package io.github.monteropeterdominic.kabacanwqi;

import java.util.Locale;

/** The 5 maps behind the side buttons. Limits used in the thesis (PNSDW 2017 / DAO 2016-08). */
final class Layers {
    static final String[] NAME = {"WQI", "Turbidity, NTU", "pH", "Dissolved oxygen, mg/L", "EC, µS/cm", "TDS, mg/L"};
    static final String[] SHORT = {"WQI", "Turbidity", "pH", "DO", "EC", "TDS"};
    static final String[] LIMIT = {"", "5 at most", "6.5 to 8.5", "5 or more", "900 at most", "600 at most"};

    static double value(int layer, Data.St s) {
        switch (layer) { case 1: return s.turb; case 2: return s.ph; case 3: return s.dox; case 4: return s.ec; case 5: return s.tds; default: return s.wqi; }
    }

    static String fmt(int layer, double v) {
        if (Double.isNaN(v)) return "–";
        if (layer == 2) return String.format(Locale.US, "%.2f", v);
        if (layer == 1 || layer == 3) return String.format(Locale.US, "%.1f", v);
        return String.valueOf(Math.round(v));
    }

    /** null for WQI (it uses its class), else whether the value is within its limit. */
    static Boolean ok(int layer, Data.St s) {
        switch (layer) {
            case 1: return s.turb <= 5;
            case 2: return s.ph >= 6.5 && s.ph <= 8.5;
            case 3: return s.dox >= 5;
            case 4: return s.ec <= 900;
            case 5: return s.tds <= 600;
            default: return null;
        }
    }

    static String word(int layer, Data.St s) {
        Boolean ok = ok(layer, s);
        if (ok == null) return s.cls + " · " + fmt(1, s.turb) + " NTU";
        return (ok ? "Within · " : "Over · ") + LIMIT[layer];
    }

    private Layers() {}
}
