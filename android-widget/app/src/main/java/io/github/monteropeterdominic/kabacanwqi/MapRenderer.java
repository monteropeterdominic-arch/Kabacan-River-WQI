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
    static final int LAND = 0xFFEADFA3, FARM = 0xFFF1E8C2, FARM_EDGE = 0xFFF8F1DA, TREE = 0xFF3F6B3A, BLD = 0xFFB7A78C, BANK = 0xFFF5ECCF, WATER = 0xFF5C93C6,
        PILL = 0xFF283044, ON_PILL = 0xFFF6F1E6, CHIP = 0xFFFBF8EF, INK = 0xFF283044, SOFT = 0xFF5F6575, LINE = 0xFFD6C8A6, MUD = 0xFF8A5A2B;
    static final float GRAIN_STEP = 1.1f;   // map units between sediment grains

    private static Path[] riverPaths, tribPaths, farmPaths;
    private static Path treePath, bldPath;
    private static float[] riverLen;
    private static PathMeasure[] riverPm;

    /** The default view: all 3 stations framed in the free area (l, t, r, b are the px taken by floating controls). */
    static float[] defaultView(int w, int h, float l, float t, float r, float b) {
        float sl = Math.max(l, r), st = Math.max(t, b);   // symmetric, so a centre crop keeps the stations in view
        float iw = Math.max(1, w - 2 * sl), ih = Math.max(1, h - 2 * st);
        float sc = Math.min(iw / Geo.SPAN_X, ih / Geo.SPAN_Y);
        sc = Math.max(sc, Math.max(w / 100f, h / Geo.VH));   // never zoomed out past the edge of the data
        return new float[]{Geo.CX, Geo.CY, sc, w / 2f, h / 2f};
    }

    /** Where the labels and landmark pills go, so that none overlap each other, a column or the controls. */
    static final class Labels {
        final RectF[] chip = new RectF[3]; final String[] t1 = new String[3], t2 = new String[3];
        final java.util.ArrayList<RectF> pill = new java.util.ArrayList<>(); final java.util.ArrayList<String> pillText = new java.util.ArrayList<>();
        final float[] sx = new float[3], sy = new float[3], topY = new float[3]; float cw; boolean big, two;
        java.util.List<RectF> all() { java.util.ArrayList<RectF> a = new java.util.ArrayList<>(pill); for (RectF r : chip) if (r != null) a.add(r); return a; }
    }

    static Labels place(float dp, Data d, int layer, float[] view, RectF free) {
        Labels L = new Labels();
        float sc = view[2], gx = view[3] - view[0] * sc, gy = view[4] - view[1] * sc;
        L.big = free.width() >= 230 * dp; L.two = L.big && free.height() >= 150 * dp;
        double vmax = 0; for (Data.St s : d.st) vmax = Math.max(vmax, safe(Layers.value(layer, s)));
        vmax = vmax > 0 ? vmax * 1.05 : 1;
        float colH = Math.min(free.height() * 0.28f, 80 * dp); L.cw = (L.big ? 12 : 9) * dp;
        java.util.ArrayList<RectF> taken = new java.util.ArrayList<>();
        for (int i = 0; i < 3; i++) {
            L.sx[i] = gx + Geo.XY[i][0] * sc; L.sy[i] = gy + Geo.XY[i][1] * sc;
            L.topY[i] = L.sy[i] - (float) ((L.big ? 12 : 8) * dp + colH * safe(Layers.value(layer, d.st[i])) / vmax);
            taken.add(new RectF(L.sx[i] - L.cw, L.topY[i] - L.cw, L.sx[i] + L.cw, L.sy[i] + L.cw));   // the column itself
        }
        Paint b = new Paint(); b.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); b.setTextSize(14 * dp);
        Paint m = new Paint(); m.setTextSize(12 * dp);
        for (int i : new int[]{1, 2, 0}) {   // the intake first
            L.t1[i] = (free.width() >= 170 * dp ? Geo.STN[i] + " · " : "") + Layers.fmt(layer, Layers.value(layer, d.st[i]));
            L.t2[i] = L.two ? Layers.word(layer, d.st[i]) : null;
            float w = Math.max(b.measureText(L.t1[i]) + 16 * dp, L.t2[i] == null ? 0 : m.measureText(L.t2[i])) + 18 * dp, h = (L.two ? 40 : 24) * dp;
            float x = L.sx[i], top = L.topY[i], gap = L.cw + 4 * dp;
            float[][] cand = {{x + gap, top - 4 * dp}, {x - gap - w, top - 4 * dp}, {x - w / 2, top - h - 6 * dp},
                              {x + gap, L.sy[i] - h / 2}, {x - gap - w, L.sy[i] - h / 2}, {x - w / 2, L.sy[i] + gap}};
            RectF best = null; float bestHit = Float.MAX_VALUE;
            for (float[] c : cand) {
                RectF r = new RectF(clamp(c[0], free.left, free.right - w), clamp(c[1], free.top, free.bottom - h), 0, 0);
                r.right = r.left + w; r.bottom = r.top + h;
                float hit = overlap(r, taken, 4 * dp);
                if (hit < bestHit) { bestHit = hit; best = r; }
                if (hit == 0) break;
            }
            L.chip[i] = best; taken.add(best);
        }
        if (L.two) {
            Paint t = new Paint(); t.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); t.setTextSize(12 * dp);
            for (int i = 0; i < 3; i++) {
                String n = free.width() >= 440 * dp ? Geo.PIN_FULL[i] : Geo.PIN_NAME[i];
                float pw = t.measureText(n) + 20 * dp, ph = 24 * dp, px = gx + Geo.PIN_XY[i][0] * sc, py = gy + Geo.PIN_XY[i][1] * sc;
                if (px < free.left - pw || px > free.right + pw || py < free.top - ph || py > free.bottom + ph) continue;   // far off the view
                RectF pick = null;
                for (float dy : new float[]{0, -1.2f, 1.2f, -2.4f, 2.4f}) {
                    RectF r = new RectF(clamp(px - pw / 2, free.left, free.right - pw), clamp(py - ph / 2 + dy * ph, free.top, free.bottom - ph), 0, 0);
                    r.right = r.left + pw; r.bottom = r.top + ph;
                    if (overlap(r, taken, 4 * dp) == 0) { pick = r; break; }
                }
                if (pick == null) continue;   // no free spot: leave this pill out rather than cover a label
                L.pill.add(pick); L.pillText.add(n); taken.add(pick);
            }
        }
        return L;
    }

    private static float overlap(RectF r, java.util.List<RectF> taken, float pad) {
        float sum = 0;
        for (RectF o : taken) {
            float w = Math.min(r.right + pad, o.right) - Math.max(r.left - pad, o.left), h = Math.min(r.bottom + pad, o.bottom) - Math.max(r.top - pad, o.top);
            if (w > 0 && h > 0) sum += w * h;
        }
        return sum;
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
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.6f * dp / sc); p.setColor(FARM_EDGE); for (Path f : farmPaths) c.drawPath(f, p); p.setStyle(Paint.Style.FILL);
        p.setColor(BLD); c.drawPath(bldPath, p);
        p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.ROUND); p.setStrokeJoin(Paint.Join.ROUND);
        for (int i = 0; i < tribPaths.length; i++) {
            p.setColor(BANK); p.setStrokeWidth((2.2f + Geo.TRIB_ORDER[i]) * dp / sc); c.drawPath(tribPaths[i], p);
            p.setColor(0xFF7FAAD2); p.setStrokeWidth((0.8f + 0.5f * Geo.TRIB_ORDER[i]) * dp / sc); c.drawPath(tribPaths[i], p);
        }
        boolean big = free.width() >= 230 * dp;
        for (Path rp : riverPaths) { p.setColor(BANK); p.setStrokeWidth((big ? 10 : 7) * dp / sc); c.drawPath(rp, p); }
        for (Path rp : riverPaths) { p.setColor(WATER); p.setStrokeWidth((big ? 5 : 3.5f) * dp / sc); c.drawPath(rp, p); }
        p.setStyle(Paint.Style.FILL); p.setColor(TREE); c.drawPath(treePath, p);
        c.restore();

        // station columns, as high as the value, then labels and pills where place() put them
        Labels L = place(dp, d, layer, view, free);
        float cw = L.cw;
        for (int i = 0; i < 3; i++) {
            float x = L.sx[i], y = L.sy[i];
            int col = colorOf(layer, d.st[i]);
            p.setShader(null); p.setColor(0x33283044); c.drawOval(new RectF(x - cw * 1.1f, y - cw * 0.4f, x + cw * 1.1f, y + cw * 0.4f), p);
            p.setShader(new LinearGradient(x - cw / 2, 0, x + cw / 2, 0, new int[]{shade(col, 0.78f), col, shade(col, 1.12f), shade(col, 0.70f)}, new float[]{0f, 0.35f, 0.6f, 1f}, Shader.TileMode.CLAMP));
            c.drawRect(new RectF(x - cw / 2, L.topY[i], x + cw / 2, y), p);
            c.drawOval(new RectF(x - cw / 2, y - cw * 0.3f, x + cw / 2, y + cw * 0.3f), p);
            p.setShader(null); p.setColor(shade(col, 1.18f)); c.drawOval(new RectF(x - cw / 2, L.topY[i] - cw * 0.3f, x + cw / 2, L.topY[i] + cw * 0.3f), p);
        }
        Paint t = new Paint(Paint.ANTI_ALIAS_FLAG); t.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); t.setTextSize(12 * dp); t.setColor(ON_PILL);
        for (int i = 0; i < L.pill.size(); i++) {
            RectF r = L.pill.get(i); float ph = r.height();
            p.setColor(PILL); c.drawRoundRect(r, ph / 2, ph / 2, p);
            p.setColor(0xFFD3BC8E); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.2f * dp); c.drawRoundRect(r, ph / 2, ph / 2, p); p.setStyle(Paint.Style.FILL);
            c.drawText(L.pillText.get(i), r.left + 10 * dp, r.centerY() + 4.5f * dp, t);
        }
        Paint b = new Paint(Paint.ANTI_ALIAS_FLAG); b.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); b.setTextSize(14 * dp); b.setColor(INK);
        Paint m = new Paint(Paint.ANTI_ALIAS_FLAG); m.setTextSize(12 * dp); m.setColor(SOFT);
        for (int i = 0; i < 3; i++) {
            RectF box = L.chip[i];
            p.setColor(0x22283044); c.drawRoundRect(new RectF(box.left, box.top + 1.5f * dp, box.right, box.bottom + 1.5f * dp), 9 * dp, 9 * dp, p);   // soft shadow
            p.setColor(CHIP); c.drawRoundRect(box, 9 * dp, 9 * dp, p);
            p.setColor(LINE); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.2f * dp); c.drawRoundRect(box, 9 * dp, 9 * dp, p); p.setStyle(Paint.Style.FILL);
            float ty = L.two ? box.top + 17 * dp : box.top + 16.5f * dp;
            p.setColor(colorOf(layer, d.st[i])); c.drawCircle(box.left + 13 * dp, ty - 5 * dp, 5 * dp, p);
            c.drawText(L.t1[i], box.left + 24 * dp, ty, b);
            if (L.two) c.drawText(L.t2[i], box.left + 9 * dp, box.top + 33 * dp, m);
        }
        c.restore();
        if (roundEdge) { p.setColor(LINE); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(2f * dp); c.drawRoundRect(new RectF(dp, dp, w - dp, h - dp), 22 * dp, 22 * dp, p); }
    }

    /** Sediment grains on the river at a phase 0..1 (one grain spacing), browner where turbidity is higher. Transparent elsewhere. */
    static void sediment(Canvas c, float dp, Data d, float[] view, float phase, java.util.List<RectF> skip) {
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
                boolean hidden = false; if (skip != null) for (RectF sk : skip) if (sk.contains(x, y)) { hidden = true; break; }
                if (hidden) continue;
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
    static Bitmap grains(int w, int h, float dp, Data d, int layer, float[] view, RectF free, float phase, float f) {
        Bitmap bmp = Bitmap.createBitmap(Math.max(1, Math.round(w * f)), Math.max(1, Math.round(h * f)), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        c.scale(f, f);
        Path clip = new Path(); clip.addRoundRect(new RectF(0, 0, w, h), 22 * dp, 22 * dp, Path.Direction.CW); c.clipPath(clip);
        sediment(c, dp, d, view, phase, place(dp, d, layer, view, free).all());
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
