package com.pawankurdi.app;

import android.app.Activity;
import android.app.AlarmManager;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.WallpaperManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.text.Layout;
import android.text.StaticLayout;
import android.text.TextDirectionHeuristics;
import android.text.TextPaint;
import android.util.Base64;
import android.util.DisplayMetrics;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Calendar;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * The Hijri date under the clock on the lock screen (a setting, off unless chosen). Apps cannot write on the lock
 * screen itself, so the date is drawn into the lock-screen wallpaper: the user's own ("auto", the home screen's, once
 * the user lets the app read it: Android 11 and later ask for "all files access" for that), a photo the user picks, or a plain
 * dark one. Drawn again just after midnight, after a restart or a clock change, and when the app opens (only when the
 * day or a setting changed); with "auto", a wallpaper the user put there since is taken in first. Turned off, the
 * picture goes back without the date (the plain one: the home-screen wallpaper shows there again).
 */
public class HijriLock extends BroadcastReceiver {
    static final String ACTION = "com.pawankurdi.app.HIJRI_DAY";
    private static final String PREFS = "hijri";
    /** text sizes, a share of the screen's width: Kurdish in Ruqaa calligraphy, English in the phone's font */
    static final float AR = 0.075f, SIZE = 0.05f;
    static final float POS = 0.26f; // just under the clock and its date, as most phones put them
    private static final ExecutorService ONE = Executors.newSingleThreadExecutor();

    // as in www/js/util.js
    static final String[] HIJRI = {"محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب",
            "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"};
    static final String[] HIJRI_EN = {"Muharram", "Safar", "Rabi' al-Awwal", "Rabi' al-Akhir", "Jumada al-Ula", "Jumada al-Akhirah",
            "Rajab", "Sha'ban", "Ramadan", "Shawwal", "Dhu al-Qa'dah", "Dhu al-Hijjah"};

    @Override
    public void onReceive(Context c, Intent intent) {
        if (!ACTION.equals(intent.getAction())) return;
        final PendingResult r = goAsync();
        final Context app = c.getApplicationContext();
        ONE.execute(() -> {
            try { update(app); } finally { r.finish(); }
        });
    }

    /** What the settings page shows. */
    static JSONObject state(Context c) {
        SharedPreferences p = prefs(c);
        int[] s = screen(c);
        JSONObject o = new JSONObject();
        try {
            o.put("ok", canSet(c)).put("on", on(c)).put("bg", p.getString("bg", ""))
                    .put("read", canRead(c)).put("ask", Build.VERSION.SDK_INT >= 30)
                    .put("v", p.getLong("photo", 0)).put("w", s[0]).put("h", s[1]).put("text", String.join("|", today(c)))
                    .put("lang", p.getString("lang", "ku"));
        } catch (JSONException ignored) { }
        return o;
    }

    static boolean on(Context c) {
        SharedPreferences p = prefs(c);
        return p.getBoolean("on", false) && !p.getString("bg", "").isEmpty();
    }

    /** Takes what changed ({on, bg: "plain"|"auto", adj}); call update() after it. */
    static void set(Context c, String json) {
        SharedPreferences.Editor e = prefs(c).edit();
        try {
            JSONObject o = new JSONObject(json);
            if (o.has("on")) e.putBoolean("on", o.getBoolean("on"));
            if ("plain".equals(o.optString("bg"))) e.putString("bg", "plain");
            if ("auto".equals(o.optString("bg"))) e.putString("bg", "auto").putBoolean("fetch", true); // taken in by update()
            String lang = o.optString("lang");
            if ("ku".equals(lang) || "en".equals(lang)) e.putString("lang", lang);
            if (o.has("adj")) e.putInt("adj", Math.max(-2, Math.min(2, o.getInt("adj"))));
        } catch (JSONException | IllegalArgumentException ignored) { }
        e.apply();
    }

