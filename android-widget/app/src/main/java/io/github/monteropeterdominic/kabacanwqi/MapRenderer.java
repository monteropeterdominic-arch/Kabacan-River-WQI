package io.github.monteropeterdominic.kabacanwqi;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Shader;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;

/** Draws the twin-style map: farmland, buildings, the river with its bank, trees, one column per station with a label, and landmark pills. */
final class MapRenderer {
    private static Path riverPath, treePath, bldPath;
    private static Path[] farmPaths;

    /** w, h in px; dp = px per dp. */
    static Bitmap draw(int w, int h, float dp, Data d, int layer, boolean night, float inL, float inT, float inR, float inB) {
        Bitmap bmp = Bitmap.createBitmap(Math.max(1, w), Math.max(1, h), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        // the whole picture is map; the stations and labels stay in the free area between the floating controls
        float iw = Math.max(1, w - inL - inR), ih = Math.max(1, h - inT - inB);
        float sc = Math.min(Math.max(iw / 100f, ih / Geo.VH), Math.min(iw / 88f, ih / 46f));
        float gx = inL + iw / 2f - 50 * sc, gy = inT + ih / 2f - (Geo.VH / 2f + 1) * sc;   // where map unit (0, 0) lands
        float mw = iw, mh = ih, ox = inL, oy = inT;                                        // the free area
        // the twin's colors: pale farmland plain, wheat crop patches, dark tree marks, a blue river with a cream bank
        int land = 0xFFF0E6B4, farm = 0xFFE2D08A, tree = 0xFF3F6B3A, bld = 0xFFB4A68E, bank = 0xFFF7EFD2, water = 0xFF4F86B5,
            pill = 0xFF283044, onPill = 0xFFF6F1E6, chip = 0xFFFBF8EF, ink = 0xFF283044, soft = 0xFF5F6575, line = 0xFFD6C8A6;
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);

        // ground, clipped to a rounded tile
        RectF tile = new RectF(0, 0, w, h);
        Path clip = new Path(); clip.addRoundRect(tile, 22 * dp, 22 * dp, Path.Direction.CW);
        c.save(); c.clipPath(clip);
        p.setColor(land); c.drawRect(tile, p);
        c.save(); c.translate(gx, gy); c.scale(sc, sc);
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
            float x = Geo.XY[i][0], y = Geo.XY[i][1], cw = (roomy ? 11 : 8) * dp / sc;
            float hv = (float) Math.min(y - 3, (roomy ? 6 : 4) + (roomy ? 16 : 10) * safe(Layers.value(layer, d.st[i])) / vmax);
            top[i] = y - hv;
            int col = colorOf(layer, d.st[i], night);
            p.setShader(null); p.setColor(0x33283044); c.drawOval(new RectF(x - cw * 1.1f, y - cw * 0.4f, x + cw * 1.1f, y + cw * 0.4f), p);
            p.setShader(new LinearGradient(x - cw / 2, 0, x + cw / 2, 0, new int[]{shade(col, 0.78f), col, shade(col, 1.12f), shade(col, 0.70f)}, new float[]{0f, 0.35f, 0.6f, 1f}, Shader.TileMode.CLAMP));
            c.drawRect(new RectF(x - cw / 2, y - hv, x + cw / 2, y), p);
            c.drawOval(new RectF(x - cw / 2, y - cw * 0.3f, x + cw / 2, y + cw * 0.3f), p);
            p.setShader(null); p.setColor(shade(col, 1.18f)); c.drawOval(new RectF(x - cw / 2, y - hv - cw * 0.3f, x + cw / 2, y - hv + cw * 0.3f), p);
        }
        c.restore();

        // landmark pills (large tiles only)
        Paint t = new Paint(Paint.ANTI_ALIAS_FLAG);
        if (roomy && mh >= 150 * dp) {
            t.setTextSize(11 * dp); t.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
            for (int i = 0; i < 3; i++) {
                String n = mw >= 420 * dp ? Geo.PIN_FULL[i] : Geo.PIN_NAME[i];
                float tw = t.measureText(n), pw = tw + 18 * dp, ph = 22 * dp;
                float px = clamp(gx + Geo.PIN_XY[i][0] * sc - pw / 2, ox, ox + mw - pw);
                float py = clamp(gy + Geo.PIN_XY[i][1] * sc - ph / 2 + Geo.PIN_DY[i] * 13 * dp, oy, oy + mh - ph);
                p.setColor(pill); c.drawRoundRect(new RectF(px, py, px + pw, py + ph), ph / 2, ph / 2, p);
                t.setColor(onPill); c.drawText(n, px + 9 * dp, py + ph / 2 + 4 * dp, t);
                p.setColor(line); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1 * dp); c.drawRoundRect(new RectF(px, py, px + pw, py + ph), ph / 2, ph / 2, p); p.setStyle(Paint.Style.FILL);
            }
        }

        // labels beside each column top: S3 to its right, S2 and S1 to their left
        Paint b = new Paint(Paint.ANTI_ALIAS_FLAG); b.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD)); b.setTextSize(13 * dp); b.setColor(ink);
        Paint m = new Paint(Paint.ANTI_ALIAS_FLAG); m.setTextSize(11 * dp); m.setColor(soft);
        boolean two = roomy && mh >= 150 * dp;
        for (int i = 0; i < 3; i++) {
            String t1 = (mw >= 170 * dp ? Geo.STN[i] + " · " : "") + Layers.fmt(layer, Layers.value(layer, d.st[i]));
            String t2 = two ? Layers.word(layer, d.st[i]) : null;
            float cwid = Math.max(b.measureText(t1) + 14 * dp, t2 == null ? 0 : m.measureText(t2)) + 16 * dp, chh = (two ? 36 : 20) * dp;
            float colx = gx + Geo.XY[i][0] * sc, cy = gy + top[i] * sc;
            float cx = i == 2 ? colx + 6 * dp : colx - cwid - 6 * dp;
            cx = clamp(cx, ox, ox + mw - cwid);
            float cyy = clamp(cy - 2 * dp, oy, oy + mh - chh);
            RectF box = new RectF(cx, cyy, cx + cwid, cyy + chh);
            p.setColor(chip); c.drawRoundRect(box, 8 * dp, 8 * dp, p);
            p.setColor(line); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.2f * dp); c.drawRoundRect(box, 8 * dp, 8 * dp, p); p.setStyle(Paint.Style.FILL);
            float ty = two ? cyy + 16 * dp : cyy + 14.5f * dp;
            p.setColor(colorOf(layer, d.st[i], night)); c.drawCircle(cx + 12 * dp, ty - 4.5f * dp, 4.5f * dp, p);
            c.drawText(t1, cx + 22 * dp, ty, b);
            if (two) c.drawText(t2, cx + 8 * dp, cyy + 30 * dp, m);
        }
        c.restore();
        p.setColor(line); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(2f * dp); c.drawRoundRect(new RectF(dp, dp, w - dp, h - dp), 22 * dp, 22 * dp, p); p.setStyle(Paint.Style.FILL);
        return bmp;
    }

    static int colorOf(int layer, Data.St s, boolean night) {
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
        int r = Math.min(255, (int) (Color.red(c) * f)), g = Math.min(255, (int) (Color.green(c) * f)), b = Math.min(255, (int) (Color.blue(c) * f));
        return Color.argb(255, r, g, b);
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
