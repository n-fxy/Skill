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
    /** text height for the three sizes, a share of the screen's width (the date under Samsung's clock is about 0.045) */
    static final float[] SIZES = {0.042f, 0.052f, 0.064f};
    static final float POS = 0.26f; // just under the clock and its date, as most phones put them
    private static final ExecutorService ONE = Executors.newSingleThreadExecutor();

    // as in www/js/util.js
    static final String[] HIJRI = {"محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب",
            "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"};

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
                    .put("pos", p.getFloat("pos", POS)).put("size", p.getInt("size", 1))
                    .put("color", String.format("#%06X", p.getInt("color", Color.WHITE) & 0xFFFFFF))
                    .put("v", p.getLong("photo", 0)).put("w", s[0]).put("h", s[1]).put("text", hijri(Calendar.getInstance(), p.getInt("adj", -1)));
        } catch (JSONException ignored) { }
        return o;
    }

    static boolean on(Context c) {
        SharedPreferences p = prefs(c);
        return p.getBoolean("on", false) && !p.getString("bg", "").isEmpty();
    }

    /** Takes what changed ({on, bg: "plain"|"auto", pos, size, color: "#RRGGBB", adj}); call update() after it. */
    static void set(Context c, String json) {
        SharedPreferences.Editor e = prefs(c).edit();
        try {
            JSONObject o = new JSONObject(json);
            if (o.has("on")) e.putBoolean("on", o.getBoolean("on"));
            if ("plain".equals(o.optString("bg"))) e.putString("bg", "plain");
            if ("auto".equals(o.optString("bg"))) e.putString("bg", "auto").putBoolean("fetch", true); // taken in by update()
            if (o.has("pos")) e.putFloat("pos", (float) Math.max(0.08, Math.min(0.9, o.getDouble("pos"))));
            if (o.has("size")) e.putInt("size", Math.max(0, Math.min(SIZES.length - 1, o.getInt("size"))));
            if (o.has("color")) e.putInt("color", Color.parseColor(o.getString("color")) | 0xFF000000);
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
            String text = hijri(Calendar.getInstance(), p.getInt("adj", -1));
            String key = text + "|" + p.getString("bg", "") + p.getLong("photo", 0) + "|" + p.getFloat("pos", POS) + "|"
                    + p.getInt("size", 1) + "|" + p.getInt("color", Color.WHITE) + "|" + s[0] + "x" + s[1];
            if (!key.equals(p.getString("last", ""))) {
                ok = write(c, render(c, s[0], s[1], text));
                if (ok) p.edit().putString("last", key).putBoolean("written", true).putInt("wid", lockId(c)).apply();
            }
            schedule(c, true);
        } else {
            if (p.getBoolean("written", false)) {
                ok = restore(c);
                if (ok) p.edit().putBoolean("written", false).remove("last").apply();
            }
            schedule(c, false);
        }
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
        if (importCurrent(c, moved)) return true;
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
     * The home screen's wallpaper becomes the picture to write on, or (lock: the user put a new one on the lock screen
     * since the date was written) the lock screen's. Not the lock screen's at first: it can still be one this app wrote,
     * with a date on it (after the app was put on again, or an older version's), and the date would be there twice.
     */
    static boolean importCurrent(Context c, boolean lock) {
        if (!canRead(c)) return false;
        WallpaperManager wm = WallpaperManager.getInstance(c);
        int[] s = screen(c);
        Bitmap src = null;
        for (int which : lock ? new int[]{WallpaperManager.FLAG_LOCK, WallpaperManager.FLAG_SYSTEM} : new int[]{WallpaperManager.FLAG_SYSTEM}) {
            try (ParcelFileDescriptor fd = wm.getWallpaperFile(which)) {
                if (fd == null) continue;
                BitmapFactory.Options o = new BitmapFactory.Options();
                o.inJustDecodeBounds = true;
                BitmapFactory.decodeFileDescriptor(fd.getFileDescriptor(), null, o); // puts the file's place back after
                o.inSampleSize = sample(o.outWidth, o.outHeight, s[0], s[1]);
                o.inJustDecodeBounds = false;
                src = BitmapFactory.decodeFileDescriptor(fd.getFileDescriptor(), null, o);
            } catch (IOException | RuntimeException | OutOfMemoryError ignored) { }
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
        if (!on) { am.cancel(tick); return; }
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

    /** The lock-screen picture: the background, and the date (when text is given) centred, its baseline at pos. */
    static Bitmap render(Context c, int w, int h, String text) {
        Bitmap out;
        try {
            out = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        } catch (OutOfMemoryError e) {
            return null;
        }
        Canvas cv = new Canvas(out);
        background(c, cv, w, h);
        if (text == null || text.isEmpty()) return out;
        SharedPreferences p = prefs(c);
        int color = p.getInt("color", Color.WHITE);
        TextPaint tp = new TextPaint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        tp.setColor(color);
        tp.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        tp.setTextSize(w * SIZES[Math.max(0, Math.min(SIZES.length - 1, p.getInt("size", 1)))]);
        // a soft shadow so it can be read on a light photo too (a light glow behind dark text)
        boolean dark = Color.luminance(color) < 0.4f;
        tp.setShadowLayer(w * 0.007f, 0, w * 0.0018f, dark ? 0x66FFFFFF : 0x80000000);
        StaticLayout l = StaticLayout.Builder.obtain(text, 0, text.length(), tp, w)
                .setAlignment(Layout.Alignment.ALIGN_CENTER)
                .setTextDirection(TextDirectionHeuristics.RTL)
                .setIncludePad(false).build();
        cv.save();
        cv.translate(0, p.getFloat("pos", POS) * h - l.getLineBaseline(0));
        l.draw(cv);
        cv.restore();
        return out;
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

    /** The background alone, small, as a data: URL for the settings page (which draws the date over it itself). */
    static String preview(Context c) {
        int[] s = screen(c);
        int w = 360, h = Math.round(360f * s[1] / s[0]);
        Bitmap b;
        try {
            b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        } catch (OutOfMemoryError e) {
            return "";
        }
        background(c, new Canvas(b), w, h);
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

    /** "١٦ جمادى الآخرة ١٤٤٨ ک" for this day, by the Umm al-Qura calendar moved by adj days (as the app shows it). */
    static String hijri(Calendar day, int adj) {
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
            if (m < 0 || m > 11) return "";
            return kn(d) + " " + HIJRI[m] + " " + kn(y) + " ک";
        } catch (RuntimeException e) {
            return "";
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
