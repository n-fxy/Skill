package com.shev.icons;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.app.role.RoleManager;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Finds installed home-screen apps and asks them to use this icon pack. */
final class Launchers {
    private static final int NOVA = 1, LAWNCHAIR = 2, LAWNCHAIR_LEGACY = 3, NIAGARA = 4, SMART = 5,
            ACTION = 6, ADW = 7, APEX = 8, MANUAL = 9, UNSUPPORTED = 10;

    private static final Map<String, Integer> KNOWN = new LinkedHashMap<>();

    static {
        KNOWN.put("com.teslacoilsw.launcher", NOVA);
        KNOWN.put("com.teslacoilsw.launcher.prime", NOVA);
        KNOWN.put("app.lawnchair", LAWNCHAIR);
        KNOWN.put("app.lawnchair.play", LAWNCHAIR);
        KNOWN.put("app.lawnchair.nightly", LAWNCHAIR);
        KNOWN.put("ch.deletescape.lawnchair.plah", LAWNCHAIR_LEGACY);
        KNOWN.put("ch.deletescape.lawnchair.ci", LAWNCHAIR_LEGACY);
        KNOWN.put("bitpit.launcher", NIAGARA);
        KNOWN.put("ginlemon.flowerfree", SMART);
        KNOWN.put("ginlemon.flowerpro", SMART);
        KNOWN.put("ginlemon.flowerpro.special", SMART);
        KNOWN.put("com.actionlauncher.playstore", ACTION);
        KNOWN.put("org.adw.launcher", ADW);
        KNOWN.put("org.adwfreak.launcher", ADW);
        KNOWN.put("com.anddoes.launcher", APEX);
        KNOWN.put("com.anddoes.launcher.pro", APEX);
        // these support icon packs, but only from their own settings screen
        KNOWN.put("projekt.launcher", MANUAL);
        KNOWN.put("com.microsoft.launcher", MANUAL);
        KNOWN.put("com.mi.android.globallauncher", MANUAL);
        KNOWN.put("de.mm20.launcher2.release", MANUAL);
        KNOWN.put("com.ss.launcher2", MANUAL);
        KNOWN.put("com.ss.squarehome2", MANUAL);
        KNOWN.put("com.hdeva.launcher", MANUAL);
        KNOWN.put("com.nothing.launcher", MANUAL);
        KNOWN.put("com.oneplus.launcher", MANUAL);
        KNOWN.put("net.oneplus.launcher", MANUAL);
        KNOWN.put("rocks.tbog.tblauncher", MANUAL);
        // stock launchers without icon-pack support
        KNOWN.put("com.sec.android.app.launcher", UNSUPPORTED);
        KNOWN.put("com.google.android.apps.nexuslauncher", UNSUPPORTED);
        KNOWN.put("com.miui.home", UNSUPPORTED);
        KNOWN.put("com.android.launcher3", UNSUPPORTED);
    }

    private Launchers() {}

    private static final class Home {
        final String pkg;
        final String label;
        final int type;
        boolean current;

        Home(String pkg, String label, int type) {
            this.pkg = pkg;
            this.label = label;
            this.type = type;
        }
    }

    static void showApplyDialog(Activity a) {
        PackageManager pm = a.getPackageManager();
        Intent home = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        ResolveInfo def = pm.resolveActivity(home, PackageManager.MATCH_DEFAULT_ONLY);
        String defPkg = def != null && def.activityInfo != null ? def.activityInfo.packageName : "";

        List<Home> homes = new ArrayList<>();
        for (ResolveInfo ri : pm.queryIntentActivities(home, 0)) {
            String pkg = ri.activityInfo.packageName;
            if ("android".equals(pkg) || pkg.equals(a.getPackageName())) continue;
            boolean dup = false;
            for (Home h : homes) dup |= h.pkg.equals(pkg);
            if (dup) continue;
            Integer type = KNOWN.get(pkg);
            Home h = new Home(pkg, String.valueOf(ri.loadLabel(pm)), type == null ? MANUAL : type);
            h.current = pkg.equals(defPkg);
            if (h.current) homes.add(0, h); else homes.add(h);
        }

        boolean anySupported = false;
        for (Home h : homes) anySupported |= h.type != UNSUPPORTED;
        if (!anySupported) {
            // e.g. Samsung One UI Home only: the simplest way is Shev Home itself
            new AlertDialog.Builder(a)
                    .setMessage(R.string.apply_use_shev_home)
                    .setPositiveButton(R.string.home_name, (d, w) -> makeShevHome(a))
                    .setNeutralButton(R.string.get_lawnchair, (d, w) -> openStore(a, "app.lawnchair.play"))
                    .setNegativeButton(R.string.close, null)
                    .show();
            return;
        }

        String[] names = new String[homes.size() + 1];
        names[0] = a.getString(R.string.home_name) + "  " + a.getString(R.string.this_app)
                + (HomeActivity.isDefaultHome(a) ? "  " + a.getString(R.string.default_tag) : "");
        for (int i = 0; i < homes.size(); i++) {
            Home h = homes.get(i);
            names[i + 1] = h.label + (h.current ? "  " + a.getString(R.string.default_tag) : "");
        }
        new AlertDialog.Builder(a)
                .setTitle(R.string.apply_title)
                .setItems(names, (d, which) -> {
                    if (which == 0) makeShevHome(a);
                    else apply(a, homes.get(which - 1));
                })
                .setNegativeButton(R.string.close, null)
                .setNeutralButton(R.string.get_lawnchair, (d, w) -> openStore(a, "app.lawnchair.play"))
                .show();
    }

