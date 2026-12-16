package com.shev.icons;

import static org.junit.Assert.assertTrue;
import static org.robolectric.Shadows.shadowOf;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.os.Looper;
import android.view.View;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;

import java.io.File;
import java.io.FileOutputStream;

@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = 35, qualifiers = "w400dp-h880dp-xhdpi")
public class ScreensTest {

    private static void shot(Activity a, String name) throws Exception {
        shadowOf(Looper.getMainLooper()).idle();
        View root = a.getWindow().getDecorView();
        int w = root.getWidth() > 0 ? root.getWidth() : 800, h = root.getHeight() > 0 ? root.getHeight() : 1760;
        root.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY));
        root.layout(0, 0, w, h);
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        root.draw(new Canvas(b));
        File dir = new File(System.getProperty("screens.dir", "build/screens"));
        dir.mkdirs();
        try (FileOutputStream out = new FileOutputStream(new File(dir, name + ".png"))) {
            b.compress(Bitmap.CompressFormat.PNG, 100, out);
        }
    }

    @Test
    public void packData() {
        assertTrue(IconPack.icons(RuntimeEnvironment.getApplication()).size() > 800);
        assertTrue(IconPack.components(RuntimeEnvironment.getApplication()).size() > 20000);
        assertTrue(IconPack.components(RuntimeEnvironment.getApplication())
                .contains("com.google.android.youtube/com.google.android.youtube.app.honeycomb.Shell$HomeActivity"));
    }

    @Test
    public void main() throws Exception {
        shot(Robolectric.buildActivity(MainActivity.class).setup().get(), "1_main");
    }

    @Test
    public void icons() throws Exception {
        shot(Robolectric.buildActivity(IconsActivity.class).setup().get(), "2_icons");
    }

    @Test
    public void picker() throws Exception {
        Intent i = new Intent("org.adw.launcher.icons.ACTION_PICK_ICON");
        shot(Robolectric.buildActivity(IconsActivity.class, i).setup().get(), "3_picker");
    }

    @Test
    public void request() throws Exception {
        Activity a = Robolectric.buildActivity(RequestActivity.class).setup().get();
        for (int k = 0; k < 40; k++) { Thread.sleep(100); shadowOf(Looper.getMainLooper()).idle(); }
        shot(a, "4_request");
    }

    @Test
    public void wallpapers() throws Exception {
        Activity a = Robolectric.buildActivity(WallpapersActivity.class).setup().get();
        for (int k = 0; k < 30; k++) { Thread.sleep(100); shadowOf(Looper.getMainLooper()).idle(); }
        shot(a, "5_wallpapers");
    }
}