    /** update() away from the caller's thread; done (if any) gets its result on the main thread. */
    static void updateAsync(Context c, final Callback done) {
        final Context app = c.getApplicationContext();
        ONE.execute(() -> {
            boolean ok = update(app);
            if (done != null) new Handler(Looper.getMainLooper()).post(() -> done.result(ok));
        });
    }

    interface Callback { void result(boolean ok); }

    /**
     * Writes today's date into the lock-screen wallpaper when it is not there yet (or takes it away when the setting
     * was turned off), and sets the next update for midnight. False when the wallpaper could not be written.
     */
    static synchronized boolean update(Context c) {
        forgetNote(c);
        SharedPreferences p = prefs(c);
        boolean got = follow(c), ok = true;
        if (on(c)) {
            int[] s = screen(c);
            String[] text = today(c);
            String key = String.join("|", text) + "|" + p.getString("lang", "ku") + "|" + p.getString("bg", "") + p.getLong("photo", 0) + "|" + p.getFloat("pos", POS)
                    + "|" + s[0] + "x" + s[1];
            if (!key.equals(p.getString("last", ""))) {
                Bitmap b = render(c, s[0], s[1], text);
                long fp = b == null ? 0 : hash(b);
                ok = write(c, b);
                if (ok) p.edit().putString("last", key).putBoolean("written", true).putInt("wid", lockId(c)).putLong("fp", fp).apply();
            }
            schedule(c, true);
        } else {
            if (p.getBoolean("written", false)) {
                ok = restore(c);
                if (ok) p.edit().putBoolean("written", false).remove("last").apply();
            }
            schedule(c, HijriWidget.any(c)); // the widget still needs the midnight update
        }
        HijriWidget.show(c);
        return got && ok;
    }

    /**
     * "auto": takes the lock-screen wallpaper in when it was just chosen, or when the user put another one there since
     * the date was written. False when it could not be read: the setting is then off (a new wallpaper of the user's is
     * left as it is).
     */
    private static boolean follow(Context c) {
        SharedPreferences p = prefs(c);
        if (!on(c) || !"auto".equals(p.getString("bg", ""))) return true;
        int wid = p.getInt("wid", 0);
        boolean fetch = p.getBoolean("fetch", false);
        boolean moved = !fetch && p.getBoolean("written", false) && wid > 0 && lockId(c) != wid;
        if (!fetch && !moved) return true;
        if (importCurrent(c)) return true;
        SharedPreferences.Editor e = p.edit().putBoolean("on", false).putBoolean("fetch", false);
        if (moved) e.putBoolean("written", false).remove("last");
        e.apply();
        return false;
    }

    /** Back from the "all files access" page asked for by the settings page: "auto" goes on if it was allowed. */
    static boolean back(Context c) {
        SharedPreferences p = prefs(c);
        if (!p.getBoolean("ask", false)) return false;
        SharedPreferences.Editor e = p.edit().remove("ask");
        if (canRead(c)) e.putBoolean("on", true).putString("bg", "auto").putBoolean("fetch", true);
        e.apply();
        return true;
    }

    static void asked(Context c) {
        prefs(c).edit().putBoolean("ask", true).apply();
    }

    /** Whether the wallpaper can be read (Android 8.1 to 10 would need the storage permission, not asked for). */
    static boolean canRead(Context c) {
        return Build.VERSION.SDK_INT >= 30 ? Environment.isExternalStorageManager() : Build.VERSION.SDK_INT < 27;
    }

    /** The lock screen's wallpaper id (a new one each time a wallpaper is put there), or -1. */
    private static int lockId(Context c) {
        try {
            return WallpaperManager.getInstance(c).getWallpaperId(WallpaperManager.FLAG_LOCK);
        } catch (RuntimeException e) {
            return -1;
        }
    }

