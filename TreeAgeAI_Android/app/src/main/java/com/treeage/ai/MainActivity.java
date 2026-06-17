package com.treeage.ai;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.webkit.*;
import android.widget.Toast;
import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class MainActivity extends Activity {
    private WebView wv;
    private ValueCallback<Uri[]> fileCb;
    private Uri camUri;
    private static final int FILE_REQ = 101;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (Build.VERSION.SDK_INT >= 21) getWindow().setStatusBarColor(0xFF0D1F14);
        wv = new WebView(this);
        setContentView(wv);
        WebSettings s = wv.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowFileAccessFromFileURLs(true);
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setGeolocationEnabled(true);
        s.setSupportZoom(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        if (Build.VERSION.SDK_INT >= 21) {
            s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        }
        wv.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String o, GeolocationPermissions.Callback c) {
                c.invoke(o, true, false);
            }
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                fileCb = cb;
                pick();
                return true;
            }
            @Override
            public boolean onConsoleMessage(ConsoleMessage m) { return true; }
        });
        wv.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                if (url != null && (url.contains("google.com/maps") || url.contains("maps.google"))) {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                    return true;
                }
                return false;
            }
            @Override
            public void onReceivedSslError(WebView view, android.webkit.SslErrorHandler handler,
                                           android.net.http.SslError error) {
                // Accepter les certificats auto-signés (HTTPS local Flask)
                handler.proceed();
            }
        });
        wv.addJavascriptInterface(new Bridge(), "AndroidBridge");
        wv.loadUrl("file:///android_asset/index.html");
    }

    void pick() {
        Intent cam = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        try {
            String ts = new SimpleDateFormat("HHmmss", Locale.getDefault()).format(new Date());
            File f = File.createTempFile("TREE_" + ts, ".jpg", getExternalFilesDir(Environment.DIRECTORY_PICTURES));
            camUri = Uri.fromFile(f);
            cam.putExtra(MediaStore.EXTRA_OUTPUT, camUri);
        } catch (IOException e) { /* ignore */ }
        Intent gal = new Intent(Intent.ACTION_GET_CONTENT);
        gal.setType("image/*");
        Intent ch = Intent.createChooser(gal, "Photo arbre");
        ch.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{cam});
        startActivityForResult(ch, FILE_REQ);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != FILE_REQ || fileCb == null) return;
        Uri[] u = null;
        if (res == RESULT_OK) {
            if (data == null || data.getData() == null) {
                if (camUri != null) u = new Uri[]{camUri};
            } else {
                u = new Uri[]{data.getData()};
            }
        }
        fileCb.onReceiveValue(u);
        fileCb = null;
    }

    @Override
    public void onBackPressed() {
        if (wv.canGoBack()) wv.goBack();
        else super.onBackPressed();
    }

    class Bridge {
        @JavascriptInterface
        public String getDeviceInfo() {
            return Build.MANUFACTURER + " " + Build.MODEL + " (Android " + Build.VERSION.RELEASE + ")";
        }
        @JavascriptInterface
        public String getSavedServerUrl() {
            return getSharedPreferences("treeage", MODE_PRIVATE).getString("serverUrl", "");
        }
        @JavascriptInterface
        public void saveServerUrl(final String url) {
            getSharedPreferences("treeage", MODE_PRIVATE).edit().putString("serverUrl", url).apply();
        }
        @JavascriptInterface
        public void openGoogleMaps(String lat, String lng) {
            Uri uri = Uri.parse("geo:" + lat + "," + lng + "?q=" + lat + "," + lng + "&z=16");
            Intent i = new Intent(Intent.ACTION_VIEW, uri);
            i.setPackage("com.google.android.apps.maps");
            if (i.resolveActivity(getPackageManager()) != null) {
                startActivity(i);
            } else {
                startActivity(new Intent(Intent.ACTION_VIEW,
                    Uri.parse("https://www.google.com/maps?q=" + lat + "," + lng)));
            }
        }
        @JavascriptInterface
        public void showToast(final String msg) {
            runOnUiThread(new Runnable() {
                public void run() {
                    Toast.makeText(MainActivity.this, msg, Toast.LENGTH_SHORT).show();
                }
            });
        }
        @JavascriptInterface
        public void shareResult(String text) {
            Intent s = new Intent(Intent.ACTION_SEND);
            s.setType("text/plain");
            s.putExtra(Intent.EXTRA_TEXT, text);
            startActivity(Intent.createChooser(s, "Partager TreeAge AI"));
        }
    }
}
