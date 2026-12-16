package com.shev.icons;

import android.content.Context;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
import android.graphics.drawable.AdaptiveIconDrawable;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.os.Build;

/**
 * The dark icon for any installed app, used by Shev Home.
 * 1. the pack's own icon for that app (or for its package);
 * 2. the app's monochrome "themed icon" layer (Android 13+), drawn white on the black plate;
 * 3. a logo-only adaptive foreground, drawn white on the black plate;
 * 4. otherwise the original icon, small, on the black plate.
 */
final class AppIcons {
    private static final int S = 192;               // same size as the pack's icons
    private static final float CY = S * 124f / 256f; // optical centre of the plate

    private AppIcons() {}

    static Drawable forApp(Context c, ResolveInfo ri) {
        String res = IconPack.drawableFor(c, ri.activityInfo.packageName, ri.activityInfo.name);
        if (res != null) {
            int id = IconPack.drawableId(c, res);
            if (id != 0) {
                try {
                    return c.getDrawable(id);
                } catch (Exception ignored) {
                }
            }
        }
        Drawable original;
        try {
            original = ri.loadIcon(c.getPackageManager());
        } catch (Exception e) {
            original = c.getPackageManager().getDefaultActivityIcon();
        }
        return darken(c, original);
    }

    static Drawable darken(Context c, Drawable original) {
        try {
            Bitmap out = Bitmap.createBitmap(S, S, Bitmap.Config.ARGB_8888);
            Canvas cv = new Canvas(out);
            Drawable back = c.getDrawable(R.drawable.iconback);
            back.setBounds(0, 0, S, S);
            back.draw(cv);

            Drawable glyph = null;
            if (Build.VERSION.SDK_INT >= 33 && original instanceof AdaptiveIconDrawable) {
                glyph = ((AdaptiveIconDrawable) original).getMonochrome();
            }
            if (glyph == null && Build.VERSION.SDK_INT >= 26 && original instanceof AdaptiveIconDrawable) {
                Drawable fg = ((AdaptiveIconDrawable) original).getForeground();
                if (fg != null && coverage(fg) < 0.42f) glyph = fg;
            }

            if (glyph != null) {
                // adaptive layers are 108dp with the logo near the middle; scale so the logo matches pack glyphs
                int l = Math.round(S * 1.12f);
                Bitmap g = Bitmap.createBitmap(l, l, Bitmap.Config.ARGB_8888);
                Drawable d = copy(glyph);
                d.setBounds(0, 0, l, l);
                d.draw(new Canvas(g));
                Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
                p.setColorFilter(new PorterDuffColorFilter(0xFFF2F2F4, PorterDuff.Mode.SRC_IN));
                int save = cv.save();
                Path clip = new Path();
                clip.addCircle(S / 2f, CY, S * 0.43f, Path.Direction.CW);
                cv.clipPath(clip);
                cv.drawBitmap(g, S / 2f - l / 2f, CY - l / 2f, p);
                cv.restoreToCount(save);
            } else {
                int s = Math.round(S * 0.6f);
                int left = Math.round(S / 2f - s / 2f), top = Math.round(CY - s / 2f);
                Drawable d = copy(original);
                d.setBounds(left, top, left + s, top + s);
                d.draw(cv);
            }
            return new BitmapDrawable(c.getResources(), out);
        } catch (Throwable t) {
            return original;
        }
    }

    private static Drawable copy(Drawable d) {
        Drawable.ConstantState cs = d.getConstantState();
        return cs != null ? cs.newDrawable().mutate() : d.mutate();
    }

    /** Share of the visible (inner) area that the foreground covers: small for a logo, large for a full picture. */
    private static float coverage(Drawable fg) {
        final int n = 54;
        Bitmap b = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888);
        Drawable d = copy(fg);
        d.setBounds(0, 0, n, n);
        d.draw(new Canvas(b));
        int inside = 0, filled = 0;
        float r = n / 3f, c = n / 2f;
        for (int y = 0; y < n; y++) {
            for (int x = 0; x < n; x++) {
                float dx = x + 0.5f - c, dy = y + 0.5f - c;
                if (dx * dx + dy * dy > r * r) continue;
                inside++;
                if ((b.getPixel(x, y) >>> 24) > 110) filled++;
            }
        }
        b.recycle();
        return inside == 0 ? 1f : filled / (float) inside;
    }
}
