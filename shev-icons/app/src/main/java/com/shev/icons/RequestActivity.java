package com.shev.icons;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.drawable.Drawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.BaseAdapter;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ProgressBar;
import android.widget.TextView;

import java.text.Collator;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** Lists installed apps that have no icon yet and shares them as ready-to-paste appfilter lines. */
public class RequestActivity extends Activity {
    private static final class App {
        final String label, component;
        final ResolveInfo info;
        Drawable icon;
        boolean checked = true;

        App(String label, String component, ResolveInfo info) {
            this.label = label;
            this.component = component;
            this.info = info;
        }
    }

    private final List<App> missing = new ArrayList<>();
    private TextView summary;
    private ProgressBar progress;
    private ListView list;
    private Button share;
    private BaseAdapter adapter;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        Ui.edgeToEdge(this, root);
        root.addView(Ui.topBar(this, getString(R.string.request_title)));

        summary = Ui.text(this, getString(R.string.request_loading), 14, Ui.DIM, false);
        int p = Ui.dp(this, 20);
        summary.setPadding(p, Ui.dp(this, 4), p, Ui.dp(this, 8));
        root.addView(summary);

        progress = new ProgressBar(this);
        LinearLayout.LayoutParams plp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        plp.gravity = Gravity.CENTER_HORIZONTAL;
        plp.topMargin = Ui.dp(this, 32);
        root.addView(progress, plp);

        list = new ListView(this);
        list.setDivider(null);
        list.setVisibility(View.GONE);
        adapter = new Adapter();
        list.setAdapter(adapter);
        list.setOnItemClickListener((parent, view, pos, id) -> {
            App a = missing.get(pos);
            a.checked = !a.checked;
            adapter.notifyDataSetChanged();
            updateShare();
        });
        root.addView(list, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        share = new Button(this);
        share.setText(R.string.request_share);
        share.setAllCaps(false);
        share.setTextSize(16);
        share.setTextColor(0xFF000000);
        share.setBackground(Ui.pressable(this, Ui.rounded(this, Ui.ACCENT, 26), 26));
        share.setEnabled(false);
        share.setOnClickListener(v -> shareList());
        LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                Ui.dp(this, 52));
        blp.setMargins(Ui.dp(this, 16), Ui.dp(this, 8), Ui.dp(this, 16), Ui.dp(this, 12));
        root.addView(share, blp);
        setContentView(root);

        Handler main = new Handler(Looper.getMainLooper());
        new Thread(() -> {
            Set<String> themed = IconPack.components(this);
            PackageManager pm = getPackageManager();
            Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
            List<ResolveInfo> apps = pm.queryIntentActivities(launcher, 0);
            List<App> out = new ArrayList<>();
            int ok = 0;
            for (ResolveInfo ri : apps) {
                String comp = ri.activityInfo.packageName + "/" + ri.activityInfo.name;
                if (ri.activityInfo.packageName.equals(getPackageName())) continue;
                if (themed.contains(comp)) { ok++; continue; }
                out.add(new App(String.valueOf(ri.loadLabel(pm)), comp, ri));
            }
            Collator col = Collator.getInstance();
            java.util.Collections.sort(out, (a, b) -> col.compare(a.label, b.label));
            int themedCount = ok;
            main.post(() -> {
                if (isFinishing()) return;
                missing.clear();
                missing.addAll(out);
                progress.setVisibility(View.GONE);
                list.setVisibility(View.VISIBLE);
                summary.setText(getString(R.string.request_summary, themedCount, out.size())
                        + "\n\n" + getString(out.isEmpty() ? R.string.request_empty : R.string.request_hint));
                adapter.notifyDataSetChanged();
                updateShare();
            });
        }).start();
    }

    private void updateShare() {
        int n = 0;
        for (App a : missing) if (a.checked) n++;
        share.setEnabled(n > 0);
        share.setAlpha(n > 0 ? 1f : 0.4f);
        share.setText(getString(R.string.request_share) + (n > 0 ? "  (" + n + ")" : ""));
    }

    private void shareList() {
        StringBuilder sb = new StringBuilder();
        List<App> chosen = new ArrayList<>();
        for (App a : missing) if (a.checked) chosen.add(a);
        sb.append("Shev Icons – icon request (").append(chosen.size()).append(" apps)\n");
        sb.append("Device: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL)
                .append(", Android ").append(Build.VERSION.RELEASE).append("\n\n");
        for (App a : chosen) {
            sb.append(a.label).append('\n');
            sb.append("<item component=\"ComponentInfo{").append(a.component).append("}\" drawable=\"")
                    .append(resName(a.label)).append("\" />\n\n");
        }
        Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain")
                .putExtra(Intent.EXTRA_SUBJECT, "Shev Icons – icon request")
                .putExtra(Intent.EXTRA_TEXT, sb.toString());
        startActivity(Intent.createChooser(send, getString(R.string.request_share)));
    }

    private static String resName(String label) {
        String s = label.toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]+", "_").replaceAll("^_+|_+$", "");
        if (s.isEmpty()) s = "app";
        if (Character.isDigit(s.charAt(0))) s = "_" + s;
        return s;
    }

    private final class Adapter extends BaseAdapter {
        @Override public int getCount() { return missing.size(); }
        @Override public Object getItem(int i) { return missing.get(i); }
        @Override public long getItemId(int i) { return i; }

        @Override
        public View getView(int pos, View convert, ViewGroup parent) {
            LinearLayout row;
            if (convert == null) {
                row = new LinearLayout(RequestActivity.this);
                row.setOrientation(LinearLayout.HORIZONTAL);
                row.setGravity(Gravity.CENTER_VERTICAL);
                int p = Ui.dp(RequestActivity.this, 16);
                row.setPadding(p, Ui.dp(RequestActivity.this, 8), Ui.dp(RequestActivity.this, 8),
                        Ui.dp(RequestActivity.this, 8));
                row.addView(Ui.icon(RequestActivity.this, 0, 44));
                LinearLayout texts = new LinearLayout(RequestActivity.this);
                texts.setOrientation(LinearLayout.VERTICAL);
                texts.setPadding(Ui.dp(RequestActivity.this, 14), 0, Ui.dp(RequestActivity.this, 8), 0);
                TextView name = Ui.text(RequestActivity.this, "", 16, Ui.TEXT, false);
                name.setSingleLine(true);
                name.setEllipsize(TextUtils.TruncateAt.END);
                TextView pkg = Ui.text(RequestActivity.this, "", 11, Ui.DIM, false);
                pkg.setSingleLine(true);
                pkg.setEllipsize(TextUtils.TruncateAt.MIDDLE);
                texts.addView(name);
                texts.addView(pkg);
                row.addView(texts, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
                CheckBox box = new CheckBox(RequestActivity.this);
                box.setClickable(false);
                box.setFocusable(false);
                row.addView(box);
            } else {
                row = (LinearLayout) convert;
            }
            App a = missing.get(pos);
            if (a.icon == null) a.icon = a.info.loadIcon(getPackageManager());
            ((ImageView) row.getChildAt(0)).setImageDrawable(a.icon);
            LinearLayout texts = (LinearLayout) row.getChildAt(1);
            ((TextView) texts.getChildAt(0)).setText(a.label);
            ((TextView) texts.getChildAt(1)).setText(a.component);
            ((CheckBox) row.getChildAt(2)).setChecked(a.checked);
            return row;
        }
    }
}
