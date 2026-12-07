package com.pawankurdi.app;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * The screen while the adhan plays: www/adhan.html (a drawn sky for the prayer's time, the mosque, the call going out
 * from its minarets), also over the lock screen, turning the screen on. Opened by AdhanService (its notification's
 * full-screen intent, or at once while the app is open). Stop silences the adhan; when the adhan is over by itself,
 * the screen closes after a while (or with "close"). Back only closes the screen.
 */
public class AdhanActivity extends Activity {
    private WebView web;
    private final Handler main = new Handler(Looper.getMainLooper());
    private boolean heard, ended;
    private long opened;
    private float barTop, barBottom;     // the status bar and the navigation bar, in CSS pixels

    private final Runnable watch = new Runnable() {
        @Override public void run() {
            if (AdhanService.playing) heard = true;
            else if (heard || System.currentTimeMillis() - opened > 8000) { over(); return; }
            main.postDelayed(this, 600);
        }
    };

    @SuppressLint({"SetJavaScriptEnabled", "JavascriptInterface"})
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 27) {
            setShowWhenLocked(true);
            setTurnScreenOn(true);
        } else {
            w.addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        }
        w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        // the sky goes behind the status bar and the navigation bar
        w.setStatusBarColor(Color.TRANSPARENT);
        w.setNavigationBarColor(Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= 29) w.setNavigationBarContrastEnforced(false);
        if (Build.VERSION.SDK_INT >= 30) {
            w.setDecorFitsSystemWindows(false);
        } else {
            w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }

        web = new WebView(this);
        web.setBackgroundColor(0xFF050B1F);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);
        s.setMediaPlaybackRequiresUserGesture(true);
        web.addJavascriptInterface(new Bridge(), "PawanAdhan");
        web.setWebViewClient(new WebViewClient() {
            // the page and its fonts, from assets/www, at the app's own local address (as MainActivity serves them)
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (!MainActivity.APP_HOST.equals(u.getHost())) return null;
                return MainActivity.asset(AdhanActivity.this, u.getPath());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return true;    // nowhere else
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                bars();
            }

            // The page's renderer died (memory, a crash): only this screen goes. Left unhandled, it would take the
            // whole app down with it, and the adhan playing in it.
            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                if (view == web) {
                    web = null;
                    main.removeCallbacksAndMessages(null);
                    setContentView(new View(AdhanActivity.this));
                    view.destroy();
                    finish();
                }
                return true;
            }
        });
        web.setOnApplyWindowInsetsListener((v, insets) -> {
            float d = getResources().getDisplayMetrics().density;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets b = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                barTop = b.top / d;
                barBottom = b.bottom / d;
            } else {
                barTop = sysTop(insets) / d;
                barBottom = sysBottom(insets) / d;
            }
            bars();
            return insets;
        });
        setContentView(web);
        show(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        show(intent);
    }

    private String shownKey;
    private long shownAt;

    private void show(Intent intent) {
        if (web == null) return;
        String key = intent.getStringExtra(Adhan.EXTRA_KEY);
        if (key == null) key = "test";
        long at = intent.getLongExtra(Adhan.EXTRA_AT, System.currentTimeMillis());
        // opened twice for the same adhan (the full-screen intent and the service itself): keep the page as it is
        if (key.equals(shownKey) && at == shownAt && !ended) return;
        shownKey = key;
        shownAt = at;
        String url = "https://" + MainActivity.APP_HOST + "/www/adhan.html?k=" + Uri.encode(key) + "&n=" + Uri.encode(Adhan.name(key))
                + "&t=" + Uri.encode(Adhan.fmt(at));
        heard = false;
        ended = false;
        opened = System.currentTimeMillis();
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        web.loadUrl(url);
        main.removeCallbacks(watch);
        main.postDelayed(watch, 600);
    }

    @SuppressWarnings("deprecation")
    private static int sysTop(WindowInsets i) { return i.getSystemWindowInsetTop(); }

    @SuppressWarnings("deprecation")
    private static int sysBottom(WindowInsets i) { return i.getSystemWindowInsetBottom(); }

    /** Room for the status bar and the navigation bar in the page (its --sat and --sab). */
    private void bars() {
        if (web == null) return;
        web.evaluateJavascript(String.format(java.util.Locale.ROOT,
                "document.documentElement.style.setProperty('--sat','%.1fpx');"
                        + "document.documentElement.style.setProperty('--sab','%.1fpx')", barTop, barBottom), null);
    }

    /** The adhan is over: the page says so, and the screen may turn off again. */
    private void over() {
        if (ended || web == null) return;
        ended = true;
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        web.evaluateJavascript("window.adhanEnded && adhanEnded()", null);
    }

    private class Bridge {
        @JavascriptInterface
        public void stop() {
            main.post(() -> {
                Intent i = new Intent(AdhanActivity.this, AdhanService.class).setAction(AdhanService.ACTION_STOP);
                try { startService(i); } catch (RuntimeException ignored) { }
            });
        }

        @JavascriptInterface
        public void close() {
            main.post(AdhanActivity.this::finish);
        }

        @JavascriptInterface
        public boolean playing() {
            return AdhanService.playing;
        }

        @JavascriptInterface
        public String track() {
            return AdhanService.track;
        }

        @JavascriptInterface
        public int position() {
            return AdhanService.position();
        }
    }

    @Override
    protected void onDestroy() {
        main.removeCallbacksAndMessages(null);
        if (web != null) {
            web.removeJavascriptInterface("PawanAdhan");
            web.destroy();
        }
        super.onDestroy();
    }
}
