package com.showroom.zakho;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.HashMap;
import java.util.Map;

/**
 * Sign-in with a Google account and the app's own folder in that account's Google Drive.
 *
 * Sign-in is OAuth 2.0 for installed apps: the browser opens Google's page, Google sends it
 * back to a one-time server on 127.0.0.1 in this app, and the code is traded (with PKCE)
 * for a refresh token. Only the refresh token and the e-mail are kept, in a file outside
 * Android's backup. The scope is drive.appdata: a hidden folder that only this app sees.
 *
 * Plain Java (no Android classes) so it can be tested on a computer against a mock server.
 */
public class Gdrive {
    static final String SCOPE = "openid email https://www.googleapis.com/auth/drive.appdata";

    String authUrl = "https://accounts.google.com/o/oauth2/v2/auth";
    String tokenUrl = "https://oauth2.googleapis.com/token";
    String revokeUrl = "https://oauth2.googleapis.com/revoke";
    String api = "https://www.googleapis.com";

    final String clientId, clientSecret;
    final File store;
    String refresh, email, access;
    boolean expired;
    long expires;

    /** Google answered with an HTTP error. */
    static class HttpError extends IOException {
        final int code;
        final String body;

        HttpError(int code, String body) {
            super("http " + code);
            this.code = code;
            this.body = body == null ? "" : body;
        }
    }

    /** Not signed in, or the sign-in ran out and must be done again. */
    static class AuthError extends IOException {
        AuthError(String m) {
            super(m);
        }
    }

    Gdrive(String clientId, String clientSecret, File store) {
        this.clientId = clientId == null ? "" : clientId;
        this.clientSecret = clientSecret == null ? "" : clientSecret;
        this.store = store;
        load();
    }

    boolean configured() {
        return clientId.length() > 0;
    }

    synchronized boolean signedIn() {
        return refresh != null;
    }

    synchronized JSONObject info() {
        JSONObject o = new JSONObject();
        try {
            o.put("configured", configured());
            o.put("signedIn", refresh != null);
            o.put("email", email == null ? "" : email);
            o.put("expired", expired);
        } catch (JSONException e) {
            // cannot happen
        }
        return o;
    }

    // ---------------------------------------------------------------- token file

    synchronized void load() {
        refresh = null;
        email = null;
        expired = false;
        if (store == null || !store.isFile()) return;
        try (InputStream in = new FileInputStream(store)) {
            JSONObject o = new JSONObject(new String(readAll(in), StandardCharsets.UTF_8));
            refresh = o.optString("refresh", "").isEmpty() ? null : o.optString("refresh");
            email = o.optString("email", "");
            expired = o.optBoolean("expired", false);
        } catch (Exception e) {
            refresh = null;
        }
    }

    synchronized void save() throws IOException {
        if (store == null) return;
        JSONObject o = new JSONObject();
        try {
            if (refresh != null) o.put("refresh", refresh);
            o.put("email", email == null ? "" : email);
            o.put("expired", expired);
        } catch (JSONException e) {
            throw new IOException(e);
        }
        File tmp = new File(store.getPath() + ".tmp");
        try (OutputStream out = new FileOutputStream(tmp)) {
            out.write(o.toString().getBytes(StandardCharsets.UTF_8));
        }
        if (!tmp.renameTo(store)) {
            if (!store.delete() || !tmp.renameTo(store)) throw new IOException("save");
        }
    }

    // ---------------------------------------------------------------- sign-in

    /** One sign-in attempt: the page to open and the server that waits for Google's answer. */
    class Login {
        ServerSocket server;
        String verifier, state, redirect, url;
        volatile boolean cancelled;

        /** A newer sign-in replaces this one. */
        void cancel() {
            cancelled = true;
            close();
        }

        void close() {
            try {
                server.close();
            } catch (IOException ignored) {
                // already closed
            }
        }
    }

    Login startLogin() throws IOException {
        Login l = new Login();
        l.server = new ServerSocket(0, 4, InetAddress.getByName("127.0.0.1"));
        l.server.setSoTimeout(10 * 60 * 1000);
        l.redirect = "http://127.0.0.1:" + l.server.getLocalPort();
        l.verifier = random(48);
        l.state = random(16);
        l.url = authUrl + "?" + form("client_id", clientId, "redirect_uri", l.redirect, "response_type", "code",
                "scope", SCOPE, "code_challenge", b64url(sha256(l.verifier)), "code_challenge_method", "S256",
                "state", l.state, "access_type", "offline", "prompt", "consent select_account");
        return l;
    }

