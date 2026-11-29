"""Summarize tourney_bt.py output files: per-variant averages and paired differences vs the current engine."""
import sys, json, statistics as st, collections

rows = []
for f in sys.argv[1:]:
    for line in open(f):
        if line.startswith('{'): rows.append(json.loads(line))
by = collections.defaultdict(list)
for r in rows:
    for k, v in r.items():
        if k != 'label': by[k].append((r['label'], v))
base = 'V0 current (70 cands, top1+2win)'
print(f"{len(rows)} slates\n")
print(f"{'variant':38} {'return/$1':>9} {'vs now':>14} {'best pct':>8} {'top 1%':>7} {'won':>5} {'avg pct':>7} {'own':>5}")
b = dict(by[base])
for k, vals in by.items():
    rets = [v['roi'] for _, v in vals]
    diffs = [v['roi'] - b[l]['roi'] for l, v in vals if l in b]
    se = st.stdev(diffs) / len(diffs) ** .5 if len(diffs) > 1 else 0
    vs = '' if k == base else f"{st.mean(diffs):+.2f} ±{se:.2f}"
    print(f"{k:38} {st.mean(rets):9.2f} {vs:>14} {st.mean(v['best'] for _, v in vals):8.3f} {st.mean(v['top1'] for _, v in vals):7.0%} "
          f"{st.mean(v['win'] for _, v in vals):5.0%} {st.mean(v['avg'] for _, v in vals):7.2f} {st.mean(v['own'] for _, v in vals):5.2f}")
