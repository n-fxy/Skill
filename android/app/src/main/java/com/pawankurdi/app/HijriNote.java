package com.pawankurdi.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import java.util.Calendar;

/**
 * The Hijri date as a quiet notification that stays, so it shows on the lock screen (a setting, off unless chosen).
 * Written again just after midnight, after a restart or a clock change, and when the app opens.
 */
public class HijriNote extends BroadcastReceiver {
    static final String CH = "hijri_date";
    static final int ID = 47;
    static final String ACTION = "com.pawankurdi.app.HIJRI_DAY";
    private static final String PREFS = "hijri";

    // as in www/js/util.js
    static final String[] HIJRI = {"محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب",
            "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"};
    static final String[] MONTHS = {"کانوونا دووێ", "شوبات", "ئادار", "نیسان", "گولان", "حزیران", "تیرمەه", "تەباخ",
            "ئەیلوول", "چریا ئێکێ", "چریا دووێ", "کانوونا ئێکێ"};
    static final String[] DAYS = {"یەکشەمب", "دووشەمب", "سێشەمب", "چارشەمب", "پێنجشەمب", "ئەینی", "شەمبی"};

    @Override
    public void onReceive(Context c, Intent intent) {
        if (ACTION.equals(intent.getAction())) update(c);
    }

    /** On or off, and the days the Umm al-Qura date is moved by (the app's setting: Iraq is often a day behind). */
    static void set(Context c, boolean on, int adj) {
        prefs(c).edit().putBoolean("on", on).putInt("adj", Math.max(-2, Math.min(2, adj))).apply();
        update(c);
    }

    static boolean on(Context c) {
        return prefs(c).getBoolean("on", false);
    }

    /** Shows today's date (or takes it away when the setting is off) and sets the next update for midnight. */
    static void update(Context c) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent tick = PendingIntent.getBroadcast(c, 7, new Intent(c, HijriNote.class).setAction(ACTION),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (!on(c)) {
            if (nm != null) nm.cancel(ID);
            if (am != null) am.cancel(tick);
            return;
        }
        Calendar now = Calendar.getInstance();
        if (nm != null) {
            channel(c, nm);
            String hijri = hijri(now, prefs(c).getInt("adj", -1));
            String greg = DAYS[now.get(Calendar.DAY_OF_WEEK) - 1] + "، " + kn(now.get(Calendar.DAY_OF_MONTH)) + " "
                    + MONTHS[now.get(Calendar.MONTH)] + " " + kn(now.get(Calendar.YEAR));
            Intent open = new Intent(c, MainActivity.class).putExtra("route", "#/calendar")
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, CH) : new Notification.Builder(c);
            b.setSmallIcon(R.drawable.ic_stat_hijri)
                    .setColor(0xFF1F4796)
                    .setContentTitle(hijri.isEmpty() ? greg : hijri)
                    .setContentText(hijri.isEmpty() ? null : greg)
                    .setOngoing(true)
                    .setShowWhen(false)
                    .setOnlyAlertOnce(true)
                    .setLocalOnly(true)
                    .setVisibility(Notification.VISIBILITY_PUBLIC)
                    .setCategory(Notification.CATEGORY_STATUS)
                    .setContentIntent(PendingIntent.getActivity(c, 8, open,
                            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
            if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_LOW).setSound(null).setVibrate(null);
            try {
                nm.notify(ID, b.build());
            } catch (SecurityException e) {
                // notifications not allowed: nothing to show
            }
        }
        if (am == null) return;
        Calendar next = (Calendar) now.clone();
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

    private static void channel(Context c, NotificationManager nm) {
        if (Build.VERSION.SDK_INT < 26) return;
        // default importance (without a sound) rather than low: phones that hide silent notifications on the lock
        // screen would hide it there
        NotificationChannel ch = new NotificationChannel(CH, "مێژوویا هجری", NotificationManager.IMPORTANCE_DEFAULT);
        ch.setDescription("مێژوویا هجری یا ئەڤرۆ ل سەر شاشەیا قفلکری");
        ch.setSound(null, null);
        ch.enableVibration(false);
        ch.setShowBadge(false);
        ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        nm.createNotificationChannel(ch);
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }
}
