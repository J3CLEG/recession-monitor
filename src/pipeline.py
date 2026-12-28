"""Recession Monitor data pipeline.

Usage: python3 -I src/pipeline.py <raw_dir> <data_dir> [--fetch]

Pulls official series (BLS, BEA, Census, Fed, Dept. of Labor) through the FRED
mirror, then computes for every series: latest reading, year-over-year change,
and a quarter-to-date comparison. Builds the derived "hidden slack" measures,
the state Sahm-rule map, the payroll revision history (ALFRED vintages) and the
signal board with its back-history. Writes <data_dir>/data.json.

Standard library only, so it runs unchanged in GitHub Actions.
"""
import csv, io, json, math, os, sys, time, datetime, re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalog import S, STATES

RAW, OUT = sys.argv[1], sys.argv[2]
FETCH = "--fetch" in sys.argv
os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)
START = "2006-01"          # first month kept for charts
UA = {"User-Agent": "recession-monitor (github.com/J3CLEG)"}


# ---------------------------------------------------------------- fetch
def get(url, tries=4):
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa
            err = e; time.sleep(2 + 3 * i)
    raise SystemExit(f"fetch failed: {url}: {err}")


def fetch_group(ids):
    txt = get("https://fred.stlouisfed.org/graph/fredgraph.csv?cosd=2000-01-01&id=" + ",".join(ids))
    rows = [ln.split(",") for ln in txt.splitlines() if ln.strip()]
    head = rows[0] if rows else []
    if len(head) != len(ids) + 1 or head[0] != "observation_date":
        if len(ids) > 1:      # mixed frequencies come back as a zip; fall back to one at a time
            for sid in ids: fetch_group([sid])
            return
        raise SystemExit(f"unexpected FRED response for {ids}: {txt[:120]!r}")
    for j, sid in enumerate(ids, start=1):
        with open(f"{RAW}/{sid}.csv", "w") as f:
            for r in rows[1:]:
                if len(r) > j and r[j] not in ("", "."):
                    f.write(f"{r[0]},{r[j]}\n")


def fetch_vintages():
    """PAYEMS as first published: one column per monthly release (ALFRED)."""
    page = get("https://alfred.stlouisfed.org/series/downloaddata?seid=PAYEMS")
    dates = sorted(set(re.findall(r"20\d\d-\d\d-\d\d", page)))
    today = datetime.date.today().isoformat()
    dates = [d for d in dates if "2024-06-01" <= d <= today][-30:]
    out = {}
    for i in range(0, len(dates), 6):
        ch = dates[i:i + 6]
        txt = get("https://alfred.stlouisfed.org/graph/alfredgraph.csv?cosd=2024-01-01&id=" + ",".join(["PAYEMS"] * len(ch)) + "&vintage_date=" + ",".join(ch))
        rows = [ln.split(",") for ln in txt.splitlines() if ln.strip()]
        for j, v in enumerate(ch, start=1):
            out[v] = {r[0][:7]: float(r[j]) for r in rows[1:] if len(r) > j and r[j] not in ("", ".") and r[0] >= "2024-01-01"}
    json.dump(out, open(f"{RAW}/payems_vintages.json", "w"))


if FETCH:
    st_ids = [st + "UR" for st in STATES]
    groups = [[v[0]] for v in S.values()] + [st_ids[i:i + 10] for i in range(0, len(st_ids), 10)]
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(fetch_group, groups))
    fetch_vintages()


# ---------------------------------------------------------------- helpers
def load_raw(sid, scale=1.0):
    obs = []
    with open(f"{RAW}/{sid}.csv") as f:
        for line in f:
            d, v = line.strip().split(",")
            obs.append((d, float(v) * scale))
    return obs


def mshift(m, k):
    y, mo = map(int, m.split("-")); t = y * 12 + mo - 1 + k
    return f"{t // 12}-{t % 12 + 1:02d}"


def months(a, b):
    out = []
    while a <= b:
        out.append(a); a = mshift(a, 1)
    return out


def qof(m):
    y, mo = map(int, m.split("-")); return y, (mo - 1) // 3 + 1


def qmonths(y, q):
    return [f"{y}-{(q - 1) * 3 + i:02d}" for i in (1, 2, 3)]


def monthly(obs):
    """Monthly mean of raw observations -> {month: value}."""
    acc = {}
    for d, v in obs:
        acc.setdefault(d[:7], []).append(v)
    return {m: sum(v) / len(v) for m, v in acc.items()}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def rnd(v, n=3):
    return None if v is None else round(v, n)


