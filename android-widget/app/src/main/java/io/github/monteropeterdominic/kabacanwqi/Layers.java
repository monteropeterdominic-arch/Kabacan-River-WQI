package io.github.monteropeterdominic.kabacanwqi;

/** The 5 maps behind buttons 1 to 5. Limits used in the thesis (PNSDW 2017 / DAO 2016-08). */
final class Layers {
    static final String[] NAME = {"WQI", "Turbidity, NTU", "pH", "Dissolved oxygen", "TDS, mg/L"};
    static final String[] SHORT = {"WQI", "NTU", "pH", "DO", "TDS"};

    static double value(int layer, Data.St s) {
        switch (layer) { case 1: return s.turb; case 2: return s.ph; case 3: return s.dox; case 4: return s.tds; default: return s.wqi; }
    }

    static String fmt(int layer, double v) {
        if (Double.isNaN(v)) return "–";
        switch (layer) {
            case 2: return String.format(java.util.Locale.US, "%.2f", v);
            case 1: case 3: return String.format(java.util.Locale.US, "%.1f", v);
            default: return String.valueOf(Math.round(v));
        }
    }

    /** null for WQI (it uses its class), else whether the value is within its limit. */
    static Boolean ok(int layer, Data.St s) {
        switch (layer) {
            case 1: return s.turb <= 5;
            case 2: return s.ph >= 6.5 && s.ph <= 8.5;
            case 3: return s.dox >= 5;
            case 4: return s.tds <= 600;
            default: return null;
        }
    }

    static String word(int layer, Data.St s) {
        Boolean ok = ok(layer, s);
        if (ok == null) return s.cls + " · " + fmt(1, s.turb) + " NTU";
        return ok ? "Within" : "Over";
    }

    private Layers() {}
}
