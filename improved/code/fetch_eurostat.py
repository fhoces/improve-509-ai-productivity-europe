"""Fetch the public Eurostat tables (and the OECD UK national accounts) used by the build, by script (Eurostat dissemination API, JSON-stat 2.0).

Each table is saved as the raw JSON answer under inputs/eurostat/<name>.json and as a tidy CSV
(one column per dimension plus value) under inputs/eurostat/<name>.csv. Address, date and sha256 of
every raw file are appended to inputs/SOURCES.tsv.

Run: python3 code/fetch_eurostat.py [tier1|tier2|oecd|all]   (default all)
"""
import csv, datetime, hashlib, itertools, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "inputs", "eurostat")
BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

# name: (tier, table, filter string)
TABLES = {
    # adoption: share of enterprises (10+ employees) using at least one AI technology, 2023
    "ai_use_2023": (1, "isoc_eb_ain2", "indic_is=E_AI_TANY&unit=PC_ENT&size_emp=GE10&time=2023"),
    # wages (D111) and labour costs (D01) per hour, euro, 10+ employees, 2016 and 2020 (Labour Cost Survey)
    "lcs_hourly": (1, "lc_ncost_r2", "currency=EUR&unit=P_SAL_H&sizeclas=GE10&lcstruct=D111&lcstruct=D01&time=2016&time=2020"),
    # national accounts: gross value added and compensation of employees by NACE, current prices
    "va_comp": (1, "nama_10_a64", "unit=CP_MEUR&na_item=B1G&na_item=D1&time=2019&time=2023"),
    # GDP, current prices (for GDP weights of the Europe average)
    "gdp": (1, "nama_10_gdp", "unit=CP_MEUR&na_item=B1GQ&time=2019&time=2023"),
    # tier 2 stand-ins for the EU-LFS and EU-SILC microdata
    "lfs_persons_isco_nace": (2, "lfsa_eisn2", "age=Y_GE15&sex=T&unit=THS_PER&time=2019&time=2023"),
    "lfs_hours_isco": (2, "lfsa_ewhuis", "wstatus=EMP&worktime=TOTAL&age=Y_GE15&sex=T&time=2019&time=2023"),
    "ses_hourly_isco": (2, "earn_ses18_47", "indic_se=ERN&sex=T&unit=EUR&sizeclas=GE10"),
    # euro exchange rates (to put UK GDP in euro if GDP weights are used)
    "eur_rates": (1, "ert_bil_eur_a", "statinfo=AVG&currency=GBP&currency=CHF&currency=NOK&currency=ISK&time=2019&time=2023"),
}

# The UK left Eurostat's national accounts tables (nama_10_a64 has no UK value on 2026-12-10).
# The OECD publishes the same accounts by ISIC Rev.4 section (= NACE Rev.2 section), national currency.
OECD = {
    "oecd_uk_va_2019": (1, "https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE6,/"
                           "A.GBR...........?startPeriod=2019&endPeriod=2019&format=csvfilewithlabels"),
}


def tidy(d):
    dims = d["id"]
    cats = []
    for k in dims:
        idx = d["dimension"][k]["category"]["index"]
        order = sorted(idx, key=lambda c: idx[c])
        cats.append(order)
    sizes = d["size"]
    vals = d.get("value", {})
    stat = d.get("status", {})
    rows = []
    for n, combo in enumerate(itertools.product(*cats)):
        key = str(n)
        if key in vals:
            rows.append(list(combo) + [vals[key], stat.get(key, "")])
    return dims, rows


def fetch(name):
    tier, table, filt = TABLES[name]
    url = BASE + table + "?" + filt
    req = urllib.request.Request(url)  # default Python agent, no browser identity
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
    d = json.loads(raw)
    if not d.get("value"):
        raise SystemExit(f"S2: {table} answered with no values for {filt}")
    os.makedirs(OUT, exist_ok=True)
    pj = os.path.join(OUT, name + ".json")
    with open(pj, "wb") as f:
        f.write(raw)
    dims, rows = tidy(d)
    with open(os.path.join(OUT, name + ".csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(dims + ["value", "status"])
        w.writerows(rows)
    h = hashlib.sha256(raw).hexdigest()
    with open(os.path.join(ROOT, "inputs", "SOURCES.tsv"), "a") as f:
        f.write(f"eurostat/{name}.json\t{url}\t{datetime.date.today()}\t{h}\t{len(raw)}\n")
    print(f"{name}: {table} {len(rows)} values, label: {d.get('label')}, updated {d.get('updated')}")


def fetch_oecd(name):
    tier, url = OECD[name]
    # the OECD server answers 403 to Python's default agent; curl's own agent (not a browser identity) is accepted
    raw = subprocess.run(["curl", "-s", "--fail", url], capture_output=True, check=True).stdout
    if len(raw) < 1000:
        raise SystemExit(f"S2: OECD {name} answered with no data")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".csv"), "wb") as f:
        f.write(raw)
    h = hashlib.sha256(raw).hexdigest()
    with open(os.path.join(ROOT, "inputs", "SOURCES.tsv"), "a") as f:
        f.write(f"eurostat/{name}.csv\t{url}\t{datetime.date.today()}\t{h}\t{len(raw)}\n")
    print(f"{name}: {len(raw)} bytes")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, (tier, _, _) in TABLES.items():
        if which == "oecd":
            break
        if which == "all" or which == f"tier{tier}":
            fetch(name)
    for name, (tier, _) in OECD.items():
        if which in ("all", "oecd") or which == f"tier{tier}":
            fetch_oecd(name)