def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def freq_of(obs):
    if len(obs) < 3: return "m"
    d0 = datetime.date.fromisoformat(obs[-3][0]); d1 = datetime.date.fromisoformat(obs[-1][0])
    gap = (d1 - d0).days / 2
    return "d" if gap < 4 else "w" if gap < 10 else "m" if gap < 45 else "q"


# ---------------------------------------------------------------- base series
raw, M, FREQ = {}, {}, {}
for k, (sid, *_rest) in S.items():
    scale = _rest[5]
    raw[k] = load_raw(sid, scale)
    FREQ[k] = freq_of(raw[k])
    M[k] = monthly(raw[k])

# ---------------------------------------------------------------- derived monthly series
D = {}       # key -> {month: value}
DMETA = {}   # key -> (label, group, unit, mode, decimals, bad, note)


def series_from(fn, lo="2000-01"):
    last = max(max(v) for v in M.values() if v)
    out = {}
    for m in months(lo, last):
        try:
            v = fn(m)
        except (KeyError, ZeroDivisionError, TypeError):
            v = None
        if v is not None:
            out[m] = v
    return out


def add(key, label, group, unit, mode, dec, bad, fn, note=""):
    D[key] = series_from(fn)
    DMETA[key] = (label, group, unit, mode, dec, bad, note)


g = lambda k, m: M[k][m]


def yoy_pct(k):
    return lambda m: (g(k, m) / g(k, mshift(m, -12)) - 1) * 100


def yoy_diff(k):
    return lambda m: g(k, m) - g(k, mshift(m, -12))


def ma(k, n):
    return lambda m: sum(g(k, mshift(m, -i)) for i in range(n)) / n


# yield-curve recession probability, 12 months ahead (Estrella-Mishkin probit, NY Fed coefficients)
add("yc_prob", "Recession odds from the yield curve (12 months out)", "leading", "pct", "diff", 0, "up",
    lambda m: 100 * ncdf(-0.5333 - 0.6330 * g("yc_10y3m", m)),
    "Probit on the 10-year minus 3-month spread, using the Estrella-Mishkin coefficients the New York Fed publishes. A model output, not a forecast.")
add("regional", "Regional Fed factory surveys (average)", "leading", "idx", "diff", 1, "down",
    lambda m: (g("philly", m) + g("empire", m) + g("dallas", m)) / 3,
    "Average of the Philadelphia, Empire State and Dallas general activity indexes. Above zero means more firms report growth than decline.")
add("sp_drawdown", "S&P 500 below its 12-month high", "leading", "pct", "diff", 1, "down",
    lambda m: (g("sp500", m) / max(g("sp500", mshift(m, -i)) for i in range(12)) - 1) * 100,
    "Monthly average of the index against its highest monthly average of the past year.")
add("openings_per_u", "Job openings per unemployed person", "leading", "ratio", "diff", 2, "down",
    lambda m: g("openings", m) / g("unemployed", m))
add("claims_ratio", "Continuing claims per new claim", "stress", "ratio", "diff", 1, "up",
    lambda m: g("cont_claims", m) / g("claims4", m),
    "How many people are still collecting for each new filer. It rises when the laid-off take longer to find work, even if layoffs stay low.")
# payroll flows
add("payroll_chg", "Monthly payroll change", "coincident", "k", "diff", 0, "down", lambda m: g("payrolls", m) - g("payrolls", mshift(m, -1)))
add("payroll_3m", "Payroll change, 3-month average", "coincident", "k", "diff", 0, "down", lambda m: (g("payrolls", m) - g("payrolls", mshift(m, -3))) / 3)
cyc = lambda m: g("payrolls", m) - g("i_edhealth", m) - g("i_govt", m)
add("cyclical_3m", "Payroll change outside health, education and government (3-mo avg)", "coincident", "k", "diff", 0, "down",
    lambda m: (cyc(m) - cyc(mshift(m, -3))) / 3,
    "Health care, private education and government hire through recessions. Strip them out and you see the part of the job market that responds to the business cycle.")
SECT = [k for k in S if k.startswith("i_") and k != "i_federal"]
add("diffusion", "Share of industries adding jobs (3 months)", "coincident", "pct", "diff", 0, "down",
    lambda m: 100 * sum(1 for k in SECT if g(k, m) > g(k, mshift(m, -3))) / len(SECT),
    "Of 13 major industry groups, the share with more jobs than three months earlier. Narrow job growth is fragile job growth.")
