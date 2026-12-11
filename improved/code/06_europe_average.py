"""Which average makes the paper's "Europe" point (tier 2, plan action 15)?

Uses only the authors' own country points read off Figures 3 and 4 (out/figure_targets.csv), so that no error of our
stand-in data enters the choice. Candidate averages over the 31 countries: simple mean; GDP weights (2023, UK 2019);
value-added weights of the kept sections B to S (2023, UK 2019). Weights: Eurostat nama_10_gdp and nama_10_a64; the
UK from the OECD Table 6 (total and by section, 2019, GBP at the 2019 average rate), because Eurostat no longer
carries the UK (a ruling on this source is pending; the UK's weight is reported).

Run: python3 code/06_europe_average.py
Out: out/europe_average.txt
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, SAMPLE, national_accounts
import importlib
gain = importlib.import_module("04_gain")

t = pd.read_csv(os.path.join(OUT, "figure_targets.csv"))
gdp = gain.gdp_weights(set(SAMPLE))
na = national_accounts()
va = na.groupby("geo").B1G.sum().to_dict()
lines = ["Europe point of each series against candidate averages of the authors' own 31 country points",
         "(figure, series: paper's Europe point | simple mean | GDP weights | value-added weights of kept sections)"]
best = {"simple": [], "gdp": [], "va": []}
for (fig, ser), d in t[t.figure.isin([3, 4])].groupby(["figure", "series"]):
    eu = float(d[d.geo == "Europe"].value.iloc[0])
    c = d[d.geo.isin(SAMPLE)].set_index("geo").value
    assert len(c) == 31, (fig, ser, len(c))
    cand = {"simple": c.mean(),
            "gdp": np.average(c, weights=[gdp[g] for g in c.index]),
            "va": np.average(c, weights=[va[g] for g in c.index])}
    for k, v in cand.items():
        best[k].append(abs(v - eu))
    lines.append(f"Figure {fig}, {ser}: {eu:.3f} | {cand['simple']:.3f} | {cand['gdp']:.3f} | {cand['va']:.3f}")
lines.append("")
lines.append("Mean absolute gap over the series: " + ", ".join(f"{k} {np.mean(v):.4f}" for k, v in best.items()))
lines.append(f"UK share of the weights: GDP {gdp['UK'] / sum(gdp[g] for g in SAMPLE):.3f}, "
             f"value added {va['UK'] / sum(va[g] for g in SAMPLE):.3f} (UK from the OECD, ruling pending)")
open(os.path.join(OUT, "europe_average.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
