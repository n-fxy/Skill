package com.pawankurdi.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import org.json.JSONObject;

import java.util.Calendar;

/**
 * Adhan settings (sent from the screens as JSON), the next alarm, and notifications.
 * Modes per prayer: "adhan" (play the adhan), "notify" (notification only), "off".
 */
final class Adhan {
    static final String ACTION_FIRE = "com.pawankurdi.app.ADHAN";
    static final String EXTRA_KEY = "key";
    static final String EXTRA_AT = "at";
    static final String CH_ADHAN = "adhan_play";
    static final String CH_NOTIFY = "prayer_notify";
    static final int NOTIF_ID = 41;

    private static final String PREFS = "adhan";
    private static final String[] PRAYERS = {"fajr", "dhuhr", "asr", "maghrib", "isha"};

    private Adhan() { }

    static String name(String key) {
        switch (key) {
            case "fajr": return "سپێدە";
            case "dhuhr": return "نیڤرۆ";
            case "asr": return "ئێڤار";
            case "maghrib": return "مەغرەب";
            case "isha": return "عیشا";
            case "test": return "تاقیکرن";
            default: return "";
        }
    }

    static String title(String key) {
        return "test".equals(key) ? "تاقیکرنا بانگێ" : "بانگا " + name(key);
    }

    static String text(String key, long at) {
        return "test".equals(key) ? "بانگ ل سەر ڤێ مۆبایلێ کار دکەت ✓" : "دەمێ نڤێژا " + name(key) + " هات · " + fmt(at);
    }

    static final String EXTRA_VOICE = "voice";

    /** Adhan recording for a voice id chosen on the prayer screen. */
    static int voiceRes(String id) {
        if ("raad".equals(id)) return R.raw.adhan_raad;
        if ("raad2".equals(id)) return R.raw.adhan_raad2;
        if ("shakoor".equals(id)) return R.raw.adhan_shakoor;
        if ("makkah".equals(id)) return R.raw.adhan_makkah;
        if ("makkah_short".equals(id)) return R.raw.adhan_makkah_short;
        if ("mulla".equals(id)) return R.raw.adhan_mulla;
        if ("mulla_short".equals(id)) return R.raw.adhan_mulla_short;
        if ("madinah".equals(id)) return R.raw.adhan_madinah;
        if ("madinah_short".equals(id)) return R.raw.adhan_madinah_short;
        if ("fakhri".equals(id)) return R.raw.adhan_fakhri;
        if ("v1".equals(id)) return R.raw.adhan;
        return R.raw.adhan_raad; // default, also for voices that were removed
    }

    /** Recordings the user added from the phone: [{"id","name","file","ms"}]. */
    static org.json.JSONArray customVoices(Context c) {
        try {
            return new org.json.JSONArray(prefs(c).getString("custom", "[]"));
        } catch (Exception e) {
            return new org.json.JSONArray();
        }
    }

    static void saveCustomVoices(Context c, org.json.JSONArray list) {
        prefs(c).edit().putString("custom", list.toString()).apply();
    }

    /** The file of a user-added voice, or null when the id is built in or missing. */
    static java.io.File customFile(Context c, String id) {
        if (id == null || !id.startsWith("c")) return null;
        org.json.JSONArray l = customVoices(c);
        for (int i = 0; i < l.length(); i++) {
            JSONObject o = l.optJSONObject(i);
            if (o != null && id.equals(o.optString("id"))) {
                java.io.File f = new java.io.File(o.optString("file"));
                return f.isFile() ? f : null;
            }
        }
        return null;
    }

    /** Same as voiceRes, but fajr gets the version with "as-salatu khayrun min an-nawm" when there is one. */
    static int voiceResFor(String id, String prayerKey) {
        if ("fajr".equals(prayerKey) && "makkah".equals(id)) return R.raw.adhan_makkah_fajr;
        if ("fajr".equals(prayerKey) && "mulla".equals(id)) return R.raw.adhan_mulla_fajr;
        return voiceRes(id);
    }

    static String voice(JSONObject cfg) {
        return cfg.optString("voice", "raad");
    }

    static void saveConfig(Context c, String json) {
        prefs(c).edit().putString("config", json).apply();
    }

