package com.pawankurdi.app;

import android.annotation.SuppressLint;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.drawable.Icon;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.storage.StorageManager;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * Saves surah recordings on the phone, one after the other, so they can be listened to without internet.
 * Files: noBackupFilesDir/quran/<reciter>/<NNN>.mp3 (kept out of cloud backups; a partial file ends in .part and is
 * continued next time). The audio tafsir ("taf") is saved the same way, a folder per surah with one file per clip
 * (quran/taf/<NNN>/<clip>.m4a) and "ok" once all are there. Runs in the foreground with one progress
 * notification; the screens read its state.
 */
public class DownloadService extends Service {
    static final String ACTION_ADD = "add";
    static final String ACTION_CANCEL = "cancel";
    private static final String CH = "quran_download";
    private static final int NOTIF_ID = 43;
    private static final int NOTIF_DONE_ID = 44;

    // read by the screens
    static volatile boolean running;
    static volatile String reciterId = "", error = "";
    static volatile int surah, done, total;
    static volatile long got, size;

    /** Mamosta Tahsin's audio tafsir, saved like a reciter. */
    static final String TAF = "taf";

    private static final class Job {
        final String rid, base, file;
        final int surah;
        final String[] clips;   // the audio tafsir: its clips for the surah
        final long bytes;
        Job(String rid, String base, String file, int surah, String[] clips, long bytes) {
            this.rid = rid; this.base = base; this.file = file; this.surah = surah; this.clips = clips; this.bytes = bytes;
        }
    }

    /** A surah file's name at a reciter's base: files[s - 1] when given (URL-encoded, a single path segment, as
     *  "031%20-%20...mp3"), else NNN.mp3. */
    static String fileName(String[] files, int s) {
        String f = files != null && s >= 1 && s <= files.length ? files[s - 1] : null;
        if (f != null && f.matches("[A-Za-z0-9%._~!*'()-]+") && !f.contains("..")) return f;
        return String.format(Locale.ROOT, "%03d.mp3", s);
    }

    private final ArrayDeque<Job> queue = new ArrayDeque<>(); // guarded by itself, like worker and gen
    private Thread worker;
    private int gen;
    private volatile HttpURLConnection current;
    private final Handler main = new Handler(Looper.getMainLooper());
    private String name = "";
    private long lastNotify;
    private boolean inForeground;

    // ---------- files ----------
    static String safe(String rid) { return rid == null ? "" : rid.replaceAll("[^a-z0-9_-]", ""); }

    static File dir(Context c, String rid) { return new File(new File(c.getNoBackupFilesDir(), "quran"), safe(rid)); }

    static File file(Context c, String rid, int s) {
        return new File(dir(c, rid), String.format(Locale.ROOT, "%03d.mp3", s));
    }

    /** Where a clip of the audio tafsir ("tafsir/002/b.m4a") is kept once saved. */
    static File tafFile(Context c, String path) {
        String rel = path.startsWith("tafsir/") ? path.substring(7) : path;
        return new File(dir(c, TAF), rel.matches("\\d{3}/[0-9a-z]{1,8}\\.m4a") ? rel : "-");
    }

    private static File tafDir(Context c, int s) { return new File(dir(c, TAF), String.format(Locale.ROOT, "%03d", s)); }

    static boolean isSaved(Context c, String rid, int s) {
        return TAF.equals(rid) ? new File(tafDir(c, s), "ok").isFile() : file(c, rid, s).isFile();
    }

    /** Each surah's audio tafsir, from data/tafsir.json in the app: {surah: {"i", "o", "b", "a": [ayahs], "z": bytes}}. */
    static org.json.JSONObject tafClips(Context c) {
        try (InputStream in = c.getAssets().open("www/data/tafsir.json")) {
            java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[16 * 1024];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            org.json.JSONObject all = new org.json.JSONObject(out.toString("UTF-8")).optJSONObject("s");
            return all == null ? new org.json.JSONObject() : all;
        } catch (IOException | org.json.JSONException e) {
            return new org.json.JSONObject();
        }
    }

