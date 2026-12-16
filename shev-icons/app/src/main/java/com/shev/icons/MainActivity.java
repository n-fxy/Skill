package com.shev.icons;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.GridLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.text.NumberFormat;
import java.util.Locale;

public class MainActivity extends Activity {

    private static final String[] PREVIEW = {
            "youtube", "playstation", "twitch", "txt_xbox",
            "x", "snapchat", "instagram", "facebook"};

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        FrameLayout root = new FrameLayout(this);
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = Ui.dp(this, 16);
        col.setPadding(pad, Ui.dp(this, 8), pad, Ui.dp(this, 24));
        scroll.addView(col);
        root.addView(scroll);
        Ui.edgeToEdge(this, root);

        col.addView(header());
        col.addView(hero(), block(212));
        col.addView(counter(), block(ViewGroup.LayoutParams.WRAP_CONTENT));
        col.addView(homeCard(), block(ViewGroup.LayoutParams.WRAP_CONTENT));
        col.addView(tileRow(
                tile(R.drawable.ic_apply, R.string.tile_apply, R.string.tile_apply_en, v -> Launchers.showApplyDialog(this)),
                tile(R.drawable.ic_icons, R.string.tile_icons, R.string.tile_icons_en,
                        v -> startActivity(new Intent(this, IconsActivity.class)))));
        col.addView(tileRow(
                tile(R.drawable.ic_request, R.string.tile_request, R.string.tile_request_en,
                        v -> startActivity(new Intent(this, RequestActivity.class))),
                tile(R.drawable.ic_wallpaper, R.string.tile_wallpapers, R.string.tile_wallpapers_en,
                        v -> startActivity(new Intent(this, WallpapersActivity.class)))));

        TextView foot = Ui.text(this, "شەڤ · Shev Icons " + versionName(), 12, Ui.DIM, false);
        foot.setGravity(Gravity.CENTER);
        foot.setPadding(0, Ui.dp(this, 20), 0, 0);
        col.addView(foot);

