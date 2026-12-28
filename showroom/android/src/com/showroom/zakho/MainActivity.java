package com.showroom.zakho;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ProviderInfo;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Base64;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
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

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedWriter;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * The showroom web app (assets/www/index.html) in a WebView.
 * The page is served from https://appassets.androidplatform.net/ so it gets a
 * normal origin and its localStorage keeps the contracts on the phone.
 * No other host is reachable: the app works fully offline.
 * The page calls window.Android.saveFile(name, text) and window.Android.print(html, title).
 *
 * Backup: the person picks one file once (normally on Google Drive, in their Gmail account).
 * After every change the page streams a full copy (contracts, settings and photos) through
 * beginFile / addChunk / finishBackup, and the file is rewritten in the background.
 * finishShare sends the same copy to Gmail or any other app.
 *
 * Google account: gSignIn opens Google's page in the browser (Gdrive does the OAuth part),
 * then the page syncs through gCall(id, op, arg), answered by window.onG(id, ok, result).
 */
public class MainActivity extends Activity {
    static final String HOST = "appassets.androidplatform.net";
    static final String BASE = "https://" + HOST + "/";
    static final int REQ_OPEN = 1, REQ_SAVE = 2, REQ_BACKUP = 3, REQ_RESTORE = 4;
    static final int RW = Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION;

