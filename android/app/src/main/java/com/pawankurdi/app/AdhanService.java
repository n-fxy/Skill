package com.pawankurdi.app;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

/** Plays the adhan once in the foreground, with a "stop" button in the notification. */
public class AdhanService extends Service {
    static final String ACTION_PLAY = "play";
    static final String ACTION_PREVIEW = "preview";
    static final String ACTION_STOP = "stop";
    static boolean playing;

    private MediaPlayer player;

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? ACTION_STOP : intent.getAction();
        if (ACTION_STOP.equals(action)) {
            finish();
            return START_NOT_STICKY;
        }
        boolean preview = ACTION_PREVIEW.equals(action);
        String key = preview ? null : intent.getStringExtra(Adhan.EXTRA_KEY);
        long at = intent.getLongExtra(Adhan.EXTRA_AT, System.currentTimeMillis());

        Adhan.channels(this);
        Intent stop = new Intent(this, AdhanService.class).setAction(ACTION_STOP);
        PendingIntent stopPi = PendingIntent.getService(this, 3, stop, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder b = Adhan.builder(this, Adhan.CH_ADHAN)
                .setContentTitle(preview ? "گوهداریکرنا بانگێ" : Adhan.title(key))
                .setContentText(preview ? "پاوان" : Adhan.text(key, at))
                .setOngoing(true)
                .setDeleteIntent(stopPi)
                .addAction(new Notification.Action.Builder(null, "راوەستاندن", stopPi).build());
        // the adhan's own screen (AdhanActivity): over the lock screen, turning the screen on, and from the notification
        Intent scene = new Intent(this, AdhanActivity.class).putExtra(Adhan.EXTRA_KEY, key).putExtra(Adhan.EXTRA_AT, at)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        if (!preview) {
            PendingIntent scenePi = PendingIntent.getActivity(this, 4, scene, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
            b.setContentIntent(scenePi).setFullScreenIntent(scenePi, true);
        }
        Notification n = b.build();
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(Adhan.NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        } else {
            startForeground(Adhan.NOTIF_ID, n);
        }
        ReciteService.pauseIfPlaying(this); // the adhan is not read over the Quran
        String voice = preview ? intent.getStringExtra(Adhan.EXTRA_VOICE) : Adhan.voice(Adhan.config(this));
        play(preview, Adhan.voiceResFor(voice, key), Adhan.customFile(this, voice));
        // with the app in front, the screen at once (the system shows a full-screen intent only on a locked or dark screen)
        if (!preview && playing && MainActivity.visible) {
            try { startActivity(scene); } catch (RuntimeException ignored) { }
        }
        return START_NOT_STICKY;
    }

    private void play(boolean preview, int res, java.io.File custom) {
        release();
        try {
            player = new MediaPlayer();
            player.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(preview ? AudioAttributes.USAGE_MEDIA : AudioAttributes.USAGE_ALARM)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build());
            if (custom != null) {
                player.setDataSource(custom.getAbsolutePath());
            } else {
                android.content.res.AssetFileDescriptor afd = getResources().openRawResourceFd(res);
                player.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                afd.close();
            }
            player.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK);
            player.setOnCompletionListener(mp -> finish());
            player.setOnErrorListener((mp, what, extra) -> { finish(); return true; });
            player.prepare();
            player.start();
            playing = true;
        } catch (Exception e) {
            finish();
        }
    }

    private void release() {
        if (player != null) {
            try { player.stop(); } catch (IllegalStateException ignored) { }
            player.release();
            player = null;
        }
        playing = false;
    }

    private void finish() {
        release();
        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE); else stopForeground(true);
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm != null) nm.cancel(Adhan.NOTIF_ID);
        stopSelf();
    }

    @Override
    public void onDestroy() {
        release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
