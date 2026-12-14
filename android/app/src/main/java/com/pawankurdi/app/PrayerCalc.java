package com.pawankurdi.app;

import java.util.Calendar;
import java.util.TimeZone;

/**
 * Prayer times, the same astronomical calculation as assets/www/js/prayer.js
 * (kept in Java so adhan alarms work while the app is closed and after reboot).
 */
final class PrayerCalc {
    static final String[] KEYS = {"fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"};

    private PrayerCalc() { }

    private static double sin(double d) { return Math.sin(Math.toRadians(d)); }
    private static double cos(double d) { return Math.cos(Math.toRadians(d)); }
    private static double tan(double d) { return Math.tan(Math.toRadians(d)); }
    private static double asin(double x) { return Math.toDegrees(Math.asin(x)); }
    private static double acos(double x) { return Math.toDegrees(Math.acos(x)); }
    private static double atan2(double y, double x) { return Math.toDegrees(Math.atan2(y, x)); }
    private static double acot(double x) { return Math.toDegrees(Math.atan(1 / x)); }
    private static double fix(double a, double b) { a = a - b * Math.floor(a / b); return a < 0 ? a + b : a; }

    /** fajr angle, isha angle (or NaN), isha minutes after maghrib (or 0), maghrib angle (or 0). */
    private static double[] method(String key) {
        switch (key == null ? "" : key) {
            case "Egypt": return new double[]{19.5, 17.5, 0, 0};
            case "Karachi": return new double[]{18, 18, 0, 0};
            case "Makkah": return new double[]{18.5, Double.NaN, 90, 0};
            case "ISNA": return new double[]{15, 15, 0, 0};
            case "Tehran": return new double[]{17.7, 14, 0, 4.5};
            default: return new double[]{18, 17, 0, 0}; // MWL, KRD
        }
    }

    /** Minutes the method adds to each time, in the order of {@link #KEYS} (same as P.METHODS in prayer.js). */
    private static int[] offsets(String key) {
        // KRD: the mosques of Zakho and Duhok (MWL angles plus their safety margins); also the default
        if ("KRD".equals(key) || !isKnown(key)) return new int[]{-3, -3, 8, 8, 5, -2};
        return new int[6];
    }

    private static boolean isKnown(String key) {
        return "MWL".equals(key) || "Egypt".equals(key) || "Karachi".equals(key) || "Makkah".equals(key)
                || "ISNA".equals(key) || "Tehran".equals(key) || "KRD".equals(key);
    }

    private static double julian(int y, int m, int d) {
        if (m <= 2) { y -= 1; m += 12; }
        double a = Math.floor(y / 100.0), b = 2 - a + Math.floor(a / 4);
        return Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + d + b - 1524.5;
    }

    /** {declination, equation of time} */
    private static double[] sunPos(double jd) {
        double n = jd - 2451545.0;
        double g = fix(357.529 + 0.98560028 * n, 360);
        double q = fix(280.459 + 0.98564736 * n, 360);
        double l = fix(q + 1.915 * sin(g) + 0.020 * sin(2 * g), 360);
        double e = 23.439 - 0.00000036 * n;
        double ra = atan2(cos(e) * sin(l), cos(l)) / 15;
        return new double[]{asin(sin(e) * sin(l)), q / 15 - fix(ra, 24)};
    }

    /**
     * Times for the given calendar day (year, month 1-12, day) as epoch millis,
     * in the order of {@link #KEYS}. adj = minute offsets in the same order.
     */
    static long[] times(int y, int mo, int d, double lat, double lng, String methodKey, boolean hanafi, int[] adj) {
        final double[] m = method(methodKey);
        final int[] off = offsets(methodKey);
        final double jd = julian(y, mo, d) - lng / (15 * 24);
        double fajr = 5, sunrise = 6, dhuhr = 12, asr = 13, sunset = 18, maghrib = 18, isha = 18;
        for (int i = 0; i < 2; i++) {
            fajr = angleTime(jd, lat, m[0], fajr / 24, true);
            sunrise = angleTime(jd, lat, 0.833, sunrise / 24, true);
            dhuhr = noon(jd, dhuhr / 24);
            asr = asrTime(jd, lat, hanafi ? 2 : 1, asr / 24);
            double ss = angleTime(jd, lat, 0.833, sunset / 24, false);
            maghrib = m[3] > 0 ? angleTime(jd, lat, m[3], maghrib / 24, false) : ss;
            isha = Double.isNaN(m[1]) ? 0 : angleTime(jd, lat, m[1], isha / 24, false);
            sunset = ss;
        }
        if (Double.isNaN(m[1])) isha = maghrib + m[2] / 60;
        double[] h = {fajr, sunrise, dhuhr, asr, maghrib, isha};

        Calendar utc = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        utc.clear();
        utc.set(y, mo - 1, d, 0, 0, 0);
        long base = utc.getTimeInMillis();
        long[] out = new long[6];
        for (int i = 0; i < 6; i++) {
            double hours = h[i] - lng / 15 + ((adj == null ? 0 : adj[i]) + off[i]) / 60.0;
            out[i] = base + Math.round(hours * 60) * 60000L;
        }
        return out;
    }

    private static double noon(double jd, double t) {
        return fix(12 - sunPos(jd + t)[1], 24);
    }

    private static double angleTime(double jd, double lat, double angle, double t, boolean before) {
        double decl = sunPos(jd + t)[0];
        double v = acos((-sin(angle) - sin(decl) * sin(lat)) / (cos(decl) * cos(lat))) / 15;
        return noon(jd, t) + (before ? -v : v);
    }

    private static double asrTime(double jd, double lat, int factor, double t) {
        double decl = sunPos(jd + t)[0];
        return angleTime(jd, lat, -acot(factor + tan(Math.abs(lat - decl))), t, false);
    }
}
