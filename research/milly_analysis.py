"""What did the 2026 DraftKings NFL Millionaire Maker winners have in common?

Winning lineups come from DraftKings Network's weekly "Millionaire Winning Lineup" recaps (weeks 1-11, 2026).
Each lineup is matched to that week's DraftKings salaries and Sleeper's pre-game projections, then compared with
a field of 400 typical lineups (optimizer on noisy projections, half QB-stacked) on the same slate.

Usage: python3 research/milly_analysis.py
"""
import sys, os, json, collections, statistics as st
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as B
from data import BT, load_nfl

# Winners as published (player names; team inferred from that week's DraftKings slate).
WINNERS = {
    1:  ["Derrick Henry", "Jahmyr Gibbs", "D'Andre Swift", "Jalen Coker", "D.J. Moore", "Steelers", "Jordan Love", "Christian Watson", "Dallas Goedert"],
    2:  ["Dalton Schultz", "Patriots", "Brock Purdy", "Christian McCaffrey", "George Kittle", "J.K. Dobbins", "Jaxon Smith-Njigba", "CeeDee Lamb", "Tre Tucker"],
    3:  ["Geno Smith", "Kenyon Sadiq", "Garrett Wilson", "Jahmyr Gibbs", "Jameson Williams", "Jaxon Smith-Njigba", "Jaylen Warren", "Juwan Johnson", "Vikings"],
    4:  ["Dak Prescott", "CeeDee Lamb", "Nico Collins", "Javonte Williams", "Kyren Williams", "Zach Ertz", "Zay Flowers", "Jaguars", "T.J. Hockenson"],
    5:  ["Drake Maye", "DeMario Douglas", "Jaylen Warren", "Christian Watson", "D'Andre Swift", "Jets", "Isaiah Likely", "Tre' Harris", "Jahmyr Gibbs"],
    6:  ["Michael Penix Jr.", "D'Andre Swift", "Chuba Hubbard", "Germie Bernard", "Malik Nabers", "Isaiah Likely", "Xavier Worthy", "Kenneth Walker III", "Chiefs"],
    7:  ["Tony Pollard", "Braelon Allen", "Buccaneers", "Tee Higgins", "Colby Parkinson", "Ashton Jeanty", "Jared Goff", "Amon-Ra St. Brown", "Jameson Williams"],
    8:  ["Joe Burrow", "Tee Higgins", "Ja'Marr Chase", "Braelon Allen", "Bhayshul Tuten", "Gunnar Helm", "Harold Fannin Jr.", "Michael Wilson", "Patriots"],
    9:  ["Kenneth Walker III", "Chiefs", "Jonah Coleman", "Greg Dulcich", "Darren Waller", "Jordan Love", "Christian Watson", "Matthew Golden", "DeMario Douglas"],
    10: ["Brock Purdy", "Christian McCaffrey", "George Pickens", "Emmett Johnson", "Chuba Hubbard", "Gavin Bartholomew", "Deebo Samuel Sr.", "Jordyn Tyson", "Seahawks"],
    11: ["Dak Prescott", "CeeDee Lamb", "Emmett Johnson", "Jonah Coleman", "Travis Kelce", "Khalil Shakir", "Chimere Dike", "Breece Hall", "Jets"],
}
WINNERS_10B = ["Brock Purdy", "Christian McCaffrey", "George Pickens", "Emmett Johnson", "Chuba Hubbard", "Gavin Bartholomew", "KC Concepcion Jr.", "Parker Washington", "Dolphins"]
GROUPS = {2: 153428, 3: 153769, 4: 154078, 5: 154468, 6: 154941, 7: 155198, 8: 153728, 9: 155994, 10: 156416, 11: 156561}

def players_for(week):
    gid = GROUPS[week]
    dg = json.load(open(f"{BT}/dg/{gid}.json"))["draftables"]
    nfl = load_nfl()
    wk = nfl[week]
    idx = {}; defs = {}
    for p in wk.values():
        if p["pos"] == "DEF": defs[p["team"]] = p
        else: idx[(B.norm(p["name"]), p["team"])] = p
    out = {}
    for x in dg:
        if x["playerId"] in out or x.get("isDisabled"): continue
        pos, team = x["position"], x["teamAbbreviation"]
        sp = defs.get(team) if pos == "DST" else idx.get((B.norm(x["displayName"]), team))
        out[x["playerId"]] = dict(name=x["displayName"], pos=pos, team=team, salary=x["salary"], game=x["competition"]["name"],
                                  opp=sp["opp"] if sp else None, proj=sp["proj"] if sp else 0.0, act=(sp["act"] or 0.0) if sp else 0.0,
                                  status=x.get("status") or "None")
    return list(out.values())

