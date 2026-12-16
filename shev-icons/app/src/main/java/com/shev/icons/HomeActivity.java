package com.shev.icons;

import android.app.Activity;
import android.app.ActivityOptions;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.provider.Settings;
import android.text.Editable;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.InputMethodManager;
import android.widget.AbsListView;
import android.widget.BaseAdapter;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.TextClock;
import android.widget.TextView;
import android.widget.Toast;

import java.text.Collator;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Shev Home: a small home-screen app. Once it is the default Home app every app icon is dark,
 * with no other launcher needed. Clock, favourites, dock and an all-apps drawer (swipe up).
 */
public class HomeActivity extends Activity {

    static final class App {
        final String label;
        final ComponentName cn;
        final Drawable icon;

        App(String label, ComponentName cn, Drawable icon) {
            this.label = label;
            this.cn = cn;
            this.icon = icon;
        }

        String key() {
            return cn.flattenToString();
        }
    }

    private static final int MAX_FAVS = 20, DOCK = 4, COLS = 4;
    private static List<App> cache;            // survives activity re-creation

    private final Handler main = new Handler(Looper.getMainLooper());
    private final List<App> apps = new ArrayList<>();
    private final List<App> drawerApps = new ArrayList<>();
    private final Map<String, App> byKey = new HashMap<>();
    private SharedPreferences prefs;
    private LinearLayout favBox, dock;
    private FrameLayout drawer;
    private GridView drawerGrid;
    private EditText search;
    private BaseAdapter drawerAdapter;
    private GestureDetector gestures;
    private BroadcastReceiver packages;
    private boolean drawerOpen, loading;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("home", MODE_PRIVATE);

        FrameLayout root = new FrameLayout(this);
        root.addView(buildHome());
        root.addView(buildDrawer());
        root.setLongClickable(true);
        root.setOnLongClickListener(this::homeMenu);
        Ui.edgeToEdge(this, root.getChildAt(0));
        setContentView(root);

