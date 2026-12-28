package com.showroom.zakho;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;

/**
 * Hands one backup file (cache/share/NAME) to the app the person shares it with,
 * such as Gmail or Google Drive. Read only; nothing else in the app is reachable.
 */
public class ShareProvider extends ContentProvider {
    static final String AUTHORITY = "com.showroom.zakho.share";

    static Uri uriFor(File f) {
        return new Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(f.getName()).build();
    }

    static File dir(android.content.Context c) {
        return new File(c.getCacheDir(), "share");
    }

    File fileFor(Uri u) {
        String name = u.getLastPathSegment();
        if (name == null || !name.matches("[A-Za-z0-9._-]{1,80}") || name.startsWith(".")) return null;
        File f = new File(dir(getContext()), name);
        return f.isFile() ? f : null;
    }

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] args, String sort) {
        File f = fileFor(uri);
        if (f == null) return null;
        String[] cols = projection != null ? projection : new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        java.util.ArrayList<String> keep = new java.util.ArrayList<>();
        java.util.ArrayList<Object> vals = new java.util.ArrayList<>();
        for (String c : cols) {
            if (OpenableColumns.DISPLAY_NAME.equals(c)) {
                keep.add(c);
                vals.add(f.getName());
            } else if (OpenableColumns.SIZE.equals(c)) {
                keep.add(c);
                vals.add(f.length());
            }
        }
        MatrixCursor m = new MatrixCursor(keep.toArray(new String[0]), 1);
        m.addRow(vals.toArray());
        return m;
    }

    @Override
    public String getType(Uri uri) {
        return "application/json";
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (mode == null || !mode.equals("r")) throw new FileNotFoundException("read only");
        File f = fileFor(uri);
        if (f == null) throw new FileNotFoundException("no such file");
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        throw new UnsupportedOperationException("read only");
    }

    @Override
    public int delete(Uri uri, String selection, String[] args) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] args) {
        return 0;
    }
}