    /**
     * A surah whose clips were cut again has a higher "v" (revision) in data/tafsir.json: the clips saved before
     * this app had it are thrown away once, so the new ones are fetched (and saved again) the next time.
     */
    static void dropOldTafsir(Context c) {
        android.content.SharedPreferences p = c.getSharedPreferences("tafsir_revisions", Context.MODE_PRIVATE);
        org.json.JSONObject all = tafClips(c);
        android.content.SharedPreferences.Editor ed = null;
        for (java.util.Iterator<String> it = all.keys(); it.hasNext(); ) {
            String k = it.next();
            org.json.JSONObject m = all.optJSONObject(k);
            int v = m == null ? 1 : m.optInt("v", 1);
            if (v <= 1 || p.getInt(k, 1) >= v) continue;
            File d;
            try { d = tafDir(c, Integer.parseInt(k)); } catch (NumberFormatException e) { continue; }
            File[] fs = d.listFiles();
            if (fs != null) for (File f : fs) { //noinspection ResultOfMethodCallIgnored
                f.delete();
            }
            if (ed == null) ed = p.edit();
            ed.putInt(k, v);
        }
        if (ed != null) ed.apply();
    }

    /** The file names of a surah's clips, as js/recite.js plays them. */
    static String[] clipsOf(org.json.JSONObject m) {
        List<String> out = new ArrayList<>();
        for (String k : new String[] {"i", "o", "b"}) if (m.optInt(k) == 1) out.add("o".equals(k) ? "0" : k);
        org.json.JSONArray a = m.optJSONArray("a");
        for (int i = 0; a != null && i < a.length(); i++) out.add(String.valueOf(a.optInt(i)));
        return out.toArray(new String[0]);
    }

    /** Bytes that can still be written where the recordings are kept. */
    @SuppressLint("UsableSpace") // the older way only for Android 7, which has no getAllocatableBytes
    static long free(Context c) {
        File d = c.getNoBackupFilesDir();
        if (Build.VERSION.SDK_INT >= 26) {
            try {
                StorageManager sm = c.getSystemService(StorageManager.class);
                if (sm != null) return sm.getAllocatableBytes(sm.getUuidForPath(d));
            } catch (IOException | RuntimeException ignored) { }
        }
        return d.getUsableSpace();
    }

    /** Surah numbers saved for a reciter, in order. */
    static List<Integer> saved(Context c, String rid) {
        List<Integer> out = new ArrayList<>();
        File[] fs = dir(c, rid).listFiles();
        if (fs == null) return out;
        boolean taf = TAF.equals(rid);
        for (File f : fs) {
            String n = f.getName();
            if (taf ? n.matches("\\d{3}") && new File(f, "ok").isFile() : n.matches("\\d{3}\\.mp3")) {
                int s = Integer.parseInt(n.substring(0, 3));
                if (s >= 1 && s <= 114) out.add(s);
            }
        }
        Collections.sort(out);
        return out;
    }

    /** Removes one saved surah, or all of a reciter's (surah 0). Not while that reciter is being saved. */
    static boolean delete(Context c, String rid, int s) {
        if (safe(rid).isEmpty() || (running && safe(rid).equals(reciterId))) return false;
        File d = dir(c, rid);
        File[] fs = d.listFiles();
        if (fs == null) return true;
        String prefix = s > 0 ? String.format(Locale.ROOT, TAF.equals(rid) ? "%03d" : "%03d.", s) : "";
        for (File f : fs) {
            if (!f.getName().startsWith(prefix)) continue;
            File[] inside = f.isDirectory() ? f.listFiles() : null;   // a surah of the audio tafsir
            if (inside != null) for (File x : inside) if (!x.delete()) return false;
            if (!f.delete()) return false;
        }
        if (s == 0) //noinspection ResultOfMethodCallIgnored
            d.delete();
        return true;
    }

