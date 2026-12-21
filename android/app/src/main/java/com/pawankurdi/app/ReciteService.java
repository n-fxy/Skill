package com.pawankurdi.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ServiceInfo;
import android.content.res.AssetFileDescriptor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.drawable.Icon;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaMetadata;
import android.media.MediaPlayer;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Recitation of the Quran: plays one surah file at a time in the foreground, so it keeps playing with the screen
 * off: the copy saved by DownloadService when there is one, else streamed (mp3quran.net; Rayan al-Muhaisni from archive.org). The screens start it, send commands and read its state through MainActivity.
 * With the audio tafsir on, the reciter pauses between two ayahs (data/rec/<reciter>.json says where) and one of
 * Mamosta Tahsin's clips plays there (data/tafsir.json lists them): saved by DownloadService, in the app
 * (al-Fatiha) or from the website, got ready while the reciter reads so it starts at once. Where his pause is long
 * ("e"), he is paused as soon as his voice has ended, and goes on from where his next ayah starts.
 */
public class ReciteService extends Service implements AudioManager.OnAudioFocusChangeListener {
    static final String ACTION_PLAY = "play";
    static final String ACTION_TOGGLE = "toggle";
    static final String ACTION_PAUSE = "pause";
    static final String ACTION_RESUME = "resume";
    static final String ACTION_SEEK = "seek";
    static final String ACTION_STOP = "stop";
    private static final String CH = "quran_play";
    private static final int NOTIF_ID = 42;

    // read by the screens
    static volatile boolean active, playing, buffering, failed;
    static volatile int surah;
    static volatile String reciterId = "";
    /** The ayah whose tafsir is playing, 0 for the opening, -1 while the reciter reads. */
    static volatile int tafAyah = -1;
    /** The surah a tafsir clip did not come for (no internet, not saved), so the page can say why; 0 = none. */
    static volatile int tafMissed;
    private static volatile ReciteService self;
    private static final String SITE = "https://pawankurdi.pages.dev/app/";
    private static final int AT_END = Integer.MAX_VALUE;

    private MediaPlayer player;
    private final Handler main = new Handler(Looper.getMainLooper());
    private boolean prepared, focusHeld, pausedByFocus;
    private int pendingSeek;
    private String base = "", reciterName = "";
    private String[] names = new String[0];
    private String[] files;     // the surah files' names at base, when not NNN.mp3
    private boolean autoNext = true;
    private MediaSession session;
    private AudioFocusRequest focusRequest;
    private BroadcastReceiver noisy;
    private Bitmap art;                  // the app's logo, shown with the notification and on the lock screen
    private String metaOf = "";          // the title and artist last given to the session

    // the audio tafsir
    private boolean tafOn, keepOn;   // keepOn: save what is heard, for listening without internet
    private JSONObject tafList, times;    // data/tafsir.json, and data/rec/<reciter>.json
    private String timesOf = "";
    private int[] cueAt = new int[0];
    // where the reciter is paused for each cue: as his voice ends (data/rec/<id>.json "e"), when that is before the
    // stop; after the clips he goes on from the stop itself (resumeAt), so his pause is not heard twice as long
    private int[] cuePause = new int[0];
    private int resumeAt = -1;
    private String[][] cueClips = new String[0][];
    private int[][] cueAyahs = new int[0][];   // the ayah each clip explains (0: the opening)
    private int cue;                     // the next one
    private boolean wholeCue;            // the next loadCues keeps all the clips of the first cue ahead
    // parts of the file that are not of the surah (data/rec/<id>.json "x": al-Fatiha in a recording made in prayer),
    // passed over: {from, to} ms; {from, 0}: from there to its end (another surah after it), where the surah ends
    private int[] skipFrom = new int[0], skipTo = new int[0];
    private MediaPlayer taf;
    private boolean tafPrepared, endAfterTaf;
    // the next clip, got ready while the reciter (or the clip before it) plays, so it starts at once
    private MediaPlayer pre;
    private String preFor;
    private boolean preReady;
    private final ArrayDeque<String> clips = new ArrayDeque<>();
    private final ArrayDeque<Integer> clipAyahs = new ArrayDeque<>();
    private String tafBy = "";
    private final Runnable watch = this::watchCue;

    /** Position in the current surah file in ms, or -1. */
    static int position() {
        ReciteService s = self;
        MediaPlayer p = s == null ? null : s.player;
        if (p == null || !s.prepared) return -1;
        try { return p.getCurrentPosition(); } catch (IllegalStateException e) { return -1; }
    }

