package com.pawankurdi.app;

import android.content.Context;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Saves what is being listened to, quietly and one file after the other, where DownloadService keeps its files, so
 * it plays without internet the next time (the "save while listening" setting). A surah's recording, or all the
 * clips of its audio tafsir and then "ok". A file still coming is called .keep (DownloadService uses .part, so the
 * two never write the same file) and is continued the next time.
 */
final class Keeper {
    private static final class Job {
        final List<String> urls = new ArrayList<>();
        final List<File> files = new ArrayList<>();
        File ok;            // the audio tafsir: written once all its clips are there
        String key() { return files.isEmpty() ? "" : files.get(files.size() - 1).getPath(); }
    }

    private static final ArrayDeque<Job> queue = new ArrayDeque<>();
    private static Thread worker;
    private static String current = "";

    private Keeper() { }

    /** A reciter's surah file. */
    static void keep(Context c, String url, File f) {
        if (f.isFile() || !url.startsWith("https://")) return;
        Job j = new Job();
        j.urls.add(url);
        j.files.add(f);
        add(c, j);
    }

    /** All the clips of a surah's audio tafsir, from base ("https://.../tafsir/"). */
    static void keepTaf(Context c, String base, int surah, String[] clips) {
        if (clips == null || clips.length == 0 || DownloadService.isSaved(c, DownloadService.TAF, surah)) return;
        Job j = new Job();
        for (String k : clips) {
            String path = String.format(Locale.ROOT, "tafsir/%03d/%s.m4a", surah, k);
            j.urls.add(base + path.substring(7));
            j.files.add(DownloadService.tafFile(c, path));
        }
        j.ok = new File(j.files.get(0).getParentFile(), "ok");
        add(c, j);
    }

    private static void add(Context c, Job j) {
        final Context app = c.getApplicationContext();
        synchronized (queue) {
            String k = j.key();
            if (k.equals(current)) return;
            for (Job q : queue) if (q.key().equals(k)) return;
            queue.add(j);
            if (worker == null) {
                worker = new Thread(() -> work(app), "pawan-keep");
                worker.setPriority(Thread.MIN_PRIORITY);
                worker.start();
            }
        }
    }

    private static void work(Context c) {
        while (true) {
            Job j;
            synchronized (queue) {
                j = queue.poll();
                if (j == null) { worker = null; current = ""; return; }
                current = j.key();
            }
            try {
                for (int i = 0; i < j.files.size(); i++) {
                    File f = j.files.get(i);
                    if (!f.isFile()) fetch(c, j.urls.get(i), f);
                }
                if (j.ok != null && !j.ok.isFile() && !j.ok.createNewFile()) throw new IOException("ok");
            } catch (IOException ignored) {
                // no internet or no room: what came is kept, the rest the next time this is heard
            }
        }
    }

    private static void fetch(Context c, String url, File f) throws IOException {
        File part = new File(f.getPath() + ".keep");
        File d = f.getParentFile();
        if (d != null && !d.isDirectory() && !d.mkdirs()) throw new IOException("mkdir");
        long have = part.isFile() ? part.length() : 0;
        HttpURLConnection con = (HttpURLConnection) new URL(url).openConnection();
        try {
            con.setConnectTimeout(20000);
            con.setReadTimeout(30000);
            if (have > 0) con.setRequestProperty("Range", "bytes=" + have + "-");
            int code = con.getResponseCode();
            if (code == 416) { //noinspection ResultOfMethodCallIgnored
                part.delete();
                throw new IOException("range");
            }
            if (code == 200) have = 0;
            else if (code != 206 || have == 0) throw new IOException("http " + code);
            String type = con.getContentType();
            if (type != null && type.startsWith("text/")) throw new IOException("not audio");
            long len = con.getContentLengthLong();
            // room for it, and some left over for everything else on the phone
            if (DownloadService.free(c) < Math.max(len, 0) + 300L * 1024 * 1024) throw new IOException("space");
            byte[] buf = new byte[32 * 1024];
            try (InputStream in = con.getInputStream(); FileOutputStream out = new FileOutputStream(part, have > 0)) {
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            }
            if (len > 0 && part.length() != have + len) throw new IOException("short");
            if (f.isFile()) { //noinspection ResultOfMethodCallIgnored
                part.delete();   // DownloadService saved it meanwhile
                return;
            }
            if (!part.renameTo(f)) throw new IOException("rename");
        } finally {
            con.disconnect();
        }
    }
}
