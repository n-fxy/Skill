package com.pawankurdi.app;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.util.TypedValue;
import android.view.View;
import android.widget.RemoteViews;

/**
 * Today's Hijri date as a widget: real text (not drawn into a picture), Kurdish in Ruqaa calligraphy or English in the
 * phone's own font.
 * Samsung's lock screen takes no other apps' widgets itself; Good Lock's LockStar can put this one there.
 * HijriLock.update() fills it in and keeps its midnight update set while one is placed.
 */
public class HijriWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        final PendingResult r = goAsync();
        HijriLock.updateAsync(c, ok -> r.finish());
    }

    @Override
    public void onDisabled(Context c) {
        final PendingResult r = goAsync();
        HijriLock.updateAsync(c, ok -> r.finish()); // stops the midnight update when nothing needs it
    }

    static boolean any(Context c) {
        return ids(c).length > 0;
    }

    static void show(Context c) {
        int[] ids = ids(c);
        if (ids.length == 0) return;
        boolean en = HijriLock.english(c);
        String t = HijriLock.today(c)[en ? 1 : 0];
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.hijri_widget);
        if (en) v.setTextViewText(R.id.date_en, t);
        else {
            float size = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, 28, c.getResources().getDisplayMetrics());
            v.setImageViewBitmap(R.id.date_ku, HijriLock.ruqaaLine(c, t, size));
            v.setContentDescription(R.id.date_ku, t);
        }
        v.setViewVisibility(R.id.date_ku, en ? View.GONE : View.VISIBLE);
        v.setViewVisibility(R.id.date_en, en ? View.VISIBLE : View.GONE);
        AppWidgetManager.getInstance(c).updateAppWidget(ids, v);
    }

    private static int[] ids(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        return m == null ? new int[0] : m.getAppWidgetIds(new ComponentName(c, HijriWidget.class));
    }
}