    WebView web;
    WebView printView;
    ValueCallback<Uri[]> fileCallback;
    Uri cameraUri;   // where the camera writes a new car photo (Pictures/Showroom)
    String pendingText;
    Writer part;     // the backup being streamed in from the page (JavaBridge thread only)
    final ExecutorService io = Executors.newSingleThreadExecutor();
    volatile Gdrive google;
    Gdrive.Login login;   // the sign-in that is waiting for Google, if any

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
        String[] c = client();
        google = new Gdrive(c[0], c[1], new File(getNoBackupFilesDir(), "google.json"));
        web.addJavascriptInterface(new Bridge(), "Android");
        web.loadUrl(BASE + "index.html");
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);       // back from Google's page: nothing else to do, the page already knows
    }

    @Override
    protected void onPause() {
        super.onPause();
        // going to the background: write any change that is still waiting
        if (web != null) web.evaluateJavascript("window.flushBackup&&flushBackup()", null);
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
            Uri[] picked = null;
            ClipData clip = (res == RESULT_OK && data != null) ? data.getClipData() : null;
            if (clip != null && clip.getItemCount() > 0) {
                picked = new Uri[clip.getItemCount()];
                for (int i = 0; i < picked.length; i++) picked[i] = clip.getItemAt(i).getUri();
            } else if (uri != null) {
                picked = new Uri[]{uri};
            } else if (res == RESULT_OK && cameraUri != null) {
                picked = new Uri[]{cameraUri};          // the camera wrote to our file
            }
            if (cameraUri != null && !contains(picked, cameraUri)) {
                try {
                    getContentResolver().delete(cameraUri, null, null);   // no photo taken: drop the empty file
                } catch (Exception e) {
                    // nothing to clean up
                }
            }
            cameraUri = null;
            if (fileCallback != null) fileCallback.onReceiveValue(picked);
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
        } else if (req == REQ_BACKUP) {
            boolean ok = uri != null && useBackupTarget(uri, data.getFlags());
            js("window.onBackupTarget&&onBackupTarget(" + ok + ")");
        } else if (req == REQ_RESTORE) {
            // a new phone: the page reads this file at /__backup.json, then keeps writing to it
            boolean ok = uri != null && useBackupTarget(uri, data.getFlags());
            js("window.onBackupOpened&&onBackupOpened(" + ok + ")");
        }
    }

    SharedPreferences prefs() {
        return getSharedPreferences("backup", MODE_PRIVATE);
    }

    /** Remembers the file the person picked for the automatic copy. */
    boolean useBackupTarget(Uri uri, int flags) {
        boolean kept = false;
        try {
            int f = flags & RW;
            if ((flags & Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION) != 0 && f != 0) {
                getContentResolver().takePersistableUriPermission(uri, f);
                kept = true;
            }
        } catch (SecurityException e) {
            kept = false;   // works until the app is closed, the page says so
        }
        String old = prefs().getString("uri", null);
        if (old != null && !old.equals(uri.toString())) release(Uri.parse(old));
        String auth = uri.getAuthority() == null ? "" : uri.getAuthority();
        boolean drive = auth.startsWith("com.google.android.apps.docs");
        prefs().edit()
                .putString("uri", uri.toString())
                .putString("name", displayName(uri))
                .putString("where", drive ? "Google Drive" : providerLabel(auth))
                .putBoolean("drive", drive)
                .putBoolean("kept", kept)
                .putLong("last", 0)
                .putString("error", "")
                .apply();
        return true;
    }

    void release(Uri u) {
        try {
            getContentResolver().releasePersistableUriPermission(u, RW);
        } catch (Exception e) {
            try {
                getContentResolver().releasePersistableUriPermission(u, Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            } catch (Exception ignored) {
                // it was never kept
            }
        }
    }

    String displayName(Uri u) {
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst() && !c.isNull(0)) return c.getString(0);
        } catch (Exception e) {
            // some providers answer no queries
        }
        String n = u.getLastPathSegment();
        return n == null ? "showroom-backup.json" : n;
    }

    String providerLabel(String auth) {
        if (auth.startsWith("com.android.externalstorage") || auth.startsWith("com.android.providers.downloads")
                || auth.startsWith("com.android.providers.media")) return "ڤێ مۆبایلێ";
        try {
            ProviderInfo pi = getPackageManager().resolveContentProvider(auth, 0);
            if (pi != null) {
                CharSequence l = pi.applicationInfo.loadLabel(getPackageManager());
                if (l != null && l.length() > 0) return l.toString();
            }
        } catch (Exception e) {
            // label unknown
        }
        return auth;
    }

    /** Runs a line of script in the page, on the UI thread. */
    void js(final String code) {
        runOnUiThread(new Runnable() {
            public void run() {
                if (web != null) web.evaluateJavascript(code, null);
            }
        });
    }

    File backupDir() {
        File d = new File(getCacheDir(), "backup");
        d.mkdirs();
        return d;
    }

    /** Closes the streamed backup and moves it to dest. */
    File endPart(File dest) throws IOException {
        if (part == null) throw new IOException("nothing streamed");
        try {
            part.close();
        } finally {
            part = null;
        }
        File src = new File(backupDir(), "part.json");
        if (dest.exists() && !dest.delete()) throw new IOException("busy");
        if (!src.renameTo(dest)) throw new IOException("rename");
        return dest;
    }

    /** Rewrites the backup file with a finished copy. Runs on the io thread. */
    class Upload implements Runnable {
        final File file;

        Upload(File file) {
            this.file = file;
        }

        public void run() {
            String target = prefs().getString("uri", null);
            String err = null;
            if (target == null) err = "off";
            else {
                try {
                    copy(file, Uri.parse(target));
                } catch (SecurityException e) {
                    err = "gone";
                } catch (FileNotFoundException e) {
                    err = "gone";
                } catch (Exception e) {
                    err = "io";
                }
            }
            if (!file.delete()) file.deleteOnExit();
            SharedPreferences.Editor ed = prefs().edit();
            if (err == null) ed.putLong("last", System.currentTimeMillis()).putString("error", "");
            else if (!err.equals("off")) ed.putString("error", err);
            ed.apply();
            js("window.onBackupDone&&onBackupDone(" + (err == null) + "," + JSONObject.quote(err == null ? "" : err) + ")");
        }
    }

    void copy(File f, Uri u) throws IOException {
        OutputStream out;
        try {
            out = getContentResolver().openOutputStream(u, "wt");     // write and truncate
        } catch (SecurityException e) {
            throw e;
        } catch (Exception e) {
            out = null;
        }
        if (out == null) out = getContentResolver().openOutputStream(u, "w");   // some providers know only "w"
        if (out == null) throw new FileNotFoundException("no stream");
        try (InputStream in = new FileInputStream(f); OutputStream o = out) {
            byte[] b = new byte[65536];
            int n;
            while ((n = in.read(b)) > 0) o.write(b, 0, n);
        }
    }

    File clientFile() {
        return new File(getFilesDir(), "google-client.json");
    }

    /** The Google sign-in client: built into the app, or the file the person picked once. */
    String[] client() {
        if (Config.GOOGLE_ID.length() > 0) return new String[]{Config.GOOGLE_ID, Config.GOOGLE_SECRET};
        try (InputStream in = new FileInputStream(clientFile())) {
            JSONObject o = new JSONObject(new String(Gdrive.readAll(in), StandardCharsets.UTF_8));
            return new String[]{o.optString("id", ""), o.optString("secret", "")};
        } catch (Exception e) {
            return new String[]{"", ""};
        }
    }

    /** Google's page, in a Chrome tab over the app when Chrome is there (Google refuses sign-in inside a WebView). */
    void openBrowser(String url) {
        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
        Bundle b = new Bundle();
        b.putBinder("android.support.customtabs.extra.SESSION", null);
        i.putExtras(b);
        i.putExtra("android.support.customtabs.extra.TOOLBAR_COLOR", 0xff1d4f91);
        try {
            startActivity(i);
        } catch (ActivityNotFoundException e) {
            toast("هیچ براوسەرەک ل سەر ڤێ مۆبایلێ نینە");
            synchronized (this) {
                if (login != null) login.cancel();
            }
        }
    }

    static final String BACK = "intent://login#Intent;scheme=showroom-zakho;package=com.showroom.zakho;end";

    /** What the browser shows when Google sends it back to the app. */
    static String page(boolean ok) {
        return "<!DOCTYPE html><html lang=\"ku\" dir=\"rtl\"><head><meta charset=\"utf-8\">"
                + "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Showroom</title>"
                + "<style>body{font-family:sans-serif;background:#0b1322;color:#e6ecf6;margin:0;min-height:90vh;display:flex;"
                + "align-items:center;justify-content:center;text-align:center;padding:24px}h1{font-size:26px}p{font-size:18px;line-height:1.6}"
                + "a{display:inline-block;margin-top:16px;background:#ffc000;color:#14213a;padding:14px 28px;border-radius:12px;"
                + "font-weight:700;font-size:19px;text-decoration:none}</style></head><body><div>"
                + (ok ? "<h1>✓ login سەرکەفت</h1><p>نوکە بزڤڕە ئەپێ. گرێبەست و وێنە ب خۆ دچنە سەر Google Drive.</p>"
                      : "<h1>login سەرنەکەفت</h1><p>بزڤڕە ئەپێ و دیسا «Login ب Gmail» لێدە.</p>")
                + "<a href=\"" + BACK + "\">بزڤڕە ئەپێ</a></div>"
                + "<script>setTimeout(function(){location.href='" + BACK + "'},700)</script></body></html>";
    }

    /** One sign-in: open Google, wait for the answer, tell the page. */
    class SignIn implements Runnable {
        public void run() {
            Gdrive.Login l;
            try {
                l = google.startLogin();
            } catch (IOException e) {
                js("window.onGoogle&&onGoogle(false,'net')");
                return;
            }
            synchronized (MainActivity.this) {
                if (login != null) login.cancel();
                login = l;
            }
            final String url = l.url;
            runOnUiThread(new Runnable() {
                public void run() {
                    openBrowser(url);
                }
            });
            boolean ok = false;
            String res;
            try {
                res = google.finishLogin(l, page(true), page(false));
                ok = true;
            } catch (Gdrive.AuthError e) {
                res = e.getMessage();
            } catch (Gdrive.HttpError e) {
                res = "http" + e.code;
            } catch (IOException e) {
                res = l.cancelled ? "cancel" : "net";
            }
            synchronized (MainActivity.this) {
                if (login == l) login = null;
            }
            if (ok) backToApp();
            js("window.onGoogle&&onGoogle(" + ok + "," + JSONObject.quote(res) + ")");
        }
    }

    /** Closes the Chrome tab and shows the app again (allowed: the app is under the tab). */
    void backToApp() {
        runOnUiThread(new Runnable() {
            public void run() {
                try {
                    Intent i = new Intent(MainActivity.this, MainActivity.class);
                    i.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
                    startActivity(i);
                } catch (Exception e) {
                    // the "back to the app" button on the page does it
                }
            }
        });
    }

    /** One Drive call from the page; the answer goes to window.onG(id, ok, result). */
    class GCall implements Runnable {
        final int id;
        final String op, arg;

        GCall(int id, String op, String arg) {
            this.id = id;
            this.op = op == null ? "" : op;
            this.arg = arg == null ? "" : arg;
        }

        public void run() {
            boolean ok = true;
            String out;
            try {
                if (op.equals("list")) {
                    out = google.list().toString();
                } else if (op.equals("get")) {
                    out = new String(google.download(arg), StandardCharsets.UTF_8);
                } else if (op.equals("getb64")) {
                    out = Base64.encodeToString(google.download(arg), Base64.NO_WRAP);
                } else if (op.equals("put")) {
                    JSONObject a = new JSONObject(arg);
                    byte[] data = a.has("b64") ? Base64.decode(a.getString("b64"), Base64.DEFAULT)
                            : a.optString("text", "").getBytes(StandardCharsets.UTF_8);
                    String fid = a.isNull("id") ? "" : a.optString("id", "");
                    out = google.put(fid, a.getString("name"), a.optString("mime", "application/octet-stream"), data).toString();
                } else if (op.equals("del")) {
                    google.delete(arg);
                    out = "";
                } else {
                    throw new IOException("op");
                }
            } catch (Gdrive.AuthError e) {
                ok = false;
                out = e.getMessage();
            } catch (Gdrive.HttpError e) {
                ok = false;
                out = e.code == 403 && e.body.contains("storageQuotaExceeded") ? "quota" : "http" + e.code;
            } catch (JSONException e) {
                ok = false;
                out = "bad";
            } catch (IOException e) {
                ok = false;
                out = "net";
            } catch (RuntimeException e) {
                ok = false;
                out = "bad";
            }
            js("window.onG&&onG(" + id + "," + ok + "," + JSONObject.quote(out) + ")");
        }
    }

    void share(File f) {
        Uri u = ShareProvider.uriFor(f);
        String day = new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
        Intent s = new Intent(Intent.ACTION_SEND);
        s.setType("application/json");
        s.putExtra(Intent.EXTRA_STREAM, u);
        s.putExtra(Intent.EXTRA_SUBJECT, "کۆپیا مەعرەزا ترومبێلان " + day);
        s.putExtra(Intent.EXTRA_TEXT, "کۆپیا هەمی گرێبەستان و وێنەیان. بۆ ڤەگەڕاندنێ: ئەپ ← ڕێکخستن ← ڤەگەڕاندن ژ فایلێ.");
        s.setClipData(ClipData.newRawUri("", u));
        s.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(Intent.createChooser(s, "ناردن بۆ Gmail یان Google Drive"));
        } catch (ActivityNotFoundException e) {
            toast("هیچ ئەپەک بۆ ناردنێ نینە");
        }
    }

    static boolean contains(Uri[] list, Uri u) {
        if (list == null) return false;
        for (Uri x : list) if (u.equals(x)) return true;
        return false;
    }

    /** A camera intent that saves a full-size photo into Pictures/Showroom (Android 10+), or null. */
    Intent cameraIntent() {
        if (Build.VERSION.SDK_INT < 29) return null;
        Intent cam = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        if (cam.resolveActivity(getPackageManager()) == null) return null;
        try {
            ContentValues v = new ContentValues();
            v.put(MediaStore.Images.Media.DISPLAY_NAME, "car_" + System.currentTimeMillis() + ".jpg");
            v.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
            v.put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/Showroom");
            cameraUri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
        } catch (Exception e) {
            cameraUri = null;
        }
        if (cameraUri == null) return null;
        cam.putExtra(MediaStore.EXTRA_OUTPUT, cameraUri);
        cam.setClipData(ClipData.newRawUri("", cameraUri));
        cam.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        return cam;
    }

    void toast(final String m) {
        runOnUiThread(new Runnable() {     // also called from the JavaBridge thread
            public void run() {
                Toast.makeText(MainActivity.this, m, Toast.LENGTH_SHORT).show();
            }
        });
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
            if (p.equals("/__backup.json")) return backupFile();
            try {
                InputStream in = getAssets().open("www" + p);
                String m = mime(p);
                return new WebResourceResponse(m, m.startsWith("text/") || m.endsWith("json") ? "utf-8" : null, in);
            } catch (IOException e) {
                return empty(404, "Not Found");
            }
        }

        /** The chosen backup file (on Google Drive), streamed to the page. */
        WebResourceResponse backupFile() {
            String t = prefs().getString("uri", null);
            if (t == null) return empty(404, "Not Found");
            try {
                InputStream in = getContentResolver().openInputStream(Uri.parse(t));
                if (in == null) return empty(404, "Not Found");
                java.util.Map<String, String> h = new java.util.HashMap<>();
                h.put("Cache-Control", "no-store");
                return new WebResourceResponse("application/json", "utf-8", 200, "OK", h, in);
            } catch (Exception e) {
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
            boolean images = false;
            for (String t : p.getAcceptTypes()) if (t != null && t.startsWith("image")) images = true;
            Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
            pick.addCategory(Intent.CATEGORY_OPENABLE);
            pick.setType(images ? "image/*" : "*/*");
            if (p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) pick.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
            Intent start = pick;
            cameraUri = null;
            Intent cam = images ? cameraIntent() : null;
            if (cam != null) {                      // gallery or camera, the person chooses
                start = Intent.createChooser(pick, "وێنێ ترومبێلێ");
                start.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{cam});
            }
            try {
                startActivityForResult(start, REQ_OPEN);
            } catch (ActivityNotFoundException e) {
                fileCallback = null;
                cameraUri = null;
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

        /** {configured, signedIn, email, expired} of the Google account. */
        @JavascriptInterface
        public String gInfo() {
            return google.info().toString();
        }

        /** Keeps the client from the client_secret….json the person downloaded from Google Cloud. */
        @JavascriptInterface
        public boolean gSetClient(String id, String secret) {
            if (id == null || !id.matches("[A-Za-z0-9._-]{1,200}\\.apps\\.googleusercontent\\.com")) return false;
            if (secret == null || !secret.matches("[A-Za-z0-9_-]{0,200}")) return false;
            try (OutputStream out = new FileOutputStream(clientFile())) {
                JSONObject o = new JSONObject();
                o.put("id", id);
                o.put("secret", secret);
                out.write(o.toString().getBytes(StandardCharsets.UTF_8));
            } catch (Exception e) {
                return false;
            }
            google = new Gdrive(id, secret, new File(getNoBackupFilesDir(), "google.json"));
            return true;
        }

        @JavascriptInterface
        public void gSignIn() {
            if (!google.configured()) {
                js("window.onGoogle&&onGoogle(false,'setup')");
                return;
            }
            new Thread(new SignIn(), "google-sign-in").start();
        }

        @JavascriptInterface
        public void gSignOut() {
            io.execute(new Runnable() {
                public void run() {
                    google.signOut();
                    js("window.onGoogleOut&&onGoogleOut()");
                }
            });
        }

        @JavascriptInterface
        public void gCall(int id, String op, String arg) {
            io.execute(new GCall(id, op, arg));
        }

        /** {on, name, where, drive, kept, last, error} of the automatic copy. */
        @JavascriptInterface
        public String backupInfo() {
            SharedPreferences p = prefs();
            JSONObject o = new JSONObject();
            try {
                o.put("on", p.getString("uri", null) != null);
                o.put("name", p.getString("name", ""));
                o.put("where", p.getString("where", ""));
                o.put("drive", p.getBoolean("drive", false));
                o.put("kept", p.getBoolean("kept", true));
                o.put("last", p.getLong("last", 0));
                o.put("error", p.getString("error", ""));
            } catch (JSONException e) {
                // cannot happen with these values
            }
            return o.toString();
        }

        /** The person picks where the copy lives (Google Drive, normally). */
        @JavascriptInterface
        public void chooseBackup() {
            runOnUiThread(new Runnable() {
                public void run() {
                    Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("application/json");
                    i.putExtra(Intent.EXTRA_TITLE, "showroom-backup.json");
                    try {
                        startActivityForResult(i, REQ_BACKUP);
                    } catch (ActivityNotFoundException e) {
                        toast("پاشەکەفتکرنا فایلێ ل ڤێ مۆبایلێ نینە");
                        js("window.onBackupTarget&&onBackupTarget(false)");
                    }
                }
            });
        }

        /** A new phone: the person picks the backup file they made before (on Google Drive). */
        @JavascriptInterface
        public void openBackup() {
            runOnUiThread(new Runnable() {
                public void run() {
                    Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("*/*");
                    i.addFlags(RW | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
                    try {
                        startActivityForResult(i, REQ_RESTORE);
                    } catch (ActivityNotFoundException e) {
                        toast("هەلبژارتنا فایلێ ل ڤێ مۆبایلێ نینە");
                    }
                }
            });
        }

        @JavascriptInterface
        public void clearBackup() {
            String old = prefs().getString("uri", null);
            if (old != null) release(Uri.parse(old));
            prefs().edit().clear().apply();
        }

        /** Starts streaming a backup copy into the app's cache. */
        @JavascriptInterface
        public boolean beginFile() {
            if (part != null) {
                try {
                    part.close();
                } catch (IOException ignored) {
                    // replaced below
                }
                part = null;
            }
            try {
                part = new BufferedWriter(new OutputStreamWriter(
                        new FileOutputStream(new File(backupDir(), "part.json")), StandardCharsets.UTF_8), 65536);
                return true;
            } catch (IOException e) {
                return false;
            }
        }

        @JavascriptInterface
        public boolean addChunk(String text) {
            if (part == null || text == null) return false;
            try {
                part.write(text);
                return true;
            } catch (IOException e) {
                try {
                    part.close();
                } catch (IOException ignored) {
                    // already failing
                }
                part = null;
                return false;
            }
        }

        /** Writes the streamed copy to the chosen file; the page hears onBackupDone(ok, error). */
        @JavascriptInterface
        public void finishBackup() {
            try {
                io.execute(new Upload(endPart(new File(backupDir(), "upload-" + System.nanoTime() + ".json"))));
            } catch (IOException e) {
                js("window.onBackupDone&&onBackupDone(false,\"io\")");
            }
        }

        /** Shares the streamed copy (Gmail, Drive, …). */
        @JavascriptInterface
        public void finishShare(String name) {
            if (name == null || !name.matches("[A-Za-z0-9._-]{1,80}") || name.startsWith(".")) name = "showroom-backup.json";
            File d = ShareProvider.dir(MainActivity.this);
            d.mkdirs();
            File[] old = d.listFiles();
            if (old != null) for (File f : old) f.delete();
            final File out;
            try {
                out = endPart(new File(d, name));
            } catch (IOException e) {
                toast("ئامادەکرنا کۆپیێ سەرنەکەفت");
                return;
            }
            runOnUiThread(new Runnable() {
                public void run() {
                    share(out);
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
