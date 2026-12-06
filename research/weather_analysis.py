"""Does bad weather cost NFL offenses more than Sleeper's projections expect? (2026 weeks 2-12, main slates)

For every outdoor main-slate game: Open-Meteo historical weather for the kickoff window (wind, gusts, rain),
then actual vs. projected production by weather bucket. If Sleeper already accounted for weather, the
actual/projected ratio would be ~1.0 in windy and rainy games too.

Usage: python3 research/weather_analysis.py
"""
import sys, os, json, math, time, collections, statistics as st, urllib.request
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import BT, nfl_proj_dk, nfl_act_dk

# Home stadiums: (lat, lon, roof). Retractable roofs are counted as covered (closed in bad weather).
STADIUMS = {
    "BAL": (39.278, -76.623, "open"), "BUF": (42.774, -78.787, "open"), "CAR": (35.226, -80.853, "open"),
    "CHI": (41.862, -87.617, "open"), "CIN": (39.095, -84.516, "open"), "CLE": (41.506, -81.700, "open"),
    "DEN": (39.744, -105.020, "open"), "GB": (44.501, -88.062, "open"), "JAX": (30.324, -81.638, "open"),
    "KC": (39.049, -94.484, "open"), "MIA": (25.958, -80.239, "open"), "NE": (42.091, -71.264, "open"),
    "NYG": (40.814, -74.074, "open"), "NYJ": (40.814, -74.074, "open"), "PHI": (39.901, -75.168, "open"),
    "PIT": (40.447, -80.016, "open"), "SEA": (47.595, -122.332, "open"), "SF": (37.403, -121.970, "open"),
    "TB": (27.976, -82.503, "open"), "TEN": (36.166, -86.771, "open"), "WAS": (38.908, -76.864, "open"),
    "ATL": (33.755, -84.401, "roof"), "DET": (42.340, -83.046, "roof"), "MIN": (44.974, -93.258, "roof"),
    "NO": (29.951, -90.081, "roof"), "LV": (36.091, -115.184, "roof"), "LAR": (33.953, -118.339, "roof"),
    "LAC": (33.953, -118.339, "roof"), "IND": (39.760, -86.164, "roof"), "HOU": (29.685, -95.411, "roof"),
    "DAL": (32.748, -97.093, "roof"), "ARI": (33.528, -112.263, "roof"),
}
GROUPS = {2: 153428, 3: 153769, 4: 154078, 5: 154468, 6: 154941, 7: 155198, 8: 153728, 9: 155994, 10: 156416, 11: 156561, 12: 157066}
CACHE = os.path.join(BT, "weather_cache.json")

def weather(team, start_iso):
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    key = f"{team}|{start_iso[:13]}"
    if key in cache: return cache[key]
    lat, lon, _ = STADIUMS[team]
    t0 = datetime.fromisoformat(start_iso.replace("Z", "").split(".")[0])
    d = t0.strftime("%Y-%m-%d")
    url = (f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={d}&end_date={(t0 + timedelta(days=1)).strftime('%Y-%m-%d')}"
           "&hourly=precipitation,wind_speed_10m,wind_gusts_10m,temperature_2m&wind_speed_unit=mph&temperature_unit=fahrenheit&timezone=UTC")
    for k in range(3):
        try:
            h = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "cap-room-research/1.0"}), timeout=60))["hourly"]; break
        except Exception as e:
            time.sleep(2 ** k); h = None
    if not h: return None
    idx = [i for i, t in enumerate(h["time"]) if t0 <= datetime.fromisoformat(t) <= t0 + timedelta(hours=3)]
    w = dict(wind=st.mean(h["wind_speed_10m"][i] for i in idx), gust=max(h["wind_gusts_10m"][i] for i in idx),
             rain=sum(h["precipitation"][i] for i in idx), temp=st.mean(h["temperature_2m"][i] for i in idx))
    cache[key] = w; json.dump(cache, open(CACHE, "w"))
    return w

def load_week(w):
    """player rows with proj/actual stats for a week, including kickers."""
    P = {}
    for f in (f"nfl_proj_w{w}.json", f"nfl_projK_w{w}.json"):
        if os.path.exists(f"{BT}/{f}"):
            for r in json.load(open(f"{BT}/{f}")):
                if r.get("stats") and r.get("player"): P[r["player_id"]] = r
    A = {}
    for f in (f"nfl_stats_w{w}.json", f"nfl_statsK_w{w}.json"):
        if os.path.exists(f"{BT}/{f}"):
            for r in json.load(open(f"{BT}/{f}")):
                if r.get("stats"): A[r["player_id"]] = r
    return P, A

def kdk(s):
    g = lambda k: float(s.get(k) or 0)
    return g("xpm") + 3 * (g("fgm_0_19") + g("fgm_20_29") + g("fgm_30_39")) + 4 * g("fgm_40_49") + 5 * g("fgm_50p")

