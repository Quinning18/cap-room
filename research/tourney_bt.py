"""Tournament-engine experiments on past slates (actual DraftKings results).

For each slate: one shared evaluation field of 400 opponent lineups (optimizer on noisy Sleeper projections,
half stacked in NFL) scored on actual results, one shared 80-lineup "simulated field" the engine sees, and
several engine variants that each pick 20 lineups. Each variant is judged on actual results:
  - roi:   actual return of its 20 lineups in a 1,000-entry, DraftKings-style payout table (per $1 entry)
  - best:  percentile of its best lineup in the evaluation field
  - top1 / win: best lineup reached the field's 99th percentile / beat every field lineup
  - avg:   average percentile of its 20 lineups

Usage: python3 research/tourney_bt.py nba|nfl [slate index range a:b] > results file
"""
import sys, os, json, collections, statistics as st
import math
import numpy as np
ERFC = np.frompyfunc(math.erfc, 1, 1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as B

SPORT = sys.argv[1]; B.SPORT = SPORT
RANGE = sys.argv[2] if len(sys.argv) > 2 else ":"
rng = np.random.default_rng(11); B.rng = np.random.default_rng(12)
N_ENTRIES = 1000

def payout_table(size, fee=1.0):
    pool = fee * size * 0.87; paid = max(1, round(size * 0.2)); min_cash = min(2 * fee, pool / paid)
    w = np.arange(1, paid + 1, dtype=float) ** -1.1
    return min_cash + max(0, pool - paid * min_cash) * w / w.sum()
TABLE = payout_table(N_ENTRIES)

def q_beaten(field_scores, x):
    """Share of opponents scoring above x: empirical where enough field lineups are above, normal tail beyond.
    field_scores: (S, F); x: (S, C) -> (S, C)"""
    srt = np.sort(field_scores, axis=1); F = srt.shape[1]
    above = np.stack([F - np.searchsorted(srt[s], x[s], side='right') for s in range(srt.shape[0])])
    mu = field_scores.mean(1, keepdims=True); sd = field_scores.std(1, keepdims=True) + 1e-9
    tail = 0.5 * ERFC((x - mu) / sd / np.sqrt(2)).astype(float)
    return np.where(above >= 8, above / F, tail)

def expected_payout(q, draws=1):
    rank = 1 + rng.binomial(N_ENTRIES - 1, np.clip(q, 0, 1))
    pay = np.where(rank <= len(TABLE), TABLE[np.minimum(rank, len(TABLE)) - 1], 0.0)
    return pay

def lu_scores(lus, outcomes):   # outcomes (S, P) -> (S, L)
    return np.stack([outcomes[:, list(lu)].sum(1) for lu in lus], 1)

def pick(cands, value, size, k=20):
    order = np.argsort(-value); chosen = []
    for c in order:
        if all(len(cands[c] & ch) <= size - 3 for ch in chosen): chosen.append(cands[c])
        if len(chosen) == k: break
    return chosen

def run():
    slates = [s for s in B.build_slates() if 'wk1 2026-11-01' not in s['label']]
    a, b = RANGE.split(':'); slates = slates[int(a) if a else 0: int(b) if b else None]
    size = 9 if SPORT == 'nfl' else 8
    rows = []
    for sl in slates:
        P = [p for p in sl['players'] if p['status'] not in B.NEVER]
        act = np.array([p['act'] for p in P]); proj = np.array([p['proj'] for p in P]); sal = np.array([p['salary'] for p in P])
        base = B.Model(P)
        stk1 = B.Model(P, stack=1, no_def_vs_off=True) if SPORT == 'nfl' else base
        stk2 = B.Model(P, stack=2, no_def_vs_off=True, bringback=True) if SPORT == 'nfl' else base
        def field_of(n):
            out = []
            for k in range(n):
                lu = (stk1 if SPORT == 'nfl' and k % 2 else base).solve(proj * np.exp(rng.normal(0, .15, len(P))))
                if lu: out.append(lu)
            return out
        evalf = field_of(400); simf = field_of(80)
        if len(evalf) < 200 or len(simf) < 40: print('skip', sl['label'], flush=True); continue
        ev_act = np.array([act[list(lu)].sum() for lu in evalf]); p99, fmax = np.percentile(ev_act, 99), ev_act.max()
        own = np.zeros(len(P))
        for lu in simf: own[list(lu)] += 1 / len(simf)
        # candidate pools
        draws = B.simulate(P, 250)
        def gen(n, mix=0.5, lev=0.0, rule='mixed'):
            out = set()
            for k in range(n):
                v = (1 - mix) * proj + mix * draws[k]
                if lev: v = v * (1 - lev * own)
                if SPORT == 'nba': m = base
                elif rule == 'stack2': m = stk2
                elif rule == 'stack1': m = stk1
                else: m = stk2 if k % 3 else stk1
                lu = m.solve(v)
                if lu: out.add(lu)
            return list(out)
        poolA = gen(250)                      # same generator as the app (more of it)
        poolF = gen(125, mix=1.0)             # full simulated outcomes: more ceiling
        poolL = gen(250, lev=0.35)            # leverage: discount players the field plays a lot
        pools = {'A': poolA, 'F': poolF, 'L': poolL}
        if SPORT == 'nfl':
            pools['S2'] = gen(150, rule='stack2'); pools['S1'] = gen(150, rule='stack1')
        sims = B.simulate(P, 1500)
        simf_sc = lu_scores(simf, sims)
        def score_top1win(c):
            cs = lu_scores(c, sims); line = np.percentile(simf_sc, 99, axis=1, keepdims=True); mx = simf_sc.max(1, keepdims=True)
            return (cs >= line).mean(0) + 2 * (cs > mx).mean(0)
        def score_payout(c):
            cs = lu_scores(c, sims); return expected_payout(q_beaten(simf_sc, cs)).mean(0)
        variants = {
            'V0 current (70 cands, top1+2win)': pick(poolA[:70], score_top1win(poolA[:70]), size),
            'V1 250 cands, top1+2win': pick(poolA, score_top1win(poolA), size),
            'V2 250 cands, payout pick': pick(poolA, score_payout(poolA), size),
        }
        mixed = poolA[:125] + poolF
        variants['V3 ceiling mix, payout pick'] = pick(mixed, score_payout(mixed), size)
        variants['V4 leverage, payout pick'] = pick(poolL, score_payout(poolL), size)
        floor = 49000 if SPORT == 'nfl' else 49500
        rich = [lu for lu in poolA if sal[list(lu)].sum() >= floor]
        if len(rich) >= 30: variants[f'V5 salary >= {floor}, payout pick'] = pick(rich, score_payout(rich), size)
        allc = poolA + poolF + poolL
        variants['V6 all pools, payout pick'] = pick(allc, score_payout(allc), size)
        if SPORT == 'nfl':
            variants['V7 all QB+2+bring-back, payout'] = pick(pools['S2'], score_payout(pools['S2']), size)
            variants['V8 all QB+1, payout'] = pick(pools['S1'], score_payout(pools['S1']), size)
        row = {'label': sl['label']}
        for name, lus in variants.items():
            sc = np.array([act[list(lu)].sum() for lu in lus])
            pct = np.array([(ev_act < s).mean() for s in sc])
            # actual expected return per $1 entry in a 1,000-entry contest (average over 400 rank draws)
            qt = q_beaten(ev_act[None, :], sc[None, :])[0]
            roi = float(expected_payout(np.tile(qt, (400, 1))).mean())
            row[name] = dict(roi=float(roi), best=float(pct.max()), top1=bool(sc.max() >= p99), win=bool(sc.max() > fmax), avg=float(pct.mean()),
                             sal=float(np.mean([sal[list(lu)].sum() for lu in lus])), own=float(np.mean([own[list(lu)].sum() for lu in lus])))
        rows.append(row)
        print(json.dumps(row), flush=True)

if __name__ == '__main__':
    run()
