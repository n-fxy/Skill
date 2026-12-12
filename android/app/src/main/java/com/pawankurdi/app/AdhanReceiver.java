package com.pawankurdi.app;

import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.media.AudioManager;
import android.os.Build;
import android.os.PowerManager;

import org.json.JSONObject;

/** Fires at prayer time: plays the adhan or shows a reminder, then sets the next alarm. */
public class AdhanReceiver extends BroadcastReceiver {

    @Override
    public void onReceive(Context c, Intent intent) {
        if (Adhan.ACTION_FIRE.equals(intent.getAction())) {
            // keep the phone awake until the player has started
            PowerManager pm = (PowerManager) c.getSystemService(Context.POWER_SERVICE);
            if (pm != null) {
                pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "pawan:adhan").acquire(15000L);
            }
            String key = intent.getStringExtra(Adhan.EXTRA_KEY);
            long at = intent.getLongExtra(Adhan.EXTRA_AT, System.currentTimeMillis());
            // ignore an alarm that arrives very late (phone was off); the next one is set below
            if (key != null && System.currentTimeMillis() - at < 15 * 60000L) {
                JSONObject cfg = Adhan.config(c);
                String mode = "test".equals(key) ? "adhan" : Adhan.mode(cfg, key);
                if ("adhan".equals(mode) && (Adhan.loud(cfg) || soundAllowed(c))) {
                    Intent s = new Intent(c, AdhanService.class).setAction(AdhanService.ACTION_PLAY)
                            .putExtra(Adhan.EXTRA_KEY, key).putExtra(Adhan.EXTRA_AT, at);
                    try {
                        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(s); else c.startService(s);
                    } catch (RuntimeException e) {
                        Adhan.notifyOnly(c, key, at); // the system refused to start the player
                    }
                } else if (!"off".equals(mode)) {
                    Adhan.notifyOnly(c, key, at);
                }
            }
        }
        Adhan.schedule(c);
    }

    /** False when the phone is on silent/vibrate or Do Not Disturb. */
    static boolean soundAllowed(Context c) {
        AudioManager am = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
        if (am != null && am.getRingerMode() != AudioManager.RINGER_MODE_NORMAL) return false;
        if (Build.VERSION.SDK_INT >= 23) {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null && nm.getCurrentInterruptionFilter() > NotificationManager.INTERRUPTION_FILTER_ALL) return false;
        }
        return true;
    }
}