    /**
     * The lock screen's own wallpaper (the home screen's when it has none) becomes the picture to write on. While the
     * one there is still this app's, with the date on it, the home screen's (6.3.8 and 6.3.9 always took that one).
     */
    static boolean importCurrent(Context c) {
        if (!canRead(c)) return false;
        SharedPreferences p = prefs(c);
        WallpaperManager wm = WallpaperManager.getInstance(c);
        int[] s = screen(c);
        int wid = p.getInt("wid", 0);
        // shortcut: after the app is put on again, a dated wallpaper of the old install is not known as ours (date twice)
        boolean ours = p.getBoolean("written", false) && (wid <= 0 || lockId(c) == wid);
        Bitmap src = null;
        for (int which : ours ? new int[]{WallpaperManager.FLAG_SYSTEM} : new int[]{WallpaperManager.FLAG_LOCK, WallpaperManager.FLAG_SYSTEM}) {
            try (ParcelFileDescriptor fd = wm.getWallpaperFile(which)) {
                if (fd == null) continue;
                BitmapFactory.Options o = new BitmapFactory.Options();
                o.inJustDecodeBounds = true;
                BitmapFactory.decodeFileDescriptor(fd.getFileDescriptor(), null, o); // puts the file's place back after
                o.inSampleSize = sample(o.outWidth, o.outHeight, s[0], s[1]);
                o.inJustDecodeBounds = false;
                src = BitmapFactory.decodeFileDescriptor(fd.getFileDescriptor(), null, o);
            } catch (IOException | RuntimeException | OutOfMemoryError ignored) { }
            if (src != null && which == WallpaperManager.FLAG_LOCK && p.contains("fp") && near(hash(src), p.getLong("fp", 0))) {
                // the picture this app wrote there (its id changed without a new picture): the kept one stays
                src.recycle();
                p.edit().putInt("wid", lockId(c)).putBoolean("fetch", false).apply();
                return true;
            }
            if (src != null) break;
        }
        if (src == null) {
            // a moving (live) wallpaper has no file: its still picture, copied (the system keeps the one it gives)
            try {
                Drawable d = wm.getDrawable();
                if (d instanceof BitmapDrawable) src = ((BitmapDrawable) d).getBitmap().copy(Bitmap.Config.ARGB_8888, false);
            } catch (RuntimeException | OutOfMemoryError ignored) { }
        }
        return src != null && keep(c, src, "auto");
    }

    /** A picture's outline in 64 bits (each of 8×8 cells lighter than the next or not): the same after it is scaled or saved again. */
    static long hash(Bitmap b) {
        int w = b.getWidth(), h = b.getHeight();
        float[] v = new float[72];
        for (int i = 0; i < 72; i++)
            for (int k = 0; k < 64; k++) // 64 points in each of 9×8 cells
                v[i] += Color.luminance(b.getPixel((i % 9 * 8 + k % 8) * w / 72 + w / 144, (i / 9 * 8 + k / 8) * h / 64 + h / 128));
        long r = 0;
        for (int i = 0; i < 72; i++) if (i % 9 < 8) r = r << 1 | (v[i] > v[i + 1] ? 1 : 0);
        return r;
    }

    /** Two outlines of one picture (the date written on it or not changes a few cells); other pictures differ in about half. */
    static boolean near(long a, long b) {
        return Long.bitCount(a ^ b) <= 10;
    }