    static final int REQ_HOME = 7;

    /** Make Shev Home the default home app: one system dialog on Android 10+, the Home settings page before. */
    static void makeShevHome(Activity a) {
        if (HomeActivity.isDefaultHome(a)) {
            goHome(a);
            return;
        }
        if (Build.VERSION.SDK_INT >= 29) {
            try {
                RoleManager rm = a.getSystemService(RoleManager.class);
                if (rm != null && rm.isRoleAvailable(RoleManager.ROLE_HOME)) {
                    a.startActivityForResult(rm.createRequestRoleIntent(RoleManager.ROLE_HOME), REQ_HOME);
                    return;
                }
            } catch (Exception ignored) {
            }
        }
        openHomeSettings(a);
    }

    /** Called with the result of the role dialog. */
    static void onHomeResult(Activity a) {
        if (HomeActivity.isDefaultHome(a)) goHome(a);
        else openHomeSettings(a);
    }

    private static void openHomeSettings(Activity a) {
        Toast.makeText(a, R.string.home_set_hint, Toast.LENGTH_LONG).show();
        try {
            a.startActivity(new Intent(Settings.ACTION_HOME_SETTINGS));
            return;
        } catch (Exception ignored) {
        }
        try {
            if (Build.VERSION.SDK_INT >= 24) {
                a.startActivity(new Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS));
                return;
            }
        } catch (Exception ignored) {
        }
        try {
            a.startActivity(new Intent(Settings.ACTION_SETTINGS));
        } catch (Exception ignored) {
        }
    }

    static void goHome(Activity a) {
        try {
            a.startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                    .setPackage(a.getPackageName()).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (Exception ignored) {
        }
    }

    private static void apply(Activity a, Home h) {
        String me = a.getPackageName();
        Intent i = null;
        switch (h.type) {
            case NOVA:
                i = new Intent("com.teslacoilsw.launcher.APPLY_ICON_THEME")
                        .putExtra("com.teslacoilsw.launcher.extra.ICON_THEME_TYPE", "GO")
                        .putExtra("com.teslacoilsw.launcher.extra.ICON_THEME_PACKAGE", me);
                break;
            case LAWNCHAIR:
                i = new Intent("app.lawnchair.APPLY_ICONS").putExtra("packageName", me);
                break;
            case LAWNCHAIR_LEGACY:
                i = new Intent("ch.deletescape.lawnchair.APPLY_ICONS").putExtra("packageName", me);
                break;
            case NIAGARA:
                i = new Intent("bitpit.launcher.APPLY_ICONS").putExtra("packageName", me);
                break;
            case SMART:
                i = new Intent("ginlemon.smartlauncher.setGSLTHEME").putExtra("package", me);
                break;
            case ACTION:
                i = a.getPackageManager().getLaunchIntentForPackage(h.pkg);
                if (i != null) i.putExtra("apply_icon_pack", me);
                break;
            case ADW:
                i = new Intent("org.adw.launcher.SET_THEME").putExtra("org.adw.launcher.theme.NAME", me);
                break;
            case APEX:
                i = new Intent("com.anddoes.launcher.SET_THEME")
                        .putExtra("com.anddoes.launcher.THEME_PACKAGE_NAME", me)
                        .putExtra("com.anddoes.launcher.THEME_TYPE", "ICON");
                break;
            case UNSUPPORTED:
                new AlertDialog.Builder(a)
                        .setMessage(a.getString(R.string.apply_unsupported, h.label) + "\n\n"
                                + a.getString(R.string.apply_use_shev_home))
                        .setPositiveButton(R.string.home_name, (d, w) -> makeShevHome(a))
                        .setNeutralButton(R.string.get_lawnchair, (d, w) -> openStore(a, "app.lawnchair.play"))
                        .setNegativeButton(R.string.close, null)
                        .show();
                return;
            default:
                break;
        }
        if (i != null) {
            i.setPackage(h.pkg);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            try {
                a.startActivity(i);
                Toast.makeText(a, R.string.applied, Toast.LENGTH_SHORT).show();
                return;
            } catch (Exception ignored) {
                // fall through to opening the launcher by hand
            }
        }
        openManually(a, h);
    }

    private static void openManually(Activity a, Home h) {
        Intent launch = a.getPackageManager().getLaunchIntentForPackage(h.pkg);
        if (launch == null) launch = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).setPackage(h.pkg);
        launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            a.startActivity(launch);
        } catch (Exception ignored) {
        }
        Toast.makeText(a, a.getString(R.string.apply_manual, h.label), Toast.LENGTH_LONG).show();
    }

    static void openStore(Activity a, String pkg) {
        try {
            a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + pkg)));
        } catch (Exception e) {
            try {
                a.startActivity(new Intent(Intent.ACTION_VIEW,
                        Uri.parse("https://play.google.com/store/apps/details?id=" + pkg)));
            } catch (Exception ignored) {
            }
        }
    }
}
