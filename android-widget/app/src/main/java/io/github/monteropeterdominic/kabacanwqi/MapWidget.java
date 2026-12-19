package io.github.monteropeterdominic.kabacanwqi;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.widget.RemoteViews;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** Home-screen widget: the twin-style map, colored by 1 of 5 measures picked with the side buttons. Works offline. */
public class MapWidget extends AppWidgetProvider {
    static final String SHOW = "io.github.monteropeterdominic.kabacanwqi.SHOW";
    static final String NEXT = "io.github.monteropeterdominic.kabacanwqi.NEXT";
    static final String WEEK = "io.github.monteropeterdominic.kabacanwqi.WEEK";
    static final String REFRESH = "io.github.monteropeterdominic.kabacanwqi.REFRESH";
    static final String TWIN = "https://monteropeterdominic-arch.github.io/Kabacan-River-WQI/";
    private static final int[] BTN = {R.id.b1, R.id.b2, R.id.b3, R.id.b4, R.id.b5, R.id.b6};
    private static final int[] WK = {R.id.w1, R.id.w2, R.id.w3, R.id.w4, R.id.w5, R.id.w6, R.id.w7, R.id.w8};

    @Override public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        renderAll(ctx);
        final PendingResult pr = goAsync();
        new Thread(() -> { try { if (fetch(ctx)) renderAll(ctx); } finally { pr.finish(); } }).start();
    }

    @Override public void onAppWidgetOptionsChanged(Context ctx, AppWidgetManager mgr, int id, Bundle o) { render(ctx, mgr, id); }

    @Override public void onReceive(Context ctx, Intent in) {
        super.onReceive(ctx, in);
        String a = in.getAction();
        SharedPreferences sp = prefs(ctx);
        if (SHOW.equals(a)) { sp.edit().putInt("layer", in.getIntExtra("n", 0)).apply(); renderAll(ctx); }
        else if (WEEK.equals(a)) { sp.edit().putInt("week", in.getIntExtra("n", 0)).apply(); renderAll(ctx); }
        else if (NEXT.equals(a)) { sp.edit().putInt("layer", (sp.getInt("layer", 0) + 1) % Layers.SHORT.length).apply(); renderAll(ctx); }
        else if (REFRESH.equals(a)) {
            final PendingResult pr = goAsync();
            new Thread(() -> { try { fetch(ctx); renderAll(ctx); } finally { pr.finish(); } }).start();
        }
    }

    static SharedPreferences prefs(Context ctx) { return ctx.getSharedPreferences("wqi", Context.MODE_PRIVATE); }

    static java.util.TreeMap<Integer, Data> weeks(Context ctx) {
        java.util.TreeMap<Integer, Data> m = Data.parseAll(prefs(ctx).getString("csv", null));
        return m != null ? m : Data.builtInAll();
    }

    /** Downloads the newest CSV; offline or on any error the saved copy stays. */
    static boolean fetch(Context ctx) {
        HttpURLConnection con = null;
        try {
            con = (HttpURLConnection) new URL(Data.SRC).openConnection();
            con.setConnectTimeout(15000); con.setReadTimeout(15000);
            if (con.getResponseCode() != 200) return false;
            try (InputStream is = con.getInputStream()) {
                ByteArrayOutputStream bo = new ByteArrayOutputStream(); byte[] buf = new byte[8192]; int n;
                while ((n = is.read(buf)) > 0) bo.write(buf, 0, n);
                String csv = bo.toString("UTF-8");
                if (Data.parseAll(csv) == null) return false;
                prefs(ctx).edit().putString("csv", csv).putLong("at", System.currentTimeMillis()).apply();
                return true;
            }
        } catch (Exception e) { return false; }
        finally { if (con != null) con.disconnect(); }
    }

    static void renderAll(Context ctx) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        for (int id : mgr.getAppWidgetIds(new ComponentName(ctx, MapWidget.class))) render(ctx, mgr, id);
    }

    static void render(Context ctx, AppWidgetManager mgr, int id) {
        Bundle o = mgr.getAppWidgetOptions(id);
        // the current orientation's size: landscape = max width x min height, portrait = min width x max height
        boolean land = ctx.getResources().getConfiguration().orientation == Configuration.ORIENTATION_LANDSCAPE;
        int wdp = o.getInt(land ? AppWidgetManager.OPTION_APPWIDGET_MAX_WIDTH : AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 300);
        int hdp = o.getInt(land ? AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT : AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT, 180);
        if (android.os.Build.VERSION.SDK_INT >= 31) {   // newer launchers list the exact sizes; take the one for this orientation
            java.util.ArrayList<android.util.SizeF> sizes = o.getParcelableArrayList(AppWidgetManager.OPTION_APPWIDGET_SIZES);
            if (sizes != null && !sizes.isEmpty()) {
                android.util.SizeF pick = sizes.get(0);
                for (android.util.SizeF s : sizes) if (land ? s.getWidth() > pick.getWidth() : s.getHeight() > pick.getHeight()) pick = s;
                wdp = Math.round(pick.getWidth()); hdp = Math.round(pick.getHeight());
            }
        }
        if (wdp <= 0) wdp = 300; if (hdp <= 0) hdp = 180;
        boolean tallSide = hdp >= 290;
        int layer = prefs(ctx).getInt("layer", 0);
        java.util.TreeMap<Integer, Data> all = weeks(ctx);
        int pick = prefs(ctx).getInt("week", 0);   // 0 = the newest week
        Data d = all.containsKey(pick) ? all.get(pick) : all.lastEntry().getValue();
        boolean night = false;   // the twin's look in both modes

        RemoteViews v = new RemoteViews(ctx.getPackageName(), tallSide ? R.layout.widget : R.layout.widget_low);
        String title = Layers.NAME[layer];
        if (wdp >= 300) title += " · week " + d.week + " of " + Data.WEEKS; else if (wdp < 220) title = Layers.SHORT[layer];
        v.setTextViewText(R.id.title, title);

        // map bitmap at the image's own size, capped so the launcher accepts it
        float density = ctx.getResources().getDisplayMetrics().density;
        float mapWdp = Math.max(120, wdp), mapHdp = Math.max(90, hdp);   // the map is the whole widget
        float k = density; if (mapWdp * mapHdp * k * k > 2_000_000f) k = (float) Math.sqrt(2_000_000f / (mapWdp * mapHdp));   // sharp, within the launcher's memory limit
        float sideW = tallSide ? 126 : 132;   // room the floating controls take, in dp: left, top (title), right (buttons), bottom (weeks)
        int pw = Math.round(mapWdp * k), ph = Math.round(mapHdp * k);
        float l = 6 * k, t = 56 * k, r = sideW * k, bt = 58 * k;
        float[] view = MapRenderer.defaultView(pw, ph, l, t, r, bt);
        android.graphics.RectF free = new android.graphics.RectF(r, t, pw - r, ph - bt);   // symmetric: a centre crop never cuts a label
        v.setImageViewBitmap(R.id.map, MapRenderer.bitmap(pw, ph, k, d, layer, view, free));
        int[] g = {R.id.g1, R.id.g2, R.id.g3, R.id.g4};
        for (int i = 0; i < g.length; i++) v.setImageViewBitmap(g[i], MapRenderer.grains(pw, ph, k, d, layer, view, free, i / (float) g.length, 0.5f));
        StringBuilder desc = new StringBuilder(Layers.NAME[layer]).append(" map: ");
        for (int i = 0; i < 3; i++) desc.append(Geo.NAME[i]).append(' ').append(Layers.fmt(layer, Layers.value(layer, d.st[i]))).append(i < 2 ? ", " : "");
        v.setContentDescription(R.id.map, desc);

        PendingIntent open = PendingIntent.getActivity(ctx, 100, new Intent(ctx, MapActivity.class), PendingIntent.FLAG_IMMUTABLE);   // the movable map
        v.setOnClickPendingIntent(R.id.map, open);
        for (int gi : new int[]{R.id.flow, R.id.g1, R.id.g2, R.id.g3, R.id.g4}) v.setOnClickPendingIntent(gi, open);
        v.setOnClickPendingIntent(R.id.title, broadcast(ctx, REFRESH, 0, 200));
        if (tallSide) {
            for (int i = 0; i < BTN.length; i++) {
                boolean on = i == layer;
                v.setInt(BTN[i], "setBackgroundResource", on ? R.drawable.pill_on : R.drawable.pill_off);
                v.setTextColor(BTN[i], ctx.getColor(on ? R.color.on_accent : R.color.ink));
                v.setContentDescription(BTN[i], Layers.NAME[i] + " map" + (on ? ", shown" : ""));
                v.setOnClickPendingIntent(BTN[i], broadcast(ctx, SHOW, i, 300 + i));
            }
        } else {
            v.setTextViewText(R.id.next, Layers.SHORT[layer] + " ▾");
            v.setTextViewText(R.id.count, (layer + 1) + "/" + Layers.SHORT.length);
            v.setContentDescription(R.id.next, "Next map, " + Layers.NAME[(layer + 1) % Layers.SHORT.length]);
            v.setOnClickPendingIntent(R.id.next, broadcast(ctx, NEXT, 0, 400));
        }
        // week buttons under the map, one for each week with data
        for (int i = 0; i < WK.length; i++) {
            int wk = i + 1;
            if (!all.containsKey(wk)) { v.setViewVisibility(WK[i], android.view.View.GONE); continue; }
            boolean on = wk == d.week;
            v.setViewVisibility(WK[i], android.view.View.VISIBLE);
            v.setInt(WK[i], "setBackgroundResource", on ? R.drawable.pill_on : R.drawable.pill_off);
            v.setTextColor(WK[i], ctx.getColor(on ? R.color.on_accent : R.color.ink));
            v.setContentDescription(WK[i], "Week " + wk + (on ? ", shown" : ""));
            v.setOnClickPendingIntent(WK[i], broadcast(ctx, WEEK, wk, 500 + i));
        }
        mgr.updateAppWidget(id, v);
    }

    private static PendingIntent broadcast(Context ctx, String action, int n, int code) {
        Intent i = new Intent(ctx, MapWidget.class).setAction(action).putExtra("n", n);
        return PendingIntent.getBroadcast(ctx, code, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }
}
