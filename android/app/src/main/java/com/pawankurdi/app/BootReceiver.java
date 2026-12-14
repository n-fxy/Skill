package com.pawankurdi.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/**
 * After a restart, an app update, a clock / time zone change, or exact alarms being allowed: set the adhan alarm
 * again, and the Hijri date on the lock screen (when chosen, and the day changed).
 */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        String a = intent.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)
                || Intent.ACTION_TIME_CHANGED.equals(a) || Intent.ACTION_TIMEZONE_CHANGED.equals(a)
                || "android.app.action.SCHEDULE_EXACT_ALARM_PERMISSION_STATE_CHANGED".equals(a)) {
            Adhan.schedule(c);
            final PendingResult r = goAsync();
            HijriLock.updateAsync(c, ok -> r.finish());
        }
    }
}