        gestures = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override
            public boolean onFling(MotionEvent e1, MotionEvent e2, float vx, float vy) {
                if (e1 == null || Math.abs(vy) < Math.abs(vx) * 1.2f || Math.abs(vy) < 900) return false;
                if (!drawerOpen && vy < 0) { openDrawer(); return true; }
                if (!drawerOpen && vy > 0) { expandNotifications(); return true; }
                if (drawerOpen && vy > 0 && !drawerGrid.canScrollVertically(-1)) { closeDrawer(); return true; }
                return false;
            }
        });

        packages = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent i) {
                reload();
            }
        };
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_PACKAGE_ADDED);
        f.addAction(Intent.ACTION_PACKAGE_REMOVED);
        f.addAction(Intent.ACTION_PACKAGE_CHANGED);
        f.addAction(Intent.ACTION_PACKAGE_REPLACED);
        f.addDataScheme("package");
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(packages, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(packages, f);

        if (cache != null) show(cache); else reload();
    }

    @Override
    protected void onDestroy() {
        try {
            unregisterReceiver(packages);
        } catch (Exception ignored) {
        }
        super.onDestroy();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        closeDrawer();               // pressing Home on the home screen closes the drawer
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (drawerOpen) closeDrawer();   // a home screen has nothing to go back to
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent e) {
        if (gestures != null && gestures.onTouchEvent(e)) {
            MotionEvent cancel = MotionEvent.obtain(e);
            cancel.setAction(MotionEvent.ACTION_CANCEL);
            super.dispatchTouchEvent(cancel);
            cancel.recycle();
            return true;
        }
        return super.dispatchTouchEvent(e);
    }

    // ------------------------------------------------------------------ layout

    private View buildHome() {
        LinearLayout home = new LinearLayout(this);
        home.setOrientation(LinearLayout.VERTICAL);
        home.setGravity(Gravity.CENTER_HORIZONTAL);

        TextClock clock = new TextClock(this);
        clock.setFormat12Hour("h:mm");
        clock.setFormat24Hour("HH:mm");
        clock.setTextSize(TypedValue.COMPLEX_UNIT_SP, 68);
        clock.setTypeface(Typeface.create("sans-serif-light", Typeface.NORMAL));
        clock.setTextColor(0xFFFFFFFF);
        shadow(clock);
        clock.setOnClickListener(v -> open(new Intent(android.provider.AlarmClock.ACTION_SHOW_ALARMS)));
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        clp.topMargin = Ui.dp(this, 36);
        home.addView(clock, clp);

        TextClock date = new TextClock(this);
        date.setFormat12Hour("EEEE, d MMMM");
        date.setFormat24Hour("EEEE, d MMMM");
        date.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        date.setTextColor(0xE6FFFFFF);
        date.setGravity(Gravity.CENTER);
        shadow(date);
        home.addView(date, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));

        View space = new View(this);
        home.addView(space, new LinearLayout.LayoutParams(1, 0, 1));

        favBox = new LinearLayout(this);
        favBox.setOrientation(LinearLayout.VERTICAL);
        favBox.setPadding(Ui.dp(this, 8), 0, Ui.dp(this, 8), 0);
        home.addView(favBox, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView handle = Ui.text(this, "︿\n" + getString(R.string.all_apps), 12, 0xCCFFFFFF, false);
        handle.setGravity(Gravity.CENTER);
        shadow(handle);
        int hp = Ui.dp(this, 6);
        handle.setPadding(hp * 3, hp, hp * 3, hp);
        handle.setOnClickListener(v -> openDrawer());
        home.addView(handle);

        dock = new LinearLayout(this);
        dock.setOrientation(LinearLayout.HORIZONTAL);
        dock.setBackground(Ui.rounded(this, 0x66000000, 30));
        int dp = Ui.dp(this, 6);
        dock.setPadding(dp, dp, dp, dp);
        LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        dlp.setMargins(Ui.dp(this, 12), Ui.dp(this, 4), Ui.dp(this, 12), Ui.dp(this, 12));
        home.addView(dock, dlp);
        return home;
    }

    private View buildDrawer() {
        drawer = new FrameLayout(this);
        drawer.setBackgroundColor(0xFF050506);
        drawer.setVisibility(View.GONE);
        drawer.setClickable(true);

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        Ui.padInsets(col);

        search = new EditText(this);
        search.setHint(R.string.search_hint);
        search.setSingleLine(true);
        search.setTextColor(Ui.TEXT);
        search.setHintTextColor(Ui.DIM);
        search.setTextSize(16);
        search.setCompoundDrawablesRelativeWithIntrinsicBounds(R.drawable.ic_search, 0, 0, 0);
        search.setCompoundDrawablePadding(Ui.dp(this, 10));
        search.setBackground(Ui.rounded(this, Ui.CARD, 24));
        int p = Ui.dp(this, 14);
        search.setPadding(p, Ui.dp(this, 10), p, Ui.dp(this, 10));
        search.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void afterTextChanged(Editable s) { filterDrawer(); }
        });
        search.setOnEditorActionListener((v, id, ev) -> {
            if (!drawerApps.isEmpty()) launch(drawerApps.get(0), v);
            return true;
        });
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        slp.setMargins(Ui.dp(this, 16), Ui.dp(this, 12), Ui.dp(this, 16), Ui.dp(this, 8));
        col.addView(search, slp);

        drawerGrid = new GridView(this);
        drawerGrid.setNumColumns(COLS);
        drawerGrid.setVerticalSpacing(Ui.dp(this, 10));
        drawerGrid.setPadding(Ui.dp(this, 8), Ui.dp(this, 4), Ui.dp(this, 8), Ui.dp(this, 16));
        drawerGrid.setClipToPadding(false);
        drawerGrid.setSelector(Ui.pressable(this, null, 18));
        drawerGrid.setFastScrollEnabled(true);
        drawerAdapter = new BaseAdapter() {
            @Override public int getCount() { return drawerApps.size(); }
            @Override public Object getItem(int i) { return drawerApps.get(i); }
            @Override public long getItemId(int i) { return i; }

            @Override
            public View getView(int pos, View convert, ViewGroup parent) {
                App a = drawerApps.get(pos);
                LinearLayout cell = convert instanceof LinearLayout ? (LinearLayout) convert : appCell(false);
                bindCell(cell, a);
                return cell;
            }
        };
        drawerGrid.setAdapter(drawerAdapter);
        drawerGrid.setOnItemClickListener((parent, v, pos, id) -> launch(drawerApps.get(pos), v));
        drawerGrid.setOnItemLongClickListener((parent, v, pos, id) -> {
            appMenu(drawerApps.get(pos), v, false);
            return true;
        });
        col.addView(drawerGrid, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));
        drawer.addView(col);
        return drawer;
    }

    private LinearLayout appCell(boolean onWallpaper) {
        LinearLayout cell = new LinearLayout(this);
        cell.setOrientation(LinearLayout.VERTICAL);
        cell.setGravity(Gravity.CENTER_HORIZONTAL);
        cell.setPadding(0, Ui.dp(this, 6), 0, Ui.dp(this, 4));
        cell.setLayoutParams(new AbsListView.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        ImageView img = new ImageView(this);
        cell.addView(img, new LinearLayout.LayoutParams(Ui.dp(this, 58), Ui.dp(this, 58)));
        TextView label = Ui.text(this, "", 12, 0xFFF2F2F4, false);
        label.setSingleLine(true);
        label.setEllipsize(TextUtils.TruncateAt.END);
        label.setGravity(Gravity.CENTER);
        label.setPadding(Ui.dp(this, 2), Ui.dp(this, 4), Ui.dp(this, 2), 0);
        if (onWallpaper) shadow(label);
        cell.addView(label, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        return cell;
    }

    private void bindCell(LinearLayout cell, App a) {
        ((ImageView) cell.getChildAt(0)).setImageDrawable(a.icon);
        ((TextView) cell.getChildAt(1)).setText(a.label);
        cell.setContentDescription(a.label);
    }

    private static void shadow(TextView t) {
        t.setShadowLayer(6f, 0f, 1.5f, 0x99000000);
    }

    // ------------------------------------------------------------------ data

    private void reload() {
        if (loading) return;
        loading = true;
        Context c = getApplicationContext();
        new Thread(() -> {
            List<App> list = loadApps(c);
            main.post(() -> {
                loading = false;
                cache = list;
                if (!isFinishing()) show(list);
            });
        }).start();
    }

    static List<App> loadApps(Context c) {
        PackageManager pm = c.getPackageManager();
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        List<App> out = new ArrayList<>();
        for (ResolveInfo ri : pm.queryIntentActivities(launcher, 0)) {
            ComponentName cn = new ComponentName(ri.activityInfo.packageName, ri.activityInfo.name);
            String label;
            try {
                label = String.valueOf(ri.loadLabel(pm));
            } catch (Exception e) {
                label = ri.activityInfo.packageName;
            }
            out.add(new App(label, cn, AppIcons.forApp(c, ri)));
        }
        Collator col = Collator.getInstance();
        Collections.sort(out, (a, b) -> col.compare(a.label, b.label));
        return out;
    }

    private void show(List<App> list) {
        apps.clear();
        apps.addAll(list);
        byKey.clear();
        for (App a : apps) byKey.put(a.key(), a);
        if (!prefs.getBoolean("seeded", false) && !apps.isEmpty()) seedDefaults();
        renderHome();
        filterDrawer();
    }

    private List<String> list(String key) {
        String s = prefs.getString(key, "");
        List<String> out = new ArrayList<>();
        for (String k : s.split("\n")) if (!k.isEmpty()) out.add(k);
        return out;
    }

    private void save(String key, List<String> l) {
        prefs.edit().putString(key, TextUtils.join("\n", l)).apply();
    }

    /** First run: phone, messages, browser and camera in the dock; popular apps on the home screen. */
    private void seedDefaults() {
        List<String> dockKeys = new ArrayList<>();
        Intent[] dockIntents = {
                new Intent(Intent.ACTION_DIAL),
                Intent.makeMainSelectorActivity(Intent.ACTION_MAIN, Intent.CATEGORY_APP_MESSAGING),
                Intent.makeMainSelectorActivity(Intent.ACTION_MAIN, Intent.CATEGORY_APP_BROWSER),
                new Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA)};
        for (Intent i : dockIntents) {
            App a = appForIntent(i);
            if (a != null && !dockKeys.contains(a.key())) dockKeys.add(a.key());
        }
        String[] popular = {"com.whatsapp", "org.telegram.messenger", "com.instagram.android", "com.google.android.youtube",
                "com.snapchat.android", "com.zhiliaoapp.musically", "com.ss.android.ugc.trill", "com.facebook.katana",
                "com.facebook.orca", "com.viber.voip", "com.sec.android.gallery3d", "com.google.android.apps.photos",
                "com.android.vending", "com.google.android.gm", "com.google.android.apps.maps",
                "com.sec.android.app.clockpackage", "com.google.android.deskclock", "com.android.settings"};
        List<String> favKeys = new ArrayList<>();
        for (String pkg : popular) {
            for (App a : apps) {
                if (a.cn.getPackageName().equals(pkg) && !dockKeys.contains(a.key()) && !favKeys.contains(a.key())) {
                    favKeys.add(a.key());
                    break;
                }
            }
            if (favKeys.size() >= 12) break;
        }
        save("dock", dockKeys);
        save("favs", favKeys);
        prefs.edit().putBoolean("seeded", true).apply();
    }

    private App appForIntent(Intent i) {
        try {
            ResolveInfo ri = getPackageManager().resolveActivity(i, PackageManager.MATCH_DEFAULT_ONLY);
            if (ri == null || ri.activityInfo == null) return null;
            String pkg = ri.activityInfo.packageName;
            for (App a : apps) if (a.cn.getPackageName().equals(pkg)) return a;
        } catch (Exception ignored) {
        }
        return null;
    }

    private void renderHome() {
        favBox.removeAllViews();
        List<App> favs = new ArrayList<>();
        for (String k : list("favs")) if (byKey.containsKey(k)) favs.add(byKey.get(k));
        LinearLayout row = null;
        for (int i = 0; i < favs.size(); i++) {
            if (i % COLS == 0) {
                row = new LinearLayout(this);
                row.setOrientation(LinearLayout.HORIZONTAL);
                favBox.addView(row);
            }
            row.addView(homeCell(favs.get(i), false), new LinearLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        }
        if (row != null) {
            for (int i = favs.size() % COLS; i > 0 && i < COLS; i++) {
                row.addView(new View(this), new LinearLayout.LayoutParams(0, 1, 1));
            }
        }
        dock.removeAllViews();
        int n = 0;
        for (String k : list("dock")) {
            App a = byKey.get(k);
            if (a == null || n >= DOCK) continue;
            LinearLayout cell = homeCell(a, true);
            ((TextView) cell.getChildAt(1)).setVisibility(View.GONE);
            dock.addView(cell, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
            n++;
        }
        dock.setVisibility(n == 0 ? View.GONE : View.VISIBLE);
    }

    private LinearLayout homeCell(App a, boolean inDock) {
        LinearLayout cell = appCell(true);
        bindCell(cell, a);
        cell.setBackground(Ui.pressable(this, null, 18));
        cell.setOnClickListener(v -> launch(a, v));
        cell.setOnLongClickListener(v -> {
            appMenu(a, v, true);
            return true;
        });
        return cell;
    }

    private void filterDrawer() {
        String q = search == null ? "" : search.getText().toString().trim().toLowerCase(Locale.ROOT);
        drawerApps.clear();
        for (App a : apps) {
            if (q.isEmpty() || a.label.toLowerCase(Locale.ROOT).contains(q)
                    || a.cn.getPackageName().toLowerCase(Locale.ROOT).contains(q)) drawerApps.add(a);
        }
        drawerAdapter.notifyDataSetChanged();
    }

    // ------------------------------------------------------------------ actions

    private void launch(App a, View from) {
        Intent i = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setComponent(a.cn)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
        try {
            Bundle opts = from == null ? null : ActivityOptions.makeScaleUpAnimation(from, 0, 0,
                    from.getWidth(), from.getHeight()).toBundle();
            startActivity(i, opts);
        } catch (Exception e) {
            Toast.makeText(this, a.label, Toast.LENGTH_SHORT).show();
            reload();
        }
    }

    private void open(Intent i) {
        try {
            startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (Exception ignored) {
        }
    }

    private void appMenu(App a, View anchor, boolean onHome) {
        List<String> favs = list("favs"), dockKeys = list("dock");
        boolean isFav = favs.contains(a.key()), isDock = dockKeys.contains(a.key());
        PopupMenu m = new PopupMenu(this, anchor);
        if (!isFav && !isDock) m.getMenu().add(0, 1, 0, R.string.menu_add_home);
        if (!isDock) m.getMenu().add(0, 2, 0, R.string.menu_add_dock);
        if (isFav && favs.indexOf(a.key()) > 0) m.getMenu().add(0, 3, 0, R.string.menu_front);
        if (isFav || isDock) m.getMenu().add(0, 4, 0, R.string.menu_remove);
        m.getMenu().add(0, 5, 0, R.string.menu_info);
        m.getMenu().add(0, 6, 0, R.string.menu_uninstall);
        m.setOnMenuItemClickListener(item -> {
            switch (item.getItemId()) {
                case 1:
                    if (favs.size() >= MAX_FAVS) {
                        Toast.makeText(this, R.string.home_full, Toast.LENGTH_SHORT).show();
                    } else {
                        favs.add(a.key());
                        save("favs", favs);
                    }
                    break;
                case 2:
                    favs.remove(a.key());
                    dockKeys.add(0, a.key());
                    while (dockKeys.size() > DOCK) dockKeys.remove(dockKeys.size() - 1);
                    save("favs", favs);
                    save("dock", dockKeys);
                    break;
                case 3:
                    favs.remove(a.key());
                    favs.add(0, a.key());
                    save("favs", favs);
                    break;
                case 4:
                    favs.remove(a.key());
                    dockKeys.remove(a.key());
                    save("favs", favs);
                    save("dock", dockKeys);
                    break;
                case 5:
                    open(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.fromParts("package", a.cn.getPackageName(), null)));
                    break;
                case 6:
                    open(new Intent(Intent.ACTION_DELETE, Uri.fromParts("package", a.cn.getPackageName(), null)));
                    break;
                default:
                    return false;
            }
            renderHome();
            if (item.getItemId() <= 2 && !onHome) closeDrawer();
            return true;
        });
        m.show();
    }

    private boolean homeMenu(View anchor) {
        if (drawerOpen) return false;
        PopupMenu m = new PopupMenu(this, anchor, Gravity.CENTER);
        m.getMenu().add(0, 1, 0, R.string.wall_title);
        m.getMenu().add(0, 2, 0, R.string.app_name);
        m.getMenu().add(0, 3, 0, R.string.menu_settings);
        m.setOnMenuItemClickListener(item -> {
            if (item.getItemId() == 1) startActivity(new Intent(this, WallpapersActivity.class));
            else if (item.getItemId() == 2) startActivity(new Intent(this, MainActivity.class));
            else open(new Intent(Settings.ACTION_SETTINGS));
            return true;
        });
        m.show();
        return true;
    }

    private void openDrawer() {
        if (drawerOpen) return;
        drawerOpen = true;
        drawer.setVisibility(View.VISIBLE);
        drawer.requestApplyInsets();
        drawer.setAlpha(0f);
        drawer.setTranslationY(Ui.dp(this, 80));
        drawer.animate().alpha(1f).translationY(0).setDuration(220).start();
        drawerGrid.setSelection(0);
    }

    private void closeDrawer() {
        if (!drawerOpen) return;
        drawerOpen = false;
        if (search.length() > 0) search.setText("");
        InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (imm != null) imm.hideSoftInputFromWindow(search.getWindowToken(), 0);
        drawer.animate().alpha(0f).translationY(Ui.dp(this, 80)).setDuration(180)
                .withEndAction(() -> { if (!drawerOpen) drawer.setVisibility(View.GONE); }).start();
    }

    /** Swipe down on the home screen pulls down the notification shade, like the stock launcher. */
    @SuppressWarnings({"WrongConstant", "JavaReflectionMemberAccess"})
    private void expandNotifications() {
        try {
            Object sb = getSystemService("statusbar");
            Class.forName("android.app.StatusBarManager").getMethod("expandNotificationsPanel").invoke(sb);
        } catch (Throwable ignored) {
        }
    }

    static boolean isDefaultHome(Context c) {
        Intent home = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        ResolveInfo ri = c.getPackageManager().resolveActivity(home, PackageManager.MATCH_DEFAULT_ONLY);
        return ri != null && ri.activityInfo != null && c.getPackageName().equals(ri.activityInfo.packageName);
    }
}
