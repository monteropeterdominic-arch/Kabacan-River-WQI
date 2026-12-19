package io.github.monteropeterdominic.kabacanwqi;

import java.util.Map;
import java.util.TreeMap;

/** Station readings of one week, from the thesis CSV on GitHub, or the built-in copy offline. */
final class Data {
    static final String SRC = "https://raw.githubusercontent.com/monteropeterdominic-arch/Kabacan-River-WQI/main/data/station_week_WQI.csv";
    static final int WEEKS = 8;

    static final class St { double wqi, turb, ph, dox, tds, ec; String cls; }

    int week;
    final St[] st = new St[3];   // S1, S2, S3

    /** Weeks 1 to 3 as measured (built in, so the widget works before the first download). */
    static TreeMap<Integer, Data> builtInAll() {
        TreeMap<Integer, Data> m = new TreeMap<>();
        m.put(1, of(1, make(128, "Poor", 11.7, 7.20, 5.9, 121, 238), make(128, "Poor", 11.6, 7.23, 6.0, 117, 235), make(127, "Poor", 11.8, 7.24, 6.4, 130, 255)));
        m.put(2, of(2, make(224, "Very poor", 24.6, 7.12, 6.3, 108, 220), make(288, "Very poor", 32.8, 7.18, 6.4, 122, 242), make(245, "Very poor", 27.0, 7.21, 6.2, 114, 225)));
        m.put(3, of(3, make(253, "Very poor", 28.1, 7.12, 5.8, 113, 233), make(559, "Unsuitable", 68.0, 7.25, 6.4, 116, 235), make(223, "Very poor", 23.6, 7.26, 5.2, 117, 228)));
        return m;
    }

    private static Data of(int w, St a, St b, St c) { Data d = new Data(); d.week = w; d.st[0] = a; d.st[1] = b; d.st[2] = c; return d; }

    private static St make(double wqi, String cls, double turb, double ph, double dox, double tds, double ec) {
        St s = new St(); s.wqi = wqi; s.cls = cls; s.turb = turb; s.ph = ph; s.dox = dox; s.tds = tds; s.ec = ec; return s;
    }

    /** Every week that has all 3 stations; null if the file is not the expected one. */
    static TreeMap<Integer, Data> parseAll(String csv) {
        if (csv == null) return null;
        String[] lines = csv.trim().split("\\r?\\n");
        if (lines.length < 2) return null;
        String[] h = lines[0].split(",");
        int iw = idx(h, "week"), is = idx(h, "station"), iq = idx(h, "WQI"), ic = idx(h, "WQI_class"),
            it = idx(h, "turbidity"), ip = idx(h, "pH"), io = idx(h, "DO"), id = idx(h, "TDS"), ie = idx(h, "EC");
        if (iw < 0 || is < 0 || iq < 0 || ic < 0) return null;
        TreeMap<Integer, St[]> weeks = new TreeMap<>();
        for (int i = 1; i < lines.length; i++) {
            String[] v = lines[i].split(",");
            try {
                int w = (int) Double.parseDouble(v[iw]);
                int k = "S1".equals(v[is]) ? 0 : "S2".equals(v[is]) ? 1 : "S3".equals(v[is]) ? 2 : -1;
                if (k < 0) continue;
                St s = make(Math.round(Double.parseDouble(v[iq])), v[ic], num(v, it), num(v, ip), num(v, io), num(v, id), num(v, ie));
                weeks.computeIfAbsent(w, x -> new St[3])[k] = s;
            } catch (RuntimeException e) { /* skip a broken row */ }
        }
        TreeMap<Integer, Data> out = new TreeMap<>();
        for (Map.Entry<Integer, St[]> e : weeks.entrySet()) {
            St[] a = e.getValue();
            if (a[0] != null && a[1] != null && a[2] != null) out.put(e.getKey(), of(e.getKey(), a[0], a[1], a[2]));
        }
        return out.isEmpty() ? null : out;
    }

    private static int idx(String[] h, String k) { for (int i = 0; i < h.length; i++) if (h[i].trim().equals(k)) return i; return -1; }
    private static double num(String[] v, int i) { return i < 0 || i >= v.length || v[i].isEmpty() ? Double.NaN : Double.parseDouble(v[i]); }
}