    // ---------- commands ----------
    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? null : intent.getAction();
        if (ACTION_ADD.equals(action)) {
            startForegroundNow();
            add(safe(intent.getStringExtra("rid")), intent.getStringExtra("base"), intent.getStringArrayExtra("files"),
                    intent.getStringExtra("name"), intent.getIntArrayExtra("surahs"), intent.getStringExtra("tafBase"));
        } else if (ACTION_CANCEL.equals(action)) {
            cancel();
        } else if (!running) {
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    /** tafBase: also the audio tafsir of these surahs, after the reciter's (so that both play without internet). */
    private void add(String rid, String base, String[] files, String nm, int[] list, String tafBase) {
        synchronized (queue) {
            // one reciter at a time: asking for another one replaces what was waiting
            if (!rid.equals(reciterId) || !running) {
                queue.clear();
                if (worker != null) { gen++; worker = null; disconnect(); }
                done = 0;
                total = 0;
            }
            if (!rid.isEmpty() && base != null && base.startsWith("https://") && list != null) {
                org.json.JSONObject taf = TAF.equals(rid) ? tafClips(this) : null;
                for (int s : list) {
                    if (s < 1 || s > 114 || isSaved(this, rid, s) || queued(rid, s)) continue;
                    org.json.JSONObject m = taf == null ? null : taf.optJSONObject(String.valueOf(s));
                    if (taf != null && m == null) continue;  // no audio tafsir for this surah
                    queue.add(new Job(rid, base, fileName(files, s), s, m == null ? null : clipsOf(m), m == null ? 0 : m.optLong("z")));
                    total++;
                }
                if (taf == null && tafBase != null && tafBase.startsWith("https://")) {
                    org.json.JSONObject clips = tafClips(this);
                    for (int s : list) {
                        org.json.JSONObject m = clips.optJSONObject(String.valueOf(s));
                        if (s < 1 || s > 114 || m == null || isSaved(this, TAF, s) || queued(TAF, s)) continue;
                        queue.add(new Job(TAF, tafBase, null, s, clipsOf(m), m.optLong("z")));
                        total++;
                    }
                }
            }
            reciterId = rid;
            name = nm == null ? "" : nm;
            error = "";
            if (queue.isEmpty() && worker == null) {
                running = false;
                stopNow();
                return;
            }
            running = true;
            if (worker == null) startWorker();
        }
        update(true);
    }

    private boolean queued(String rid, int s) {
        for (Job j : queue) if (j.surah == s && j.rid.equals(rid)) return true;
        return worker != null && running && rid.equals(reciterId) && surah == s;
    }

    private void cancel() {
        synchronized (queue) {
            queue.clear();
            gen++;
            worker = null;
        }
        disconnect();
        running = false;
        error = "";
        stopNow();
    }

    private void disconnect() {
        HttpURLConnection c = current;
        if (c != null) new Thread(c::disconnect).start(); // not on the main thread: it may touch the network
    }

    // ---------- the work ----------
    private void startWorker() {
        final int myGen = gen;
        final Thread previous = worker;
        worker = new Thread(() -> work(myGen, previous), "pawan-download");
        worker.start();
    }

    private boolean stale(int myGen) {
        synchronized (queue) { return myGen != gen; }
    }

    private void work(int myGen, Thread previous) {
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        PowerManager.WakeLock wake = pm == null ? null : pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "pawan:download");
        if (wake != null) wake.acquire(6 * 60 * 60 * 1000L);
        String err = "";
        try {
            if (previous != null) previous.join(5000);
            while (true) {
                Job j;
                synchronized (queue) {
                    if (myGen != gen) return;
                    j = queue.poll();
                    if (j == null) break;
                }
                surah = j.surah;
                got = 0;
                size = 0;
                update(true);
                String fail = "net";
                for (int attempt = 0; attempt < 4 && !stale(myGen); attempt++) {
                    try {
                        fetch(j, myGen);
                        fail = "";
                        break;
                    } catch (NoSpace e) {
                        fail = "space";
                        break;
                    } catch (IOException e) {
                        if (stale(myGen)) return;
                        Thread.sleep(3000L * (attempt + 1));
                    }
                }
                if (stale(myGen)) return;
                if (!fail.isEmpty()) { err = fail; break; }
                done++;
            }
        } catch (InterruptedException ignored) {
            return;
        } finally {
            if (wake != null && wake.isHeld()) wake.release();
        }
        final String e = err;
        main.post(() -> finished(myGen, e));
    }