add("hh_gap", "Household survey minus payroll survey (12-month job change)", "quality", "k", "diff", 0, "none",
    lambda m: (g("employed", m) - g("employed", mshift(m, -12))) - (g("payrolls", m) - g("payrolls", mshift(m, -12))),
    "The two BLS surveys count jobs differently. When the household survey runs far below payrolls for a year, payrolls have usually been the one revised down.")
# slack
add("want_rate", "Unemployed plus want-a-job rate", "slack", "pct", "diff", 1, "up",
    lambda m: 100 * (g("unemployed", m) + g("nilf_want", m)) / (g("labor_force", m) + g("nilf_want", m)),
    "Counts everyone who says they want a job, whether or not they searched in the past four weeks. U-3 only counts recent searchers.")
add("want_share", "Share of non-participants who want a job", "slack", "pct", "diff", 2, "up",
    lambda m: 100 * g("nilf_want", m) / g("nilf", m))
add("u6_gap", "U-6 minus U-3", "slack", "pp", "diff", 1, "up", lambda m: g("u6", m) - g("unrate", m),
    "The slack the headline rate leaves out: marginally attached workers and people stuck in part-time work.")
add("pter_share", "Involuntary part-time (% of employed)", "slack", "pct", "diff", 2, "up",
    lambda m: 100 * g("pter", m) / g("employed", m))
add("perm_share", "Permanent job losers (% of unemployed)", "labor", "pct", "diff", 1, "up",
    lambda m: 100 * g("perm_losers", m) / g("unemployed", m))
add("long_share", "Unemployed 27+ weeks (% of unemployed)", "labor", "pct", "diff", 1, "up",
    lambda m: 100 * g("u_27plus", m) / g("unemployed", m))
add("finding", "Job-finding rate", "flows", "pct", "diff", 1, "down",
    lambda m: 100 * g("f_ue", m) / g("unemployed", mshift(m, -1)),
    "Share of last month's unemployed who had a job this month.")
add("giving_up", "Exits from unemployment that were dropouts, not hires", "flows", "pct", "diff", 1, "up",
    lambda m: 100 * g("f_un", m) / (g("f_un", m) + g("f_ue", m)),
    "Of everyone who left unemployment this month, the share who stopped looking instead of finding work. Every one of them lowers the unemployment rate.")
add("separation", "Job-loss rate (employed to unemployed)", "flows", "pct", "diff", 2, "up",
    lambda m: 100 * g("f_eu", m) / g("employed", mshift(m, -1)))
add("hire_from_out", "New hires who came from outside the labor force", "flows", "pct", "diff", 1, "none",
    lambda m: 100 * g("f_ne", m) / (g("f_ne", m) + g("f_ue", m)),
    "Most people who start a job in a given month were not counted as unemployed the month before.")


def cf_u(m):
    lf = g("population", m) * g("part", mshift(m, -12)) / 100
    return 100 * (lf - g("employed", m)) / lf


add("u_fixed_part", "Unemployment rate if participation had held at its year-ago level", "slack", "pct", "diff", 1, "up", cf_u,
    "Holds the participation rate where it was 12 months earlier and counts the people who left as unemployed.")
add("part_mask", "Unemployment hidden by people leaving the labor force", "slack", "pp", "diff", 1, "up",
    lambda m: cf_u(m) - g("unrate", m),
    "Positive means the headline rate is being held down by people leaving the labor force. Negative means new entrants are pushing it up.")
add("real_wage", "Real hourly earnings, change from a year ago", "stress", "pct", "diff", 1, "down",
    lambda m: ((g("ahe", m) / g("ahe", mshift(m, -12))) / (g("cpi", m) / g("cpi", mshift(m, -12))) - 1) * 100,
    "Average hourly earnings growth minus CPI inflation.")
add("bw_gap", "Black minus white unemployment rate", "demo", "pp", "diff", 1, "up", lambda m: g("u_black", m) - g("u_white", m),
    "Historically this gap widens early in downturns, because the least-protected workers lose jobs first.")
add("young_gap", "Ages 16-24 minus overall unemployment rate", "demo", "pp", "diff", 1, "up", lambda m: g("u_young", m) - g("unrate", m))
add("ft_yoy", "Full-time jobs, change from a year ago", "labor", "pct", "diff", 1, "down", yoy_pct("full_time"))
add("unrate_3m", "Unemployment rate, 3-month average", "lagging", "pct", "diff", 2, "up", ma("unrate", 3))

# ---------------------------------------------------------------- manual inputs (ISM headline, birth-death)
MAN = {}
if os.path.exists(f"{OUT}/manual.json"):
    MAN = json.load(open(f"{OUT}/manual.json"))
