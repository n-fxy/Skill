package com.shev.icons;

import android.content.Context;
import android.content.res.XmlResourceParser;

import org.xmlpull.v1.XmlPullParser;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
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
        if (components != null) return components;
        Set<String> out = new HashSet<>(32768);
        try (XmlResourceParser p = c.getResources().getXml(R.xml.appfilter)) {
            int ev;
            while ((ev = p.next()) != XmlPullParser.END_DOCUMENT) {
                if (ev != XmlPullParser.START_TAG || !"item".equals(p.getName())) continue;
                String comp = p.getAttributeValue(null, "component");
                if (comp == null || !comp.startsWith("ComponentInfo{") || !comp.endsWith("}")) continue;
                out.add(comp.substring(14, comp.length() - 1));
            }
        } catch (Exception ignored) {
        }
        components = out;
        return components;
    }
}