    private static final class NoSpace extends IOException { }

    private void fetch(Job j, int myGen) throws IOException {
        if (j.clips == null) {
            got = 0;
            fetchFile(j.base + j.file, file(this, j.rid, j.surah), myGen, true);
            return;
        }
        // the audio tafsir: each clip of the surah, then "ok"
        File d = tafDir(this, j.surah);
        if (!d.isDirectory() && !d.mkdirs()) throw new IOException("mkdir");
        got = 0;
        size = j.bytes;
        for (String k : j.clips) {
            File f = new File(d, k + ".m4a");
            if (!f.isFile()) fetchFile(j.base + String.format(Locale.ROOT, "%03d/%s.m4a", j.surah, k), f, myGen, false);
            else got += f.length();
        }
        if (!new File(d, "ok").createNewFile() && !new File(d, "ok").isFile()) throw new IOException("ok");
    }

    /** Downloads url into f (continuing a .part file). whole: f is the job's only file (its size is the job's). */
    private void fetchFile(String url, File f, int myGen, boolean whole) throws IOException {
        File part = new File(f.getPath() + ".part");
        File d = f.getParentFile();
        if (d != null && !d.isDirectory() && !d.mkdirs()) throw new IOException("mkdir");
        long have = part.isFile() ? part.length() : 0;
        long before = got;
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        current = c;
        try {
            c.setConnectTimeout(20000);
            c.setReadTimeout(30000);
            if (have > 0) c.setRequestProperty("Range", "bytes=" + have + "-");
            int code = c.getResponseCode();
            if (code == 416) { //noinspection ResultOfMethodCallIgnored
                part.delete();
                throw new IOException("range");
            }
            if (code == 200) have = 0; // the whole file came back: start again
            else if (code != 206 || have == 0) throw new IOException("http " + code);
            String type = c.getContentType();
            if (type != null && type.startsWith("text/")) throw new IOException("not audio");
            long len = c.getContentLengthLong();
            if (whole) size = len < 0 ? 0 : have + len;
            if (len > 0 && free(this) < len + 50L * 1024 * 1024) throw new NoSpace();
            got = before + have;
            byte[] buf = new byte[64 * 1024];
            try (InputStream in = c.getInputStream(); FileOutputStream out = new FileOutputStream(part, have > 0)) {
                int n;
                while ((n = in.read(buf)) > 0) {
                    if (stale(myGen)) throw new IOException("cancelled");
                    out.write(buf, 0, n);
                    got += n;
                    update(false);
                }
            } catch (IOException e) {
                String m = String.valueOf(e.getMessage());
                if (m.contains("ENOSPC") || m.contains("No space")) throw new NoSpace();
                throw e;
            }
            if (len > 0 && part.length() != have + len) throw new IOException("short");
            if (!part.renameTo(f)) throw new IOException("rename");
        } catch (IOException e) {
            got = before;   // the next try counts this file again
            throw e;
        } finally {
            current = null;
            c.disconnect();
        }
    }

    private void finished(int myGen, String err) {
        synchronized (queue) {
            if (myGen != gen) return; // cancelled, or replaced by a newer run
            if (!queue.isEmpty() && err.isEmpty()) { startWorker(); return; } // more was asked meanwhile
            queue.clear();
            worker = null;
        }
        running = false;
        error = err;
        stopNow();
        showResult(err);
    }

