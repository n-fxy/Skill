package com.shev.icons;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AbsListView;
import android.widget.BaseAdapter;
import android.widget.EditText;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Browses every icon. When a launcher opens it to pick a single icon
 * (Nova, ADW, Lawnchair, …) tapping an icon returns it to the launcher.
 */
public class IconsActivity extends Activity {
    private boolean picker;
    private final List<IconPack.Icon> shown = new ArrayList<>();
    private List<IconPack.Icon> all;
    private BaseAdapter adapter;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        String action = getIntent().getAction();
        picker = action != null && !Intent.ACTION_MAIN.equals(action);
        all = IconPack.icons(this);
        shown.addAll(all);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        Ui.edgeToEdge(this, root);
        root.addView(Ui.topBar(this, getString(picker ? R.string.pick_title : R.string.icons_title)
                + "  " + all.size()));

        EditText search = new EditText(this);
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
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        slp.setMargins(Ui.dp(this, 16), Ui.dp(this, 4), Ui.dp(this, 16), Ui.dp(this, 8));
        root.addView(search, slp);

        GridView grid = new GridView(this);
        grid.setColumnWidth(Ui.dp(this, 84));
        grid.setNumColumns(GridView.AUTO_FIT);
        grid.setStretchMode(GridView.STRETCH_COLUMN_WIDTH);
        grid.setVerticalSpacing(Ui.dp(this, 6));
        grid.setPadding(Ui.dp(this, 8), 0, Ui.dp(this, 8), Ui.dp(this, 16));
        grid.setClipToPadding(false);
        grid.setSelector(Ui.pressable(this, null, 18));
        grid.setFastScrollEnabled(true);
        adapter = new Adapter();
        grid.setAdapter(adapter);
        grid.setOnItemClickListener((parent, view, pos, id) -> onIcon(shown.get(pos)));
        root.addView(grid, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        search.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void afterTextChanged(Editable s) { filter(s.toString()); }
        });
        setContentView(root);
    }

    private void filter(String q) {
        String needle = q.trim().toLowerCase(Locale.ROOT);
        shown.clear();
        for (IconPack.Icon i : all) {
            if (needle.isEmpty() || i.title.toLowerCase(Locale.ROOT).contains(needle)
                    || i.res.contains(needle.replace(' ', '_'))) shown.add(i);
        }
        adapter.notifyDataSetChanged();
    }

    private void onIcon(IconPack.Icon icon) {
        if (picker) {
            Intent result = new Intent();
            Drawable d = getDrawable(icon.id);
            if (d instanceof BitmapDrawable) {
                Bitmap b = ((BitmapDrawable) d).getBitmap();
                result.putExtra("icon", b);
            }
            result.putExtra("android.intent.extra.shortcut.ICON_RESOURCE",
                    Intent.ShortcutIconResource.fromContext(this, icon.id));
            result.putExtra("drawable_name", icon.res);
            setResult(RESULT_OK, result);
            finish();
            return;
        }
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setPadding(0, Ui.dp(this, 24), 0, Ui.dp(this, 8));
        ImageView big = Ui.icon(this, icon.id, 168);
        box.addView(big);
        TextView t = Ui.text(this, icon.title, 18, Ui.TEXT, true);
        t.setGravity(Gravity.CENTER);
        t.setPadding(0, Ui.dp(this, 12), 0, 0);
        box.addView(t);
        new AlertDialog.Builder(this).setView(box).setPositiveButton(R.string.close, null).show();
    }

    private final class Adapter extends BaseAdapter {
        @Override public int getCount() { return shown.size(); }
        @Override public Object getItem(int i) { return shown.get(i); }
        @Override public long getItemId(int i) { return shown.get(i).id; }

        @Override
        public View getView(int pos, View convert, ViewGroup parent) {
            LinearLayout cell;
            ImageView img;
            TextView label;
            if (convert == null) {
                cell = new LinearLayout(IconsActivity.this);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER_HORIZONTAL);
                cell.setPadding(0, Ui.dp(IconsActivity.this, 8), 0, Ui.dp(IconsActivity.this, 4));
                cell.setLayoutParams(new AbsListView.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT));
                img = Ui.icon(IconsActivity.this, 0, 60);
                cell.addView(img);
                label = Ui.text(IconsActivity.this, "", 11, 0xFFB4B4BA, false);
                label.setSingleLine(true);
                label.setEllipsize(TextUtils.TruncateAt.END);
                label.setGravity(Gravity.CENTER);
                label.setPadding(Ui.dp(IconsActivity.this, 2), Ui.dp(IconsActivity.this, 4),
                        Ui.dp(IconsActivity.this, 2), 0);
                cell.addView(label, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT));
            } else {
                cell = (LinearLayout) convert;
                img = (ImageView) cell.getChildAt(0);
                label = (TextView) cell.getChildAt(1);
            }
            IconPack.Icon icon = shown.get(pos);
            img.setImageResource(icon.id);
            label.setText(icon.title);
            return cell;
        }
    }
}