ISM_NOTE = "Headline index from ISM's public monthly release. Above 50 means the sector is growing. History here starts with the first release this site recorded."
if MAN.get("ism"):
    D["ism_mfg"] = dict(MAN["ism"]["mfg"]); DMETA["ism_mfg"] = ("ISM manufacturing PMI", "leading", "idx", "diff", 1, "down", ISM_NOTE)
    D["ism_svc"] = dict(MAN["ism"]["svc"]); DMETA["ism_svc"] = ("ISM services PMI", "leading", "idx", "diff", 1, "down", ISM_NOTE)
bd = {}
if MAN.get("birth_death"):
    v = MAN["birth_death"]["values"]; ms_ = sorted(v)
    last12 = ms_[-12:]
    nsa = M["payrolls_nsa"]
    bd = {"months": ms_, "values": [v[m] for m in ms_], "sum12": sum(v[m] for m in last12), "from": last12[0], "to": last12[-1],
          "nsa_change12": rnd(nsa[last12[-1]] - nsa[mshift(last12[0], -1)], 0) if last12[-1] in nsa and mshift(last12[0], -1) in nsa else None}

# ---------------------------------------------------------------- states
ST = {}
for st in STATES:
    ST[st] = monthly(load_raw(st + "UR"))


def sahm_of(d, m):
    def a3(x):
        vals = [d.get(mshift(x, -i)) for i in range(3)]
        return mean(vals) if sum(v is not None for v in vals) >= 2 else None
    cur = a3(m)
    prior = [a3(mshift(m, -i)) for i in range(1, 13)]
    prior = [p for p in prior if p is not None]
    return None if cur is None or len(prior) < 8 else cur - min(prior)


st_last = min(max(d) for d in ST.values())
states = []
for st, name in STATES.items():
    d = ST[st]
    states.append({"st": st, "name": name, "ur": d.get(st_last), "yoy": rnd(d[st_last] - d[mshift(st_last, -12)], 2) if mshift(st_last, -12) in d and st_last in d else None,
                   "sahm": rnd(sahm_of(d, st_last), 2)})
breadth = {}
for m in months("2001-06", st_last):
    vals = [sahm_of(ST[st], m) for st in STATES]
    vals = [v for v in vals if v is not None]
    if len(vals) >= 40:
        breadth[m] = 100 * sum(1 for v in vals if v >= 0.5) / len(vals)
M["__breadth"] = breadth
D["state_breadth"] = breadth
DMETA["state_breadth"] = ("States tripping the Sahm rule", "coincident", "pct", "diff", 0, "up",
                          "Share of the 50 states plus DC whose 3-month average unemployment rate is at least half a point above its low of the prior 12 months.")
rising = {}
for m in months("2001-06", st_last):
    ok = [st for st in STATES if m in ST[st] and mshift(m, -12) in ST[st]]
    if len(ok) >= 40:
        rising[m] = 100 * sum(1 for st in ok if ST[st][m] > ST[st][mshift(m, -12)]) / len(ok)
D["state_rising"] = rising
DMETA["state_rising"] = ("States with unemployment above a year ago", "local", "pct", "diff", 0, "up", "")

# ---------------------------------------------------------------- comparisons
ALL = {}
for k, (sid, label, group, unit, mode, dec, scale, src, bad) in S.items():
    ALL[k] = dict(id=sid, label=label, group=group, unit=unit, mode=mode, dec=dec, src=src, bad=bad, freq=FREQ[k], data=M[k], raw=raw[k], note="")
for k, (label, group, unit, mode, dec, bad, note) in DMETA.items():
    ALL[k] = dict(id=None, label=label, group=group, unit=unit, mode=mode, dec=dec, src=("ISM Report On Business" if k.startswith("ism_") else "Computed from BLS / Fed series"), bad=bad, freq="m", data=D[k], raw=None, note=note)


def delta(a, b, mode):
    if a is None or b is None: return None
    if mode == "pct":
        return None if b == 0 else (a / b - 1) * 100
    return a - b


