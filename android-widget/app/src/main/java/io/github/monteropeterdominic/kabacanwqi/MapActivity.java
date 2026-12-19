package io.github.monteropeterdominic.kabacanwqi;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.RectF;
import android.net.Uri;
import android.os.Bundle;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.TreeMap;

/** The movable map: drag to pan, pinch to zoom, double-tap to reset; sediment grains flow downstream. Opened by tapping the widget. */
public class MapActivity extends Activity {
    private MapView map;
    private TextView title;
    private final TextView[] layerBtn = new TextView[Layers.SHORT.length];
    private LinearLayout weekRow;
    private TreeMap<Integer, Data> all;
    private int layer, week;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        float dp = getResources().getDisplayMetrics().density;
        all = MapWidget.weeks(this);
        layer = MapWidget.prefs(this).getInt("layer", 0);
        week = MapWidget.prefs(this).getInt("week", 0);
        if (!all.containsKey(week)) week = all.lastKey();

        FrameLayout root = new FrameLayout(this);
        map = new MapView(this);
        root.addView(map, new FrameLayout.LayoutParams(-1, -1));

        title = new TextView(this);
        title.setTextColor(getColor(R.color.on_accent)); title.setTextSize(17); title.setTypeface(android.graphics.Typeface.SERIF);
        title.setBackgroundResource(R.drawable.title_bg); title.setPadding((int) (16 * dp), (int) (8 * dp), (int) (16 * dp), (int) (8 * dp));
        FrameLayout.LayoutParams tp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START); tp.setMargins((int) (16 * dp), (int) (16 * dp), 0, 0);
        root.addView(title, tp);

        LinearLayout side = new LinearLayout(this); side.setOrientation(LinearLayout.VERTICAL);
        for (int i = 0; i < layerBtn.length; i++) {
            final int n = i;
            layerBtn[i] = pill(Layers.SHORT[i], 108, 40, dp);
            layerBtn[i].setOnClickListener(v -> { layer = n; changed(); });
            side.addView(layerBtn[i]);
        }
        TextView twin = pill("3D twin ↗", 108, 40, dp);
        twin.setOnClickListener(v -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(MapWidget.TWIN))));
        side.addView(twin);
        FrameLayout.LayoutParams sp = new FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.CENTER_VERTICAL); sp.setMargins(0, 0, (int) (14 * dp), 0);
        root.addView(side, sp);

        weekRow = new LinearLayout(this); weekRow.setOrientation(LinearLayout.HORIZONTAL); weekRow.setGravity(Gravity.CENTER_VERTICAL);
        weekRow.setBackgroundResource(R.drawable.panel); weekRow.setPadding((int) (10 * dp), (int) (4 * dp), (int) (4 * dp), (int) (4 * dp));
        FrameLayout.LayoutParams wp = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.START); wp.setMargins((int) (16 * dp), 0, 0, (int) (16 * dp));
        root.addView(weekRow, wp);

        TextView hint = new TextView(this); hint.setText("Drag to move · pinch to zoom · double-tap to reset");
        hint.setTextColor(getColor(R.color.ink)); hint.setTextSize(13); hint.setBackgroundResource(R.drawable.panel);
        hint.setPadding((int) (12 * dp), (int) (6 * dp), (int) (12 * dp), (int) (6 * dp));
        FrameLayout.LayoutParams hp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.CENTER_HORIZONTAL); hp.setMargins(0, (int) (18 * dp), 0, 0);
        root.addView(hint, hp);

        setContentView(root);
        changed();
    }

    private TextView pill(String text, int wdp, int hdp, float dp) {
        TextView t = new TextView(this); t.setText(text); t.setGravity(Gravity.CENTER); t.setTextSize(14);
        t.setTypeface(null, android.graphics.Typeface.BOLD);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams((int) (wdp * dp), (int) (hdp * dp)); lp.setMargins((int) (3 * dp), (int) (3 * dp), (int) (3 * dp), (int) (3 * dp));
        t.setLayoutParams(lp);
        t.setBackgroundResource(R.drawable.pill_off); t.setTextColor(getColor(R.color.ink));
        return t;
    }

    private void changed() {
        float dp = getResources().getDisplayMetrics().density;
        Data d = all.get(week);
        title.setText(Layers.NAME[layer] + " · week " + week + " of " + Data.WEEKS);
        for (int i = 0; i < layerBtn.length; i++) {
            boolean on = i == layer;
            layerBtn[i].setBackgroundResource(on ? R.drawable.pill_on : R.drawable.pill_off);
            layerBtn[i].setTextColor(getColor(on ? R.color.on_accent : R.color.ink));
        }
        weekRow.removeAllViews();
        TextView lab = new TextView(this); lab.setText("Week  "); lab.setTextColor(getColor(R.color.ink)); lab.setTextSize(14);
        weekRow.addView(lab);
        for (int wk : all.keySet()) {
            final int n = wk;
            TextView t = pill(String.valueOf(wk), 40, 36, dp);
            boolean on = wk == week;
            t.setBackgroundResource(on ? R.drawable.pill_on : R.drawable.pill_off);
            t.setTextColor(getColor(on ? R.color.on_accent : R.color.ink));
            t.setOnClickListener(v -> { week = n; changed(); });
            weekRow.addView(t);
        }
        map.set(d, layer);
        MapWidget.prefs(this).edit().putInt("layer", layer).putInt("week", week).apply();
        MapWidget.renderAll(this);   // the home-screen widget shows the same map
    }

    /** Draws the map with a pan/zoom view and animates the sediment. */
    static final class MapView extends View {
        private final float dp = getResources().getDisplayMetrics().density;
        private Data d; private int layer;
        private float[] view;            // {cx, cy, sc, screen x, screen y}
        private float baseSc;
        private final long start = System.nanoTime();
        private final ScaleGestureDetector scale;
        private final GestureDetector gest;

        MapView(Context c) {
            super(c);
            scale = new ScaleGestureDetector(c, new ScaleGestureDetector.SimpleOnScaleGestureListener() {
                @Override public boolean onScale(ScaleGestureDetector s) {
                    if (view == null) return true;
                    float f = s.getScaleFactor(), ns = MapRenderer.clamp(view[2] * f, baseSc * 0.8f, baseSc * 8f);
                    // keep the map point under the fingers in place
                    float mx = view[0] + (s.getFocusX() - view[3]) / view[2], my = view[1] + (s.getFocusY() - view[4]) / view[2];
                    view[2] = ns; view[0] = mx - (s.getFocusX() - view[3]) / ns; view[1] = my - (s.getFocusY() - view[4]) / ns;
                    keepInside(); return true;
                }
            });
            gest = new GestureDetector(c, new GestureDetector.SimpleOnGestureListener() {
                @Override public boolean onScroll(MotionEvent a, MotionEvent b, float dx, float dy) {
                    if (view == null) return true;
                    view[0] += dx / view[2]; view[1] += dy / view[2]; keepInside(); return true;
                }
                @Override public boolean onDoubleTap(MotionEvent e) { view = null; return true; }
                @Override public boolean onDown(MotionEvent e) { return true; }
            });
        }

        void set(Data d, int layer) { this.d = d; this.layer = layer; invalidate(); }

        private void keepInside() {
            float hw = (getWidth() / 2f) / view[2], hh = (getHeight() / 2f) / view[2];
            view[0] = MapRenderer.clamp(view[0], Math.min(hw, 50), Math.max(100 - hw, 50));
            view[1] = MapRenderer.clamp(view[1], Math.min(hh, Geo.VH / 2), Math.max(Geo.VH - hh, Geo.VH / 2));
        }

        @Override public boolean onTouchEvent(MotionEvent e) { scale.onTouchEvent(e); gest.onTouchEvent(e); invalidate(); return true; }

        @Override protected void onDraw(Canvas c) {
            if (d == null) return;
            int w = getWidth(), h = getHeight();
            float l = 16 * dp, t = 70 * dp, r = 140 * dp, b = 76 * dp;
            if (view == null) {
                float[] v0 = MapRenderer.defaultView(w, h, l, t, r, b);
                baseSc = v0[2]; view = new float[]{v0[0], v0[1], v0[2], w / 2f, h / 2f};
                view[0] -= (v0[3] - w / 2f) / v0[2]; view[1] -= (v0[4] - h / 2f) / v0[2];   // same picture, centred on the screen
            }
            RectF free = new RectF(l, t, w - r, h - b);
            MapRenderer.scene(c, w, h, dp, d, layer, view, free, false);
            float phase = ((System.nanoTime() - start) / 1e9f) * 0.9f;   // grains per second along the river
            MapRenderer.sediment(c, dp, d, view, phase, MapRenderer.place(dp, d, layer, view, free).all());
            postInvalidateOnAnimation();
        }
    }
}
