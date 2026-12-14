package com.pawankurdi.app;

import android.content.Context;
import android.hardware.GeomagneticField;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.SystemClock;
import android.view.Display;
import android.view.Surface;

/**
 * Phone heading for the Qibla screen, relative to TRUE north.
 * Uses the fused rotation-vector sensor (or accelerometer + magnetometer when it is missing),
 * corrects for the screen rotation, and adds the local magnetic declination
 * (World Magnetic Model via GeomagneticField), which is about 5-6 degrees in Kurdistan.
 */
final class Compass implements SensorEventListener {

    interface Listener {
        /** heading in degrees from true north, magnetometer accuracy (-1 = unknown, 0..3), tilt in degrees. */
        void onHeading(float heading, int accuracy, float pitch, float roll, float declination);
    }

    private final SensorManager sm;
    private final Sensor rotation, accel, magnet;
    private final Display display;
    private final Listener listener;
    private final float[] r = new float[9], remapped = new float[9], orientation = new float[3];
    private float[] gravity, geomag;
    private float declination;
    private int accuracy = -1;
    private long lastSent;
    private boolean running;

    Compass(Context c, Display display, Listener listener) {
        sm = (SensorManager) c.getSystemService(Context.SENSOR_SERVICE);
        rotation = sm == null ? null : sm.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR);
        accel = sm == null ? null : sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        magnet = sm == null ? null : sm.getDefaultSensor(Sensor.TYPE_MAGNETIC_FIELD);
        this.display = display;
        this.listener = listener;
    }

    boolean available() {
        return sm != null && magnet != null && (rotation != null || accel != null);
    }

    boolean start(double lat, double lng) {
        if (!available()) return false;
        declination = new GeomagneticField((float) lat, (float) lng, 0f, System.currentTimeMillis()).getDeclination();
        resume();
        return true;
    }

    void resume() {
        if (!available()) return;
        stop();
        running = true;
        if (rotation != null) {
            sm.registerListener(this, rotation, SensorManager.SENSOR_DELAY_GAME);
            sm.registerListener(this, magnet, SensorManager.SENSOR_DELAY_UI); // for its accuracy (calibration) only
        } else {
            sm.registerListener(this, accel, SensorManager.SENSOR_DELAY_GAME);
            sm.registerListener(this, magnet, SensorManager.SENSOR_DELAY_GAME);
        }
    }

    void stop() {
        if (sm != null) sm.unregisterListener(this);
        running = false;
    }

    boolean isRunning() {
        return running;
    }

    @Override
    public void onSensorChanged(SensorEvent e) {
        switch (e.sensor.getType()) {
            case Sensor.TYPE_ROTATION_VECTOR:
                SensorManager.getRotationMatrixFromVector(r, e.values);
                emit();
                break;
            case Sensor.TYPE_ACCELEROMETER:
                gravity = lowPass(e.values, gravity);
                if (rotation == null && geomag != null && SensorManager.getRotationMatrix(r, null, gravity, geomag)) emit();
                break;
            case Sensor.TYPE_MAGNETIC_FIELD:
                geomag = lowPass(e.values, geomag);
                break;
            default:
        }
    }

    private static float[] lowPass(float[] in, float[] out) {
        if (out == null) return in.clone();
        for (int i = 0; i < 3; i++) out[i] = out[i] + 0.15f * (in[i] - out[i]);
        return out;
    }

    private void emit() {
        long now = SystemClock.elapsedRealtime();
        if (now - lastSent < 50) return; // about 20 updates a second is plenty
        lastSent = now;
        int rot = display == null ? Surface.ROTATION_0 : display.getRotation();
        switch (rot) {
            case Surface.ROTATION_90:
                SensorManager.remapCoordinateSystem(r, SensorManager.AXIS_Y, SensorManager.AXIS_MINUS_X, remapped);
                break;
            case Surface.ROTATION_180:
                SensorManager.remapCoordinateSystem(r, SensorManager.AXIS_MINUS_X, SensorManager.AXIS_MINUS_Y, remapped);
                break;
            case Surface.ROTATION_270:
                SensorManager.remapCoordinateSystem(r, SensorManager.AXIS_MINUS_Y, SensorManager.AXIS_X, remapped);
                break;
            default:
                System.arraycopy(r, 0, remapped, 0, 9);
        }
        SensorManager.getOrientation(remapped, orientation);
        float azimuth = (float) Math.toDegrees(orientation[0]);
        float heading = (azimuth + declination + 720f) % 360f;
        listener.onHeading(heading, accuracy, (float) Math.toDegrees(orientation[1]),
                (float) Math.toDegrees(orientation[2]), declination);
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int acc) {
        if (sensor.getType() == Sensor.TYPE_MAGNETIC_FIELD) accuracy = acc;
    }
}