        setContentView(root);
    }

    private LinearLayout.LayoutParams block(int heightDp) {
        int h = heightDp == ViewGroup.LayoutParams.WRAP_CONTENT ? heightDp : Ui.dp(this, heightDp);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, h);
        lp.topMargin = Ui.dp(this, 16);
        return lp;
    }

    private View header() {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
        row.setPadding(Ui.dp(this, 4), Ui.dp(this, 12), 0, 0);
        TextView title = Ui.text(this, getString(R.string.header), 28, Ui.TEXT, false);
        row.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        ImageView info = new ImageView(this);
        info.setImageResource(R.drawable.ic_info);
        int p = Ui.dp(this, 8);
        info.setPadding(p, p, p, p);
        info.setBackground(Ui.pressable(this, null, 24));
        info.setContentDescription("About");
        info.setOnClickListener(v -> about());
        row.addView(info, new LinearLayout.LayoutParams(Ui.dp(this, 44), Ui.dp(this, 44)));
        return row;
    }

    private View hero() {
        FrameLayout f = new Ui.RoundFrame(this, 28);
        f.setBackground(Ui.rounded(this, 0xFF1A2A6C, 28));
        ImageView bg = new ImageView(this);
        bg.setImageResource(R.drawable.hero_bg);
        bg.setScaleType(ImageView.ScaleType.CENTER_CROP);
        f.addView(bg, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        GridLayout grid = new GridLayout(this);
        grid.setColumnCount(4);
        grid.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
        int size = Ui.dp(this, 66), m = Ui.dp(this, 5);
        for (String name : PREVIEW) {
            int id = IconPack.drawableId(this, name);
            if (id == 0) continue;
            ImageView iv = new ImageView(this);
            iv.setImageResource(id);
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams();
            lp.width = size;
            lp.height = size;
            lp.setMargins(m, m, m, m);
            grid.addView(iv, lp);
        }
        f.addView(grid, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.CENTER));
        return f;
    }

    private View counter() {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setGravity(Gravity.CENTER_HORIZONTAL);
        c.setBackground(Ui.rounded(this, Ui.CARD, 28));
        int p = Ui.dp(this, 22);
        c.setPadding(p, Ui.dp(this, 26), p, Ui.dp(this, 26));

        NumberFormat nf = NumberFormat.getIntegerInstance(Locale.US);
        int icons = getResources().getInteger(R.integer.icon_count);
        int apps = getResources().getInteger(R.integer.app_count);

        TextView num = Ui.text(this, nf.format(icons) + "+", 58, Ui.ACCENT, false);
        num.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
        num.setGravity(Gravity.CENTER);
        c.addView(num);
        TextView t = Ui.text(this, getString(R.string.count_title), 28, Ui.TEXT, true);
        t.setGravity(Gravity.CENTER);
        c.addView(t);
        String n = nf.format(apps / 1000 * 1000);
        TextView sub = Ui.text(this, getString(R.string.count_sub, n), 14, Ui.DIM, false);
        sub.setGravity(Gravity.CENTER);
        sub.setPadding(0, Ui.dp(this, 10), 0, 0);
        c.addView(sub);
        TextView subEn = Ui.text(this, getString(R.string.count_sub_en, n), 13, Ui.DIM, false);
        subEn.setGravity(Gravity.CENTER);
        c.addView(subEn);
        return c;
    }

    private TextView homeStatus;

    /** The big "make my home screen dark" card: Shev Home works on Samsung without another launcher. */
    private View homeCard() {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.HORIZONTAL);
        c.setGravity(Gravity.CENTER_VERTICAL);
        android.graphics.drawable.GradientDrawable bg = Ui.card(this, 28);
        bg.setStroke(Ui.dp(this, 1.5f), Ui.ACCENT);
        c.setBackground(Ui.pressable(this, bg, 28));
        int p = Ui.dp(this, 18);
        c.setPadding(p, p, p, p);
        c.setClickable(true);
        c.setOnClickListener(v -> Launchers.makeShevHome(this));
        ImageView moon = new ImageView(this);
        moon.setImageResource(R.mipmap.ic_launcher);
        c.addView(moon, new LinearLayout.LayoutParams(Ui.dp(this, 52), Ui.dp(this, 52)));
        LinearLayout texts = new LinearLayout(this);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.setPadding(Ui.dp(this, 14), 0, Ui.dp(this, 4), 0);
        texts.addView(Ui.text(this, getString(R.string.home_tile), 19, Ui.TEXT, true));
        texts.addView(Ui.text(this, getString(R.string.home_tile_en), 12, Ui.DIM, false));
        homeStatus = Ui.text(this, "", 13, Ui.ACCENT, true);
        homeStatus.setPadding(0, Ui.dp(this, 6), 0, 0);
        texts.addView(homeStatus);
        c.addView(texts, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        return c;
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (homeStatus != null) {
            homeStatus.setText(HomeActivity.isDefaultHome(this) ? R.string.home_tile_on : R.string.home_tile_off);
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request == Launchers.REQ_HOME) Launchers.onHomeResult(this);
    }

    private View tileRow(View a, View b) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        LinearLayout.LayoutParams la = new LinearLayout.LayoutParams(0, Ui.dp(this, 156), 1);
        LinearLayout.LayoutParams lb = new LinearLayout.LayoutParams(0, Ui.dp(this, 156), 1);
        la.setMarginEnd(Ui.dp(this, 8));
        lb.setMarginStart(Ui.dp(this, 8));
        row.addView(a, la);
        row.addView(b, lb);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Ui.dp(this, 16);
        row.setLayoutParams(lp);
        return row;
    }

    private View tile(int icon, int label, int labelEn, View.OnClickListener click) {
        LinearLayout t = new LinearLayout(this);
        t.setOrientation(LinearLayout.VERTICAL);
        t.setGravity(Gravity.CENTER);
        t.setBackground(Ui.pressable(this, Ui.card(this, 28), 28));
        t.setClickable(true);
        t.setOnClickListener(click);
        t.addView(Ui.icon(this, icon, 42));
        TextView ku = Ui.text(this, getString(label), 19, Ui.TEXT, true);
        ku.setGravity(Gravity.CENTER);
        ku.setPadding(0, Ui.dp(this, 10), 0, 0);
        t.addView(ku, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        TextView en = Ui.text(this, getString(labelEn), 12, Ui.DIM, false);
        en.setGravity(Gravity.CENTER);
        t.addView(en, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return t;
    }

    private void about() {
        new AlertDialog.Builder(this)
                .setTitle(getString(R.string.app_name) + " " + versionName())
                .setMessage(R.string.about_body)
                .setPositiveButton(R.string.close, null)
                .show();
    }

    private String versionName() {
        try {
            PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
            return getString(R.string.version, pi.versionName);
        } catch (Exception e) {
            return "";
        }
    }
}