    // ---------- notifications ----------
    private void channel() {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = getSystemService(NotificationManager.class);
        if (nm != null && nm.getNotificationChannel(CH) == null) {
            NotificationChannel ch = new NotificationChannel(CH, "دابەزاندنا قورئانێ", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("دەمێ سوورەت بۆ گوهداریکرنا بێ ئینتەرنێت دهێنە دابەزاندن");
            ch.setShowBadge(false);
            nm.createNotificationChannel(ch);
        }
    }

    private Notification.Builder builder() {
        channel();
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP)
                .putExtra("route", "#/downloads");
        return b.setSmallIcon(R.drawable.ic_stat_adhan)
                .setColor(0xFF1F4796)
                .setShowWhen(false)
                .setContentIntent(PendingIntent.getActivity(this, 7, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
    }

    private Notification progress() {
        int t = Math.max(1, total);
        double part = size > 0 ? (double) got / size : 0;
        int pct = (int) Math.min(100, Math.floor((done + part) * 100 / t));
        PendingIntent stop = PendingIntent.getService(this, 13, new Intent(this, DownloadService.class).setAction(ACTION_CANCEL),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        return builder()
                .setContentTitle("دابەزاندنا قورئانێ" + (name.isEmpty() ? "" : " – " + name))
                .setContentText("سوورەت " + kn(Math.min(done + 1, t)) + " ژ " + kn(t) + " · " + kn(pct) + "٪")
                .setProgress(100, pct, false)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .addAction(new Notification.Action.Builder(Icon.createWithResource(this, R.drawable.ic_media_stop),
                        "راوەستاندن", stop).build())
                .build();
    }

    private void showResult(String err) {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm == null) return;
        String text = err.isEmpty() ? kn(done) + " سوورەت هاتنە دابەزاندن. نوکە بێ ئینتەرنێت گوهداری دبن."
                : "space".equals(err) ? "جهێ ڤالا ل سەر مۆبایلێ نەما."
                : "time".equals(err) ? "دەمەکێ درێژ بوو. ل پەڕێ دابەزاندنێ دیسان دەست پێ بکە، ژ وێرێ بەردەوام دبیت."
                : "ئینتەرنێت برا. ل پەڕێ دابەزاندنێ دیسان دەست پێ بکە، ژ وێرێ بەردەوام دبیت.";
        Notification n = builder()
                .setContentTitle(err.isEmpty() ? "دابەزاندن ب دوماهی هات" : "دابەزاندن راوەستا")
                .setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setAutoCancel(true)
                .build();
        try { nm.notify(NOTIF_DONE_ID, n); } catch (SecurityException ignored) { }
    }

    private void update(boolean force) {
        long now = System.currentTimeMillis();
        if (!force && now - lastNotify < 1000) return;
        lastNotify = now;
        if (!running) return;
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm == null) return;
        try { nm.notify(NOTIF_ID, progress()); } catch (SecurityException ignored) { }
    }

    private void startForegroundNow() {
        Notification n = progress();
        if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        else startForeground(NOTIF_ID, n);
        inForeground = true;
    }

    private void stopNow() {
        if (inForeground) {
            stopForeground(STOP_FOREGROUND_REMOVE);
            inForeground = false;
        }
        stopSelf();
    }

    private static String kn(long v) {
        String s = String.valueOf(v);
        StringBuilder b = new StringBuilder();
        for (char ch : s.toCharArray()) b.append(ch >= '0' && ch <= '9' ? (char) ('٠' + (ch - '0')) : ch);
        return b.toString();
    }

    /** Android 15+ allows data transfer in the background for a limited time: stop cleanly when it ends. */
    @Override
    public void onTimeout(int startId, int fgsType) {
        synchronized (queue) {
            queue.clear();
            gen++;
            worker = null;
        }
        disconnect();
        running = false;
        error = "time";
        stopNow();
        showResult("time");
    }

    @Override
    public void onDestroy() {
        synchronized (queue) {
            queue.clear();
            gen++;
            worker = null;
        }
        disconnect();
        running = false;
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
