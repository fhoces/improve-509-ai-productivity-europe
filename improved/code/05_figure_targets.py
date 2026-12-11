"""Targets read off the paper's vector figures (tier 2, plan action 12).

The figures of the IMF working paper (PDF pages 11, 12, 13 and 15) are vector drawings. Their tick labels are drawn as
outlines, so the values are read from the drawing commands (PyMuPDF get_drawings): the y axis is calibrated on the
tick marks, whose values are read on the rendered page; the x position of each marker is matched to the nearest x
tick, in the country order printed under the axis (read on the rendered page).

  Figure 2 (page 11): blue bars, Acemoglu (2024) baseline by country; black line = Europe, red line = US.
  Figure 3 (page 12): filled red diamonds, Eloundou et al. (2024) beta at the uniform 23 percent adoption.
  Figure 4 (page 13): blue = Acemoglu baseline, red = uniform 18 percent, green triangles = adjusted country-sector 1
                      (shifted), purple squares = adjusted country-sector 2 (rescaled); all with the baseline exposure.
  Figure 6 (page 15): bars US Acemoglu (2024), Europe baseline, Europe preferred.
  Figure 5 (page 14) is a raster image: read by 05b_figure5_raster.py.

A marker's value is the centre of its bounding box (for the triangles of Figure 4 this may sit a little off the data
point; a triangle is about 4.5 points tall, about 0.04 on that axis, so its centre is within about 0.01 of the point
if Stata centres the symbol on its bounding box; not proven).

Run: python3 code/05_figure_targets.py [path to the paper's PDF]
Out: out/figure_targets.csv (figure, series, geo, value)
"""
import os, sys
import fitz
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "inputs", "paper.pdf")   # the CESifo PDF; pass its path as the first argument

ORDER_34 = ("RO PL MT LT HU EL CZ SK IE BG IT LV NL NO HR IS Europe SE UK AT SI EE CY PT FI ES CH FR DE BE DK LU"
            .split())
ORDER_2 = [g for g in ORDER_34 if g != "Europe"]


def col(d):
    c = d.get("fill") if d["type"] == "f" else d.get("color")
    return tuple(round(x, 2) for x in c) if c else None


def ticks_y(drs, x_axis):
    """y positions of the y-axis tick marks (short black horizontal strokes ending on the axis), top to bottom."""
    ys = sorted({round(d["rect"].y0, 2) for d in drs if d["type"] == "s" and col(d) == (0.0, 0.0, 0.0)
                 and abs(d["rect"].y1 - d["rect"].y0) < 0.01 and abs(d["rect"].x1 - x_axis) < 0.2
                 and d["rect"].x1 - d["rect"].x0 < 5})
    return ys


def ticks_x(drs, y_axis):
    return sorted({round(d["rect"].x0, 2) for d in drs if d["type"] == "s" and col(d) == (0.0, 0.0, 0.0)
                   and abs(d["rect"].x1 - d["rect"].x0) < 0.01 and abs(d["rect"].y0 - y_axis) < 0.2
                   and d["rect"].y1 - d["rect"].y0 < 5})


def calib(ys, values):
    """linear map from page y to value, fitted on the tick marks (values bottom to top)."""
    ys = sorted(ys, reverse=True)  # bottom first
    assert len(ys) == len(values), (ys, values)
    import numpy as np
    b, a = np.polyfit(ys, values, 1)
    resid = max(abs(a + b * y - v) for y, v in zip(ys, values))
    return (lambda y: a + b * y), resid


def markers(drs, colour, typ, xlim, ylim):
    out = []
    for d in drs:
        if d["type"] == typ and col(d) == colour:
            r = d["rect"]
            cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
            if xlim[0] <= cx <= xlim[1] and ylim[0] <= cy <= ylim[1]:
                out.append((cx, cy))
    return out


def assign(points, xt, order, f):
    rows = {}
    for cx, cy in points:
        i = min(range(len(xt)), key=lambda k: abs(xt[k] - cx))
        assert abs(xt[i] - cx) < 2, (cx, xt[i])
        assert order[i] not in rows, ("two markers at", order[i])
        rows[order[i]] = f(cy)
    return rows