    /**
     * Waits (up to 10 minutes) for the browser to come back from Google, trades the code for
     * tokens and answers the browser with donePage or failPage. Returns the account's e-mail.
     */
    String finishLogin(Login l, String donePage, String failPage) throws IOException {
        try {
            while (true) {
                Socket s;
                try {
                    s = l.server.accept();
                } catch (SocketTimeoutException e) {
                    throw new AuthError("timeout");
                }
                try {
                    s.setSoTimeout(15000);
                    String target = requestTarget(s.getInputStream());
                    Map<String, String> q = query(target);
                    if (!q.containsKey("code") && !q.containsKey("error")) {
                        respond(s, 404, "");          // favicon and the like
                        continue;
                    }
                    if (!l.state.equals(q.get("state"))) {
                        respond(s, 400, failPage);
                        continue;                     // not our answer: keep waiting
                    }
                    if (q.containsKey("error")) {
                        respond(s, 200, failPage);
                        throw new AuthError("access_denied".equals(q.get("error")) ? "denied" : "error");
                    }
                    try {
                        JSONObject t = post(tokenUrl, form("code", q.get("code"), "client_id", clientId,
                                "client_secret", clientSecret, "redirect_uri", l.redirect,
                                "grant_type", "authorization_code", "code_verifier", l.verifier));
                        String r = t.optString("refresh_token", "");
                        if (r.isEmpty()) throw new AuthError("no-refresh");
                        String mail = emailOf(t.optString("id_token", ""));
                        synchronized (this) {
                            refresh = r;
                            email = mail;
                            expired = false;
                            access = t.optString("access_token", null);
                            expires = System.currentTimeMillis() + t.optLong("expires_in", 3600) * 1000;
                            save();
                        }
                        respond(s, 200, donePage);
                        return mail;
                    } catch (IOException e) {
                        respond(s, 200, failPage);
                        throw e;
                    }
                } finally {
                    s.close();
                }
            }
        } finally {
            l.close();
        }
    }

    synchronized void signOut() {
        String r = refresh;
        refresh = null;
        access = null;
        email = null;
        expired = false;
        try {
            save();
        } catch (IOException ignored) {
            // the file is gone anyway on the next try
        }
        if (store != null) store.delete();
        if (r != null) {
            try {
                http("POST", revokeUrl, "application/x-www-form-urlencoded",
                        form("token", r).getBytes(StandardCharsets.UTF_8), false);
            } catch (IOException ignored) {
                // offline: the token stays unused
            }
        }
    }

    /** A valid access token, refreshed when needed. */
    synchronized String token() throws IOException {
        if (refresh == null) throw new AuthError(expired ? "expired" : "signed-out");
        if (access != null && System.currentTimeMillis() < expires - 60000) return access;
        JSONObject t;
        try {
            t = post(tokenUrl, form("client_id", clientId, "client_secret", clientSecret,
                    "refresh_token", refresh, "grant_type", "refresh_token"));
        } catch (HttpError e) {
            if (e.body.contains("invalid_grant")) {
                refresh = null;              // revoked or ran out: ask to sign in again
                access = null;
                expired = true;
                save();
                throw new AuthError("expired");
            }
            throw e;
        }
        access = t.optString("access_token", null);
        if (access == null || access.isEmpty()) throw new IOException("no access token");
        expires = System.currentTimeMillis() + t.optLong("expires_in", 3600) * 1000;
        return access;
    }

    // ---------------------------------------------------------------- Drive app folder

