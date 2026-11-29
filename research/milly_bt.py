"""THE Milly engine backtest: 5 lineups per past NFL main slate, judged against the REAL winning score of that
week's DraftKings Millionaire Maker (DraftKings Network recaps) and against a 150,000-entry field model.

Usage: python3 research/milly_bt.py [slate range a:b]
"""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as B
B.SPORT = "nfl"
_argv = sys.argv; sys.argv = [_argv[0], "nfl"]      # tourney_bt reads its sport from argv at import
from tourney_bt import q_beaten, lu_scores
sys.argv = _argv; B.SPORT = "nfl"
WIN = {"2026-09-20": 232.38, "2026-09-27": 239.8, "2026-10-04": 234.2, "2026-10-11": 250.06, "2026-10-18": 210.5,
       "2026-10-25": 225.42, "2026-11-01": 259.08, "2026-11-08": 221.38, "2026-11-15": 270.26, "2026-11-22": 219.3}
N = 150000
rng = np.random.default_rng(21); B.rng = np.random.default_rng(22)

def p_first(field_scores, cand_scores):
    """Mean over sims of P(no opponent in an N-entry field beats the lineup) = (1 - q)^(N-1)."""
    q = q_beaten(field_scores, cand_scores)
    return np.exp((N - 1) * np.log1p(-np.clip(q, 0, 1 - 1e-12))).mean(0)

def pick(cands, value, P, k=5, distinct_qb=False, max_shared=6):
    order = np.argsort(-value); chosen = []
    for c in order:
        lu = cands[c]
        qb = next(i for i in lu if P[i]["pos"] == "QB")
        if distinct_qb and any(next(i for i in ch if P[i]["pos"] == "QB") == qb for ch in chosen): continue
        if all(len(lu & ch) <= max_shared for ch in chosen): chosen.append(lu)
        if len(chosen) == k: break
    return chosen

def run():
    slates = B.build_slates()
    a, b = (sys.argv[1] if len(sys.argv) > 1 else ":").split(":")
    slates = slates[int(a) if a else 0: int(b) if b else None]
    for sl in slates:
        date = sl["label"].split()[-1]
        if date not in WIN: continue
        P = [p for p in sl["players"] if p["status"] not in B.NEVER]
        act = np.array([p["act"] for p in P]); proj = np.array([p["proj"] for p in P])
        base = B.Model(P); stk1 = B.Model(P, stack=1, no_def_vs_off=True)
        stk2 = B.Model(P, stack=2, no_def_vs_off=True, bringback=True)
        stk1bb = B.Model(P, stack=1, no_def_vs_off=True, bringback=True)
        def field(n):
            out = []
            for k in range(n):
                lu = (stk1 if k % 2 else base).solve(proj * np.exp(rng.normal(0, .15, len(P))))
                if lu: out.append(lu)
            return out
        simf = field(80); evalf = field(400)
        ev_act = np.array([act[list(lu)].sum() for lu in evalf])
        own = np.zeros(len(P))
        for lu in simf: own[list(lu)] += 1 / len(simf)
        draws = B.simulate(P, 300)
        def gen(n, rule, mix, lev=0.0, offset=0):
            out = set()
            for k in range(n):
                v = (1 - mix) * proj + mix * draws[(k + offset) % 300]
                if lev: v = v * (1 - lev * own)
                m = {"mixed": stk2 if k % 3 else stk1, "milli": stk2 if k % 3 else stk1bb}[rule]
                lu = m.solve(v)
                if lu: out.add(lu)
            return list(out)
        poolT = gen(250, "mixed", 0.5)
        poolM = gen(150, "milli", 0.5) + gen(150, "milli", 1.0, offset=150)
        sims = B.simulate(P, 1500); fs = lu_scores(simf, sims)
        def t_score(c):
            cs = lu_scores(c, sims); line = np.percentile(fs, 99, axis=1, keepdims=True); mx = fs.max(1, keepdims=True)
            return (cs >= line).mean(0) + 2 * (cs > mx).mean(0)
        def w_score(c): return p_first(fs, lu_scores(c, sims))
        tT = t_score(poolT)
        def pick_game(cands, value, k=5):     # each lineup's QB from a different game
            order = np.argsort(-value); chosen, games = [], set()
            for c in order:
                g = P[next(i for i in cands[c] if P[i]["pos"] == "QB")]["game"] if False else None
                qb = next(i for i in cands[c] if P[i]["pos"] == "QB"); g = tuple(sorted((P[qb]["team"], P[qb]["opp"] or "")))
                if g in games: continue
                if all(len(cands[c] & ch) <= 6 for ch in chosen): chosen.append(cands[c]); games.add(g)
                if len(chosen) == k: break
            return chosen
        variants = {
            "T  tournament engine (top 5)": pick(poolT, tT, P),
            "TQ tournament, different QBs": pick(poolT, tT, P, distinct_qb=True),
            "TG tournament, different games": pick_game(poolT, tT),
            "TB tournament, bigger pool (T+M)": pick(poolT + poolM, t_score(poolT + poolM), P),
        }
        win = WIN[date]
        row = {"label": sl["label"], "winning_score": win, "field_top": float(ev_act.max())}
        for name, lus in variants.items():
            sc = np.array([act[list(lu)].sum() for lu in lus])
            q = q_beaten(ev_act[None, :], sc[None, :])[0]
            row[name] = dict(best=float(sc.max()), gap=float(sc.max() - win), beat=bool(sc.max() >= win),
                             pfirst=float(np.exp((N - 1) * np.log1p(-np.clip(q, 0, 1 - 1e-12))).max()),
                             top001=float((q.min() * N) <= 150), mean=float(sc.mean()))
        print(json.dumps(row), flush=True)

if __name__ == "__main__":
    run()
