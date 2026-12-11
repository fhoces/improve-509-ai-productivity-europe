"""Execution test of 03_weights.py and 04_gain.py on made-up files (no real data).

Writes made-up inputs (first line "MADE UP, FOR EXECUTION ONLY") to test/madeup/, runs the scripts on them with
their outputs in a temporary folder that is deleted afterwards, and writes only "passed" or "failed" per check to
test/RESULT.txt. No number from the made-up files is printed or kept anywhere else.

Run: python3 test/run_test.py
"""
import importlib, os, shutil, subprocess, sys, tempfile
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CODE = os.path.join(ROOT, "code")
MU = os.path.join(HERE, "madeup")
TAG = "MADE UP, FOR EXECUTION ONLY\n"
sys.path.insert(0, CODE)


def write(name, df):
    p = os.path.join(MU, name)
    with open(p, "w") as f:
        f.write(TAG)
        df.to_csv(f, index=False)
    return p


def run(args):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True, cwd=ROOT)
    return r.returncode == 0, r


def main():
    os.makedirs(MU, exist_ok=True)
    tmp = tempfile.mkdtemp()
    results = []
    try:
        geos, secs, occs = ["AA", "BB", "CC"], ["C", "J"], ["111", "222", "333", "444"]
        # hours: 3-digit occupations; occupation 444 only in section J
        hrs = {("C", "111"): 10, ("C", "222"): 30, ("C", "333"): 40, ("C", "444"): 0,
               ("J", "111"): 25, ("J", "222"): 5, ("J", "333"): 10, ("J", "444"): 20}
        hours = pd.DataFrame([(g, s, o, hrs[(s, o)]) for g in geos for s in secs for o in occs],
                             columns=["geo", "nace_r2", "isco", "hours"])
        # wages at 2 digits (3-digit hours must take the 2-digit wage)
        wg = {"11": 40.0, "22": 20.0, "33": 10.0, "44": 30.0}
        wages = pd.DataFrame([(g, k, v) for g in geos for k, v in wg.items()], columns=["geo", "isco", "wage"])
        # planted exposure: occupation 111 fully exposed, the others not
        expo = pd.DataFrame([("planted", 3, o, 1.0 if o == "111" else 0.0, 1) for o in occs],
                            columns=["measure", "digits", "isco", "value", "n_below"])
        va = {"C": 300.0, "J": 100.0}
        ls = {"C": 0.5, "J": 0.6}
        na = pd.DataFrame([(g, s, va[s], ls[s] * va[s], ls[s]) for g in geos for s in secs],
                          columns=["geo", "nace_r2", "B1G", "D1", "ls"])
        ph, pw, pe, pn = (write("hours.csv", hours), write("wages.csv", wages), write("exposure.csv", expo),
                          write("national_accounts.csv", na))
        ie = os.path.join(tmp, "ind.csv")
        ok1, r = run([os.path.join(CODE, "03_weights.py"), "--hours", ph, "--wages", pw, "--exposure", pe,
                      "--out", ie])
        results.append(("03_weights.py finishes on made-up files", ok1))

        def gain(adopt, extra=(), name="g"):
            ok, r = run([os.path.join(CODE, "04_gain.py"), "--exposure", ie, "--measure", "planted",
                         "--adoption", adopt, "--na", pn, "--name", name, "--outdir", tmp] + list(extra))
            return ok, (pd.read_csv(os.path.join(tmp, f"gains_{name}.csv")) if ok else None)

        ok2, g20 = gain("uniform:20", name="u20")
        results.append(("04_gain.py finishes on made-up files", ok2))
        # closed form, computed here by hand from the made-up inputs
        expect = 0.0
        for s in secs:
            wb = {o: hrs[(s, o)] * wg[o[:2]] for o in occs}
            share111 = wb["111"] / sum(wb.values())
            expect += va[s] / sum(va.values()) * ls[s] * share111 * 0.20 * 0.27
        expect *= 100
        planted = ok2 and all(abs(v - expect) < 1e-12 for v in g20.gain)
        results.append(("planted gain comes back exactly (one occupation fully exposed, others zero)", planted))
        ok3, g40 = gain("uniform:40", name="u40")
        results.append(("doubling uniform adoption doubles the gain",
                        ok3 and all(abs(b - 2 * a) < 1e-12 for a, b in zip(g20.gain, g40.gain))))
        ok4, gva = gain("uniform:20", ["--europe", "va"], name="u20va")
        mod = importlib.import_module("04_gain")
        res = g20[g20.geo != "Europe"].reset_index(drop=True)
        eg = mod.europe(res, "gdp", {"AA": 1.0, "BB": 7.0, "CC": 3.0})
        e_simple = float(g20[g20.geo == "Europe"].gain.iloc[0])
        same = ok4 and abs(float(gva[gva.geo == "Europe"].gain.iloc[0]) - e_simple) < 1e-12 \
            and abs(eg["gain"] - e_simple) < 1e-12
        results.append(("Europe average switch (simple, value added, GDP) changes nothing when countries are equal",
                        same))
        # country-section adoption file: per-section rates give the closed form with section rates
        ad = pd.DataFrame([(g, "C", 10.0, 0, 0) for g in geos] + [(g, "J", 30.0, 0, 0) for g in geos],
                          columns=["geo", "nace_r2", "shifted", "pred", "rescaled"])
        pa = write("adoption_cs.csv", ad)
        ok5, gcs = gain(pa, ["--adoption-col", "shifted"], name="cs")
        exp2 = 0.0
        for s, rate in (("C", 0.10), ("J", 0.30)):
            wb = {o: hrs[(s, o)] * wg[o[:2]] for o in occs}
            exp2 += va[s] / sum(va.values()) * ls[s] * wb["111"] / sum(wb.values()) * rate * 0.27
        results.append(("country-section adoption file gives the closed form",
                        ok5 and all(abs(v - 100 * exp2) < 1e-12 for v in gcs.gain)))
        # labour share switch: the country average equals the section value when all sections share one value
        na2 = na.copy(); na2["ls"] = 0.55; na2["D1"] = 0.55 * na2.B1G
        pn2 = write("national_accounts_equal_ls.csv", na2)
        okA, rA = run([os.path.join(CODE, "04_gain.py"), "--exposure", ie, "--measure", "planted", "--adoption",
                       "uniform:20", "--na", pn2, "--name", "lsA", "--outdir", tmp])
        okB, rB = run([os.path.join(CODE, "04_gain.py"), "--exposure", ie, "--measure", "planted", "--adoption",
                       "uniform:20", "--na", pn2, "--name", "lsB", "--outdir", tmp, "--labour-share", "country"])
        sameA = okA and okB and (pd.read_csv(os.path.join(tmp, "gains_lsA.csv")).gain -
                                 pd.read_csv(os.path.join(tmp, "gains_lsB.csv")).gain).abs().max() < 1e-12
        results.append(("labour share switch changes nothing when all sections share one labour share", sameA))
        # 1-digit hours with 1-digit wages and 1-digit exposure (the stand-in layout)
        h1 = hours.assign(isco=hours.isco.str[0]).groupby(["geo", "nace_r2", "isco"], as_index=False).hours.sum()
        w1 = pd.DataFrame([(g, k[0], v) for g in geos for k, v in wg.items()], columns=["geo", "isco", "wage"])
        e1 = pd.DataFrame([("planted", 1, o[0], 1.0 if o == "111" else 0.0, 1) for o in occs],
                          columns=["measure", "digits", "isco", "value", "n_below"])
        p1h, p1w, p1e = write("hours_1digit.csv", h1), write("wages_1digit.csv", w1), write("exposure_1digit.csv", e1)
        ie1 = os.path.join(tmp, "ind1.csv")
        ok6, _ = run([os.path.join(CODE, "03_weights.py"), "--hours", p1h, "--wages", p1w, "--exposure", p1e,
                      "--out", ie1])
        same1 = ok6 and (pd.read_csv(ie1).exposure.values - pd.read_csv(ie).exposure.values).__abs__().max() < 1e-12
        results.append(("1-digit layout gives the same industry exposure when the codes nest one to one", same1))
    finally:
        shutil.rmtree(tmp)
    with open(os.path.join(HERE, "RESULT.txt"), "w") as f:
        f.write("Execution test on made-up files (test/madeup/, first line MADE UP, FOR EXECUTION ONLY)\n")
        for name, ok in results:
            f.write(f"{'passed' if ok else 'failed'}: {name}\n")
        f.write(f"{sum(ok for _, ok in results)} of {len(results)} passed\n")
    print(open(os.path.join(HERE, "RESULT.txt")).read())


if __name__ == "__main__":
    main()