    /** [{id, name, size, modifiedTime}] of every file in the app folder. */
    JSONArray list() throws IOException {
        JSONArray all = new JSONArray();
        String page = "";
        do {
            String u = api + "/drive/v3/files?spaces=appDataFolder&pageSize=1000&orderBy=modifiedTime%20desc"
                    + "&fields=" + enc("nextPageToken,files(id,name,size,modifiedTime)")
                    + (page.isEmpty() ? "" : "&pageToken=" + enc(page));
            JSONObject o = json(http("GET", u, null, null, true));
            JSONArray f = o.optJSONArray("files");
            if (f != null) for (int i = 0; i < f.length(); i++) all.put(f.opt(i));
            page = o.optString("nextPageToken", "");
        } while (!page.isEmpty());
        return all;
    }

    byte[] download(String id) throws IOException {
        return http("GET", api + "/drive/v3/files/" + enc(id) + "?alt=media", null, null, true);
    }

    /** Creates a file in the app folder; returns {id, modifiedTime}. */
    JSONObject create(String name, String mime, byte[] data) throws IOException {
        String b = "showroom" + random(12);
        JSONObject meta = new JSONObject();
        try {
            meta.put("name", name);
            meta.put("parents", new JSONArray().put("appDataFolder"));
        } catch (JSONException e) {
            throw new IOException(e);
        }
        ByteArrayOutputStream body = new ByteArrayOutputStream();
        body.write(("--" + b + "\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" + meta + "\r\n--" + b
                + "\r\nContent-Type: " + mime + "\r\n\r\n").getBytes(StandardCharsets.UTF_8));
        body.write(data);
        body.write(("\r\n--" + b + "--\r\n").getBytes(StandardCharsets.UTF_8));
        return json(http("POST", api + "/upload/drive/v3/files?uploadType=multipart&fields=id%2CmodifiedTime",
                "multipart/related; boundary=" + b, body.toByteArray(), true));
    }

    /** Replaces a file's content; if the file is gone, makes a new one. Returns {id, modifiedTime}. */
    JSONObject put(String id, String name, String mime, byte[] data) throws IOException {
        if (id == null || id.isEmpty()) return create(name, mime, data);
        try {
            return json(http("PATCH", api + "/upload/drive/v3/files/" + enc(id)
                    + "?uploadType=media&fields=id%2CmodifiedTime", mime, data, true));
        } catch (HttpError e) {
            if (e.code != 404) throw e;
            return create(name, mime, data);
        }
    }

    void delete(String id) throws IOException {
        try {
            http("DELETE", api + "/drive/v3/files/" + enc(id), null, null, true);
        } catch (HttpError e) {
            if (e.code != 404) throw e;
        }
    }

    // ---------------------------------------------------------------- HTTP

    byte[] http(String method, String url, String type, byte[] body, boolean auth) throws IOException {
        for (int attempt = 0; ; attempt++) {
            HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
            try {
                c.setConnectTimeout(20000);
                c.setReadTimeout(90000);
                c.setUseCaches(false);
                if (method.equals("PATCH")) {          // HttpURLConnection has no PATCH
                    c.setRequestMethod("POST");
                    c.setRequestProperty("X-HTTP-Method-Override", "PATCH");
                } else {
                    c.setRequestMethod(method);
                }
                if (auth) c.setRequestProperty("Authorization", "Bearer " + token());
                if (body != null) {
                    c.setDoOutput(true);
                    c.setRequestProperty("Content-Type", type);
                    c.setFixedLengthStreamingMode(body.length);
                    try (OutputStream o = c.getOutputStream()) {
                        o.write(body);
                    }
                }
                int code = c.getResponseCode();
                InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
                byte[] data = in == null ? new byte[0] : readAll(in);
                if (code == 401 && auth && attempt == 0) {
                    synchronized (this) {
                        access = null;                // try once more with a fresh token
                    }
                    continue;
                }
                if ((code == 429 || code >= 500) && attempt < 2) {
                    sleep(1500L * (attempt + 1));
                    continue;
                }
                if (code >= 400) throw new HttpError(code, new String(data, StandardCharsets.UTF_8));
                return data;
            } finally {
                c.disconnect();
            }
        }
    }

    JSONObject post(String url, String formBody) throws IOException {
        return json(http("POST", url, "application/x-www-form-urlencoded",
                formBody.getBytes(StandardCharsets.UTF_8), false));
    }

    // ---------------------------------------------------------------- helpers

    static JSONObject json(byte[] b) throws IOException {
        try {
            return new JSONObject(new String(b, StandardCharsets.UTF_8));
        } catch (JSONException e) {
            throw new IOException("bad json");
        }
    }