def compare(s):
    d, mode = s["data"], s["mode"]
    if not d: return {}
    last = max(d)
    out = {"month": last, "value": rnd(d[last], 4)}
    if s["raw"] and s["freq"] in ("d", "w"):
        out["date"], v = s["raw"][-1]; out["latest"] = rnd(v, 4)
    ya = mshift(last, -12)
    out["yago"] = rnd(d.get(ya), 4)
    out["yoy"] = rnd(delta(d[last], d.get(ya), mode), 3)
    out["prev"] = rnd(d.get(mshift(last, -1)), 4)
    # quarter to date
    y, q = qof(last)
    if s["freq"] == "q":
        pq = mshift(last, -3)
        out["q"] = {"label": f"Q{q} {y}", "n": 3, "of": 3, "cur": rnd(d[last], 4), "prev": rnd(d.get(pq), 4), "yago": rnd(d.get(ya), 4),
                    "vs_prev": rnd(delta(d[last], d.get(pq), mode), 3), "vs_yago": rnd(delta(d[last], d.get(ya), mode), 3), "quarterly": True}
        return out
    qm = qmonths(y, q)
    have = [m for m in qm if m in d]
    cur = mean([d[m] for m in have])
    py, pq = (y, q - 1) if q > 1 else (y - 1, 4)
    prev = mean([d.get(m) for m in qmonths(py, pq)])
    # same months of the year-ago quarter, so the comparison covers the same span
    yq = [mshift(m, -12) for m in have]
    yago = mean([d.get(m) for m in yq])
    miss = [m for m in yq if m not in d]
    out["q"] = {"label": f"Q{q} {y}", "n": len(have), "of": 3, "through": have[-1], "cur": rnd(cur, 4), "prev": rnd(prev, 4), "yago": rnd(yago, 4),
                "vs_prev": rnd(delta(cur, prev, mode), 3), "vs_yago": rnd(delta(cur, yago, mode), 3), "prev_label": f"Q{pq} {py}", "yago_missing": miss}
    return out


for k, s in ALL.items():
    s["cmp"] = compare(s)

# ---------------------------------------------------------------- signal board
# status: 0 calm, 1 watch, 2 warning.  hi=True means higher is worse.
def thr(watch, warn, hi=True):
    def f(v):
        if v is None: return None
        if hi: return 2 if v >= warn else 1 if v >= watch else 0
        return 2 if v <= warn else 1 if v <= watch else 0
    return f


def metric(key, how="level"):
    d = ALL[key]["data"]
    if how == "level": return dict(d)
    if how == "yoy_pct": return {m: (d[m] / d[mshift(m, -12)] - 1) * 100 for m in d if mshift(m, -12) in d and d[mshift(m, -12)]}
    if how == "yoy_diff": return {m: d[m] - d[mshift(m, -12)] for m in d if mshift(m, -12) in d}
    if how == "ma3": return {m: mean([d.get(mshift(m, -i)) for i in range(3)]) for m in d if all(mshift(m, -i) in d for i in range(3))}
    raise ValueError(how)


yc = ALL["yc_10y3m"]["data"]


def yc_status(m):
    v = yc.get(m)
    if v is None: return None
    if v < 0: return 2
    back = [yc.get(mshift(m, -i)) for i in range(1, 19)]
    return 1 if v < 0.5 or any(b is not None and b < 0 for b in back) else 0


