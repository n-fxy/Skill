package com.shev.icons;

import static org.junit.Assert.assertTrue;
import static org.robolectric.Shadows.shadowOf;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.app.AlertDialog;
import android.app.Dialog;
import android.os.Looper;
import android.view.View;
import android.widget.TextView;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;

import java.io.File;
import java.io.FileOutputStream;
import org.robolectric.shadows.ShadowBuild;
import org.robolectric.shadows.ShadowDialog;
import org.robolectric.shadows.ShadowPackageManager;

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
        Canvas canvas = new Canvas(b);
        root.draw(canvas);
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
    public void wallpapers() throws Exception {
        Activity a = Robolectric.buildActivity(WallpapersActivity.class).setup().get();
        for (int k = 0; k < 30; k++) { Thread.sleep(100); shadowOf(Looper.getMainLooper()).idle(); }
        shot(a, "5_wallpapers");
    }

    private static final String[][] FAKE_APPS = {
            {"YouTube", "com.google.android.youtube", "com.google.android.youtube.app.honeycomb.Shell$HomeActivity"},
            {"WhatsApp", "com.whatsapp", "com.whatsapp.Main"},
            {"Instagram", "com.instagram.android", "com.instagram.mainactivity.LauncherActivity"},
            {"Snapchat", "com.snapchat.android", "com.snap.mushroom.MainActivity"},
            {"FIB", "iq.fib.example", "iq.fib.example.MainActivity"},
            {"Fastpay", "iq.fastpay.example", "iq.fastpay.example.SplashActivity"},
    };

    private static void installFakeApps() {
        ShadowPackageManager spm = shadowOf(RuntimeEnvironment.getApplication().getPackageManager());
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        for (String[] a : FAKE_APPS) spm.addResolveInfoForIntent(launcher, fakeActivity(spm, a[0], a[1], a[2]));
    }

    private static ResolveInfo fakeActivity(ShadowPackageManager spm, String label, String pkg, String cls) {
        ApplicationInfo ai = new ApplicationInfo();
        ai.packageName = pkg;
        ai.name = label;
        ai.nonLocalizedLabel = label;
        ai.enabled = true;
        PackageInfo pi = new PackageInfo();
        pi.packageName = pkg;
        pi.applicationInfo = ai;
        ActivityInfo act = new ActivityInfo();
        act.packageName = pkg;
        act.name = cls;
        act.applicationInfo = ai;
        act.nonLocalizedLabel = label;
        act.exported = true;
        pi.activities = new ActivityInfo[]{act};
        spm.installPackage(pi);
        ResolveInfo ri = new ResolveInfo();
        ri.activityInfo = act;
        ri.nonLocalizedLabel = label;
        return ri;
    }

    /** A Samsung phone with One UI Home as its home screen. */
    private static void samsungPhone() {
        ShadowBuild.setManufacturer("samsung");
        ShadowPackageManager spm = shadowOf(RuntimeEnvironment.getApplication().getPackageManager());
        ResolveInfo home = fakeActivity(spm, "One UI Home", Launchers.SAMSUNG_HOME,
                "com.sec.android.app.launcher.activities.LauncherActivity");
        Intent h = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        spm.addResolveInfoForIntent(h, home);
    }

    @Test
    public void requestWithApps() throws Exception {
        installFakeApps();
        Activity a = Robolectric.buildActivity(RequestActivity.class).setup().get();
        for (int k = 0; k < 40; k++) { Thread.sleep(100); shadowOf(Looper.getMainLooper()).idle(); }
        shot(a, "4_request");
    }

    @Test
    public void samsungMain() throws Exception {
        samsungPhone();
        Activity a = Robolectric.buildActivity(MainActivity.class).setup().get();
        assertTrue(Launchers.isSamsungHome(a));
        shot(a, "6_main_samsung");
    }

    @Test
    public void samsungApplyShowsThemePark() throws Exception {
        samsungPhone();
        Activity a = Robolectric.buildActivity(MainActivity.class).setup().get();
        Launchers.showApplyDialog(a);
        shadowOf(Looper.getMainLooper()).idle();
        Dialog d = ShadowDialog.getLatestDialog();
        assertTrue(d instanceof AlertDialog && d.isShowing());
        View msg = d.findViewById(android.R.id.message);
        String text = String.valueOf(((TextView) msg).getText());
        assertTrue(text, text.contains("Theme Park") && text.contains(a.getString(R.string.app_name)));
        // the dialog's own window, drawn on its own
        View root = d.getWindow().getDecorView();
        int w = 760, h = 1500;
        root.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.AT_MOST));
        root.layout(0, 0, w, root.getMeasuredHeight());
        Bitmap b = Bitmap.createBitmap(w, root.getMeasuredHeight(), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        c.drawColor(0xFF000000);
        root.draw(c);
        File dir = new File(System.getProperty("screens.dir", "build/screens"));
        dir.mkdirs();
        try (FileOutputStream out = new FileOutputStream(new File(dir, "7_samsung_dialog.png"))) {
            b.compress(Bitmap.CompressFormat.PNG, 100, out);
        }
    }

    @Test
    public void noHomeScreenActivity() {
        // the app must never offer itself as a home screen
        Intent h = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        for (ResolveInfo ri : RuntimeEnvironment.getApplication().getPackageManager().queryIntentActivities(h, 0)) {
            assertTrue(!ri.activityInfo.packageName.equals(RuntimeEnvironment.getApplication().getPackageName()));
        }
    }
}
