package com.pawankurdi.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.window.OnBackInvokedDispatcher;

import java.io.IOException;
import java.io.InputStream;
import java.util.Collections;
import java.util.Locale;

/**
 * Pawan: Quran with Kurdish tafsir, prayer times, Qibla and tasbih.
 * The screens are local HTML/JS bundled in assets/www and work without internet.
 * They are served from https://appassets.androidplatform.net/www/ so that
 * fetch(), localStorage and geolocation work like on a normal secure site.
 */
public class MainActivity extends Activity {

    static final String APP_HOST = "appassets.androidplatform.net";
    /** The app is on the screen (the adhan's screen may then open at once). */
    static volatile boolean visible;
    private static final String HOME = "https://" + APP_HOST + "/www/index.html";
    private static final int BLUE = 0xFF1F4796;
    private static final int REQ_LOCATION = 7;
    private static final int REQ_NOTIFY = 8;
    private static final int REQ_PICK_ADHAN = 9;
    private static final int REQ_PICK_PHOTO = 10;

    private LinearLayout root;
    private View topBar, bottomBar;
    private WebView web;
    private int rendererLosses;
    private View crashScreen;
    private Compass compass;
    private boolean compassWanted;
    private String pendingGeoOrigin;
    private GeolocationPermissions.Callback pendingGeoCallback;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        drawBehindSystemBars();
        new Thread(() -> DownloadService.dropOldTafsir(getApplicationContext()), "pawan-taf-rev").start();

        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(BLUE);
        topBar = new View(this);
        topBar.setBackgroundColor(BLUE);
        bottomBar = new View(this);
        bottomBar.setBackgroundColor(Color.WHITE);
        root.addView(topBar, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0));
        createWebView();
        root.addView(bottomBar, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0));
        setContentView(root);
        applySystemBarInsets();
        Adhan.channels(this);
        Adhan.schedule(this);

        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }

        if (savedInstanceState == null || web.restoreState(savedInstanceState) == null) {
            web.loadUrl(HOME + route(getIntent()));
        }
    }

    @SuppressLint({"SetJavaScriptEnabled", "JavascriptInterface"})
    private void createWebView() {
        web = new WebView(this);
        web.setBackgroundColor(Color.TRANSPARENT);
        root.addView(web, 1, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setSupportZoom(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);
        web.addJavascriptInterface(new Bridge(), "PawanNative");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (!APP_HOST.equals(u.getHost())) return null;
                return asset(MainActivity.this, u.getPath());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (APP_HOST.equals(u.getHost())) return false; // our own screens
                openExternal(u);                               // anything else: browser / other apps
                return true;
            }

            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                if (view == web) view.post(MainActivity.this::recoverFromRendererLoss);
                return true; // handled: keep the app running
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                if (hasLocationPermission()) {
                    callback.invoke(origin, true, false);
                } else if (Build.VERSION.SDK_INT >= 23) {
                    pendingGeoOrigin = origin;
                    pendingGeoCallback = callback;
                    requestPermissions(new String[]{Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_LOCATION);
                } else {
                    callback.invoke(origin, false, false);
                }
            }
        });
    }

    /** Serves a file from assets/www for the local app host (also for AdhanActivity). */
    static WebResourceResponse asset(android.content.Context c, String path) {
        if (path == null || path.contains("..") || !path.startsWith("/www/")) return notFound();
        String file = path.substring(1);
        if (file.endsWith("/")) file += "index.html";
        try {
            InputStream in = c.getAssets().open(file);
            WebResourceResponse r = new WebResourceResponse(mime(file), "UTF-8", in);
            r.setResponseHeaders(Collections.singletonMap("Cache-Control", "no-cache"));
            return r;
        } catch (IOException e) {
            return notFound();
        }
    }

    private static WebResourceResponse notFound() {
        return new WebResourceResponse("text/plain", "UTF-8", 404, "Not Found",
                Collections.emptyMap(), new java.io.ByteArrayInputStream(new byte[0]));
    }

    private static String mime(String f) {
        String n = f.toLowerCase(Locale.ROOT);
        if (n.endsWith(".html")) return "text/html";
        if (n.endsWith(".css")) return "text/css";
        if (n.endsWith(".js")) return "application/javascript";
        if (n.endsWith(".json")) return "application/json";
        if (n.endsWith(".ttf")) return "font/ttf";
        if (n.endsWith(".svg")) return "image/svg+xml";
        if (n.endsWith(".png")) return "image/png";
        return "application/octet-stream";
    }

    /** Methods the screens can call as window.PawanNative.*. */
    private class Bridge {
        @JavascriptInterface
        public void share(String text) {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text);
                try { startActivity(Intent.createChooser(i, null)); } catch (ActivityNotFoundException ignored) { }
            });
        }

        @JavascriptInterface
        public void copy(String text) {
            ClipboardManager cm = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
            if (cm != null) cm.setPrimaryClip(ClipData.newPlainText("Pawan", text));
        }

        @JavascriptInterface
        public void openUrl(String url) {
            runOnUiThread(() -> openExternal(Uri.parse(url)));
        }

        /** Saves the adhan settings (JSON from the prayer screen) and sets the next alarm. */
        @JavascriptInterface
        public String setAdhanConfig(String json) {
            Adhan.saveConfig(MainActivity.this, json);
            Adhan.schedule(MainActivity.this);
            return adhanStatus();
        }

        /** {"notify": bool, "exact": bool, "next": "dhuhr", "at": millis, "playing": bool} */
        @JavascriptInterface
        public String adhanStatus() {
            try {
                org.json.JSONObject o = new org.json.JSONObject();
                o.put("notify", notificationsAllowed());
                o.put("exact", Adhan.canExact(MainActivity.this));
                o.put("playing", AdhanService.playing);
                o.put("loud", Adhan.loud(Adhan.config(MainActivity.this)));
                android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
                o.put("battery", Build.VERSION.SDK_INT < 23 || pm == null || pm.isIgnoringBatteryOptimizations(getPackageName()));
                android.media.AudioManager am = (android.media.AudioManager) getSystemService(AUDIO_SERVICE);
                if (am != null) {
                    int r = am.getRingerMode();
                    o.put("ringer", r == android.media.AudioManager.RINGER_MODE_NORMAL ? "normal"
                            : r == android.media.AudioManager.RINGER_MODE_VIBRATE ? "vibrate" : "silent");
                    o.put("alarmVol", am.getStreamVolume(android.media.AudioManager.STREAM_ALARM));
                    o.put("alarmMax", am.getStreamMaxVolume(android.media.AudioManager.STREAM_ALARM));
                }
                android.app.NotificationManager nm = (android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE);
                o.put("dnd", Build.VERSION.SDK_INT >= 23 && nm != null
                        && nm.getCurrentInterruptionFilter() > android.app.NotificationManager.INTERRUPTION_FILTER_ALL);
                o.put("maker", Build.MANUFACTURER == null ? "" : Build.MANUFACTURER.toLowerCase(Locale.ROOT));
                // the adhan's screen over the lock screen (Android 14+ lets the user turn this off)
                o.put("fsi", Build.VERSION.SDK_INT < 34 || nm == null || nm.canUseFullScreenIntent());
                o.put("overlay", AdhanService.overlay(MainActivity.this));
                long[] nx = Adhan.next(MainActivity.this, System.currentTimeMillis() + 2000);
                if (nx != null) { o.put("next", PrayerCalc.KEYS[(int) nx[0]]); o.put("at", nx[1]); }
                return o.toString();
            } catch (org.json.JSONException e) {
                return "{}";
            }
        }

        /** The Hijri date under the lock-screen clock: {ok, on, bg, read, ask, pos, size, color, w, h, text}. */
        @JavascriptInterface
        public String hijriLockState() {
            return HijriLock.state(MainActivity.this).toString();
        }

        /** Changes it ({on, bg: "plain"|"auto", pos, size, color, adj}); the page hears Pawan.onHijriLock(ok) once written. */
        @JavascriptInterface
        public void setHijriLock(String json) {
            HijriLock.set(MainActivity.this, json);
            HijriLock.updateAsync(MainActivity.this, MainActivity.this::hijriDone);
        }

        /** The phone's photo picker, for the lock-screen picture the date is written on. */
        @JavascriptInterface
        public void pickHijriPhoto() {
            runOnUiThread(() -> {
                Intent i = Build.VERSION.SDK_INT >= 33 ? new Intent(android.provider.MediaStore.ACTION_PICK_IMAGES)
                        : new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("image/*");
                try { startActivityForResult(i, REQ_PICK_PHOTO); } catch (ActivityNotFoundException e) {
                    try {
                        startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).setType("image/*"), REQ_PICK_PHOTO);
                    } catch (ActivityNotFoundException e2) {
                        toastScreens("ئەپەکێ هەلبژارتنا وێنەیان ل سەر ڤێ مۆبایلێ نینە");
                    }
                }
            });
        }

        /** The lock-screen picture without the date, small (data: URL). */
        @JavascriptInterface
        public String hijriLockPreview() {
            return HijriLock.preview(MainActivity.this);
        }

        @JavascriptInterface
        public void requestNotifications() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= 33 && !notificationsAllowed()) {
                    requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFY);
                } else if (!notificationsAllowed()) {
                    openAppSettings();
                }
            });
        }

        /** A test adhan in one minute, through the same alarm as a real prayer. Returns its time. */
        @JavascriptInterface
        public long testAdhan() {
            return Adhan.test(MainActivity.this, 60000L);
        }

        /** The adhan at once, with its screen (the app is in front, so the screen opens straight away). */
        @JavascriptInterface
        public void adhanNow() {
            runOnUiThread(() -> {
                Intent s = new Intent(MainActivity.this, AdhanService.class).setAction(AdhanService.ACTION_PLAY)
                        .putExtra(Adhan.EXTRA_KEY, "test").putExtra(Adhan.EXTRA_AT, System.currentTimeMillis());
                try {
                    if (Build.VERSION.SDK_INT >= 26) startForegroundService(s); else startService(s);
                } catch (RuntimeException ignored) { }
            });
        }

        @JavascriptInterface
        public boolean adhanPlaying() {
            return AdhanService.playing;
        }

        /** "battery": let the app run in the background; "exact": exact alarms; "fsi": the adhan's screen over the
         *  lock screen; "overlay": "appear on top" (the adhan's screen by itself); "files": all files access (the
         *  Hijri date on the user's own lock-screen wallpaper, turned on when back); anything else: app info. */
        @JavascriptInterface
        public void openSystemSettings(String which) {
            runOnUiThread(() -> {
                String pkg = "package:" + getPackageName();
                try {
                    if ("battery".equals(which) && Build.VERSION.SDK_INT >= 23) {
                        android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
                        if (pm != null && !pm.isIgnoringBatteryOptimizations(getPackageName())) {
                            @SuppressLint("BatteryLife")
                            Intent i = new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse(pkg));
                            startActivity(i);
                            return;
                        }
                    }
                    if ("exact".equals(which) && Build.VERSION.SDK_INT >= 31) {
                        startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse(pkg)));
                        return;
                    }
                    if ("overlay".equals(which)) {
                        startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse(pkg)));
                        return;
                    }
                    if ("files".equals(which) && Build.VERSION.SDK_INT >= 30) {
                        HijriLock.asked(MainActivity.this);
                        try {
                            startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse(pkg)));
                        } catch (ActivityNotFoundException e) {
                            startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
                        }
                        return;
                    }
                    if ("fsi".equals(which) && Build.VERSION.SDK_INT >= 34) {
                        startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, Uri.parse(pkg)));
                        return;
                    }
                } catch (ActivityNotFoundException ignored) {
                    // fall back to the app's info page
                }
                openAppSettings();
            });
        }

        /** A JSON array of strings, or null. */
        private String[] strings(org.json.JSONArray a) {
            if (a == null) return null;
            String[] out = new String[a.length()];
            for (int i = 0; i < out.length; i++) out[i] = a.optString(i);
            return out;
        }

        /** Starts a recitation: {"base","files":[114 file names at base, or null for NNN.mp3],"rid","name","surah","ms","auto","names":[114 names],
         *  "cues":{surah:[{"at","ayah","clips":[...]}]} for the audio tafsir, "by": who explains}. */
        @JavascriptInterface
        public void recPlay(String json) {
            try {
                org.json.JSONObject o = new org.json.JSONObject(json);
                org.json.JSONArray a = o.optJSONArray("names");
                String[] names = new String[a == null ? 0 : a.length()];
                for (int i = 0; i < names.length; i++) names[i] = a.optString(i);
                String[] files = strings(o.optJSONArray("files"));
                String base = o.optString("base");
                if (!base.startsWith("https://")) return;
                // a failure from an earlier try must not look like this one failing before the service starts
                ReciteService.failed = false;
                Intent s = new Intent(MainActivity.this, ReciteService.class).setAction(ReciteService.ACTION_PLAY)
                        .putExtra("base", base).putExtra("rid", o.optString("rid")).putExtra("name", o.optString("name"))
                        .putExtra("surah", o.optInt("surah", 1)).putExtra("ms", o.optInt("ms", 0))
                        .putExtra("auto", o.optBoolean("auto", true)).putExtra("names", names).putExtra("files", files)
                        .putExtra("by", o.optString("by")).putExtra("taf", o.optBoolean("taf", false))
                        .putExtra("keep", o.optBoolean("keep", false));
                if (Build.VERSION.SDK_INT >= 26) startForegroundService(s); else startService(s);
            } catch (org.json.JSONException | RuntimeException ignored) {
                // nothing starts; the screen sees an inactive state
            }
        }

        /** "toggle", "pause", "resume", "stop" or "seek" (with ms). */
        @JavascriptInterface
        public void recCmd(String action, int ms) {
            if (!ReciteService.active) return;
            try {
                startService(new Intent(MainActivity.this, ReciteService.class).setAction(action).putExtra("ms", ms));
            } catch (RuntimeException ignored) { }
        }

        /** Saves surahs for listening offline: {"rid","base","files":[file names at base, or null],"name","surahs":[n...]}. */
        @JavascriptInterface
        public void dlStart(String json) {
            try {
                org.json.JSONObject o = new org.json.JSONObject(json);
                org.json.JSONArray a = o.optJSONArray("surahs");
                int[] list = new int[a == null ? 0 : a.length()];
                for (int i = 0; i < list.length; i++) list[i] = a.optInt(i);
                String base = o.optString("base");
                if (!base.startsWith("https://") || list.length == 0) return;
                Intent s = new Intent(MainActivity.this, DownloadService.class).setAction(DownloadService.ACTION_ADD)
                        .putExtra("rid", o.optString("rid")).putExtra("base", base).putExtra("name", o.optString("name"))
                        .putExtra("surahs", list).putExtra("files", strings(o.optJSONArray("files")))
                        .putExtra("tafBase", o.optString("tafBase", null));
                if (Build.VERSION.SDK_INT >= 26) startForegroundService(s); else startService(s);
            } catch (org.json.JSONException | RuntimeException ignored) {
                // nothing starts; the screen sees it is not running
            }
        }

        @JavascriptInterface
        public void dlCancel() {
            if (!DownloadService.running) return;
            try {
                startService(new Intent(MainActivity.this, DownloadService.class).setAction(DownloadService.ACTION_CANCEL));
            } catch (RuntimeException ignored) { }
        }

        /** {"running","rid","surah","done","total","got","size","error","free"} */
        @JavascriptInterface
        public String dlState() {
            try {
                return new org.json.JSONObject()
                        .put("running", DownloadService.running).put("rid", DownloadService.reciterId)
                        .put("surah", DownloadService.surah).put("done", DownloadService.done).put("total", DownloadService.total)
                        .put("got", DownloadService.got).put("size", DownloadService.size).put("error", DownloadService.error)
                        .put("free", DownloadService.free(MainActivity.this)).toString();
            } catch (org.json.JSONException e) {
                return "{}";
            }
        }

        /** The surahs saved for a reciter: [n...]. */
        @JavascriptInterface
        public String dlSaved(String rid) {
            return new org.json.JSONArray(DownloadService.saved(MainActivity.this, rid)).toString();
        }

        /** Removes a saved surah, or all of the reciter's with 0. */
        @JavascriptInterface
        public boolean dlDelete(String rid, int surah) {
            return DownloadService.delete(MainActivity.this, rid, surah);
        }

        /** {"active","playing","buffering","failed","surah","pos","rid","taf"} */
        @JavascriptInterface
        public String recState() {
            try {
                return new org.json.JSONObject()
                        .put("active", ReciteService.active).put("playing", ReciteService.playing)
                        .put("buffering", ReciteService.buffering).put("failed", ReciteService.failed)
                        .put("surah", ReciteService.surah).put("pos", ReciteService.position())
                        .put("rid", ReciteService.reciterId).put("taf", ReciteService.tafAyah)
                        .put("tafMiss", ReciteService.tafMissed).toString();
            } catch (org.json.JSONException e) {
                return "{}";
            }
        }

        @JavascriptInterface
        public void previewAdhan(String voice) {
            Intent s = new Intent(MainActivity.this, AdhanService.class).setAction(AdhanService.ACTION_PREVIEW)
                    .putExtra(Adhan.EXTRA_VOICE, voice);
            if (Build.VERSION.SDK_INT >= 26) startForegroundService(s); else startService(s);
        }

        /** Starts the Qibla compass; headings arrive as Pawan.onHeading(...). false = no compass sensor. */
        @JavascriptInterface
        public boolean startCompass(double lat, double lng) {
            final boolean[] ok = {false};
            final java.util.concurrent.CountDownLatch done = new java.util.concurrent.CountDownLatch(1);
            runOnUiThread(() -> {
                if (compass == null) {
                    compass = new Compass(MainActivity.this, getWindowManager().getDefaultDisplay(),
                            (h, acc, pitch, roll, decl) -> {
                                if (web != null) web.evaluateJavascript(String.format(Locale.ROOT,
                                        "window.Pawan&&Pawan.onHeading&&Pawan.onHeading(%.1f,%d,%.1f,%.1f,%.2f)",
                                        h, acc, pitch, roll, decl), null);
                            });
                }
                ok[0] = compass.start(lat, lng);
                compassWanted = ok[0];
                done.countDown();
            });
            try { done.await(2, java.util.concurrent.TimeUnit.SECONDS); } catch (InterruptedException ignored) { }
            return ok[0];
        }

        @JavascriptInterface
        public void stopCompass() {
            runOnUiThread(() -> { if (compass != null) compass.stop(); compassWanted = false; });
        }

        /** Opens the phone's file picker to choose an audio file to use as an adhan. */
        @JavascriptInterface
        public void pickAdhanFile() {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*");
                try { startActivityForResult(i, REQ_PICK_ADHAN); } catch (ActivityNotFoundException e) {
                    toastScreens("ئەپەکێ هەلبژارتنا فایلان ل سەر ڤێ مۆبایلێ نینە");
                }
            });
        }

        @JavascriptInterface
        public String customVoices() {
            return Adhan.customVoices(MainActivity.this).toString();
        }

        @JavascriptInterface
        public void deleteVoice(String id) {
            org.json.JSONArray l = Adhan.customVoices(MainActivity.this), keep = new org.json.JSONArray();
            for (int i = 0; i < l.length(); i++) {
                org.json.JSONObject o = l.optJSONObject(i);
                if (o == null) continue;
                if (id.equals(o.optString("id"))) {
                    //noinspection ResultOfMethodCallIgnored
                    new java.io.File(o.optString("file")).delete();
                } else {
                    keep.put(o);
                }
            }
            Adhan.saveCustomVoices(MainActivity.this, keep);
        }

        @JavascriptInterface
        public void stopAdhan() {
            startService(new Intent(MainActivity.this, AdhanService.class).setAction(AdhanService.ACTION_STOP));
        }

        /** Colours of the strips behind the status bar and the navigation bar, e.g. "#1f4796". */
        @JavascriptInterface
        public void setSystemColors(String top, String bottom) {
            runOnUiThread(() -> {
                try {
                    int t = Color.parseColor(top), b = Color.parseColor(bottom);
                    topBar.setBackgroundColor(t);
                    bottomBar.setBackgroundColor(b);
                    setNavIconsDark(luminance(b) > 0.6);
                } catch (IllegalArgumentException ignored) { }
            });
        }
    }

    private static double luminance(int c) {
        return (0.299 * Color.red(c) + 0.587 * Color.green(c) + 0.114 * Color.blue(c)) / 255.0;
    }

    @SuppressWarnings("deprecation")
    private void setNavIconsDark(boolean dark) {
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = getWindow().getInsetsController();
            if (c != null) {
                c.setSystemBarsAppearance(dark ? WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS : 0,
                        WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS);
                c.setSystemBarsAppearance(0, WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
            }
        } else if (Build.VERSION.SDK_INT >= 26) {
            View d = getWindow().getDecorView();
            int f = d.getSystemUiVisibility();
            f = dark ? (f | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR) : (f & ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
            d.setSystemUiVisibility(f);
        }
    }

    private boolean notificationsAllowed() {
        android.app.NotificationManager nm = (android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        return nm == null || nm.areNotificationsEnabled();
    }

    private void openAppSettings() {
        try {
            startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                    Uri.parse("package:" + getPackageName())));
        } catch (ActivityNotFoundException ignored) { }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_PICK_PHOTO) {
            final Uri photo = resultCode == RESULT_OK && data != null ? data.getData() : null;
            if (photo == null) { hijriDone(null); return; }
            new Thread(() -> {
                if (HijriLock.importPhoto(this, photo)) HijriLock.updateAsync(this, this::hijriDone);
                else runOnUiThread(() -> { toastScreens("نەشیا ئەو وێنە بهێتە خواندن"); hijriDone(null); });
            }).start();
            return;
        }
        if (requestCode != REQ_PICK_ADHAN || resultCode != RESULT_OK || data == null || data.getData() == null) return;
        final Uri uri = data.getData();
        new Thread(() -> {
            String msg = importAdhan(uri);
            runOnUiThread(() -> { toastScreens(msg); notifyScreens(); });
        }).start();
    }

    /** Copies the chosen audio into the app, checks it plays, and adds it to the list. */
    private String importAdhan(Uri uri) {
        String name = "بانگ";
        try (android.database.Cursor c = getContentResolver().query(uri, new String[]{android.provider.OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) name = c.getString(0);
        } catch (Exception ignored) { }
        String ext = name.contains(".") ? name.substring(name.lastIndexOf('.')).toLowerCase(Locale.ROOT) : ".mp3";
        if (ext.length() > 6) ext = ".mp3";
        String id = "c" + System.currentTimeMillis();
        java.io.File dir = new java.io.File(getFilesDir(), "adhans");
        //noinspection ResultOfMethodCallIgnored
        dir.mkdirs();
        java.io.File out = new java.io.File(dir, id + ext);
        try (InputStream in = getContentResolver().openInputStream(uri);
             java.io.OutputStream os = new java.io.FileOutputStream(out)) {
            if (in == null) throw new IOException("no stream");
            byte[] buf = new byte[65536];
            long total = 0;
            for (int n; (n = in.read(buf)) > 0; ) {
                total += n;
                if (total > 40L * 1024 * 1024) throw new IOException("too big");
                os.write(buf, 0, n);
            }
        } catch (IOException e) {
            //noinspection ResultOfMethodCallIgnored
            out.delete();
            return "نەشیا فایل بهێتە زێدەکرن";
        }
        long ms = 0;
        android.media.MediaMetadataRetriever r = new android.media.MediaMetadataRetriever();
        try {
            r.setDataSource(out.getAbsolutePath());
            String d = r.extractMetadata(android.media.MediaMetadataRetriever.METADATA_KEY_DURATION);
            ms = d == null ? 0 : Long.parseLong(d);
        } catch (Exception ignored) {
        } finally {
            try { r.release(); } catch (Exception ignored) { }
        }
        if (ms <= 0) {
            //noinspection ResultOfMethodCallIgnored
            out.delete();
            return "ئەڤ فایلە دەنگەکێ دروست نینە";
        }
        String label = name.contains(".") ? name.substring(0, name.lastIndexOf('.')) : name;
        try {
            org.json.JSONArray l = Adhan.customVoices(this);
            l.put(new org.json.JSONObject().put("id", id).put("name", label).put("file", out.getAbsolutePath()).put("ms", ms));
            Adhan.saveCustomVoices(this, l);
        } catch (org.json.JSONException e) {
            return "نەشیا فایل بهێتە زێدەکرن";
        }
        return "بانگ هاتە زێدەکرن ✓";
    }

    private void toastScreens(String msg) {
        if (web != null) web.evaluateJavascript("window.Pawan && Pawan.toast(" + org.json.JSONObject.quote(msg) + ", 3000)", null);
    }

    /** The lock-screen date was written (true), could not be (false), or no photo was chosen (null). */
    private void hijriDone(Boolean ok) {
        if (web != null) web.evaluateJavascript("window.Pawan && Pawan.onHijriLock && Pawan.onHijriLock(" + ok + ")", null);
    }

    /** Lets the screens refresh after a permission answer or when the app comes back. */
    private void notifyScreens() {
        if (web != null) web.evaluateJavascript("window.Pawan && Pawan.onNative && Pawan.onNative()", null);
    }

    private boolean hasLocationPermission() {
        return Build.VERSION.SDK_INT < 23
                || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
                || checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_LOCATION && pendingGeoCallback != null) {
            boolean ok = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            pendingGeoCallback.invoke(pendingGeoOrigin, ok, false);
            pendingGeoCallback = null;
            pendingGeoOrigin = null;
        }
        if (requestCode == REQ_NOTIFY) notifyScreens();
    }

    /**
     * The page renderer crashed or Android killed it to free memory. Without
     * this the whole app would close; instead rebuild the WebView and reload.
     */
    private void recoverFromRendererLoss() {
        root.removeView(web);
        web.destroy();
        web = null;
        rendererLosses++;
        if (rendererLosses > 3) {
            showCrashScreen();
            return;
        }
        createWebView();
        web.loadUrl(HOME);
    }

    private void showCrashScreen() {
        if (crashScreen != null) return;
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setPadding(dp(24), dp(24), dp(24), dp(24));
        TextView msg = new TextView(this);
        msg.setText("هەلەیەک چێبوو. دیسان هەولبدە.");
        msg.setTextColor(0xFFF3EAD2);
        msg.setTextSize(19);
        msg.setGravity(Gravity.CENTER);
        Button retry = new Button(this);
        retry.setText("دیسان هەولبدە");
        retry.setOnClickListener(v -> {
            root.removeView(crashScreen);
            crashScreen = null;
            rendererLosses = 0;
            createWebView();
            web.loadUrl(HOME);
        });
        box.addView(msg);
        box.addView(retry);
        crashScreen = box;
        root.addView(box, 1, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
    }

    private void openExternal(Uri uri) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (ActivityNotFoundException ignored) {
            // nothing on the phone can open it
        }
    }

    private void handleBack() {
        if (web == null) {
            finish();
            return;
        }
        // the screens close an open sheet or go back a screen; "1" means handled
        web.evaluateJavascript("window.PawanBack ? PawanBack() : 0", result -> {
            if (!"1".equals(result)) finish();
        });
    }

    @SuppressWarnings("deprecation")
    @SuppressLint("GestureBackNavigation") // Android 13+ goes through the dispatcher registered in onCreate
    @Override
    public void onBackPressed() {
        handleBack(); // Android 12 and older; newer versions use the dispatcher above
    }

    /** Same layout on every Android version: the app draws behind both system bars. */
    @SuppressWarnings("deprecation")
    private void drawBehindSystemBars() {
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
        } else {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= 29) getWindow().setNavigationBarContrastEnforced(false);
    }

    /** Edge-to-edge: coloured strips take the place of the status bar and navigation bar. */
    @SuppressWarnings("deprecation")
    private void applySystemBarInsets() {
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            int top, bottom, left, right;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets b = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                top = b.top; bottom = b.bottom; left = b.left; right = b.right;
            } else {
                top = insets.getSystemWindowInsetTop(); bottom = insets.getSystemWindowInsetBottom();
                left = insets.getSystemWindowInsetLeft(); right = insets.getSystemWindowInsetRight();
            }
            topBar.getLayoutParams().height = top;
            bottomBar.getLayoutParams().height = bottom;
            topBar.requestLayout();
            bottomBar.requestLayout();
            v.setPadding(left, 0, right, 0);
            return insets;
        });
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    /** "#/surah/N", "#/downloads" or "#/calendar" when opened from the recitation, download or Hijri date notification. */
    private static String route(Intent i) {
        String r = i == null ? null : i.getStringExtra("route");
        return r != null && (r.matches("#/surah/\\d{1,3}") || r.equals("#/downloads") || r.equals("#/calendar")) ? r : "";
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String r = route(intent);
        if (!r.isEmpty() && web != null) web.evaluateJavascript("location.hash='" + r + "'", null);
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (web != null) web.saveState(outState);
    }

    @Override
    protected void onPause() {
        visible = false;
        if (compass != null) compass.stop(); // no sensors while the app is in the background
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        visible = true;
        if (compass != null && compassWanted) compass.resume();
        if (web != null) web.onResume();
        notifyScreens();
        // the day may have turned (the date under the lock-screen clock is written only when it did)
        HijriLock.remember(this);
        HijriLock.updateAsync(this, HijriLock.back(this) ? this::hijriDone : null);
    }

    @Override
    protected void onDestroy() {
        root.removeAllViews();
        if (web != null) web.destroy();
        super.onDestroy();
    }
}