def find(players, name):
    n = B.norm(name)
    hits = [p for p in players if B.norm(p["name"]) == n or (p["pos"] == "DST" and B.norm(p["name"]) == n)]
    if not hits:   # last-name + first initial fallback
        hits = [p for p in players if B.norm(p["name"]).split()[-1] == n.split()[-1] and B.norm(p["name"])[0] == n[0]]
    return hits[0] if hits else None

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
    return dict(
        stack=len(mates), stack_pass=sum(p["pos"] in ("WR", "TE") for p in mates), bringback=len(bring),
        max_game=max(games.values()), games=len(games), salary=sum(p["salary"] for p in lu),
        rb=sum(p["pos"] == "RB" for p in lu), te=sum(p["pos"] == "TE" for p in lu), wr=sum(p["pos"] == "WR" for p in lu),
        dst_with_rb=bool(dst and any(p["pos"] == "RB" and p["team"] == dst["team"] for p in lu)),
        dst_vs_own=bool(dst and any(p["pos"] != "DST" and p["team"] == dst["opp"] for p in lu)),
        proj=sum(p["proj"] for p in lu), act=sum(p["act"] for p in lu),
        deep=sum(rank.get(id(p), 99) > {"QB": 12, "RB": 24, "WR": 36, "TE": 12, "DST": 12}[p["pos"]] for p in lu),
        cheap=sum(p["salary"] <= (3500 if p["pos"] != "DST" else 2600) for p in lu),
        qb_rank=rank.get(id(qb), 99) if qb else 99,
    )

def main():
    B.SPORT = "nfl"
    rows, base = [], collections.defaultdict(list)
    rng = np.random.default_rng(5)
    for week, names in sorted(WINNERS.items()):
        if week not in GROUPS: continue
        players = players_for(week)
        for label, nm in [(f"wk{week}", names)] + ([("wk10b", WINNERS_10B)] if week == 10 else []):
            lu = [find(players, n) for n in nm]
            missing = [n for n, p in zip(nm, lu) if p is None]
            lu = [p for p in lu if p]
            f = features(lu, players)
            P = [p for p in players if p["status"] not in B.NEVER and p["proj"] > 0]
            proj = np.array([p["proj"] for p in P])
            best = B.Model(P).solve(proj)
            f["proj_vs_best"] = f["proj"] / sum(P[i]["proj"] for i in best)
            rows.append((label, f, missing))
        # typical field on this slate
        P = [p for p in players if p["status"] not in B.NEVER and p["proj"] > 0]
        proj = np.array([p["proj"] for p in P]); base_m = B.Model(P); stk = B.Model(P, stack=1, no_def_vs_off=True)
        bestp = sum(P[i]["proj"] for i in base_m.solve(proj))
        for k in range(200):
            lu = (stk if k % 2 else base_m).solve(proj * np.exp(rng.normal(0, .15, len(P))))
            if lu:
                f = features([P[i] for i in lu], players); f["proj_vs_best"] = f["proj"] / bestp
                base[week].append(f)
        print(f"week {week} done", file=sys.stderr, flush=True)
    keys = ["stack", "stack_pass", "bringback", "max_game", "games", "salary", "rb", "te", "dst_with_rb", "dst_vs_own", "deep", "cheap", "qb_rank", "proj_vs_best"]
    print(f"{'lineup':7} " + " ".join(f"{k[:10]:>10}" for k in keys) + "  missing")
    for label, f, miss in rows:
        print(f"{label:7} " + " ".join(f"{float(f[k]):10.2f}" for k in keys) + ("  " + ",".join(miss) if miss else ""))
    allb = [f for v in base.values() for f in v]
    print(f"{'WINNERS':7} " + " ".join(f"{st.mean(float(f[k]) for _, f, _ in rows):10.2f}" for k in keys))
    print(f"{'FIELD':7} " + " ".join(f"{st.mean(float(f[k]) for f in allb):10.2f}" for k in keys))
    json.dump({"winners": [(l, f) for l, f, _ in rows], "field_mean": {k: st.mean(float(f[k]) for f in allb) for k in keys}},
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "milly_features.json"), "w"), indent=1, default=float)

if __name__ == "__main__":
    main()