    static JSONObject config(Context c) {
        try {
            return new JSONObject(prefs(c).getString("config", "{}"));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    /** Play the adhan even when the phone is on vibrate, silent or Do Not Disturb (on by default). */
    static boolean loud(JSONObject cfg) {
        return cfg.optBoolean("loud", true);
    }

    static String mode(JSONObject cfg, String key) {
        JSONObject modes = cfg.optJSONObject("modes");
        return modes == null ? "adhan" : modes.optString(key, "adhan");
    }

    /** All six times for the day containing `day`, using the saved settings. */
    static long[] timesFor(JSONObject cfg, Calendar day) {
        JSONObject adjO = cfg.optJSONObject("adj");
        int[] adj = new int[6];
        for (int i = 0; i < 6; i++) adj[i] = adjO == null ? 0 : adjO.optInt(PrayerCalc.KEYS[i], 0);
        return PrayerCalc.times(day.get(Calendar.YEAR), day.get(Calendar.MONTH) + 1, day.get(Calendar.DAY_OF_MONTH),
                cfg.optDouble("lat", 36.8669), cfg.optDouble("lng", 42.9503),
                cfg.optString("method", "KRD"), "hanafi".equals(cfg.optString("asr")), adj);
    }

    /** {index into PrayerCalc.KEYS, epoch millis} of the next enabled prayer, or null. */
    static long[] next(Context c, long after) {
        JSONObject cfg = config(c);
        Calendar day = Calendar.getInstance();
        day.setTimeInMillis(after);
        for (int d = 0; d < 3; d++) {
            long[] t = timesFor(cfg, day);
            for (String p : PRAYERS) {
                int i = indexOf(p);
                if (!"off".equals(mode(cfg, p)) && t[i] > after) return new long[]{i, t[i]};
            }
            day.add(Calendar.DAY_OF_MONTH, 1);
        }
        return null;
    }

    private static int indexOf(String key) {
        for (int i = 0; i < PrayerCalc.KEYS.length; i++) if (PrayerCalc.KEYS[i].equals(key)) return i;
        return -1;
    }

    /** Sets (or clears) the single alarm for the next enabled prayer. */
    static long[] schedule(Context c) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        Intent i = new Intent(c, AdhanReceiver.class).setAction(ACTION_FIRE);
        long[] nx = next(c, System.currentTimeMillis() + 2000);
        if (nx == null) {
            PendingIntent old = PendingIntent.getBroadcast(c, 1, i, PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE);
            if (old != null && am != null) am.cancel(old);
            return null;
        }
        i.putExtra(EXTRA_KEY, PrayerCalc.KEYS[(int) nx[0]]).putExtra(EXTRA_AT, nx[1]);
        PendingIntent pi = PendingIntent.getBroadcast(c, 1, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (am != null) set(c, am, nx[1], pi);
        return nx;
    }

    /**
     * An alarm-clock alarm: the strongest kind Android has. It wakes the phone from deep sleep
     * on time and is allowed to start the adhan player, also on phones that save battery hard.
     */
    private static void set(Context c, AlarmManager am, long at, PendingIntent pi) {
        if (canExact(c)) {
            try {
                Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                PendingIntent show = PendingIntent.getActivity(c, 4, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
                am.setAlarmClock(new AlarmManager.AlarmClockInfo(at, show), pi);
                return;
            } catch (SecurityException e) {
                // fall through to the weaker alarm
            }
        }
        am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
    }

    /** A one-off test adhan in `delayMs`, through exactly the same path as a real prayer. */
    static long test(Context c, long delayMs) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        long at = System.currentTimeMillis() + delayMs;
        Intent i = new Intent(c, AdhanReceiver.class).setAction(ACTION_FIRE)
                .putExtra(EXTRA_KEY, "test").putExtra(EXTRA_AT, at);
        PendingIntent pi = PendingIntent.getBroadcast(c, 5, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (am != null) set(c, am, at, pi);
        return at;
    }

    static boolean canExact(Context c) {
        if (Build.VERSION.SDK_INT < 31) return true;
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        return am != null && am.canScheduleExactAlarms();
    }

    static void channels(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (nm == null) return;
        NotificationChannel a = new NotificationChannel(CH_ADHAN, "بانگ", NotificationManager.IMPORTANCE_HIGH);
        a.setDescription("دەمێ بانگێ، بانگ ب دەنگ دهێتە خواندن");
        a.setSound(null, null); // the service plays the adhan itself
        nm.createNotificationChannel(a);
        NotificationChannel n = new NotificationChannel(CH_NOTIFY, "ئاگەهداریا نڤێژێ", NotificationManager.IMPORTANCE_HIGH);
        n.setDescription("ئاگەهداری ب دەنگێ ئاسایی یێ مۆبایلێ");
        nm.createNotificationChannel(n);
    }

    static String fmt(long at) {
        Calendar k = Calendar.getInstance();
        k.setTimeInMillis(at);
        int h = k.get(Calendar.HOUR), m = k.get(Calendar.MINUTE);
        if (h == 0) h = 12;
        String s = h + ":" + (m < 10 ? "0" + m : String.valueOf(m));
        StringBuilder b = new StringBuilder();
        for (char ch : s.toCharArray()) b.append(Character.isDigit(ch) ? (char) ('٠' + (ch - '0')) : ch);
        return b.toString();
    }

    static Notification.Builder builder(Context c, String channel) {
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, channel) : new Notification.Builder(c);
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        b.setSmallIcon(R.drawable.ic_stat_adhan)
                .setColor(0xFF1F4796)
                .setCategory(Notification.CATEGORY_ALARM)
                .setContentIntent(PendingIntent.getActivity(c, 2, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
        if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_HIGH);
        return b;
    }

    /** Notification-only reminder (default notification sound). */
    static void notifyOnly(Context c, String key, long at) {
        channels(c);
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        Notification.Builder b = builder(c, CH_NOTIFY)
                .setContentTitle(title(key))
                .setContentText(text(key, at))
                .setAutoCancel(true);
        if (Build.VERSION.SDK_INT < 26) b.setDefaults(Notification.DEFAULT_ALL);
        nm.notify(NOTIF_ID, b.build());
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }
}