    /** Pauses the recitation (e.g. when the adhan starts). */
    static void pauseIfPlaying(Context c) {
        if (active && playing) {
            try { c.startService(new Intent(c, ReciteService.class).setAction(ACTION_PAUSE)); } catch (RuntimeException ignored) { }
        }
    }

    @Override
    public void onCreate() {
        super.onCreate();
        self = this;
        session = new MediaSession(this, "pawan-quran");
        session.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { resume(); }
            @Override public void onPause() { pause(); }
            @Override public void onStop() { finish(); }
        });
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? ACTION_STOP : intent.getAction();
        if (ACTION_PLAY.equals(action)) {
            base = str(intent.getStringExtra("base"));
            reciterId = str(intent.getStringExtra("rid"));
            reciterName = str(intent.getStringExtra("name"));
            String[] n = intent.getStringArrayExtra("names");
            if (n != null) names = n;
            files = intent.getStringArrayExtra("files");
            autoNext = intent.getBooleanExtra("auto", true);
            tafOn = intent.getBooleanExtra("taf", false);
            keepOn = intent.getBooleanExtra("keep", false);
            tafBy = str(intent.getStringExtra("by"));
            active = true;
            startForegroundNow();
            play(intent.getIntExtra("surah", 1), intent.getIntExtra("ms", 0));
        } else if (!active) {
            stopSelf();
        } else if (ACTION_TOGGLE.equals(action)) {
            if (playing) pause(); else resume();
        } else if (ACTION_PAUSE.equals(action)) {
            pause();
        } else if (ACTION_RESUME.equals(action)) {
            resume();
        } else if (ACTION_SEEK.equals(action)) {
            seek(intent.getIntExtra("ms", 0));
        } else {
            finish();
        }
        return START_NOT_STICKY;
    }

    private static String str(String s) { return s == null ? "" : s; }

    private boolean online() {
        ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        if (cm == null) return true;
        Network n = cm.getActiveNetwork();
        if (n == null) return false;
        NetworkCapabilities c = cm.getNetworkCapabilities(n);
        return c == null || c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    private void play(int s, int ms) {
        releasePlayer();
        stopTafsir();
        surah = Math.max(1, Math.min(114, s));
        tafMissed = 0;
        pendingSeek = Math.max(0, ms);
        loadCues(surah, pendingSeek);
        failed = false;
        buffering = true;
        playing = true;
        File saved = DownloadService.file(this, reciterId, surah);
        if (!saved.isFile() && !online()) {
            // not downloaded and no internet: say so now instead of letting the player try for half a minute
            failed = true;
            finish();
            return;
        }
        if (keepOn) keep(saved);
        try {
            player = new MediaPlayer();
            player.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            player.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK);
            if (saved.isFile()) {
                // downloaded for listening without internet
                try (FileInputStream in = new FileInputStream(saved)) { player.setDataSource(in.getFD()); }
            } else {
                player.setDataSource(base + DownloadService.fileName(files, surah));
            }
            player.setOnPreparedListener(mp -> {
                prepared = true;
                int from = pendingSeek, to = pastSkip(pendingSeek);
                if (to > 0) mp.seekTo(to);
                pendingSeek = 0;
                buffering = tafAyah >= 0 && !tafPrepared;
                if (tafAyah >= 0) { update(); return; }  // the opening is playing: the reciter waits for it
                if (from == 0 && cue < cueAt.length && cueAt[cue] == 0) { startCue(); return; }
                if (playing && requestFocus()) mp.start(); else playing = false;
                update();
                watchSoon(0);
            });
            player.setOnCompletionListener(mp -> fileEnded());
            player.setOnErrorListener((mp, what, extra) -> { failed = true; finish(); return true; });
            player.setOnInfoListener((mp, what, extra) -> {
                if (what == MediaPlayer.MEDIA_INFO_BUFFERING_START) buffering = true;
                else if (what == MediaPlayer.MEDIA_INFO_BUFFERING_END) buffering = false;
                return false;
            });
            player.prepareAsync();
            // the opening does not wait for the reciter's file
            if (pendingSeek == 0 && cue < cueAt.length && cueAt[cue] == 0) startCue();
            final MediaPlayer mine = player;
            main.postDelayed(() -> {
                if (player == mine && !prepared && active) { failed = true; finish(); }
            }, 45000);
        } catch (Exception e) {
            failed = true;
            finish();
            return;
        }
        listenNoisy(true);
        update();
    }

    /** Saves this surah (and its audio tafsir) quietly while it is heard, unless it is saved already. */
    private void keep(File saved) {
        if (!online()) return;
        if (!saved.isFile()) Keeper.keep(this, base + DownloadService.fileName(files, surah), saved);
        if (!tafOn || tafList == null || cueAt.length == 0) return;   // no tafsir with this reciter here
        JSONObject all = tafList.optJSONObject("s"), m = all == null ? null : all.optJSONObject(String.valueOf(surah));
        String[] cl = m == null ? null : DownloadService.clipsOf(m);
        if (cl == null || cl.length == 0) return;
        try { getAssets().open(String.format(Locale.ROOT, "www/tafsir/%03d/%s.m4a", surah, cl[0])).close(); return; }
        catch (IOException inTheApp) { /* not in the app: from the website */ }
        Keeper.keepTaf(this, SITE + "tafsir/", surah, cl);
    }

    /** The surah is over (its file ended, or what follows in it is not of the surah): the last tafsir, then the next. */
    private void fileEnded() {
        if (cue < cueAt.length && cueAt[cue] == AT_END) { endAfterTaf = true; startCue(); return; }
        surahDone();
    }

    private void surahDone() {
        // the next surah the reciter has: data/rec/<id>.json gives size 0 to one that is not on the internet from him
        int next = surah + 1;
        JSONArray sizes = times == null ? null : times.optJSONArray("s");
        while (sizes != null && next <= 114 && sizes.optLong(next - 1, 1) == 0) next++;
        if (autoNext && next <= 114) play(next, 0); else finish();
    }

    private void pause() {
        pausedByFocus = false;
        playing = false;
        MediaPlayer p = tafAyah >= 0 ? (tafPrepared ? taf : null) : (prepared ? player : null);
        if (p != null) {
            try { if (p.isPlaying()) p.pause(); } catch (IllegalStateException ignored) { }
        }
        update();
    }

    private void resume() {
        if (player == null && tafAyah < 0) return;
        AudioManager am = (AudioManager) getSystemService(AUDIO_SERVICE);
        if (am != null && inCall(am)) { againForCall(); return; }
        playing = true;
        MediaPlayer p = tafAyah >= 0 ? (tafPrepared ? taf : null) : (prepared ? player : null);
        if (p != null && requestFocus()) {
            try { p.start(); } catch (IllegalStateException ignored) { }
        }
        update();
        watchSoon(0);
    }

    /**
     * Played during a call: the system keeps players that were there when the call began silent until it ends (new
     * ones are heard), so the surah starts again where it was with new ones; in his tafsir, that ayah's tafsir again.
     */
    private void againForCall() {
        int at = pendingSeek;
        if (player != null && prepared) {
            try { at = player.getCurrentPosition(); } catch (IllegalStateException ignored) { }
        }
        if (tafAyah >= 0 && cue > 0 && cueAt[cue - 1] != AT_END) { at = Math.max(0, cueAt[cue - 1] - 1); wholeCue = true; }
        play(surah, at);
    }

    private void seek(int ms) {
        ms = Math.max(0, ms);
        boolean wasTaf = tafAyah >= 0 || endAfterTaf;
        stopTafsir();
        loadCues(surah, ms);
        if (player != null && prepared) {
            try { player.seekTo(pastSkip(ms)); } catch (IllegalStateException ignored) { }
            if (ms == 0 && cue < cueAt.length && cueAt[cue] == 0) { startCue(); return; }
            if (wasTaf && playing && requestFocus()) {
                try { player.start(); } catch (IllegalStateException ignored) { }
            }
        } else {
            pendingSeek = ms;
        }
        update();
        watchSoon(0);
    }

    // ---------- the audio tafsir ----------
    private JSONObject asset(String path) {
        try (InputStream in = getAssets().open(path)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[16 * 1024];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return new JSONObject(new String(out.toByteArray(), StandardCharsets.UTF_8));
        } catch (IOException | JSONException e) {
            return null;
        }
    }

    private static boolean has(JSONArray a, int v) {
        for (int i = 0; a != null && i < a.length(); i++) if (a.optInt(i) == v) return true;
        return false;
    }

    /**
     * The cues of a surah still ahead when its file plays from ms (the same as cuesOf in js/recite.js). The tafsir of
     * an ayah stops the reciter where the next ayah starts, or where data/rec/<id>.json "c" has his stop after it
     * (tools/aligner/stops.py); where he goes on into the next ayah without one ("c" 0), it waits for his next stop,
     * and the ayahs' explanations play there one after the other.
     */
    private void loadCues(int s, int ms) {
        List<Integer> when = new ArrayList<>();
        List<List<String>> what = new ArrayList<>();
        List<List<Integer>> whose = new ArrayList<>();   // the ayah each clip explains
        List<List<Integer>> past = new ArrayList<>();    // from where in the file a clip is not wanted (the ayah was skipped)
        List<Integer> leads = new ArrayList<>();          // how long before it the reciter is paused
        JSONObject m = null;
        JSONArray st = null;
        if (!reciterId.equals(timesOf)) {
            times = asset("www/data/rec/" + DownloadService.safe(reciterId) + ".json");
            timesOf = reciterId;
        }
        loadSkips(s);
        if (tafOn) {
            if (tafList == null) tafList = asset("www/data/tafsir.json");
            JSONObject all = tafList == null ? null : tafList.optJSONObject("s");
            JSONArray t = times == null ? null : times.optJSONArray("t");
            m = all == null ? null : all.optJSONObject(String.valueOf(s));
            st = t == null ? null : t.optJSONArray(s - 1);
        }
        if (m != null && st != null && st.length() > 0) {
            String dir = String.format(Locale.ROOT, "tafsir/%03d/", s), ext = "." + tafList.optString("x", "m4a");
            JSONObject stops = times.optJSONObject("c");
            stops = stops == null ? null : stops.optJSONObject(String.valueOf(s));
            JSONObject early = times.optJSONObject("e");
            early = early == null ? null : early.optJSONObject(String.valueOf(s));
            int first = st.optInt(0);
            List<String> head = new ArrayList<>();
            if (m.optInt("i") == 1) {
                // al-Fatiha: his isti'adha after the reciter's, then his opening words (first, with a reciter without it)
                boolean ist = has(times.optJSONArray("i"), s);
                if (ist) head.add("i");
                if (m.optInt("o") == 1) head.add("0");
                addCue(when, what, whose, past, leads, ist ? first : 0, ist ? lead(early, 0) : 0, head, 0, 0, dir, ext);
            } else {
                // his opening words before the reciter starts, and his basmala after the reciter's (before it, when
                // the reciter goes on from his basmala into the surah without a stop)
                if (m.optInt("o") == 1) head.add("0");
                boolean basmala = m.optInt("b") == 1;
                int after = stops != null && stops.has("0") ? stops.optInt("0") : first;
                if (basmala && after <= 300) head.add("b");
                addCue(when, what, whose, past, leads, 0, 0, head, 0, 0, dir, ext);
                if (basmala && after > 300) addCue(when, what, whose, past, leads, after, lead(early, 0), Collections.singletonList("b"), 0, 0, dir, ext);
            }
            JSONArray a = m.optJSONArray("a");
            List<String> wait = new ArrayList<>();
            for (int k = 1; a != null && k <= st.length(); k++) {
                if (has(a, k)) wait.add(String.valueOf(k));
                if (wait.isEmpty()) continue;
                int next = k < st.length() ? st.optInt(k) : AT_END;
                int stop = next == AT_END || stops == null ? next : stops.optInt(String.valueOf(k), next);
                if (stop == 0 && next != AT_END) continue;   // no stop after it: with the next stop
                addCue(when, what, whose, past, leads, stop == 0 ? AT_END : stop, stop == 0 ? 0 : lead(early, k), wait, -1, 0, dir, ext);
                // each clip waiting there is not wanted from its next ayah's start on
                List<Integer> ks = whose.get(whose.size() - 1), from = past.get(past.size() - 1);
                for (int j = 0; j < ks.size(); j++) from.set(j, ks.get(j) < st.length() ? st.optInt(ks.get(j)) : AT_END);
                wait = new ArrayList<>();
            }
        }
        List<Integer> at = new ArrayList<>(), pz = new ArrayList<>();
        List<String[]> cl = new ArrayList<>();
        List<int[]> ay = new ArrayList<>();
        for (int i = 0; i < when.size(); i++) {
            int t = when.get(i);
            if (!(t > ms || (ms == 0 && t == 0))) continue;
            boolean all = wholeCue && at.isEmpty();
            List<String> c = new ArrayList<>();
            List<Integer> w = new ArrayList<>();
            for (int j = 0; j < what.get(i).size(); j++) {
                int from = past.get(i).get(j);
                if (all || from == 0 || from > ms) { c.add(what.get(i).get(j)); w.add(whose.get(i).get(j)); }
            }
            if (c.isEmpty()) continue;
            int[] wa = new int[w.size()];
            for (int j = 0; j < wa.length; j++) wa[j] = w.get(j);
            at.add(t);
            pz.add(t == AT_END ? t : t - leads.get(i));
            cl.add(c.toArray(new String[0]));
            ay.add(wa);
        }
        wholeCue = false;
        cueAt = new int[at.size()];
        cuePause = new int[at.size()];
        for (int i = 0; i < cueAt.length; i++) { cueAt[i] = at.get(i); cuePause[i] = pz.get(i); }
        cueClips = cl.toArray(new String[0][]);
        cueAyahs = ay.toArray(new int[0][]);
        cue = 0;
    }

    /** One cue: its clips (file keys), each explaining ayah (or, with -1, the ayah its key names). */
    private static void addCue(List<Integer> when, List<List<String>> what, List<List<Integer>> whose,
                               List<List<Integer>> past, List<Integer> leads, int at, int lead, List<String> keys,
                               int ayah, int from, String dir, String ext) {
        if (keys.isEmpty()) return;
        leads.add(Math.max(0, Math.min(lead, at)));
        List<String> c = new ArrayList<>();
        List<Integer> w = new ArrayList<>(), p = new ArrayList<>();
        for (String k : keys) {
            c.add(dir + k + ext);
            w.add(ayah >= 0 ? ayah : Integer.parseInt(k));
            p.add(from);
        }
        when.add(at);
        what.add(c);
        whose.add(w);
        past.add(p);
    }

    /** How long before his stop after ayah k (0: before ayah 1) the reciter's voice has ended, from "e". */
    private static int lead(JSONObject early, int k) {
        return early == null ? 0 : early.optInt(String.valueOf(k), 0);
    }

    private void loadSkips(int s) {
        JSONObject x = times == null ? null : times.optJSONObject("x");
        JSONArray a = x == null ? null : x.optJSONArray(String.valueOf(s));
        int n = a == null ? 0 : a.length();
        skipFrom = new int[n];
        skipTo = new int[n];
        for (int i = 0; i < n; i++) {
            JSONArray r = a.optJSONArray(i);
            skipFrom[i] = r == null ? 0 : r.optInt(0);
            skipTo[i] = r == null ? 0 : r.optInt(1);
        }
    }

    /** Where the reciter goes on from ms: past the skip it is in, if any. */
    private int pastSkip(int ms) {
        for (int i = 0; i < skipFrom.length; i++) if (ms >= skipFrom[i] - 30 && ms < skipTo[i] - 200) return skipTo[i];
        return ms;
    }

    private boolean watching() {
        return active && (skipFrom.length > 0 || (cue < cueAt.length && cueAt[cue] != AT_END));
    }

    /** Checks the reciter's position often enough to stop right between the two ayahs (and to pass over a skip). */
    private void watchSoon(int delay) {
        main.removeCallbacks(watch);
        if (watching()) main.postDelayed(watch, delay);
    }

    private void watchCue() {
        if (!watching()) return;
        int wait = 250;
        if (tafAyah < 0 && player != null && prepared && playing) {
            int pos;
            try { pos = player.getCurrentPosition(); } catch (IllegalStateException e) { pos = -1; }
            if (pos >= 0) {
                int next = cue < cueAt.length ? cuePause[cue] : AT_END;
                int to = pastSkip(pos);
                for (int i = 0; i < skipFrom.length; i++) {
                    if (skipTo[i] <= skipFrom[i] && pos >= skipFrom[i] - 30) {   // the rest of the file is not of it
                        try { player.pause(); } catch (IllegalStateException ignored) { }
                        fileEnded();
                        return;
                    }
                }
                if (to != pos) {
                    try { player.seekTo(to); } catch (IllegalStateException ignored) { }
                    main.postDelayed(this::update, 300);   // the lock screen's position, once there
                    main.postDelayed(watch, 250);
                    return;
                }
                for (int f : skipFrom) if (f > pos) next = Math.min(next, f);
                if (cue < cueAt.length && cueAt[cue] != AT_END && pos >= cuePause[cue] - 30) { startCue(); return; }
                if (cue < cueAt.length && (cueAt[cue] == AT_END ? duration() - pos : cuePause[cue] - pos) < 30000) {
                    preload(cueClips[cue][0]);
                }
                if (next != AT_END) wait = Math.max(20, Math.min(250, next - pos - 60));
            }
        }
        main.postDelayed(watch, wait);
    }

    /** Pauses the reciter and plays the clips of the next cue. */
    private void startCue() {
        if (cue >= cueAt.length) return;
        main.removeCallbacks(watch);
        if (player != null && prepared) {
            try { if (player.isPlaying()) player.pause(); } catch (IllegalStateException ignored) { }
        }
        tafAyah = cueAyahs[cue][0];
        resumeAt = cuePause[cue] < cueAt[cue] ? cueAt[cue] : -1;
        clips.clear();
        clipAyahs.clear();
        for (int i = 0; i < cueClips[cue].length; i++) { clips.add(cueClips[cue][i]); clipAyahs.add(cueAyahs[cue][i]); }
        cue++;
        nextClip();
    }

    private void releaseTaf() {
        tafPrepared = false;
        if (taf != null) {
            try { taf.stop(); } catch (IllegalStateException ignored) { }
            taf.release();
            taf = null;
        }
    }

    private void nextClip() {
        releaseTaf();
        String c = clips.poll();
        Integer ayah = clipAyahs.poll();
        if (c == null) { endTafsir(); return; }
        if (ayah != null) tafAyah = ayah;   // the ayahs he went on through are explained one after the other
        if (pre != null && c.equals(preFor)) {
            taf = pre;                      // got ready while the reciter read
            tafPrepared = preReady;
            pre = null;
            preFor = null;
            preReady = false;
        } else {
            dropPre();
            try {
                taf = open(c);
            } catch (IOException | RuntimeException e) {
                if (!online()) tafMissed = surah;
                main.post(this::nextClip);  // the next clip, or the reciter, at once
                return;
            }
        }
        buffering = !tafPrepared;
        if (tafPrepared && playing && requestFocus()) {
            try { taf.start(); } catch (IllegalStateException ignored) { }
        }
        preload(clips.peek());              // the one after it, ready when it ends
        update();
    }

    /** A player for the clip c, being prepared: the saved copy, the app's own, or the website's (IOException: offline). */
    private MediaPlayer open(String c) throws IOException {
        MediaPlayer mp = new MediaPlayer();
        try {
            mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            mp.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK);
            File saved = DownloadService.tafFile(this, c);
            if (saved.isFile()) {
                // downloaded for listening without internet
                try (FileInputStream in = new FileInputStream(saved)) { mp.setDataSource(in.getFD()); }
            } else {
                try (AssetFileDescriptor fd = getAssets().openFd("www/" + c)) {
                    mp.setDataSource(fd);  // in the app
                } catch (IOException notInApp) {
                    if (!online()) throw new IOException("offline");
                    mp.setDataSource(SITE + c);
                }
            }
            mp.setOnPreparedListener(x -> {
                if (x == taf) {
                    tafPrepared = true;
                    buffering = false;
                    if (playing && requestFocus()) x.start();
                    update();
                } else if (x == pre) {
                    preReady = true;
                }
            });
            mp.setOnCompletionListener(x -> { if (x == taf) nextClip(); });
            mp.setOnErrorListener((x, what, extra) -> {
                if (x == taf) {
                    if (!online()) tafMissed = surah;
                    nextClip();
                } else if (x == pre) {
                    x.release();            // preFor stays: not tried again before its time
                    pre = null;
                    preReady = false;
                }
                return true;
            });
            mp.prepareAsync();
            return mp;
        } catch (IOException | RuntimeException e) {
            mp.release();
            throw e;
        }
    }

    /** Gets the clip c ready before it is wanted (once: a clip that could not be had is not tried again until then). */
    private void preload(String c) {
        if (c == null || c.equals(preFor)) return;
        dropPre();
        preFor = c;
        try { pre = open(c); } catch (IOException | RuntimeException e) { pre = null; }
    }

    private void dropPre() {
        if (pre != null) {
            try { pre.release(); } catch (RuntimeException ignored) { }
        }
        pre = null;
        preFor = null;
        preReady = false;
    }

    private int duration() {
        int d;
        try { d = player != null && prepared ? player.getDuration() : -1; } catch (IllegalStateException e) { d = -1; }
        return d > 0 ? d : AT_END;
    }

    /** The clips are over: the reciter goes on (or the surah is over). */
    private void endTafsir() {
        releaseTaf();
        tafAyah = -1;
        buffering = player != null && !prepared;
        int from = resumeAt;
        resumeAt = -1;
        if (endAfterTaf) { endAfterTaf = false; surahDone(); return; }
        if (from >= 0 && player != null && prepared) {
            // on from his stop: the rest of his pause would only keep the listener waiting
            try { if (player.getCurrentPosition() < from) player.seekTo(from); } catch (IllegalStateException ignored) { }
        }
        if (player != null && prepared && playing && requestFocus()) {
            try { player.start(); } catch (IllegalStateException ignored) { }
        }
        update();
        watchSoon(0);
    }

    private void stopTafsir() {
        main.removeCallbacks(watch);
        clips.clear();
        clipAyahs.clear();
        releaseTaf();
        dropPre();
        tafAyah = -1;
        resumeAt = -1;
        endAfterTaf = false;
    }

    // ---------- audio focus: pause for calls and other sound, quieter for short sounds ----------
    /**
     * True when it may play. During a call the system gives the sound to no one else, but a surah the user starts then
     * still plays (with the call); the sound is asked for again every few seconds, so it is held once the call is over.
     */
    private boolean requestFocus() {
        if (focusHeld) return true;
        AudioManager am = (AudioManager) getSystemService(AUDIO_SERVICE);
        if (am == null) return true;
        int r;
        if (Build.VERSION.SDK_INT >= 26) {
            if (focusRequest == null) {
                focusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                        .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                        .setOnAudioFocusChangeListener(this)
                        .build();
            }
            r = am.requestAudioFocus(focusRequest);
        } else {
            r = requestFocusLegacy(am);
        }
        focusHeld = r == AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
        if (focusHeld) return true;
        // the call's hold on the sound can outlast it by a moment: asked again for a while after it, too
        long now = SystemClock.uptimeMillis();
        if (inCall(am)) refocusUntil = now + 30000;
        if (now >= refocusUntil) return false;
        main.removeCallbacks(refocus);
        main.postDelayed(refocus, 4000);
        return true;
    }

    private long refocusUntil;

    private final Runnable refocus = () -> {
        if (active && playing && !focusHeld) requestFocus();
    };

    private static boolean inCall(AudioManager am) {
        int m = am.getMode();
        return m == AudioManager.MODE_IN_CALL || m == AudioManager.MODE_IN_COMMUNICATION || m == AudioManager.MODE_RINGTONE
                || (Build.VERSION.SDK_INT >= 30 && m == AudioManager.MODE_CALL_SCREENING)
                || (Build.VERSION.SDK_INT >= 33 && m == AudioManager.MODE_COMMUNICATION_REDIRECT)
                || (Build.VERSION.SDK_INT >= 33 && m == AudioManager.MODE_CALL_REDIRECT);
    }

    @SuppressWarnings("deprecation")
    private int requestFocusLegacy(AudioManager am) {
        return am.requestAudioFocus(this, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN);
    }

    @SuppressWarnings("deprecation")
    private void abandonFocus() {
        if (!focusHeld) return;
        focusHeld = false;
        AudioManager am = (AudioManager) getSystemService(AUDIO_SERVICE);
        if (am == null) return;
        if (Build.VERSION.SDK_INT >= 26 && focusRequest != null) am.abandonAudioFocusRequest(focusRequest);
        else am.abandonAudioFocus(this);
    }

    @Override
    public void onAudioFocusChange(int change) {
        if (player == null) return;
        try {
            if (change == AudioManager.AUDIOFOCUS_LOSS) {
                focusHeld = false;
                pause();
            } else if (change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
                if (playing) { pause(); pausedByFocus = true; }
            } else if (change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK) {
                player.setVolume(0.3f, 0.3f);
                if (taf != null) taf.setVolume(0.3f, 0.3f);
            } else if (change == AudioManager.AUDIOFOCUS_GAIN) {
                player.setVolume(1f, 1f);
                if (taf != null) taf.setVolume(1f, 1f);
                if (pausedByFocus) resume();
            }
        } catch (IllegalStateException ignored) { }
    }

    /** Pause when headphones are taken out. */
    private void listenNoisy(boolean on) {
        if (on && noisy == null) {
            noisy = new BroadcastReceiver() {
                @Override public void onReceive(Context c, Intent i) { pause(); }
            };
            IntentFilter f = new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY);
            if (Build.VERSION.SDK_INT >= 33) registerReceiver(noisy, f, Context.RECEIVER_NOT_EXPORTED);
            else registerReceiver(noisy, f);
        } else if (!on && noisy != null) {
            try { unregisterReceiver(noisy); } catch (IllegalArgumentException ignored) { }
            noisy = null;
        }
    }

    // ---------- notification and lock-screen controls ----------
    private String title() {
        String n = surah >= 1 && surah <= names.length ? names[surah - 1] : String.valueOf(surah);
        int t = tafAyah;
        return "سوورەتا " + n + (t == 0 ? " – " + opening() : t > 0 ? " – تەفسیرا ئایەتا " + kurdish(t) : "");
    }

    /** What is heard before the first ayah: his opening words, or (only) his basmala. */
    private String opening() {
        JSONObject all = tafList == null ? null : tafList.optJSONObject("s");
        JSONObject m = all == null ? null : all.optJSONObject(String.valueOf(surah));
        return m != null && m.optInt("o") != 1 && m.optInt("b") == 1 ? "بسم الله الرحمن الرحیم" : "پێشەکی";
    }

    private String artist() {
        return tafAyah >= 0 && !tafBy.isEmpty() ? tafBy : reciterName;
    }

    private static String kurdish(int n) {
        StringBuilder b = new StringBuilder(String.valueOf(n));
        for (int i = 0; i < b.length(); i++) b.setCharAt(i, (char) ('٠' + (b.charAt(i) - '0')));
        return b.toString();
    }

    /** The app's logo (www/icons/icon-512.png), read once; null if it cannot be read. */
    private Bitmap art() {
        if (art == null) {
            try (InputStream in = getAssets().open("www/icons/icon-512.png")) {
                Bitmap b = BitmapFactory.decodeStream(in);
                // smaller, as it is sent to the system with every change of the metadata
                art = b == null ? null : Bitmap.createScaledBitmap(b, 256, 256, true);
            } catch (IOException | RuntimeException | OutOfMemoryError ignored) { }
        }
        return art;
    }

    private PendingIntent action(String a, int code) {
        return PendingIntent.getService(this, code, new Intent(this, ReciteService.class).setAction(a),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private Notification notification() {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null && nm.getNotificationChannel(CH) == null) {
                NotificationChannel ch = new NotificationChannel(CH, "خواندنا قورئانێ", NotificationManager.IMPORTANCE_LOW);
                ch.setDescription("دەمێ قورئان دهێتە خواندن");
                ch.setShowBadge(false);
                nm.createNotificationChannel(ch);
            }
        }
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP)
                .putExtra("route", "#/surah/" + surah);
        b.setSmallIcon(R.drawable.ic_stat_adhan)
                .setColor(0xFF1F4796)
                .setContentTitle(title())
                .setContentText(artist())
                .setLargeIcon(art())
                .setShowWhen(false)
                .setOngoing(true)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setCategory(Notification.CATEGORY_TRANSPORT)
                .setContentIntent(PendingIntent.getActivity(this, 6, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT))
                .setDeleteIntent(action(ACTION_STOP, 12))
                .addAction(new Notification.Action.Builder(
                        Icon.createWithResource(this, playing ? R.drawable.ic_media_pause : R.drawable.ic_media_play),
                        playing ? "راوەستان" : "خواندن", action(ACTION_TOGGLE, 10)).build())
                .addAction(new Notification.Action.Builder(
                        Icon.createWithResource(this, R.drawable.ic_media_stop), "داخستن", action(ACTION_STOP, 11)).build())
                .setStyle(new Notification.MediaStyle().setMediaSession(session.getSessionToken()).setShowActionsInCompactView(0, 1));
        return b.build();
    }

    private void startForegroundNow() {
        Notification n = notification();
        if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        else startForeground(NOTIF_ID, n);
    }

    private void update() {
        if (!active) return;
        session.setActive(true);
        String t = title(), r = artist();
        if (!(t + "\n" + r).equals(metaOf)) {
            metaOf = t + "\n" + r;
            MediaMetadata.Builder m = new MediaMetadata.Builder()
                    .putString(MediaMetadata.METADATA_KEY_TITLE, t)
                    .putString(MediaMetadata.METADATA_KEY_ARTIST, r)
                    .putString(MediaMetadata.METADATA_KEY_ALBUM, "پاوان");
            Bitmap a = art();
            if (a != null) {
                m.putBitmap(MediaMetadata.METADATA_KEY_ART, a)
                        .putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, a)
                        .putBitmap(MediaMetadata.METADATA_KEY_DISPLAY_ICON, a);
            }
            session.setMetadata(m.build());
        }
        int pos = Math.max(0, position());
        session.setPlaybackState(new PlaybackState.Builder()
                .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE | PlaybackState.ACTION_STOP)
                .setState(buffering && playing ? PlaybackState.STATE_BUFFERING : playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED,
                        pos, playing ? 1f : 0f)
                .build());
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm != null) {
            try { nm.notify(NOTIF_ID, notification()); } catch (SecurityException ignored) { }
        }
    }

    private void releasePlayer() {
        prepared = false;
        if (player != null) {
            try { player.stop(); } catch (IllegalStateException ignored) { }
            player.release();
            player = null;
        }
    }

    private void finish() {
        main.removeCallbacks(refocus);
        active = false;
        playing = false;
        buffering = false;
        stopTafsir();
        releasePlayer();
        abandonFocus();
        listenNoisy(false);
        session.setActive(false);
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
    }

    @Override
    public void onDestroy() {
        main.removeCallbacksAndMessages(null);
        if (active) finish();
        session.release();
        if (self == this) self = null;
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
