package com.showroom.zakho;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.print.PrintAttributes;
import android.print.PrintManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * The showroom web app (assets/www/index.html) in a WebView.
 * The page is served from https://appassets.androidplatform.net/ so it gets a
 * normal origin and its localStorage keeps the contracts on the phone.
 * No other host is reachable: the app works fully offline.
 * The page calls window.Android.saveFile(name, text) and window.Android.print(html, title).
 */
public class MainActivity extends Activity {
    static final String HOST = "appassets.androidplatform.net";
    static final String BASE = "https://" + HOST + "/";
    static final int REQ_OPEN = 1, REQ_SAVE = 2;

    WebView web;
    WebView printView;
    ValueCallback<Uri[]> fileCallback;
    String pendingText;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setSupportZoom(false);
        web.setWebViewClient(new LocalClient());
        web.setWebChromeClient(new Chrome());
        web.addJavascriptInterface(new Bridge(), "Android");
        web.loadUrl(BASE + "index.html");
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        Uri uri = (res == RESULT_OK && data != null) ? data.getData() : null;
        if (req == REQ_OPEN) {
            if (fileCallback != null) fileCallback.onReceiveValue(uri == null ? null : new Uri[]{uri});
            fileCallback = null;
        } else if (req == REQ_SAVE) {
            String text = pendingText;
            pendingText = null;
            if (uri == null || text == null) return;
            try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                if (out == null) throw new IOException("no stream");
                out.write(text.getBytes(StandardCharsets.UTF_8));
                toast("فایل هاتە پاشەکەفتکرن");
            } catch (Exception e) {
                toast("پاشەکەفتکرنا فایلێ سەرنەکەفت");
            }
        }
    }

    void toast(String m) {
        Toast.makeText(this, m, Toast.LENGTH_SHORT).show();
    }

    static String mime(String name) {
        String n = name.toLowerCase();
        if (n.endsWith(".html") || n.endsWith(".htm")) return "text/html";
        if (n.endsWith(".css")) return "text/css";
        if (n.endsWith(".js")) return "text/javascript";
        if (n.endsWith(".json")) return "application/json";
        if (n.endsWith(".csv")) return "text/csv";
        if (n.endsWith(".woff2")) return "font/woff2";
        if (n.endsWith(".png")) return "image/png";
        if (n.endsWith(".svg")) return "image/svg+xml";
        return "application/octet-stream";
    }

    /** Serves assets/www for our host and refuses every other host. */
    class LocalClient extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            String scheme = u.getScheme();
            if (!"http".equals(scheme) && !"https".equals(scheme)) return null;
            if (!HOST.equals(u.getHost())) return empty(403, "Forbidden");
            String p = u.getPath();
            if (p == null || p.equals("/") || p.isEmpty()) p = "/index.html";
            if (p.contains("..")) return empty(404, "Not Found");
            try {
                InputStream in = getAssets().open("www" + p);
                String m = mime(p);
                return new WebResourceResponse(m, m.startsWith("text/") || m.endsWith("json") ? "utf-8" : null, in);
            } catch (IOException e) {
                return empty(404, "Not Found");
            }
        }

        WebResourceResponse empty(int code, String reason) {
            return new WebResourceResponse("text/plain", "utf-8", code, reason, null, new ByteArrayInputStream(new byte[0]));
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (HOST.equals(u.getHost())) return false;
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, u));
            } catch (ActivityNotFoundException e) {
                // nothing can open it: stay on the page
            }
            return true;
        }
    }

    class Chrome extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView w, ValueCallback<Uri[]> cb, FileChooserParams p) {
            if (fileCallback != null) fileCallback.onReceiveValue(null);
            fileCallback = cb;
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("*/*");
            try {
                startActivityForResult(i, REQ_OPEN);
            } catch (ActivityNotFoundException e) {
                fileCallback = null;
                cb.onReceiveValue(null);
                toast("هیچ ئەپەک بۆ هەلبژارتنا فایلێ نینە");
            }
            return true;
        }
    }

    class Bridge {
        @JavascriptInterface
        public void saveFile(final String name, final String text) {
            runOnUiThread(new Runnable() {
                public void run() {
                    pendingText = text;
                    Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType(mime(name));
                    i.putExtra(Intent.EXTRA_TITLE, name);
                    try {
                        startActivityForResult(i, REQ_SAVE);
                    } catch (ActivityNotFoundException e) {
                        pendingText = null;
                        toast("پاشەکەفتکرنا فایلێ ل ڤێ مۆبایلێ نینە");
                    }
                }
            });
        }

        @JavascriptInterface
        public void print(final String html, final String title) {
            runOnUiThread(new Runnable() {
                public void run() {
                    WebView pv = new WebView(MainActivity.this);
                    pv.getSettings().setJavaScriptEnabled(false);
                    pv.setWebViewClient(new PrintClient(title == null || title.isEmpty() ? "contract" : title));
                    printView = pv;
                    pv.loadDataWithBaseURL(BASE, html, "text/html", "utf-8", null);
                }
            });
        }
    }

    /** Loads the contract sheet off screen, then hands it to the system print dialog (printer or PDF). */
    class PrintClient extends LocalClient {
        final String job;
        boolean done;

        PrintClient(String job) {
            this.job = job;
        }

        @Override
        public void onPageFinished(WebView v, String url) {
            if (done) return;
            done = true;
            v.postDelayed(new PrintJob(v, job), 500);   // a moment for the web fonts
        }
    }

    class PrintJob implements Runnable {
        final WebView view;
        final String job;

        PrintJob(WebView view, String job) {
            this.view = view;
            this.job = job;
        }

        public void run() {
            PrintManager pm = (PrintManager) getSystemService(Context.PRINT_SERVICE);
            pm.print(job, view.createPrintDocumentAdapter(job),
                    new PrintAttributes.Builder().setMediaSize(PrintAttributes.MediaSize.ISO_A4).build());
        }
    }
}
