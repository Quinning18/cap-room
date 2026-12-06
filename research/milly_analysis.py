"""What do DraftKings NFL Millionaire Maker winners have in common? (updated weekly)

Winning lineups live in research/milly_winners.json (from DraftKings Network's weekly "Millionaire Winning Lineup"
recaps). Each lineup is matched to that week's DraftKings salaries and Sleeper projections/stats (downloaded and
cached in research/.cache), its score is checked against the published winning score, and its traits are compared
with 200 typical lineups on the same slate. Writes research/milly_features.json and docs/milly.json (THE Milly card).

Usage: python3 research/milly_analysis.py            full analysis
       python3 research/milly_analysis.py --check    only verify every winner's score (fast)
"""
import sys, os, json, time, collections, statistics as st, urllib.request
from datetime import date
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import backtest as B
from data import nfl_proj_dk, nfl_act_dk
B.SPORT = "nfl"
CACHE = os.path.join(HERE, ".cache"); os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "cap-room-research/1.0 (+https://github.com/Quinning18/cap-room)"}
POS = "".join(f"&position[]={p}" for p in ("QB", "RB", "WR", "TE", "DEF"))
TOLERANCE = 4.5   # our DST scoring misses rare plays (blocked extra points, two-point returns)

def cached(name, url):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        for k in range(3):
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read(); break
            except Exception:
                time.sleep(2 ** k); data = None
        if data is None: raise RuntimeError(f"could not download {url}")
        open(path, "wb").write(data)
    return json.load(open(path))

def players_for(week, gid, season="2026"):
    dg = cached(f"dg_{gid}.json", f"https://api.draftkings.com/draftgroups/v1/draftgroups/{gid}/draftables")["draftables"]
    proj = cached(f"nfl_proj_{season}_{week}.json", f"https://api.sleeper.com/projections/nfl/{season}/{week}?season_type=regular{POS}")
    stats = cached(f"nfl_stats_{season}_{week}.json", f"https://api.sleeper.com/stats/nfl/{season}/{week}?season_type=regular{POS}")
    A = {r["player_id"]: r for r in stats if r.get("stats")}
    idx, defs = {}, {}
    for r in proj:
        if not r.get("stats") or not r.get("player"): continue
        pos = r["player"].get("position")
        if pos == "DEF": defs[r.get("team")] = r
        elif pos in ("QB", "RB", "WR", "TE"): idx[(B.norm(f"{r['player'].get('first_name','')} {r['player'].get('last_name','')}"), r.get("team"))] = r
    out = {}
    for x in dg:
        if x["playerId"] in out or x.get("isDisabled"): continue
        pos, team = x["position"], x["teamAbbreviation"]
        r = defs.get(team) if pos == "DST" else idx.get((B.norm(x["displayName"]), team))
        a = A.get(r["player_id"]) if r else None
        spos = "DEF" if pos == "DST" else pos
        played = bool(a and (spos == "DEF" or float(a["stats"].get("gp") or 0) > 0))
        out[x["playerId"]] = dict(name=x["displayName"], pos=pos, team=team, salary=x["salary"], game=x["competition"]["name"],
                                  opp=r.get("opponent") if r else None, proj=nfl_proj_dk(r["stats"], spos) if r else 0.0,
                                  act=nfl_act_dk(a["stats"], spos) if played else 0.0, status=x.get("status") or "None")
    return list(out.values())

def find(players, name):
    n = B.norm(name)
    hits = [p for p in players if B.norm(p["name"]) == n]
    if not hits:
        hits = [p for p in players if B.norm(p["name"]).split()[-1:] == n.split()[-1:] and B.norm(p["name"])[:1] == n[:1]]
    return hits[0] if len(hits) == 1 else None

def features(lu, players):
    qb = next((p for p in lu if p["pos"] == "QB"), None)
    opp = qb["opp"] if qb else None
    mates = [p for p in lu if qb and p is not qb and p["team"] == qb["team"] and p["pos"] in ("WR", "TE", "RB")]
    bring = [p for p in lu if qb and p["team"] == opp and p["pos"] in ("WR", "TE", "RB")]
    games = collections.Counter(p["game"] for p in lu)
    dst = next((p for p in lu if p["pos"] == "DST"), None)
    rank = {}
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        for i, p in enumerate(sorted([q for q in players if q["pos"] == pos], key=lambda q: -q["proj"])): rank[id(p)] = i + 1
    deep_cut = {"QB": 12, "RB": 24, "WR": 36, "TE": 12, "DST": 12}
    return dict(stack=len(mates), bringback=len(bring), max_game=max(games.values()), games=len(games),
                salary=sum(p["salary"] for p in lu), rb=sum(p["pos"] == "RB" for p in lu), te=sum(p["pos"] == "TE" for p in lu),
                dst_vs_own=bool(dst and any(p["pos"] != "DST" and p["team"] == dst["opp"] for p in lu)),
                proj=sum(p["proj"] for p in lu), act=sum(p["act"] for p in lu),
                deep=sum(rank.get(id(p), 99) > deep_cut[p["pos"]] for p in lu))

