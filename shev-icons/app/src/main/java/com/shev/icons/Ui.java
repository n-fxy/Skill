package com.shev.icons;

import android.app.Activity;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Small helpers so every screen is built in code with the same dark look. */
final class Ui {
    static final int BG = 0xFF000000;
    static final int CARD = 0xFF141416;
    static final int STROKE = 0xFF26262B;
    static final int TEXT = 0xFFE8E8EA;
    static final int DIM = 0xFF8C8C92;
    static final int ACCENT = 0xFF1DBFA4;

    private Ui() {}

    static int dp(Context c, float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, c.getResources().getDisplayMetrics()));
    }

    static GradientDrawable rounded(Context c, int color, float radiusDp) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(c, radiusDp));
        return g;
    }

    /** Dark card: soft vertical gradient, thin rim, large radius. */
    static GradientDrawable card(Context c, float radiusDp) {
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{0xFF1C1C1F, 0xFF101012});
        g.setCornerRadius(dp(c, radiusDp));
        g.setStroke(dp(c, 1), STROKE);
        return g;
    }

    static Drawable pressable(Context c, Drawable content, float radiusDp) {
        return new RippleDrawable(ColorStateList.valueOf(0x33FFFFFF), content, rounded(c, Color.WHITE, radiusDp));
    }

    static TextView text(Context c, CharSequence s, float sp, int color, boolean bold) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    static ImageView icon(Context c, int res, int sizeDp) {
        ImageView v = new ImageView(c);
        v.setImageResource(res);
        v.setLayoutParams(new LinearLayout.LayoutParams(dp(c, sizeDp), dp(c, sizeDp)));
        return v;
    }

    /** Top bar with a back arrow and a title, used by the inner screens. */
    static LinearLayout topBar(Activity a, CharSequence title) {
        LinearLayout bar = new LinearLayout(a);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
        int p = dp(a, 8);
        bar.setPadding(p, p, dp(a, 16), p);
        ImageView back = new ImageView(a);
        back.setImageResource(R.drawable.ic_back);
        int bp = dp(a, 10);
        back.setPadding(bp, bp, bp, bp);
        back.setBackground(pressable(a, null, 24));
        back.setContentDescription("Back");
        back.setOnClickListener(v -> a.finish());
        bar.addView(back, new LinearLayout.LayoutParams(dp(a, 44), dp(a, 44)));
        TextView t = text(a, title, 20, TEXT, true);
        t.setTextDirection(View.TEXT_DIRECTION_LTR);
        t.setGravity(Gravity.START);
        t.setPadding(dp(a, 8), 0, 0, 0);
        bar.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        return bar;
    }

    /**
     * Draw behind the system bars on every Android version (Android 15 forces it anyway)
     * and pad {@code root} so nothing hides under the status bar, navigation bar or keyboard.
     */
    @SuppressWarnings("deprecation")
    static void edgeToEdge(Activity a, View root) {
        Window w = a.getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            w.setDecorFitsSystemWindows(false);
        } else {
            w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
        padInsets(root);
    }

    /** Pads {@code view} by the system bar / cutout / keyboard insets it receives. */
    static void padInsets(View view) {
        view.setOnApplyWindowInsetsListener((v, insets) -> {
            int l, t, r, b;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets s = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                Insets ime = insets.getInsets(WindowInsets.Type.ime());
                l = s.left; t = s.top; r = s.right; b = Math.max(s.bottom, ime.bottom);
            } else {
                l = insets.getSystemWindowInsetLeft(); t = insets.getSystemWindowInsetTop();
                r = insets.getSystemWindowInsetRight(); b = insets.getSystemWindowInsetBottom();
            }
            v.setPadding(l, t, r, b);
            return insets;
        });
    }

    /** FrameLayout whose children are clipped to rounded corners (works on every API level). */
    static final class RoundFrame extends FrameLayout {
        private final Path path = new Path();
        private final float radius;

        RoundFrame(Context c, float radiusDp) {
            super(c);
            radius = dp(c, radiusDp);
            setWillNotDraw(false);
        }

        @Override
        protected void onSizeChanged(int w, int h, int ow, int oh) {
            super.onSizeChanged(w, h, ow, oh);
            path.reset();
            path.addRoundRect(new RectF(0, 0, w, h), radius, radius, Path.Direction.CW);
        }

        @Override
        protected void dispatchDraw(Canvas c) {
            int s = c.save();
            c.clipPath(path);
            super.dispatchDraw(c);
            c.restoreToCount(s);
        }
    }

    /** ImageView with rounded corners and a fixed height/width ratio. */
    static final class RoundImage extends ImageView {
        private final Path path = new Path();
        private final float radius, ratio;

        RoundImage(Context c, float radiusDp, float ratio) {
            super(c);
            radius = dp(c, radiusDp);
            this.ratio = ratio;
        }

        @Override
        protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            setMeasuredDimension(width, Math.round(width * ratio));
        }

        @Override
        protected void onSizeChanged(int w, int h, int ow, int oh) {
            super.onSizeChanged(w, h, ow, oh);
            path.reset();
            path.addRoundRect(new RectF(0, 0, w, h), radius, radius, Path.Direction.CW);
        }

        @Override
        protected void onDraw(Canvas c) {
            int s = c.save();
            c.clipPath(path);
            super.onDraw(c);
            c.restoreToCount(s);
        }
    }
}
