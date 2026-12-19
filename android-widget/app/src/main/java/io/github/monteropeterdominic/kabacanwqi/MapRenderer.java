package io.github.monteropeterdominic.kabacanwqi;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PathMeasure;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;

/** Draws the twin-style map: farmland, buildings, tributaries, the river with its bank, trees, one column per station with a label,
 *  landmark pills, and sediment grains moving downstream. A view is (cx, cy) = the map point at the centre of the free area, sc = px per map unit. */
final class MapRenderer {
    // the twin's colors: pale plain, wheat crop patches, dark tree marks, a blue river with a cream bank
    static final int LAND = 0xFFF0E6B4, FARM = 0xFFE2D08A, TREE = 0xFF3F6B3A, BLD = 0xFFB4A68E, BANK = 0xFFF7EFD2, WATER = 0xFF4F86B5,
        PILL = 0xFF283044, ON_PILL = 0xFFF6F1E6, CHIP = 0xFFFBF8EF, INK = 0xFF283044, SOFT = 0xFF5F6575, LINE = 0xFFD6C8A6, MUD = 0xFF8A5A2B;
    static final float GRAIN_STEP = 1.1f;   // map units between sediment grains

    private static Path[] riverPaths, tribPaths, farmPaths;
    private static Path treePath, bldPath;
    private static float[] riverLen;
    private static PathMeasure[] riverPm;

    /** The default view: all 3 stations framed in the free area (l, t, r, b are the px taken by floating controls). */
    static float[] defaultView(int w, int h, float l, float t, float r, float b) {
        float iw = Math.max(1, w - l - r), ih = Math.max(1, h - t - b);
        float sc = Math.min(iw / Geo.SPAN_X, ih / Geo.SPAN_Y);
        sc = Math.max(sc, Math.max(w / 100f, h / Geo.VH));   // never zoomed out past the edge of the data
        return new float[]{Geo.CX, Geo.CY, sc, l + iw / 2f, t + ih / 2f};
    }

    /** Whole map with labels. view = {cx, cy, sc, screen x of cx, screen y of cy}; free = area the labels must stay in. */
    static void scene(Canvas c, int w, int h, float dp, Data d, int layer, float[] view, RectF free, boolean roundEdge) {
        ensurePaths();
        float sc = view[2], gx = view[3] - view[0] * sc, gy = view[4] - view[1] * sc;
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        RectF tile = new RectF(0, 0, w, h);
        c.save();
        if (roundEdge) { Path clip = new Path(); clip.addRoundRect(tile, 22 * dp, 22 * dp, Path.Direction.CW); c.clipPath(clip); }
        p.setColor(LAND); c.drawRect(tile, p);
        c.save(); c.translate(gx, gy); c.scale(sc, sc);
        p.setStyle(Paint.Style.FILL); p.setColor(FARM); for (Path f : farmPaths) c.drawPath(f, p);
        p.setColor(BLD); c.drawPath(bldPath, p);
        p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.ROUND); p.setStrokeJoin(Paint.Join.ROUND);
        for (int i = 0; i < tribPaths.length; i++) {
            p.setColor(BANK); p.setStrokeWidth((2.2f + Geo.TRIB_ORDER[i]) * dp / sc); c.drawPath(tribPaths[i], p);
            p.setColor(0xFF6E9CC4); p.setStrokeWidth((0.8f + 0.5f * Geo.TRIB_ORDER[i]) * dp / sc); c.drawPath(tribPaths[i], p);
        }
        boolean big = free.width() >= 230 * dp;
        for (Path rp : riverPaths) { p.setColor(BANK); p.setStrokeWidth((big ? 10 : 7) * dp / sc); c.drawPath(rp, p); }
        for (Path rp : riverPaths) { p.setColor(WATER); p.setStrokeWidth((big ? 5 : 3.5f) * dp / sc); c.drawPath(rp, p); }
        p.setStyle(Paint.Style.FILL); p.setColor(TREE); c.drawPath(treePath, p);
        c.restore();

        // station columns, as high as the value (screen space)
        double vmax = 0; for (Data.St s : d.st) vmax = Math.max(vmax, safe(Layers.value(layer, s)));
        vmax = vmax > 0 ? vmax * 1.05 : 1;
        float[] topY = new float[3], sx = new float[3];
        float colH = Math.min(free.height() * 0.32f, 90 * dp), cw = (big ? 13 : 9) * dp;
        for (int i = 0; i < 3; i++) {
            float x = gx + Geo.XY[i][0] * sc, y = gy + Geo.XY[i][1] * sc;
            float hv = (float) ((big ? 14 : 8) * dp + colH * safe(Layers.value(layer, d.st[i])) / vmax);
            sx[i] = x; topY[i] = y - hv;
            int col = colorOf(layer, d.st[i]);
            p.setShader(null); p.setColor(0x33283044); c.drawOval(new RectF(x - cw * 1.1f, y - cw * 0.4f, x + cw * 1.1f, y + cw * 0.4f), p);
            p.setShader(new LinearGradient(x - cw / 2, 0, x + cw / 2, 0, new int[]{shade(col, 0.78f), col, shade(col, 1.12f), shade(col, 0.70f)}, new float[]{0f, 0.35f, 0.6f, 1f}, Shader.TileMode.CLAMP));
            c.drawRect(new RectF(x - cw / 2, y - hv, x + cw / 2, y), p);
            c.drawOval(new RectF(x - cw / 2, y - cw * 0.3f, x + cw / 2, y + cw * 0.3f), p);
            p.setShader(null); p.setColor(shade(col, 1.18f)); c.drawOval(new RectF(x - cw / 2, y - hv - cw * 0.3f, x + cw / 2, y - hv + cw * 0.3f), p);
        }

