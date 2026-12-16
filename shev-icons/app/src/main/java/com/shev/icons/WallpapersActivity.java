package com.shev.icons;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.WallpaperManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AbsListView;
import android.widget.BaseAdapter;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.Toast;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;

/** Dark wallpapers bundled in assets/wallpapers; tap one to set it. */
public class WallpapersActivity extends Activity {
    private final List<String> files = new ArrayList<>();
    private final Bitmap[] thumbs = new Bitmap[32];
    private final Handler main = new Handler(Looper.getMainLooper());
    private BaseAdapter adapter;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            String[] names = getAssets().list("wallpapers");
            if (names != null) for (String n : names) if (n.endsWith(".jpg") && files.size() < thumbs.length) files.add(n);
        } catch (Exception ignored) {
        }

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        Ui.edgeToEdge(this, root);
        root.addView(Ui.topBar(this, getString(R.string.wall_title)));

        GridView grid = new GridView(this);
        grid.setNumColumns(2);
        int s = Ui.dp(this, 12);
        grid.setHorizontalSpacing(s);
        grid.setVerticalSpacing(s);
        grid.setPadding(Ui.dp(this, 16), Ui.dp(this, 4), Ui.dp(this, 16), Ui.dp(this, 16));
        grid.setClipToPadding(false);
        grid.setSelector(new android.graphics.drawable.ColorDrawable(0));
        adapter = new Adapter();
        grid.setAdapter(adapter);
        grid.setOnItemClickListener((p, v, pos, id) -> choose(files.get(pos)));
        root.addView(grid, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));
        setContentView(root);

        new Thread(() -> {
            for (int i = 0; i < files.size(); i++) {
                try (InputStream in = getAssets().open("wallpapers/" + files.get(i))) {
                    BitmapFactory.Options o = new BitmapFactory.Options();
                    o.inSampleSize = 4;
                    Bitmap b = BitmapFactory.decodeStream(in, null, o);
                    int idx = i;
                    main.post(() -> {
                        thumbs[idx] = b;
                        adapter.notifyDataSetChanged();
                    });
                } catch (Exception ignored) {
                }
            }
        }).start();
    }

    private void choose(String file) {
        if (Build.VERSION.SDK_INT < 24) {
            set(file, 0);
            return;
        }
        String[] opts = {getString(R.string.wall_home), getString(R.string.wall_lock), getString(R.string.wall_both)};
        new AlertDialog.Builder(this)
                .setTitle(R.string.wall_title)
                .setItems(opts, (d, which) -> set(file, which == 0 ? WallpaperManager.FLAG_SYSTEM
                        : which == 1 ? WallpaperManager.FLAG_LOCK
                        : WallpaperManager.FLAG_SYSTEM | WallpaperManager.FLAG_LOCK))
                .setNegativeButton(R.string.close, null)
                .show();
    }

    private void set(String file, int flags) {
        new Thread(() -> {
            boolean ok;
            try (InputStream in = getAssets().open("wallpapers/" + file)) {
                WallpaperManager wm = WallpaperManager.getInstance(this);
                if (Build.VERSION.SDK_INT >= 24 && flags != 0) wm.setStream(in, null, true, flags);
                else wm.setStream(in);
                ok = true;
            } catch (Exception e) {
                ok = false;
            }
            boolean done = ok;
            main.post(() -> Toast.makeText(this, done ? R.string.wall_done : R.string.wall_failed,
                    Toast.LENGTH_SHORT).show());
        }).start();
    }

    private final class Adapter extends BaseAdapter {
        @Override public int getCount() { return files.size(); }
        @Override public Object getItem(int i) { return files.get(i); }
        @Override public long getItemId(int i) { return i; }

        @Override
        public View getView(int pos, View convert, ViewGroup parent) {
            ImageView iv = (ImageView) convert;
            if (iv == null) {
                iv = new Ui.RoundImage(WallpapersActivity.this, 22, 20f / 9f);
                iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
                iv.setBackground(Ui.rounded(WallpapersActivity.this, Ui.CARD, 22));
                iv.setLayoutParams(new AbsListView.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT));
            }
            iv.setImageBitmap(thumbs[pos]);
            return iv;
        }
    }
}
