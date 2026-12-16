package com.shev.icons;

import static org.junit.Assert.assertTrue;
import static org.robolectric.Shadows.shadowOf;

import android.app.Activity;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Rect;
import android.os.Looper;
import android.provider.MediaStore;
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
import java.io.InputStream;
import java.lang.reflect.Method;
import java.time.Duration;
import org.robolectric.shadows.ShadowPackageManager;

@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = 35, qualifiers = "w400dp-h880dp-xhdpi")
public class ScreensTest {

    private static void shot(Activity a, String name) throws Exception {
        shot(a, name, false);
    }

    private static void shot(Activity a, String name, boolean wallpaper) throws Exception {
        shadowOf(Looper.getMainLooper()).idle();
        View root = a.getWindow().getDecorView();
        int w = root.getWidth() > 0 ? root.getWidth() : 800, h = root.getHeight() > 0 ? root.getHeight() : 1760;
        root.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY));
        root.layout(0, 0, w, h);
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(b);
        if (wallpaper) {   // Shev Home is transparent over the system wallpaper
            try (InputStream in = a.getAssets().open("wallpapers/01_aurora_blue.jpg")) {
                Bitmap wp = BitmapFactory.decodeStream(in);
                canvas.drawBitmap(wp, null, new Rect(0, 0, w, h), null);
            }
        }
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

    private static final String[][] FAKE_APPS = {
            {"YouTube", "com.google.android.youtube", "com.google.android.youtube.app.honeycomb.Shell$HomeActivity"},
            {"WhatsApp", "com.whatsapp", "com.whatsapp.Main"},
            {"Instagram", "com.instagram.android", "com.instagram.mainactivity.LauncherActivity"},
            {"Telegram", "org.telegram.messenger", "org.telegram.ui.LaunchActivity"},
            {"Snapchat", "com.snapchat.android", "com.snap.mushroom.MainActivity"},
            {"TikTok", "com.zhiliaoapp.musically", "com.ss.android.ugc.aweme.splash.SplashActivity"},
            {"Facebook", "com.facebook.katana", "com.facebook.katana.LoginActivity"},
            {"Messenger", "com.facebook.orca", "com.facebook.orca.auth.StartScreenActivity"},
            {"Viber", "com.viber.voip", "com.viber.voip.WelcomeActivity"},
            {"Gallery", "com.sec.android.gallery3d", "com.samsung.android.gallery.app.activity.GalleryActivity"},
            {"Play Store", "com.android.vending", "com.android.vending.AssetBrowserActivity"},
            {"Gmail", "com.google.android.gm", "com.google.android.gm.ConversationListActivityGmail"},
            {"Maps", "com.google.android.apps.maps", "com.google.android.maps.MapsActivity"},
            {"Clock", "com.sec.android.app.clockpackage", "com.sec.android.app.clockpackage.ClockPackage"},
            {"Settings", "com.android.settings", "com.android.settings.Settings"},
            {"Phone", "com.samsung.android.dialer", "com.samsung.android.dialer.DialtactsActivity"},
            {"Messages", "com.samsung.android.messaging", "com.android.mms.ui.ConversationComposer"},
            {"Chrome", "com.android.chrome", "com.google.android.apps.chrome.Main"},
            {"Camera", "com.sec.android.app.camera", "com.sec.android.app.camera.Camera"},
            {"FIB", "iq.fib.example", "iq.fib.example.MainActivity"},
            {"Calculator", "com.sec.android.app.popupcalculator", "com.sec.android.app.popupcalculator.Calculator"},
            {"Spotify", "com.spotify.music", "com.spotify.music.MainActivity"},
            {"Netflix", "com.netflix.mediaclient", "com.netflix.mediaclient.ui.launch.UIWebViewActivity"},
            {"Discord", "com.discord", "com.discord.main.MainDefault"},
    };

    private static ResolveInfo fakeApp(ShadowPackageManager spm, String label, String pkg, String cls) {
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
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        spm.addResolveInfoForIntent(launcher, ri);
        return ri;
    }

    private static void installFakeApps() {
        ShadowPackageManager spm = shadowOf(RuntimeEnvironment.getApplication().getPackageManager());
        for (String[] a : FAKE_APPS) {
            ResolveInfo ri = fakeApp(spm, a[0], a[1], a[2]);
            if (a[0].equals("Phone")) spm.addResolveInfoForIntent(new Intent(Intent.ACTION_DIAL), ri);
            if (a[0].equals("Camera")) spm.addResolveInfoForIntent(new Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA), ri);
        }
    }

    private static Activity startHome() throws Exception {
        installFakeApps();
        Activity a = Robolectric.buildActivity(HomeActivity.class).setup().get();
        for (int k = 0; k < 40; k++) { Thread.sleep(100); shadowOf(Looper.getMainLooper()).idle(); }
        return a;
    }

    @Test
    public void home() throws Exception {
        Activity a = startHome();
        shot(a, "6_home", true);
    }

    @Test
    public void homeDrawer() throws Exception {
        Activity a = startHome();
        Method open = HomeActivity.class.getDeclaredMethod("openDrawer");
        open.setAccessible(true);
        open.invoke(a);
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofMillis(600));
        shot(a, "7_home_drawer", true);
    }

    @Test
    public void unknownAppGetsDarkPlate() {
        installFakeApps();
        ResolveInfo ri = new ResolveInfo();
        ri.activityInfo = new ActivityInfo();
        ri.activityInfo.packageName = "iq.fib.example";
        ri.activityInfo.name = "iq.fib.example.MainActivity";
        ri.activityInfo.applicationInfo = new ApplicationInfo();
        ri.activityInfo.applicationInfo.packageName = "iq.fib.example";
        assertTrue(AppIcons.forApp(RuntimeEnvironment.getApplication(), ri) instanceof android.graphics.drawable.BitmapDrawable);
        // package fallback: a launcher activity name the pack does not list still gets the brand icon
        assertTrue(IconPack.drawableFor(RuntimeEnvironment.getApplication(), "com.whatsapp", "com.whatsapp.SomethingNew") != null);
    }
}
