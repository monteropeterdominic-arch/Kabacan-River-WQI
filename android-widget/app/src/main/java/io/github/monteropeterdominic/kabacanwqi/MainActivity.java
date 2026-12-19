package io.github.monteropeterdominic.kabacanwqi;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.os.Build;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** A short how-to, a button to open the twin, and a refresh. The real work is the home-screen widget. */
public class MainActivity extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        float dp = getResources().getDisplayMetrics().density;
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL); l.setGravity(Gravity.CENTER); l.setPadding((int) (32 * dp), (int) (32 * dp), (int) (32 * dp), (int) (32 * dp));
        l.setBackgroundColor(getColor(R.color.ground));
        TextView h = new TextView(this); h.setText("Kabacan River WQI"); h.setTextSize(24); h.setTextColor(getColor(R.color.ink)); h.setGravity(Gravity.CENTER);
        TextView t = new TextView(this);
        t.setText("To add the map widget: pinch the home screen (or hold an empty spot), tap Widgets, find Kabacan WQI and drag the map onto the screen.\n\nThe side buttons switch the map: WQI, Turbidity, pH, DO, EC, TDS; the buttons under it pick the week. Tap the title to refresh; tap the map to open the movable map with flowing sediment.");
        t.setTextSize(16); t.setTextColor(getColor(R.color.soft)); t.setGravity(Gravity.CENTER); t.setPadding(0, (int) (16 * dp), 0, (int) (24 * dp));
        Button pin = new Button(this); pin.setText("Add widget to home screen");
        pin.setOnClickListener(x -> {
            AppWidgetManager mgr = AppWidgetManager.getInstance(this);
            boolean asked = false;
            if (Build.VERSION.SDK_INT >= 26 && mgr.isRequestPinAppWidgetSupported())
                asked = mgr.requestPinAppWidget(new ComponentName(this, MapWidget.class), null, null);
            pin.setText(asked ? "Confirm on the box that opened" : "This launcher won't let apps add widgets");
        });
        Button mapb = new Button(this); mapb.setText("Open the movable map");
        mapb.setOnClickListener(x -> startActivity(new Intent(this, MapActivity.class)));
        Button twin = new Button(this); twin.setText("Open the 3D twin");
        twin.setOnClickListener(x -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(MapWidget.TWIN))));
        Button r = new Button(this); r.setText("Refresh data now");
        r.setOnClickListener(x -> { r.setEnabled(false); new Thread(() -> { boolean ok = MapWidget.fetch(this); MapWidget.renderAll(this);
            runOnUiThread(() -> { r.setEnabled(true); r.setText(ok ? "Updated" : "Offline – using saved data"); }); }).start(); });
        l.addView(h); l.addView(t); l.addView(pin); l.addView(mapb); l.addView(twin); l.addView(r);
        setContentView(l);
    }
}