        // landmark pills
        Paint t = new Paint(Paint.ANTI_ALIAS_FLAG); t.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); t.setTextSize(12 * dp);
        if (big && free.height() >= 150 * dp) {
            for (int i = 0; i < 3; i++) {
                String n = free.width() >= 420 * dp ? Geo.PIN_FULL[i] : Geo.PIN_NAME[i];
                float pw = t.measureText(n) + 20 * dp, ph = 24 * dp;
                float px = gx + Geo.PIN_XY[i][0] * sc - pw / 2, py = gy + Geo.PIN_XY[i][1] * sc - ph / 2 + Geo.PIN_DY[i] * 14 * dp;
                if (px + pw < free.left || px > free.right || py + ph < free.top || py > free.bottom) continue;   // off screen
                px = clamp(px, free.left, free.right - pw); py = clamp(py, free.top, free.bottom - ph);
                RectF r = new RectF(px, py, px + pw, py + ph);
                p.setColor(PILL); c.drawRoundRect(r, ph / 2, ph / 2, p);
                p.setColor(LINE); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1 * dp); c.drawRoundRect(r, ph / 2, ph / 2, p); p.setStyle(Paint.Style.FILL);
                t.setColor(ON_PILL); c.drawText(n, px + 10 * dp, py + ph / 2 + 4.5f * dp, t);
            }
        }

        // labels beside each column top: S3 to its right, S2 and S1 to their left
        Paint b = new Paint(Paint.ANTI_ALIAS_FLAG); b.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); b.setTextSize(14 * dp); b.setColor(INK);
        Paint m = new Paint(Paint.ANTI_ALIAS_FLAG); m.setTextSize(12 * dp); m.setColor(SOFT);
        boolean two = big && free.height() >= 150 * dp;
        for (int i = 0; i < 3; i++) {
            String t1 = (free.width() >= 170 * dp ? Geo.STN[i] + " · " : "") + Layers.fmt(layer, Layers.value(layer, d.st[i]));
            String t2 = two ? Layers.word(layer, d.st[i]) : null;
            float cwid = Math.max(b.measureText(t1) + 16 * dp, t2 == null ? 0 : m.measureText(t2)) + 18 * dp, chh = (two ? 40 : 24) * dp;
            float cx = i == 2 ? sx[i] + cw : sx[i] - cwid - cw;
            if (cx + cwid < free.left || cx > free.right) continue;
            cx = clamp(cx, free.left, free.right - cwid);
            float cyy = clamp(topY[i] - 4 * dp, free.top, free.bottom - chh);
            RectF box = new RectF(cx, cyy, cx + cwid, cyy + chh);
            p.setColor(CHIP); c.drawRoundRect(box, 9 * dp, 9 * dp, p);
            p.setColor(LINE); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.2f * dp); c.drawRoundRect(box, 9 * dp, 9 * dp, p); p.setStyle(Paint.Style.FILL);
            float ty = two ? cyy + 17 * dp : cyy + 16.5f * dp;
            p.setColor(colorOf(layer, d.st[i])); c.drawCircle(cx + 13 * dp, ty - 5 * dp, 5 * dp, p);
            c.drawText(t1, cx + 24 * dp, ty, b);
            if (two) c.drawText(t2, cx + 9 * dp, cyy + 33 * dp, m);
        }
        c.restore();
        if (roundEdge) { p.setColor(LINE); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(2f * dp); c.drawRoundRect(new RectF(dp, dp, w - dp, h - dp), 22 * dp, 22 * dp, p); }
    }

    /** Sediment grains on the river at a phase 0..1 (one grain spacing), browner where turbidity is higher. Transparent elsewhere. */
    static void sediment(Canvas c, float dp, Data d, float[] view, float phase) {
        ensurePaths();
        float sc = view[2], gx = view[3] - view[0] * sc, gy = view[4] - view[1] * sc;
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        float[] pos = new float[2];
        float r = 2.3f * dp;
        for (int k = 0; k < riverPm.length; k++) {
            float len = riverLen[k];
            for (float s = (phase % 1f) * GRAIN_STEP; s < len; s += GRAIN_STEP) {
                riverPm[k].getPosTan(s, pos, null);
                float jitter = (float) Math.sin(s * 7.3) * 1.2f * dp;   // grains spread a little across the channel
                float x = gx + pos[0] * sc, y = gy + pos[1] * sc + jitter;
                p.setColor(mix(0xFFA9C7E0, MUD, (float) Math.min(1, turbidityAt(d, pos[0]) / 45.0)));
                c.drawCircle(x, y, r, p);
            }
        }
    }

    /** Turbidity along the river, interpolated between the stations by distance east-west. */
    static double turbidityAt(Data d, float x) {
        float x3 = Geo.XY[2][0], x2 = Geo.XY[1][0], x1 = Geo.XY[0][0];   // S3 west, S2, S1 east
        double t3 = safe(d.st[2].turb), t2 = safe(d.st[1].turb), t1 = safe(d.st[0].turb);
        if (x <= x3) return t3;
        if (x <= x2) return t3 + (t2 - t3) * (x - x3) / (x2 - x3);
        if (x <= x1) return t2 + (t1 - t2) * (x - x2) / (x1 - x2);
        return t1;
    }

    /** A whole map as a bitmap for the widget. */
    static Bitmap bitmap(int w, int h, float dp, Data d, int layer, float[] view, RectF free) {
        Bitmap bmp = Bitmap.createBitmap(Math.max(1, w), Math.max(1, h), Bitmap.Config.ARGB_8888);
        scene(new Canvas(bmp), w, h, dp, d, layer, view, free, true);
        return bmp;
    }

    /** One sediment frame, at scale f of the map bitmap (same view, scaled). */
    static Bitmap grains(int w, int h, float dp, Data d, float[] view, float phase, float f) {
        Bitmap bmp = Bitmap.createBitmap(Math.max(1, Math.round(w * f)), Math.max(1, Math.round(h * f)), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        c.scale(f, f);
        Path clip = new Path(); clip.addRoundRect(new RectF(0, 0, w, h), 22 * dp, 22 * dp, Path.Direction.CW); c.clipPath(clip);
        sediment(c, dp, d, view, phase);
        return bmp;
    }

    static int colorOf(int layer, Data.St s) {
        Boolean ok = Layers.ok(layer, s);
        String cls = ok == null ? s.cls : ok ? "Good" : "Unsuitable";
        switch (cls == null ? "" : cls) {
            case "Excellent": case "Good": return 0xFF4F9A4A;
            case "Poor": return 0xFFE8A33A;
            case "Very poor": return 0xFFD9772F;
            case "Unsuitable": return 0xFFD0453A;
            default: return 0xFF283044;
        }
    }

    private static int shade(int c, float f) {
        return Color.argb(255, Math.min(255, (int) (Color.red(c) * f)), Math.min(255, (int) (Color.green(c) * f)), Math.min(255, (int) (Color.blue(c) * f)));
    }

    private static int mix(int a, int b, float t) {
        return Color.argb(235, (int) (Color.red(a) + (Color.red(b) - Color.red(a)) * t), (int) (Color.green(a) + (Color.green(b) - Color.green(a)) * t), (int) (Color.blue(a) + (Color.blue(b) - Color.blue(a)) * t));
    }

    private static double safe(double v) { return Double.isNaN(v) ? 0 : Math.max(0, v); }
    static float clamp(float v, float lo, float hi) { return Math.max(lo, Math.min(hi, v)); }

    private static Path line(float[] a, boolean close) {
        Path p = new Path();
        for (int i = 0; i + 1 < a.length; i += 2) { if (i == 0) p.moveTo(a[0], a[1]); else p.lineTo(a[i], a[i + 1]); }
        if (close) p.close();
        return p;
    }

    private static synchronized void ensurePaths() {
        if (riverPaths != null) return;
        riverPaths = new Path[Geo.RIVER.length]; riverPm = new PathMeasure[Geo.RIVER.length]; riverLen = new float[Geo.RIVER.length];
        for (int i = 0; i < Geo.RIVER.length; i++) {
            riverPaths[i] = line(Geo.RIVER[i], false);
            riverPm[i] = new PathMeasure(riverPaths[i], false); riverLen[i] = riverPm[i].getLength();
        }
        tribPaths = new Path[Geo.TRIB.length]; for (int i = 0; i < Geo.TRIB.length; i++) tribPaths[i] = line(Geo.TRIB[i], false);
        farmPaths = new Path[Geo.FARMS.length]; for (int i = 0; i < Geo.FARMS.length; i++) farmPaths[i] = line(Geo.FARMS[i], true);
        treePath = new Path();
        for (int i = 0; i + 1 < Geo.TREES.length; i += 2) {
            float x = Geo.TREES[i], y = Geo.TREES[i + 1];
            treePath.moveTo(x, y - 0.6f); treePath.lineTo(x + 0.42f, y + 0.24f); treePath.lineTo(x - 0.42f, y + 0.24f); treePath.close();
        }
        bldPath = new Path();
        for (int i = 0; i + 1 < Geo.BLD.length; i += 2) bldPath.addRect(Geo.BLD[i] - 0.2f, Geo.BLD[i + 1] - 0.2f, Geo.BLD[i] + 0.2f, Geo.BLD[i + 1] + 0.2f, Path.Direction.CW);
    }

    private MapRenderer() {}
}