RULES = [
 # key, series, how, label, group, unit of metric, status fn, rule text, why
 ("yc", "yc_10y3m", "level", "Yield curve (10yr - 3mo)", "leading", "pp", yc_status,
  "Warning while inverted. Watch if under 0.5 points, or if it was inverted at any time in the past 18 months.",
  "Every recession since 1968 followed an inversion, usually after the curve had turned positive again."),
 ("yc_prob", "yc_prob", "level", "Yield-curve recession odds", "leading", "%", thr(15, 30),
  "Watch at 15%, warning at 30%.", "It topped 30% ahead of every recession since 1980. It also reached 64% in 2023 and no recession followed."),
 ("claims", "claims4", "yoy_pct", "Initial jobless claims vs. a year ago", "leading", "%", thr(10, 20),
  "Watch when the 4-week average is 10% above a year ago, warning at 20%.", "Claims are weekly and nearly unrevised, so they turn before any monthly report."),
 ("cont", "cont_claims", "yoy_pct", "Continuing claims vs. a year ago", "leading", "%", thr(7.5, 15),
  "Watch at +7.5%, warning at +15%.", "Shows whether the laid-off are getting rehired."),
 ("permits", "permits", "yoy_pct", "Building permits vs. a year ago", "leading", "%", thr(-5, -15, False),
  "Watch at -5%, warning at -15%.", "Housing is the most rate-sensitive sector and turns first."),
 ("mfg_hours", "mfg_hours", "yoy_diff", "Factory workweek vs. a year ago", "leading", "hrs", thr(-0.2, -0.4, False),
  "Watch at -0.2 hours, warning at -0.4.", "Employers cut hours before they cut people."),
 ("capex", "capex_orders", "yoy_pct", "Core capital goods orders vs. a year ago", "leading", "%", thr(0, -5, False),
  "Watch below zero, warning at -5%.", "Business investment plans, before the spending shows up in GDP."),
 ("temp", "temp_help", "yoy_pct", "Temp-help jobs vs. a year ago", "leading", "%", thr(-2, -5, False),
  "Watch at -2%, warning at -5%.", "Temps are the first hired and the first let go."),
 ("quits", "quits", "yoy_diff", "Quits rate vs. a year ago", "leading", "pts", thr(-0.1, -0.3, False),
  "Watch at -0.1 point, warning at -0.3.", "People stop quitting when they doubt they can find something better."),
 ("openings", "openings", "yoy_pct", "Job openings vs. a year ago", "leading", "%", thr(-5, -15, False),
  "Watch at -5%, warning at -15%.", "Demand for labor before it reaches payrolls."),
 ("sentiment", "sentiment", "yoy_diff", "Consumer sentiment vs. a year ago", "leading", "pts", thr(-5, -10, False),
  "Watch at -5 points, warning at -10.", "Level matters less than direction; sentiment has been low for years."),
 ("hy", "hy_spread", "level", "High-yield credit spread", "leading", "pts", thr(4.5, 6.0),
  "Watch at 4.5 points, warning at 6.", "What lenders charge the weakest borrowers."),
 ("nfci", "nfci", "level", "Financial conditions index", "leading", "", thr(-0.25, 0),
  "Watch above -0.25, warning above zero (tighter than average).", "A single read on credit, leverage and risk across markets."),
 ("sloos", "sloos", "level", "Banks tightening loan standards", "leading", "%", thr(10, 30),
  "Watch at a net 10% of banks tightening, warning at 30%.", "Credit supply leads business hiring by two to four quarters."),
 ("stocks", "sp_drawdown", "level", "S&P 500 drawdown", "leading", "%", thr(-10, -20, False),
  "Watch at 10% below the 12-month high, warning at 20%.", "Markets have predicted more recessions than occurred, so it counts once."),
 ("regional", "regional", "ma3", "Regional Fed factory surveys", "leading", "", thr(0, -10, False),
  "Watch when the 3-month average is below zero, warning below -10.", "Free, PMI-style surveys that come out before ISM."),
 # coincident
 ("sahm", "sahm", "level", "Sahm rule", "coincident", "pts", thr(0.3, 0.5),
  "Watch at 0.30, warning at 0.50 (the rule's own trigger).", "A half-point rise in the 3-month unemployment rate from its 12-month low has marked the start of every recession since 1970."),
 ("payroll_3m", "payroll_3m", "level", "Payroll growth, 3-month average", "coincident", "k", thr(50, 0, False),
  "Watch under 50,000 a month, warning below zero.", "With slow labor-force growth, break-even hiring is lower than it used to be, so the watch line is set low."),
 ("cyclical", "cyclical_3m", "level", "Cyclical payroll growth (ex health, education, government)", "coincident", "k", thr(25, 0, False),
  "Watch under 25,000 a month, warning below zero.", "The part of payrolls that follows the business cycle."),
 ("diffusion", "diffusion", "level", "Industries adding jobs", "coincident", "%", thr(62, 47, False),
  "Watch when 8 or fewer of 13 industries are adding jobs, warning at 6 or fewer.", "Breadth narrows before the total turns negative."),
 ("hours", "hours_index", "yoy_pct", "Total hours worked vs. a year ago", "coincident", "%", thr(0.5, 0, False),
  "Watch under +0.5%, warning below zero.", "Hours times heads: the truest measure of labor input."),
 ("fulltime", "full_time", "yoy_pct", "Full-time jobs vs. a year ago", "coincident", "%", thr(0.5, 0, False),
  "Watch under +0.5%, warning below zero.", "Full-time jobs fall year over year in recessions. They also fell in 2024 without one, so read this next to hours worked."),
 ("indpro", "indpro", "yoy_pct", "Industrial production vs. a year ago", "coincident", "%", thr(0, -2, False),
  "Watch below zero, warning at -2%.", "One of the four series NBER uses to date recessions."),
 ("income", "real_income", "yoy_pct", "Real income ex transfers vs. a year ago", "coincident", "%", thr(1, 0, False),
  "Watch under +1%, warning below zero.", "Income people earn, after inflation, without government checks."),
 ("retail", "real_retail", "yoy_pct", "Real retail sales vs. a year ago", "coincident", "%", thr(0, -1, False),
  "Watch below zero, warning at -1%.", "Consumer spending on goods, after inflation."),
 ("cfnai", "cfnai3", "level", "Chicago Fed activity index (3-mo avg)", "coincident", "", thr(-0.35, -0.7, False),
  "Watch below -0.35, warning below -0.70 (the Chicago Fed's own recession line).", "A weighted average of 85 monthly indicators."),
 ("cp_prob", "cp_prob", "level", "Chauvet-Piger recession probability", "coincident", "%", thr(20, 50),
  "Watch at 20%, warning at 50%.", "A model that asks whether the recession has already begun."),
 ("breadth", "state_breadth", "level", "States tripping the Sahm rule", "coincident", "%", thr(20, 40),
  "Watch when 20% of states trip it, warning at 40%.", "Recessions start in some states before they show in the national rate."),
 # lagging
 ("unrate", "unrate", "yoy_diff", "Unemployment rate vs. a year ago", "lagging", "pts", thr(0.3, 0.5),
  "Watch at +0.3 point, warning at +0.5.", "Confirms a downturn after it has started."),
 ("duration", "dur_mean", "yoy_diff", "Average weeks unemployed vs. a year ago", "lagging", "wks", thr(1.5, 3),
  "Watch at +1.5 weeks, warning at +3.", "Keeps rising well after layoffs peak."),
 ("perm", "perm_losers", "yoy_pct", "Permanent job losers vs. a year ago", "lagging", "%", thr(10, 20),
  "Watch at +10%, warning at +20%.", "Layoffs that are not coming back."),
 ("inv", "inv_sales", "yoy_diff", "Inventory-to-sales ratio vs. a year ago", "lagging", "", thr(0.02, 0.05),
  "Watch at +0.02, warning at +0.05.", "Unsold goods pile up after demand slows."),
 ("ci", "ci_loans", "yoy_pct", "Business loans vs. a year ago", "lagging", "%", thr(0, -2, False),
  "Watch below zero, warning at -2%.", "Loan books shrink late, after firms have already pulled back."),
 # stress
 ("cc", "cc_delinq", "yoy_diff", "Credit card delinquencies vs. a year ago", "stress", "pts", thr(0.2, 0.5),
  "Watch at +0.2 point, warning at +0.5.", "Households fall behind on cards before anything else."),
 ("cons", "cons_delinq", "yoy_diff", "Consumer loan delinquencies vs. a year ago", "stress", "pts", thr(0.15, 0.4),
  "Watch at +0.15 point, warning at +0.4.", "Cards, auto and personal loans together."),
 ("biz", "biz_delinq", "yoy_diff", "Business loan delinquencies vs. a year ago", "stress", "pts", thr(0.15, 0.4),
  "Watch at +0.15 point, warning at +0.4.", "Stress at the companies that do the hiring."),
 ("realwage", "real_wage", "level", "Real hourly earnings vs. a year ago", "stress", "%", thr(0.5, 0, False),
  "Watch under +0.5%, warning below zero.", "Pay that fails to keep up with prices forces spending cuts."),
 ("claimsratio", "claims_ratio", "yoy_diff", "Continuing claims per new claim vs. a year ago", "stress", "", thr(0.4, 0.8),
  "Watch at +0.4, warning at +0.8.", "Rises when rehiring slows, even with few layoffs."),
 ("saving", "saving", "level", "Personal saving rate", "stress", "%", thr(4.0, 3.0, False),
  "Watch at 4% or lower, warning at 3%.", "A thin cushion means a job loss hits spending immediately."),
]