def main():
    winners = json.load(open(os.path.join(HERE, "milly_winners.json")))
    check_only = "--check" in sys.argv
    rows, problems, field = [], [], []
    rng = np.random.default_rng(5)
    done_field = set()
    for w in winners:
        if not w.get("gid"): continue
        players = players_for(w["week"], w["gid"])
        lu = [find(players, n) for n in w["players"]]
        missing = [n for n, p in zip(w["players"], lu) if p is None]
        if missing:
            problems.append(f"week {w['week']} {w['winner']}: could not match {', '.join(missing)}"); continue
        f = features(lu, players)
        if abs(f["act"] - w["score"]) > TOLERANCE:
            problems.append(f"week {w['week']} {w['winner']}: computed {f['act']:.2f} vs published {w['score']}"); continue
        P = [p for p in players if p["status"] not in B.NEVER and p["proj"] > 0]
        best = B.Model(P).solve(np.array([p["proj"] for p in P]))
        f["proj_vs_best"] = f["proj"] / sum(P[i]["proj"] for i in best)
        rows.append((w, f))
        print(f"week {w['week']:2} {w['winner'][:18]:18} computed {f['act']:7.2f} published {w['score']:7.2f}  stack {f['stack']} bring-back {f['bringback']} "
              f"max-game {f['max_game']} deep {f['deep']}", flush=True)
        if check_only or w["week"] in done_field: continue
        done_field.add(w["week"])
        proj = np.array([p["proj"] for p in P]); m0 = B.Model(P); m1 = B.Model(P, stack=1, no_def_vs_off=True)
        bestp = sum(P[i]["proj"] for i in best)
        for k in range(200):
            lu2 = (m1 if k % 2 else m0).solve(proj * np.exp(rng.normal(0, .15, len(P))))
            if lu2:
                ff = features([P[i] for i in lu2], players); ff["proj_vs_best"] = ff["proj"] / bestp; field.append(ff)
    for p in problems: print("PROBLEM:", p)
    if check_only or not rows: return 1 if problems else 0
    keys = ["stack", "bringback", "max_game", "games", "rb", "te", "dst_vs_own", "deep", "proj_vs_best"]
    W = {k: st.mean(float(f[k]) for _, f in rows) for k in keys}
    F = {k: st.mean(float(f[k]) for f in field) for k in keys}
    for k in keys: print(f"{k:14} winners {W[k]:6.2f}   typical {F[k]:6.2f}")
    weeks = sorted({w['week'] for w in winners})
    allw = [w for w in winners]
    summary = {
        "updated": date.today().isoformat(), "weeks": f"{weeks[0]}-{weeks[-1]}", "lineups": len(rows),
        "stat_weeks": f"{rows[0][0]['week']}-{rows[-1][0]['week']}",
        "stacked": sum(f["stack"] >= 1 for _, f in rows), "bringback": sum(f["bringback"] >= 1 for _, f in rows),
        "stack_avg": round(W["stack"], 2), "stack_field": round(F["stack"], 2), "max_game": round(W["max_game"], 1),
        "max_game_field": round(F["max_game"], 1), "deep": round(W["deep"], 1), "deep_field": round(F["deep"], 1),
        "dst_vs_own": sum(f["dst_vs_own"] for _, f in rows), "proj_vs_best": round(W["proj_vs_best"], 2),
        "score_min": min(w["score"] for w in allw), "score_max": max(w["score"] for w in allw),
        "latest": {k: allw[-1][k] for k in ("week", "winner", "score", "source")},
    }
    json.dump(summary, open(os.path.join(ROOT, "docs", "milly.json"), "w"), indent=1)
    json.dump({"winners": [(f"wk{w['week']} {w['winner']}", f) for w, f in rows], "field_mean": F},
              open(os.path.join(HERE, "milly_features.json"), "w"), indent=1, default=float)
    print("wrote docs/milly.json:", json.dumps(summary))
    return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main())