def main():
    rows = []   # one per team-game (offense) on main slates
    for wk, gid in GROUPS.items():
        dg = json.load(open(f"{BT}/dg/{gid}.json"))
        games = {c["name"]: (c["homeTeam"]["abbreviation"], c["awayTeam"]["abbreviation"], c["startTime"]) for c in dg["competitions"]}
        P, A = load_week(wk)
        for name, (home, away, start) in games.items():
            if home not in STADIUMS: continue
            roof = STADIUMS[home][2]
            wx = weather(home, start) if roof == "open" else dict(wind=0, gust=0, rain=0, temp=70)
            if wx is None: continue
            for team, opp in ((home, away), (away, home)):
                agg = collections.defaultdict(float)
                for pid, p in P.items():
                    if p.get("team") != team or pid not in A: continue
                    pos = p["player"].get("position"); s, a = p["stats"], A[pid]["stats"]
                    if pos == "QB" and float(a.get("gp") or 0) > 0:
                        for k in ("pass_yd", "pass_td", "rush_yd"):
                            agg["p_" + k] += float(s.get(k) or 0); agg["a_" + k] += float(a.get(k) or 0)
                    if pos in ("WR", "TE", "RB") and float(a.get("gp") or 0) > 0:
                        for k in ("rec_yd", "rec", "rec_td", "rush_yd"):
                            agg["p_" + k + ("" if k != "rush_yd" else "_skill")] += float(s.get(k) or 0)
                            agg["a_" + k + ("" if k != "rush_yd" else "_skill")] += float(a.get(k) or 0)
                    if pos in ("QB", "WR", "TE") and float(a.get("gp") or 0) > 0:
                        agg["p_pass_dk"] += nfl_proj_dk(s, pos); agg["a_pass_dk"] += nfl_act_dk(a, pos)
                    if pos == "K":
                        agg["p_k"] += kdk(s); agg["a_k"] += kdk(a)
                    if pos == "DEF" and p.get("team") == opp:
                        pass
                # opposing defense
                for pid, p in P.items():
                    if p["player"].get("position") == "DEF" and p.get("team") == opp and pid in A:
                        agg["p_dst"] += nfl_proj_dk(p["stats"], "DEF"); agg["a_dst"] += nfl_act_dk(A[pid]["stats"], "DEF")
                rows.append(dict(week=wk, team=team, home=home, roof=roof, **wx, **agg))
        print(f"week {wk}: {len(games)} games", file=sys.stderr, flush=True)
    json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "weather_rows.json"), "w"), indent=0)
    def bucket(r):
        if r["roof"] == "roof": return "indoors"
        w = r["wind"]
        wb = "calm (<10 mph)" if w < 10 else "breezy (10-15)" if w < 15 else "windy (15+)"
        return wb + (" + rain" if r["rain"] >= 1.0 else "")
    print(f"\n{'conditions':26} {'teams':>5} {'QB pass yds':>12} {'QB pass TD':>11} {'WR/TE/RB rec yds':>17} {'pass-game DK':>13} {'rushing yds':>12} {'K pts':>7} {'opp DST':>8}")
    groups = collections.defaultdict(list)
    for r in rows: groups[bucket(r)].append(r)
    order = ["indoors", "calm (<10 mph)", "calm (<10 mph) + rain", "breezy (10-15)", "breezy (10-15) + rain", "windy (15+)", "windy (15+) + rain"]
    def ratio(rs, k):
        p = sum(r.get("p_" + k, 0) for r in rs); a = sum(r.get("a_" + k, 0) for r in rs)
        return f"{a / p:.2f}" if p else "-"
    for b in order:
        rs = groups.get(b, [])
        if not rs: continue
        print(f"{b:26} {len(rs):5d} {ratio(rs,'pass_yd'):>12} {ratio(rs,'pass_td'):>11} {ratio(rs,'rec_yd'):>17} {ratio(rs,'pass_dk'):>13} "
              f"{ratio(rs,'rush_yd_skill'):>12} {ratio(rs,'k'):>7} {ratio(rs,'dst'):>8}")
    # simple per-team regression of the pass-yards ratio on wind above 10 mph and rain
    pts = [(max(0, r["wind"] - 10), min(r["rain"], 10), r["a_pass_yd"] / r["p_pass_yd"]) for r in rows if r.get("p_pass_yd", 0) > 100 and r["roof"] == "open"]
    import numpy as np
    X = np.array([[1, w, rn] for w, rn, _ in pts]); y = np.array([v for *_, v in pts])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta; se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * resid.var(ddof=3))
    print(f"\nQB pass-yards ratio (outdoor team-games n={len(pts)}): base {beta[0]:.3f}, per mph of wind above 10: {beta[1]:+.4f} (se {se[1]:.4f}), per mm of rain: {beta[2]:+.4f} (se {se[2]:.4f})")

if __name__ == "__main__":
    main()
