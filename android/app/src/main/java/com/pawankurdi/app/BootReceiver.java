package com.pawankurdi.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** After a restart, an app update, or a clock / time zone change: set the adhan alarm again. */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        Adhan.schedule(c);
    }
}
