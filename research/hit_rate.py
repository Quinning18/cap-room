"""Does a player's recent record against his Sleeper projection predict his next game? (NFL 2026)

For every player-week, the adjustment looks only at earlier games the player played (projection > 0):
    resid  = mean of (actual - projection) over his last K games
    shrunk = resid * n / (n + M)          (n = games used; few games -> small adjustment)
    adjusted = projection + A * shrunk    (optionally as a ratio: projection * (1 + A * shrunk_ratio))
Settings are chosen on weeks 4-10 and checked on weeks 11-15 (data the choice never saw).

Usage: python3 research/hit_rate.py
"""
import sys, os, itertools, statistics as st
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import load_nfl

N = load_nfl()
weeks = sorted(N)
rows = []   # (week, pos, proj, act, past list of (proj, act))
for w in weeks:
    for pid, p in N[w].items():
        if p["act"] is None or p["proj"] < 3: continue
        past = [(N[v][pid]["proj"], N[v][pid]["act"]) for v in weeks if v < w and pid in N[v]
                and N[v][pid]["act"] is not None and N[v][pid]["proj"] >= 3]
        rows.append((w, p["pos"], p["proj"], p["act"], past))

def adjust(proj, past, K, M, A, mode):
    use = past[-K:]
    if not use: return proj
    n = len(use)
    if mode == "add":
        r = st.mean(a - q for q, a in use)
        return max(0.0, proj + A * r * n / (n + M))
    r = sum(a for _, a in use) / sum(q for q, _ in use) - 1
    return max(0.0, proj * (1 + A * r * n / (n + M)))

def score(rs, cfg):
    e0 = np.array([abs(a - q) for _, _, q, a, _ in rs])
    e1 = np.array([abs(a - adjust(q, past, *cfg)) for _, _, q, a, past in rs])
    d = e1 - e0
    return e0.mean(), e1.mean(), d.mean(), d.std(ddof=1) / np.sqrt(len(d))

train = [r for r in rows if 4 <= r[0] <= 10]; test = [r for r in rows if r[0] >= 11]
grid = list(itertools.product((3, 5, 8, 99), (2, 4, 8, 16), (0.25, 0.5, 0.75, 1.0), ("add", "ratio")))
best = sorted(grid, key=lambda c: score(train, c)[2])[:5]
print(f"player-games: train (weeks 4-10) {len(train)}, test (weeks 11-15) {len(test)}")
print("best settings on weeks 4-10, then checked on weeks 11-15 (avg points off per player; negative change = better):")
for c in best:
    a, b, d, se = score(train, c); a2, b2, d2, se2 = score(test, c)
    print(f"  last {c[0]:2} games, shrink {c[1]:2}, weight {c[2]:.2f}, {c[3]:5}: train {a:.3f} -> {b:.3f} ({d:+.3f} +/- {se:.3f})   "
          f"test {a2:.3f} -> {b2:.3f} ({d2:+.3f} +/- {se2:.3f})")

# Does a cold streak predict a miss? Players who missed their last 3+ projections by a lot.
print("\nstreaks (weeks 4-15): next-game actual / projection")
for label, test_fn in (("missed last 3 by 25%+", lambda u: len(u) >= 3 and all(a < 0.75 * q for q, a in u[-3:])),
                       ("beat last 3 by 25%+", lambda u: len(u) >= 3 and all(a > 1.25 * q for q, a in u[-3:])),
                       ("everyone else", None)):
    sel = [r for r in rows if r[0] >= 4 and (test_fn(r[4]) if test_fn else True)]
    q = sum(r[2] for r in sel); a = sum(r[3] for r in sel)
    print(f"  {label:24} {len(sel):5} player-games   actual {a / q:.2f} x projection")
by_pos = {}
for pos in ("QB", "RB", "WR", "TE", "DEF"):
    rs = [r for r in rows if r[0] >= 4 and r[1] == pos]
    if rs: by_pos[pos] = score(rs, best[0])
print("\nby position, best setting, weeks 4-15:", {k: f"{v[2]:+.3f}+/-{v[3]:.3f}" for k, v in by_pos.items()})

# How sure is the streak result? Bootstrap the actual/projection ratio of each streak group vs. everyone else.
rng = np.random.default_rng(1)
base = [r for r in rows if r[0] >= 4]
for label, fn in (("missed last 3 by 25%+", lambda u: len(u) >= 3 and all(a < 0.75 * q for q, a in u[-3:])),
                  ("beat last 3 by 25%+", lambda u: len(u) >= 3 and all(a > 1.25 * q for q, a in u[-3:]))):
    g = np.array([(r[2], r[3]) for r in base if fn(r[4])]); o = np.array([(r[2], r[3]) for r in base if not fn(r[4])])
    diffs = []
    for _ in range(2000):
        gi = g[rng.integers(0, len(g), len(g))]; oi = o[rng.integers(0, len(o), len(o))]
        diffs.append(gi[:, 1].sum() / gi[:, 0].sum() - oi[:, 1].sum() / oi[:, 0].sum())
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    print(f"  {label:24} vs everyone else: {np.mean(diffs):+.3f} (95% range {lo:+.3f} to {hi:+.3f})")
