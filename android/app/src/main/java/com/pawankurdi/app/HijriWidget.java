package com.pawankurdi.app;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.widget.RemoteViews;

/**
 * Today's Hijri date as a widget: real text in the phone's own font, like its clock (not drawn into a picture).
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
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.hijri_widget);
        v.setTextViewText(R.id.date, HijriLock.today(c)[HijriLock.english(c) ? 1 : 0]);
        AppWidgetManager.getInstance(c).updateAppWidget(ids, v);
    }

    private static int[] ids(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        return m == null ? new int[0] : m.getAppWidgetIds(new ComponentName(c, HijriWidget.class));
    }
}
