package io.github.monteropeterdominic.kabacanwqi;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;

/** Draws the twin-style map: farmland, buildings, the river with its bank, trees, one column per station with a label, and landmark pills. */
final class MapRenderer {
    private static Path riverPath, treePath, bldPath;
    private static Path[] farmPaths;

    /** w, h in px; dp = px per dp. */
    static Bitmap draw(int w, int h, float dp, Data d, int layer, boolean night) {
        Bitmap bmp = Bitmap.createBitmap(Math.max(1, w), Math.max(1, h), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        float sc = Math.min(w / 100f, h / Geo.VH);
        float mw = 100 * sc, mh = Geo.VH * sc, ox = (w - mw) / 2f, oy = (h - mh) / 2f;
        int land = night ? 0xFF393528 : 0xFFEFE6BF, farm = night ? 0xFF4A4431 : 0xFFE3D38F, tree = night ? 0xFF86B374 : 0xFF4E7A44,
            bld = night ? 0xFF8E8371 : 0xFFA79A86, bank = night ? 0xFF4F4939 : 0xFFF8F2DA, water = night ? 0xFF86B5DD : 0xFF4F86B5,
            pill = night ? 0xFFE9E2D2 : 0xFF283044, onPill = night ? 0xFF283044 : 0xFFF6F1E6,
            chip = night ? 0xFF2B2433 : 0xFFFBF7EC, ink = night ? 0xFFF2EAF1 : 0xFF2E2438, soft = night ? 0xFFC4B6C9 : 0xFF5A4D63;
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);

        // ground, clipped to a rounded tile
        RectF tile = new RectF(ox, oy, ox + mw, oy + mh);
        Path clip = new Path(); clip.addRoundRect(tile, 14 * dp, 14 * dp, Path.Direction.CW);
        c.save(); c.clipPath(clip);
        p.setColor(land); c.drawRect(tile, p);
        c.save(); c.translate(ox, oy); c.scale(sc, sc);
        ensurePaths();
        p.setStyle(Paint.Style.FILL); p.setColor(farm); for (Path f : farmPaths) c.drawPath(f, p);
        p.setColor(bld); c.drawPath(bldPath, p);
        boolean roomy = mw >= 230 * dp;
        p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.ROUND); p.setStrokeJoin(Paint.Join.ROUND);
        p.setColor(bank); p.setStrokeWidth((roomy ? 9 : 6) * dp / sc); c.drawPath(riverPath, p);
        p.setColor(water); p.setStrokeWidth((roomy ? 4.5f : 3f) * dp / sc); c.drawPath(riverPath, p);
        p.setStyle(Paint.Style.FILL); p.setColor(tree); c.drawPath(treePath, p);

        // station columns, as high as the value
        double vmax = 0; for (Data.St s : d.st) vmax = Math.max(vmax, safe(Layers.value(layer, s)));
        vmax = vmax > 0 ? vmax * 1.05 : 1;
        float[] top = new float[3];
        for (int i = 0; i < 3; i++) {
            float x = Geo.XY[i][0], y = Geo.XY[i][1], cw = (roomy ? 8 : 6) * dp / sc;
            float hv = (float) Math.min(y - 3, (roomy ? 6 : 4) + (roomy ? 16 : 10) * safe(Layers.value(layer, d.st[i])) / vmax);
            top[i] = y - hv;
            p.setColor(bank); c.drawOval(new RectF(x - cw * 0.9f, y - cw * 0.35f, x + cw * 0.9f, y + cw * 0.35f), p);
            p.setColor(colorOf(layer, d.st[i], night));
            c.drawRoundRect(new RectF(x - cw / 2, y - hv, x + cw / 2, y), cw / 2, cw / 2, p);
        }
        c.restore();

        // landmark pills (large tiles only)
        Paint t = new Paint(Paint.ANTI_ALIAS_FLAG);
        if (roomy && mh >= 150 * dp) {
            t.setTextSize(11 * dp); t.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
            for (int i = 0; i < 3; i++) {
                String n = Geo.PIN_NAME[i];
                float tw = t.measureText(n), pw = tw + 18 * dp, ph = 20 * dp;
                float px = clamp(ox + Geo.PIN_XY[i][0] * sc - pw / 2, ox, ox + mw - pw);
                float py = clamp(oy + Geo.PIN_XY[i][1] * sc - ph / 2 + Geo.PIN_DY[i] * 13 * dp, oy, oy + mh - ph);
                p.setColor(pill); c.drawRoundRect(new RectF(px, py, px + pw, py + ph), ph / 2, ph / 2, p);
                t.setColor(onPill); c.drawText(n, px + 9 * dp, py + ph / 2 + 4 * dp, t);
            }
        }