    static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        byte[] b = new byte[65536];
        int n;
        while ((n = in.read(b)) > 0) o.write(b, 0, n);
        return o.toByteArray();
    }

    static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static String enc(String s) {
        try {
            return URLEncoder.encode(s, "UTF-8").replace("+", "%20");
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    static String form(String... kv) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i + 1 < kv.length; i += 2) {
            if (b.length() > 0) b.append('&');
            b.append(enc(kv[i])).append('=').append(enc(kv[i + 1] == null ? "" : kv[i + 1]));
        }
        return b.toString();
    }

    static String random(int bytes) {
        byte[] b = new byte[bytes];
        new SecureRandom().nextBytes(b);
        return b64url(b);
    }

    static byte[] sha256(String s) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.US_ASCII));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    static final char[] B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_".toCharArray();

    /** base64url without padding (java.util.Base64 needs Android 8). */
    static String b64url(byte[] d) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < d.length; i += 3) {
            int n = (d[i] & 255) << 16 | (i + 1 < d.length ? (d[i + 1] & 255) << 8 : 0) | (i + 2 < d.length ? d[i + 2] & 255 : 0);
            b.append(B64[n >> 18 & 63]).append(B64[n >> 12 & 63]);
            if (i + 1 < d.length) b.append(B64[n >> 6 & 63]);
            if (i + 2 < d.length) b.append(B64[n & 63]);
        }
        return b.toString();
    }

    static byte[] b64decode(String s) {
        int[] v = new int[128];
        java.util.Arrays.fill(v, -1);
        for (int i = 0; i < 64; i++) v[B64[i]] = i;
        v['+'] = 62;
        v['/'] = 63;
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        int acc = 0, bits = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c >= 128 || v[c] < 0) continue;      // padding, spaces
            acc = acc << 6 | v[c];
            bits += 6;
            if (bits >= 8) {
                bits -= 8;
                o.write(acc >> bits & 255);
            }
        }
        return o.toByteArray();
    }

    /** The e-mail inside Google's id_token (it came straight from Google over TLS). */
    static String emailOf(String idToken) {
        String[] p = idToken.split("\\.");
        if (p.length < 2) return "";
        try {
            return new JSONObject(new String(b64decode(p[1]), StandardCharsets.UTF_8)).optString("email", "");
        } catch (JSONException e) {
            return "";
        }
    }

    /** Reads "GET /?a=b HTTP/1.1" and the headers; returns the target ("/?a=b"). */
    static String requestTarget(InputStream in) throws IOException {
        ByteArrayOutputStream line = new ByteArrayOutputStream();
        String first = null;
        int c, total = 0;
        while ((c = in.read()) != -1 && total++ < 16384) {
            if (c == '\n') {
                String l = new String(line.toByteArray(), StandardCharsets.ISO_8859_1).trim();
                line.reset();
                if (first == null) first = l;
                else if (l.isEmpty()) break;
            } else if (c != '\r') {
                line.write(c);
            }
        }
        if (first == null) return "";
        String[] parts = first.split(" ");
        return parts.length >= 2 ? parts[1] : "";
    }

    static Map<String, String> query(String target) {
        Map<String, String> m = new HashMap<>();
        int q = target.indexOf('?');
        if (q < 0) return m;
        for (String kv : target.substring(q + 1).split("&")) {
            int e = kv.indexOf('=');
            try {
                if (e > 0) m.put(URLDecoder.decode(kv.substring(0, e), "UTF-8"), URLDecoder.decode(kv.substring(e + 1), "UTF-8"));
            } catch (Exception ignored) {
                // a broken pair
            }
        }
        return m;
    }

    static void respond(Socket s, int code, String html) throws IOException {
        byte[] b = html.getBytes(StandardCharsets.UTF_8);
        String head = "HTTP/1.1 " + code + (code == 200 ? " OK" : code == 404 ? " Not Found" : " Bad Request")
                + "\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: " + b.length
                + "\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n";
        OutputStream o = s.getOutputStream();
        o.write(head.getBytes(StandardCharsets.ISO_8859_1));
        o.write(b);
        o.flush();
    }
}