if "ism_mfg" in D:
    RULES.insert(16, ("ism_mfg", "ism_mfg", "level", "ISM manufacturing PMI", "leading", "", thr(50, 47.5, False),
      "Watch below 50 (factories shrinking), warning below 47.5, the level ISM ties to a shrinking overall economy.", "The best-known monthly business survey."))
    RULES.insert(17, ("ism_svc", "ism_svc", "level", "ISM services PMI", "leading", "", thr(52, 50, False),
      "Watch below 52, warning below 50.", "Services are about 70% of jobs, so this one matters more than the factory index."))
LAG = {"q": 5}
last_month = max(max(s["data"]) for s in ALL.values() if s["data"])
hist_months = months("2006-01", last_month)
board, hist = [], {m: {"leading": [], "coincident": [], "lagging": [], "stress": []} for m in hist_months}
for key, sk, how, label, group, unit, fn, rule, why in RULES:
    met = metric(sk, how)
    if not met: continue
    lag = 6 if ALL[sk]["freq"] == "q" else 3
    track = []
    for m in hist_months:
        v, used = None, None
        for i in range(lag + 1):
            mm = mshift(m, -i)
            if mm in met: v, used = met[mm], mm; break
        st = None if used is None else (fn(used) if fn is yc_status else fn(v))
        track.append(st)
        if st is not None: hist[m][group].append(st)
    lastm = max(met)
    cur = fn(lastm) if fn is yc_status else fn(met[lastm])
    prev12 = None
    pm = mshift(lastm, -12)
    if pm in met: prev12 = fn(pm) if fn is yc_status else fn(met[pm])
    board.append({"key": key, "series": sk, "label": label, "group": group, "unit": unit, "value": rnd(met[lastm], 2), "month": lastm,
                  "status": cur, "status_yago": prev12, "rule": rule, "why": why,
                  "track": "".join("-" if t is None else str(t) for t in track[-36:])})