        // labels beside each column top: S3 to its right, S2 and S1 to their left
        Paint b = new Paint(Paint.ANTI_ALIAS_FLAG); b.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); b.setTextSize(13 * dp); b.setColor(ink);
        Paint m = new Paint(Paint.ANTI_ALIAS_FLAG); m.setTextSize(11 * dp); m.setColor(soft);
        boolean two = roomy && mh >= 150 * dp;
        for (int i = 0; i < 3; i++) {
            String t1 = (mw >= 170 * dp ? Geo.STN[i] + " · " : "") + Layers.fmt(layer, Layers.value(layer, d.st[i]));
            String t2 = two ? Layers.word(layer, d.st[i]) : null;
            float cwid = Math.max(b.measureText(t1), t2 == null ? 0 : m.measureText(t2)) + 14 * dp, chh = (two ? 36 : 20) * dp;
            float colx = ox + Geo.XY[i][0] * sc, cy = oy + top[i] * sc;
            float cx = i == 2 ? colx + 6 * dp : colx - cwid - 6 * dp;
            cx = clamp(cx, ox, ox + mw - cwid);
            float cyy = clamp(cy - 2 * dp, oy, oy + mh - chh);
            p.setColor(chip); c.drawRoundRect(new RectF(cx, cyy, cx + cwid, cyy + chh), 10 * dp, 10 * dp, p);
            if (two) { c.drawText(t1, cx + 7 * dp, cyy + 16 * dp, b); c.drawText(t2, cx + 7 * dp, cyy + 30 * dp, m); }
            else c.drawText(t1, cx + 7 * dp, cyy + 14.5f * dp, b);
        }
        c.restore();
        return bmp;
    }

    static int colorOf(int layer, Data.St s, boolean night) {
        Boolean ok = Layers.ok(layer, s);
        String cls = ok == null ? s.cls : ok ? "Good" : "Unsuitable";
        switch (cls == null ? "" : cls) {
            case "Excellent": case "Good": return night ? 0xFF94C9B3 : 0xFF3D6B5A;
            case "Poor": return night ? 0xFFE9B776 : 0xFF8A5A18;
            case "Very poor": return night ? 0xFFF2A27A : 0xFFA8552A;
            case "Unsuitable": return night ? 0xFFF08FA2 : 0xFF9B2F45;
            default: return night ? 0xFFE3BCD0 : 0xFF5B3F6E;
        }
    }

    private static double safe(double v) { return Double.isNaN(v) ? 0 : Math.max(0, v); }
    private static float clamp(float v, float lo, float hi) { return Math.max(lo, Math.min(hi, v)); }

    private static synchronized void ensurePaths() {
        if (riverPath != null) return;
        riverPath = svg(Geo.RIVER);
        farmPaths = new Path[Geo.FARMS.length];
        for (int i = 0; i < Geo.FARMS.length; i++) farmPaths[i] = svg(Geo.FARMS[i]);
        treePath = new Path();
        for (int i = 0; i + 1 < Geo.TREES.length; i += 2) {
            float x = Geo.TREES[i], y = Geo.TREES[i + 1];
            treePath.moveTo(x, y - 1.3f); treePath.lineTo(x + 0.9f, y + 0.5f); treePath.lineTo(x - 0.9f, y + 0.5f); treePath.close();
        }
        bldPath = new Path();
        for (int i = 0; i + 1 < Geo.BLD.length; i += 2) bldPath.addRect(Geo.BLD[i] - 0.45f, Geo.BLD[i + 1] - 0.45f, Geo.BLD[i] + 0.45f, Geo.BLD[i + 1] + 0.45f, Path.Direction.CW);
    }

    /** Parses "M x y L x y ... Z" paths. */
    private static Path svg(String s) {
        Path path = new Path();
        String[] tok = s.replace("M", " M ").replace("L", " L ").replace("Z", " Z ").trim().split("\\s+");
        char cmd = 'M';
        for (int i = 0; i < tok.length; ) {
            String k = tok[i];
            if (k.equals("M") || k.equals("L")) { cmd = k.charAt(0); i++; continue; }
            if (k.equals("Z")) { path.close(); i++; continue; }
            if (i + 1 >= tok.length) break;
            float x = Float.parseFloat(tok[i]), y = Float.parseFloat(tok[i + 1]);
            if (cmd == 'M') { path.moveTo(x, y); cmd = 'L'; } else path.lineTo(x, y);
            i += 2;
        }
        return path;
    }

    private MapRenderer() {}
}