def main():
    doc = fitz.open(PDF)
    rows, notes = [], []

    # Figure 2, page 11
    drs = doc[10].get_drawings()
    yt = ticks_y(drs, 136.1)
    f, res = calib(yt, [0, .2, .4, .6, .8, 1.0])
    notes.append(f"Figure 2: {len(yt)} y ticks, calibration residual {res:.5f}")
    bars = sorted((d["rect"].x0, d["rect"].x1, d["rect"].y0) for d in drs
                  if d["type"] == "f" and col(d) == (0.1, 0.52, 1.0) and d["rect"].y1 > 337)
    assert len(bars) == 31, len(bars)
    for g, (x0, x1, y0) in zip(ORDER_2, bars):
        rows.append(("2", "baseline", g, f(y0)))
    for colour, name in [((0.0, 0.0, 0.0), "Europe line"), ((1.0, 0.0, 0.0), "US line")]:
        ln = [d["rect"] for d in drs if d["type"] == "f" and col(d) == colour and d["rect"].x0 > 136
              and d["rect"].x1 - d["rect"].x0 > 300 and 120 < d["rect"].y0 < 337]
        assert len(ln) == 1, (name, ln)
        rows.append(("2", name, "Europe" if name.startswith("Europe") else "US", f((ln[0].y0 + ln[0].y1) / 2)))

    # Figures 3 and 4, pages 12 and 13
    for page, fig, yaxis_x, xaxis_y, vals, series in [
        (12, "3", 106.5, 310.5, [0, 1, 2, 3, 4],
         [((1.0, 0.0, 0.0), "f", "eloundou_beta_u23"), ((0.0, 0.0, 1.0), "f", "baseline")]),
        (13, "4", 119.3, 515.9, [0, .5, 1.0, 1.5],
         [((0.0, 0.0, 1.0), "f", "baseline"), ((1.0, 0.0, 0.0), "f", "uniform18"),
          ((0.0, 0.38, 0.0), "f", "cs1_shifted"), ((0.5, 0.0, 0.5), "f", "cs2_rescaled")])]:
        drs = doc[page - 1].get_drawings()
        yt = ticks_y(drs, yaxis_x)
        xt = ticks_x(drs, xaxis_y)
        f, res = calib(yt, vals)
        notes.append(f"Figure {fig}: {len(yt)} y ticks, {len(xt)} x ticks, calibration residual {res:.5f}")
        assert len(xt) == 32
        for colour, typ, name in series:
            pts = markers(drs, colour, typ, (xt[0] - 3, xt[-1] + 3), (100, xaxis_y))
            got = assign(pts, xt, ORDER_34, f)
            notes.append(f"  {name}: {len(got)} points")
            for g in ORDER_34:
                if g in got:
                    rows.append((fig, name, g, got[g]))

    # Figure 6, page 15
    drs = doc[14].get_drawings()
    yt = ticks_y(drs, 119.5)
    f, res = calib(yt, [0, .5, 1.0])
    notes.append(f"Figure 6: {len(yt)} y ticks, calibration residual {res:.5f}")
    bars = sorted({(round(d["rect"].x0, 1), round(d["rect"].y0, 2)) for d in drs if d["type"] == "f"
                   and col(d) == (0.1, 0.52, 1.0) and d["rect"].y1 > 473 and d["rect"].x0 > 119.5})
    notes.append(f"  bars (x, top y): {bars}")
    for (x0, y0), name in zip(bars, ["US Acemoglu (2024)", "Europe baseline", "Europe preferred"]):
        rows.append(("6", name, "US" if name.startswith("US") else "Europe", f(y0)))

    out = pd.DataFrame(rows, columns=["figure", "series", "geo", "value"])
    out["value"] = out.value.round(4)
    p = os.path.join(ROOT, "out", "figure_targets.csv")
    out.to_csv(p, index=False)
    print("\n".join(notes))
    print(f"wrote {p}: {len(out)} rows")


if __name__ == "__main__":
    main()