def heat(xs):
    return None if not xs else round(100 * sum(xs) / (2 * len(xs)), 1)


heat_hist = {"months": hist_months, "all": [], "leading": [], "coincident": [], "lagging": [], "stress": [], "n": []}
for m in hist_months:
    h = hist[m]; allx = h["leading"] + h["coincident"] + h["lagging"] + h["stress"]
    heat_hist["all"].append(heat(allx)); heat_hist["n"].append(len(allx))
    for gk in ("leading", "coincident", "lagging", "stress"):
        heat_hist[gk].append(heat(h[gk]))

# ---------------------------------------------------------------- payroll revisions (ALFRED vintages)
revisions = []
try:
    V = json.load(open(f"{RAW}/payems_vintages.json"))
    vd = sorted(V)
    seen = {}
    for v in vd:
        for m in V[v]:
            seen.setdefault(m, []).append(v)
    cur = V[vd[-1]]
    for m in sorted(cur)[-19:]:
        vs = seen.get(m, [])
        prints = []
        for v in vs:
            pm = mshift(m, -1)
            if pm in V[v]: prints.append((v, V[v][m] - V[v][pm]))
        # a month's first print only counts if an earlier vintage did not yet contain it
        if not prints or vd.index(vs[0]) == 0: continue
        first = prints[0][1]
        row = {"month": m, "first": round(first), "first_date": prints[0][0],
               "second": round(prints[1][1]) if len(prints) > 1 else None,
               "third": round(prints[2][1]) if len(prints) > 2 else None,
               "latest": round(prints[-1][1]), "n": len(prints)}
        row["rev"] = row["latest"] - row["first"] if len(prints) > 1 else None
        revisions.append(row)
except FileNotFoundError:
    pass

# ---------------------------------------------------------------- recessions (for chart shading)
rec, start = [], None
for m in months(START, last_month):
    v = M["usrec"].get(m, 0)
    if v and not start: start = m
    if not v and start: rec.append([start, mshift(m, -1)]); start = None
if start: rec.append([start, last_month])

# ---------------------------------------------------------------- write
series_out = {}
for k, s in ALL.items():
    if k == "usrec": continue
    d = s["data"]
    ms = months(START, max(d)) if d else []
    series_out[k] = {"id": s["id"], "label": s["label"], "group": s["group"], "unit": s["unit"], "mode": s["mode"], "dec": s["dec"],
                     "src": s["src"], "bad": s["bad"], "freq": s["freq"], "note": s["note"], "end": max(d) if d else None,
                     "v": [rnd(d.get(m), 3) for m in ms], **s["cmp"]}

out = {
    "start": START, "last_month": last_month,
    "series": series_out, "board": board, "heat": heat_hist, "recessions": rec,
    "states": states, "states_month": st_last, "revisions": revisions, "birth_death": bd,
    "manual": {k: MAN[k] for k in MAN if k not in ("_about", "birth_death")},
}
with open(f"{OUT}/data.json", "w") as f:
    f.write("{\n")
    keys = list(out)
    for i, k in enumerate(keys):
        if k == "series":
            f.write('"series": {\n' + ",\n".join(f"{json.dumps(sk)}: {json.dumps(sv, separators=(',', ':'))}" for sk, sv in series_out.items()) + "\n}")
        else:
            f.write(f"{json.dumps(k)}: {json.dumps(out[k], separators=(',', ':'))}")
        f.write(",\n" if i < len(keys) - 1 else "\n")
    f.write("}\n")
print(f"{len(series_out)} series, {len(board)} signals, {len(states)} states, {len(revisions)} revision rows, through {last_month}")
