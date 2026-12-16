package com.shev.icons;

import android.content.Context;
import android.content.res.XmlResourceParser;

import org.xmlpull.v1.XmlPullParser;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Reads the icon list (assets/icons.tsv) and the themed components (res/xml/appfilter.xml). */
final class IconPack {
    static final class Icon {
        final String res;
        final String title;
        final boolean system;
        final int id;

        Icon(String res, String title, boolean system, int id) {
            this.res = res;
            this.title = title;
            this.system = system;
            this.id = id;
        }
    }

    private static List<Icon> icons;
    private static Set<String> components;

    private IconPack() {}

    static synchronized List<Icon> icons(Context c) {
        if (icons != null) return icons;
        List<Icon> out = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                c.getAssets().open("icons.tsv"), StandardCharsets.UTF_8))) {
            String line;
            while ((line = r.readLine()) != null) {
                String[] p = line.split("\t");
                if (p.length < 3) continue;
                int id = drawableId(c, p[0]);
                if (id != 0) out.add(new Icon(p[0], p[1], "system".equals(p[2]), id));
            }
        } catch (Exception ignored) {
        }
        icons = Collections.unmodifiableList(out);
        return icons;
    }

    @SuppressWarnings("DiscouragedApi")
    static int drawableId(Context c, String name) {
        return c.getResources().getIdentifier(name, "drawable", c.getPackageName());
    }

    /** "package/activity" strings of every app the pack has an icon for. Slow: call off the UI thread. */
    static synchronized Set<String> components(Context c) {
        load(c);
        return components;
    }

    /** Drawable name for "package/activity", falling back to any icon drawn for the same package. */
    static synchronized String drawableFor(Context c, String pkg, String activity) {
        load(c);
        String d = byComponent.get(pkg + "/" + activity);
        return d != null ? d : byPackage.get(pkg);
    }

    private static Map<String, String> byComponent;
    private static Map<String, String> byPackage;

    private static void load(Context c) {
        if (byComponent != null) return;
        Map<String, String> comp = new HashMap<>(32768);
        Map<String, String> pkg = new HashMap<>(16384);
        try (XmlResourceParser p = c.getResources().getXml(R.xml.appfilter)) {
            int ev;
            while ((ev = p.next()) != XmlPullParser.END_DOCUMENT) {
                if (ev != XmlPullParser.START_TAG || !"item".equals(p.getName())) continue;
                String cn = p.getAttributeValue(null, "component");
                String dr = p.getAttributeValue(null, "drawable");
                if (cn == null || dr == null || !cn.startsWith("ComponentInfo{") || !cn.endsWith("}")) continue;
                String key = cn.substring(14, cn.length() - 1);
                comp.put(key, dr);
                int slash = key.indexOf('/');
                if (slash > 0 && !pkg.containsKey(key.substring(0, slash))) pkg.put(key.substring(0, slash), dr);
            }
        } catch (Exception ignored) {
        }
        byComponent = comp;
        byPackage = pkg;
        components = Collections.unmodifiableSet(comp.keySet());
    }
}