    /** 5.8 showed the date as a notification: take it and its channel away once. */
    private static void forgetNote(Context c) {
        SharedPreferences p = prefs(c);
        if (p.getInt("v", 0) >= 2) return;
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) {
            nm.cancel(47);
            if (Build.VERSION.SDK_INT >= 26) nm.deleteNotificationChannel("hijri_date");
        }
        p.edit().putInt("v", 2).putBoolean("on", false).apply();
    }

    private static void schedule(Context c, boolean on) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        PendingIntent tick = PendingIntent.getBroadcast(c, 7, new Intent(c, HijriLock.class).setAction(ACTION),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        PendingIntent look = PendingIntent.getBroadcast(c, 8, new Intent(c, HijriLock.class).setAction(ACTION),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (!on) { am.cancel(tick); am.cancel(look); return; }
        // "auto": a look each half hour while the phone is awake anyway (it does not wake it), for a wallpaper the user put there
        if (on(c) && "auto".equals(prefs(c).getString("bg", ""))) am.set(AlarmManager.RTC, System.currentTimeMillis() + 30 * 60_000L, look);
        else am.cancel(look);
        Calendar next = Calendar.getInstance();
        next.add(Calendar.DAY_OF_MONTH, 1);
        next.set(Calendar.HOUR_OF_DAY, 0);
        next.set(Calendar.MINUTE, 0);
        next.set(Calendar.SECOND, 5);
        next.set(Calendar.MILLISECOND, 0);
        long at = next.getTimeInMillis();
        try {
            if (Adhan.canExact(c)) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, tick);
            else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, tick);
        } catch (SecurityException e) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, tick);
        }
    }

    static boolean canSet(Context c) {
        WallpaperManager wm = WallpaperManager.getInstance(c);
        return wm != null && wm.isWallpaperSupported() && wm.isSetWallpaperAllowed();
    }

    private static boolean write(Context c, Bitmap b) {
        if (b == null || !canSet(c)) return false;
        try {
            // 0 when the system did not take it (seen once on a busy test phone): not kept as written, so tried again
            return WallpaperManager.getInstance(c).setBitmap(b, null, true, WallpaperManager.FLAG_LOCK) > 0;
        } catch (IOException | RuntimeException e) {
            return false;
        } finally {
            b.recycle();
        }
    }

    /** The setting turned off: the photo without the date, or (for the plain one) the home-screen wallpaper. */
    private static boolean restore(Context c) {
        int[] s = screen(c);
        if (own(c) && photo(c).exists()) return write(c, render(c, s[0], s[1], null));
        try {
            WallpaperManager.getInstance(c).clear(WallpaperManager.FLAG_LOCK);
            return true;
        } catch (IOException | RuntimeException e) {
            return false;
        }
    }

    /**
     * The lock-screen picture: the background, and the date (when given) on one line centred at pos, in Kurdish or English
     * as the user chose, in the phone's own font, white or (on a light picture there) dark, as the phone's own clock does.
     */
    static Bitmap render(Context c, int w, int h, String[] text) {
        Bitmap out;
        try {
            out = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        } catch (OutOfMemoryError e) {
            return null;
        }
        Canvas cv = new Canvas(out);
        background(c, cv, w, h);
        if (text == null || text.length < 2 || text[0].isEmpty()) return out;
        boolean en = english(c);
        float size = w * (en ? SIZE : AR), base = prefs(c).getFloat("pos", POS) * h + (en ? 0 : w * 0.02f);
        boolean dark = bright(out, w / 6, Math.round(base - size * 1.2f), w - w / 6, Math.round(base + size * 0.4f)) > 0.6f;
        line(cv, text[en ? 1 : 0], paint(en ? Typeface.create("sans-serif-medium", Typeface.NORMAL) : ruqaa(c), size, w, dark), w, base,
                en ? TextDirectionHeuristics.LTR : TextDirectionHeuristics.RTL);
        return out;
    }

    /** White with a soft shadow, or near black with a soft glow, so it reads on any picture. */
    private static TextPaint paint(Typeface f, float size, int w, boolean dark) {
        TextPaint tp = new TextPaint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        tp.setTypeface(f);
        tp.setTextSize(size);
        tp.setColor(dark ? 0xFF1C1C1E : Color.WHITE);
        tp.setShadowLayer(w * 0.006f, 0, w * 0.001f, dark ? 0x55FFFFFF : 0x66000000);
        return tp;
    }

    /** One line of text centred across w, its baseline at y. */
    private static void line(Canvas cv, String t, TextPaint tp, int w, float y, android.text.TextDirectionHeuristic dir) {
        StaticLayout l = StaticLayout.Builder.obtain(t, 0, t.length(), tp, w).setAlignment(Layout.Alignment.ALIGN_CENTER)
                .setTextDirection(dir).setIncludePad(false).setMaxLines(1).build();
        cv.save();
        cv.translate(0, y - l.getLineBaseline(0));
        l.draw(cv);
        cv.restore();
    }

    /** How light b is (0 to 1) in the box l, t, r, b2, from every 6th pixel. */
    private static float bright(Bitmap b, int l, int t, int r, int b2) {
        double sum = 0;
        int n = 0;
        for (int y = Math.max(0, t); y < Math.min(b.getHeight(), b2); y += 6)
            for (int x = Math.max(0, l); x < Math.min(b.getWidth(), r); x += 6, n++) sum += Color.luminance(b.getPixel(x, y));
        return n == 0 ? 0 : (float) (sum / n);
    }

    private static void background(Context c, Canvas cv, int w, int h) {
        Bitmap ph = own(c) ? decode(photo(c), w, h) : null;
        if (ph != null) {
            cover(cv, ph, w, h);
            ph.recycle();
            return;
        }
        // the plain one: the app's deep blue, a little lighter where the date is
        Paint g = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.DITHER_FLAG);
        g.setShader(new LinearGradient(0, 0, 0, h, new int[]{0xFF0A1330, 0xFF132552, 0xFF070D22}, new float[]{0, 0.45f, 1},
                Shader.TileMode.CLAMP));
        cv.drawRect(0, 0, w, h, g);
        g.setShader(new RadialGradient(w / 2f, h * 0.22f, w * 0.8f, 0x332F5BC0, 0x002F5BC0, Shader.TileMode.CLAMP));
        cv.drawRect(0, 0, w, h, g);
    }

    /** Draws b over the whole w×h, cut to fit (centre crop). */
    private static void cover(Canvas cv, Bitmap b, int w, int h) {
        float sc = Math.max(w / (float) b.getWidth(), h / (float) b.getHeight());
        float sw = w / sc, sh = h / sc;
        int x = Math.round((b.getWidth() - sw) / 2), y = Math.round((b.getHeight() - sh) / 2);
        Rect src = new Rect(x, y, x + Math.round(sw), y + Math.round(sh));
        cv.drawBitmap(b, src, new Rect(0, 0, w, h), new Paint(Paint.FILTER_BITMAP_FLAG | Paint.DITHER_FLAG));
    }

    /** A file's picture at no less than about w×h (so it is cut, not stretched), or null. */
    private static Bitmap decode(File f, int w, int h) {
        if (!f.exists()) return null;
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(f.getPath(), o);
        o.inSampleSize = sample(o.outWidth, o.outHeight, w, h);
        o.inJustDecodeBounds = false;
        try {
            return BitmapFactory.decodeFile(f.getPath(), o);
        } catch (OutOfMemoryError e) {
            return null;
        }
    }

    /** The largest halving that keeps sw×sh at least w×h (a photo may be turned, so callers pass the long side twice). */
    private static int sample(int sw, int sh, int w, int h) {
        int s = 1;
        while (sw / (s * 2) >= w && sh / (s * 2) >= h) s *= 2;
        return s;
    }

    /** The date goes on a kept picture (picked, or the wallpaper that was there), not the plain one. */
    private static boolean own(Context c) {
        String bg = prefs(c).getString("bg", "");
        return "photo".equals(bg) || "auto".equals(bg);
    }

    static File photo(Context c) {
        return new File(c.getFilesDir(), "hijri_bg.jpg");
    }

    /**
     * Keeps the chosen photo, turned the right way up and cut to the screen, and turns the setting on with it.
     * False when it could not be read.
     */
    @android.annotation.SuppressLint("ExifInterface") // the platform one, only on 7 to 8.1, reads the turn well enough
    static boolean importPhoto(Context c, Uri uri) {
        int[] s = screen(c);
        Bitmap src = null;
        try {
            if (Build.VERSION.SDK_INT >= 28) {
                // ImageDecoder turns camera photos the right way up by itself
                src = android.graphics.ImageDecoder.decodeBitmap(android.graphics.ImageDecoder.createSource(c.getContentResolver(), uri),
                        (dec, info, source) -> {
                            dec.setAllocator(android.graphics.ImageDecoder.ALLOCATOR_SOFTWARE);
                            android.util.Size z = info.getSize();
                            dec.setTargetSampleSize(sample(z.getWidth(), z.getHeight(), s[1], s[1]));
                        });
            } else {
                BitmapFactory.Options o = new BitmapFactory.Options();
                o.inJustDecodeBounds = true;
                try (InputStream in = c.getContentResolver().openInputStream(uri)) { BitmapFactory.decodeStream(in, null, o); }
                int rot = 0;
                try (InputStream in = c.getContentResolver().openInputStream(uri)) {
                    if (in != null) {
                        int t = new android.media.ExifInterface(in).getAttributeInt(android.media.ExifInterface.TAG_ORIENTATION, 1);
                        rot = t == 6 ? 90 : t == 3 ? 180 : t == 8 ? 270 : 0;
                    }
                } catch (IOException ignored) { }
                o.inSampleSize = sample(o.outWidth, o.outHeight, s[1], s[1]);
                o.inJustDecodeBounds = false;
                try (InputStream in = c.getContentResolver().openInputStream(uri)) { src = BitmapFactory.decodeStream(in, null, o); }
                if (src != null && rot != 0) {
                    Matrix m = new Matrix();
                    m.postRotate(rot);
                    Bitmap r = Bitmap.createBitmap(src, 0, 0, src.getWidth(), src.getHeight(), m, true);
                    if (r != src) src.recycle();
                    src = r;
                }
            }
        } catch (IOException | RuntimeException | OutOfMemoryError e) {
            src = null;
        }
        return src != null && keep(c, src, "photo");
    }

    /** Keeps src (recycled here) cut to the screen as the picture the date is written on, and turns the setting on. */
    private static boolean keep(Context c, Bitmap src, String bg) {
        int[] s = screen(c);
        Bitmap cut;
        try {
            cut = Bitmap.createBitmap(s[0], s[1], Bitmap.Config.ARGB_8888);
        } catch (OutOfMemoryError e) {
            src.recycle();
            return false;
        }
        cover(new Canvas(cut), src, s[0], s[1]);
        src.recycle();
        File f = photo(c), tmp = new File(f.getPath() + ".tmp");
        boolean ok;
        try (OutputStream os = new FileOutputStream(tmp)) {
            ok = cut.compress(Bitmap.CompressFormat.JPEG, 93, os);
        } catch (IOException e) {
            ok = false;
        }
        cut.recycle();
        ok = ok && tmp.renameTo(f);
        if (!ok) {
            //noinspection ResultOfMethodCallIgnored
            tmp.delete();
            return false;
        }
        prefs(c).edit().putString("bg", bg).putLong("photo", System.currentTimeMillis()).putBoolean("on", true)
                .putBoolean("fetch", false).apply();
        return true;
    }

    /** The lock-screen picture as it will be (the date on it while the setting is on), small, as a data: URL. */
    static String preview(Context c) {
        int[] s = screen(c);
        Bitmap b = render(c, 540, Math.round(540f * s[1] / s[0]), on(c) ? today(c) : null);
        if (b == null) return "";
        ByteArrayOutputStream os = new ByteArrayOutputStream();
        b.compress(Bitmap.CompressFormat.JPEG, 85, os);
        b.recycle();
        return "data:image/jpeg;base64," + Base64.encodeToString(os.toByteArray(), Base64.NO_WRAP);
    }

    /** The whole screen's size in pixels, upright, kept from the app (the setting is written from places without one). */
    static void remember(Activity a) {
        int w, h;
        if (Build.VERSION.SDK_INT >= 30) {
            Rect b = a.getWindowManager().getMaximumWindowMetrics().getBounds();
            w = b.width();
            h = b.height();
        } else {
            android.graphics.Point pt = new android.graphics.Point();
            //noinspection deprecation
            a.getWindowManager().getDefaultDisplay().getRealSize(pt);
            w = pt.x;
            h = pt.y;
        }
        if (w <= 0 || h <= 0) return;
        prefs(a).edit().putInt("w", Math.min(w, h)).putInt("h", Math.max(w, h)).apply();
    }

    static int[] screen(Context c) {
        SharedPreferences p = prefs(c);
        int w = p.getInt("w", 0), h = p.getInt("h", 0);
        if (w > 0 && h > 0) return new int[]{w, h};
        DisplayMetrics dm = c.getResources().getDisplayMetrics();
        return new int[]{Math.max(1, Math.min(dm.widthPixels, dm.heightPixels)), Math.max(1, Math.max(dm.widthPixels, dm.heightPixels))};
    }

    /** Today's date with the app's day setting. */
    /** Aref Ruqaa (res/font, SIL OFL), the calligraphy of the Kurdish date, here and in the widget */
    static Typeface ruqaa(Context c) {
        // shortcut: Android 7 gets a plain serif (font resources load from 8 on); copy the font to a file if 7 matters
        if (Build.VERSION.SDK_INT >= 26) {
            try {
                return c.getResources().getFont(R.font.aref_ruqaa_bold);
            } catch (RuntimeException ignored) { }
        }
        return Typeface.SERIF;
    }

    /**
     * The Kurdish date in Ruqaa, white with a soft shadow, on a clear picture just its size: for the widget, whose text
     * cannot take an app's own font (widgets ignore font resources).
     */
    static Bitmap ruqaaLine(Context c, String t, float size) {
        TextPaint tp = paint(ruqaa(c), size, Math.round(size * 8), false);
        Paint.FontMetrics fm = tp.getFontMetrics();
        int w = (int) Math.ceil(Layout.getDesiredWidth(t, tp) + size), h = (int) Math.ceil(fm.descent - fm.ascent + size * 0.2f);
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        line(new Canvas(b), t, tp, w, size * 0.1f - fm.ascent, TextDirectionHeuristics.RTL);
        return b;
    }

    /** each user's own choice of the date's language; Kurdish until they pick */
    static boolean english(Context c) {
        return "en".equals(prefs(c).getString("lang", "ku"));
    }

    static String[] today(Context c) {
        return hijri(Calendar.getInstance(), prefs(c).getInt("adj", -1));
    }

    /**
     * {"١٦ جمادى الآخرة ١٤٤٨ ک", "16 Jumada al-Akhirah 1448 AH"} for this day, by the Umm al-Qura calendar moved by adj
     * days (as the app shows it); empty strings when it cannot be worked out.
     */
    static String[] hijri(Calendar day, int adj) {
        try {
            Calendar noon = (Calendar) day.clone();
            noon.set(Calendar.HOUR_OF_DAY, 12);
            noon.set(Calendar.MINUTE, 0);
            noon.add(Calendar.DAY_OF_MONTH, adj);
            android.icu.util.IslamicCalendar ic = new android.icu.util.IslamicCalendar();
            ic.setCalculationType(android.icu.util.IslamicCalendar.CalculationType.ISLAMIC_UMALQURA);
            ic.setTimeInMillis(noon.getTimeInMillis());
            int y = ic.get(android.icu.util.Calendar.YEAR), m = ic.get(android.icu.util.Calendar.MONTH);
            int d = ic.get(android.icu.util.Calendar.DAY_OF_MONTH);
            if (m < 0 || m > 11) return new String[]{"", ""};
            return new String[]{kn(d) + " " + HIJRI[m] + " " + kn(y) + " ک", d + " " + HIJRI_EN[m] + " " + y + " AH"};
        } catch (RuntimeException e) {
            return new String[]{"", ""};
        }
    }

    static String kn(int v) {
        StringBuilder b = new StringBuilder();
        for (char ch : String.valueOf(v).toCharArray()) b.append(Character.isDigit(ch) ? (char) ('٠' + (ch - '0')) : ch);
        return b.toString();
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }
}
