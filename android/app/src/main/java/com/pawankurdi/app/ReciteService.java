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

import java.io.File;
import java.io.FileInputStream;
import java.util.Locale;

/**
 * Recitation of the Quran: plays one surah file at a time in the foreground, so it keeps playing with the screen
 * off: the copy saved by DownloadService when there is one, else streamed from mp3quran.net. The screens start it, send commands and read its state through MainActivity.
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
    private static volatile ReciteService self;

    private MediaPlayer player;
    private final Handler main = new Handler(Looper.getMainLooper());
    private boolean prepared, focusHeld, pausedByFocus;
    private int pendingSeek;
    private String base = "", reciterName = "";
    private String[] names = new String[0];
    private boolean autoNext = true;
    private MediaSession session;
    private AudioFocusRequest focusRequest;
    private BroadcastReceiver noisy;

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
            autoNext = intent.getBooleanExtra("auto", true);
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
        surah = Math.max(1, Math.min(114, s));
        pendingSeek = Math.max(0, ms);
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
                player.setDataSource(base + String.format(Locale.ROOT, "%03d.mp3", surah));
            }
            player.setOnPreparedListener(mp -> {
                prepared = true;
                if (pendingSeek > 0) mp.seekTo(pendingSeek);
                pendingSeek = 0;
                buffering = false;
                if (playing && requestFocus()) mp.start(); else playing = false;
                update();
            });
            player.setOnCompletionListener(mp -> {
                if (autoNext && surah < 114) play(surah + 1, 0); else finish();
            });
            player.setOnErrorListener((mp, what, extra) -> { failed = true; finish(); return true; });
            player.setOnInfoListener((mp, what, extra) -> {
                if (what == MediaPlayer.MEDIA_INFO_BUFFERING_START) buffering = true;
                else if (what == MediaPlayer.MEDIA_INFO_BUFFERING_END) buffering = false;
                return false;
            });
            player.prepareAsync();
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

    private void pause() {
        pausedByFocus = false;
        playing = false;
        if (player != null && prepared) {
            try { if (player.isPlaying()) player.pause(); } catch (IllegalStateException ignored) { }
        }
        update();
    }

    private void resume() {
        if (player == null) return;
        playing = true;
        if (prepared && requestFocus()) {
            try { player.start(); } catch (IllegalStateException ignored) { }
        }
        update();
    }

    private void seek(int ms) {
        if (player != null && prepared) {
            try { player.seekTo(Math.max(0, ms)); } catch (IllegalStateException ignored) { }
        } else {
            pendingSeek = Math.max(0, ms);
        }
    }

    // ---------- audio focus: pause for calls and other sound, quieter for short sounds ----------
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
        return focusHeld;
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
            } else if (change == AudioManager.AUDIOFOCUS_GAIN) {
                player.setVolume(1f, 1f);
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
        return "سوورەتا " + n;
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
                .setContentText(reciterName)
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
        session.setMetadata(new MediaMetadata.Builder()
                .putString(MediaMetadata.METADATA_KEY_TITLE, title())
                .putString(MediaMetadata.METADATA_KEY_ARTIST, reciterName)
                .build());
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
        active = false;
        playing = false;
        buffering = false;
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
