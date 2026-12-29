"""Weekly Millionaire Maker ingestion: find new DraftKings Network winner recaps and add them to milly_winners.json.

    python3 research/milly_update.py            list new recaps and propose each winning lineup
    python3 research/milly_update.py --add N    add the proposed lineup for week N (after checking it against the recap)

The recap is prose (the full lineup is usually an image), but it names every winning player with their points.
This script matches the names it finds against that week's main-slate DraftKings players and looks for the one
legal 9-player lineup (salary cap, positions) whose points add up to the published winning score. Recap text is
kept only in research/.cache (git-ignored); the repository stores the structured lineup and the source link.
After adding, run `python3 research/milly_analysis.py` to verify the score and refresh docs/milly.json.
"""
import sys, os, re, json, html, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import milly_analysis as M
from milly_analysis import B

WP = "https://dknetwork.draftkings.com/wp-json/wp/v2/posts"
WINNERS = os.path.join(HERE, "milly_winners.json")
NEED = {"QB": 1, "RB": 2, "WR": 3, "TE": 1, "DST": 1}   # plus one FLEX (RB/WR/TE)

def recaps():
    posts = M.cached("recap_index.json", f"{WP}?search=millionaire%20winning%20lineup&per_page=20&_fields=id,date,link,title,slug")
    out = []
    for p in posts:
        t = html.unescape(p["title"]["rendered"])
        m = re.search(r"NFL Millionaire Winning Lineup.*Week (\d+)", t, re.I)
        if m: out.append(dict(week=int(m.group(1)), date=p["date"][:10], link=p["link"], slug=p["slug"]))
    return out

def recap_text(slug):
    post = M.cached(f"recap_{slug}.json", f"{WP}?slug={slug}&_fields=date,content")[0]
    return html.unescape(re.sub(r"<[^>]+>", " ", post["content"]["rendered"]))

def main_gid(sunday):
    hist = json.load(open(os.path.join(HERE, "nightly", "history.json")))
    nfl = [h for h in hist if h.get("sport") == "nfl" and h.get("date") == sunday]
    return int(max(nfl, key=lambda h: h.get("games", 0))["gid"]) if nfl else None

def legal(lu):
    c = {k: sum(p["pos"] == k for p in lu) for k in NEED}
    return (sum(p["salary"] for p in lu) <= 50000 and c["QB"] == 1 and c["DST"] == 1 and c["RB"] >= 2 and c["WR"] >= 3 and c["TE"] >= 1
            and c["RB"] + c["WR"] + c["TE"] == 7)

def propose(r):
    from datetime import date, timedelta
    text = recap_text(r["slug"])
    sunday = (date.fromisoformat(r["date"]) - timedelta(days=1)).isoformat()
    gid = main_gid(sunday)
    totals = [float(x) for x in re.findall(r"(\d{3}\.\d+)\s*FPTS", text) if 120 <= float(x) <= 400]
    winner = re.search(r"entry from\s+(?:user\s+)?(?!the\b)(\S+)", text)
    out = dict(week=r["week"], date=sunday, gid=gid, winner=winner.group(1).strip(" .,'\u2018\u2019") if winner else None,
               score=max(totals) if totals else None, source=r["link"], players=None)
    if not gid:
        print(f"week {r['week']}: no main-slate DraftKings ID in nightly history for {sunday}; look it up and add it by hand"); return out
    players = M.players_for(r["week"], gid)
    # every player in the winning lineup is written as "Name (12.3 FPTS)", defenses as "Jets DST (13 FPTS)"
    named = []
    for name, pts in re.findall(r"([A-Z][\w.'\u2019\- ]{1,40}?)\s*\(\s*(-?[\d.]+)\s*FPTS\s*\)", text):
        n = B.norm(name.replace(" DST", "").replace(" D/ST", ""))
        for p in players:
            pn = B.norm(p["name"])
            if (n == pn or n.endswith(" " + pn)) and abs(p["act"] - float(pts)) <= (M.TOLERANCE if p["pos"] == "DST" else 1.5) and p not in named:
                named.append(p)
    if out["score"]:
        fits = [lu for lu in itertools.combinations(named, 9) if legal(lu) and abs(sum(p["act"] for p in lu) - out["score"]) <= M.TOLERANCE] \
            if len(named) <= 22 else []
        fits.sort(key=lambda lu: abs(sum(p["act"] for p in lu) - out["score"]))
        exact = [lu for lu in fits if abs(sum(p["act"] for p in lu) - out["score"]) <= 0.05]
        if len(fits) == 1 or len(exact) == 1:
            out["players"] = [p["name"] for p in (exact or fits)[0]]
        print(f"week {r['week']} ({sunday}, slate {gid}): winner {out['winner']}, {out['score']} points; {len(named)} slate players named in the recap, "
              f"{len(exact)} legal lineup(s) match the score exactly, {len(fits)} within {M.TOLERANCE} points (our DST scoring can miss rare plays)")
    for lu in (fits[:3] if out["score"] else []):
        print("   ", ", ".join(f"{p['name']} {p['pos']} ${p['salary']} {p['act']:.2f}" for p in lu), f"= {sum(p['act'] for p in lu):.2f}")
    if not out["players"]:
        print("    no single match: read the recap and list the players by hand:", r["link"])
        print("    named:", ", ".join(f"{p['name']} ({p['pos']}, {p['act']:.1f})" for p in named))
    return out

def save(p):
    W = json.load(open(WINNERS)); W.append(p); W.sort(key=lambda w: w["week"])
    with open(WINNERS, "w") as f:
        f.write("[\n" + ",\n".join(" " + json.dumps(w, ensure_ascii=False) for w in W) + "\n]\n")

def new_recaps():
    have = {w["week"] for w in json.load(open(WINNERS))}
    idx = os.path.join(M.CACHE, "recap_index.json")
    if os.path.exists(idx): os.remove(idx)      # refresh so new weeks appear
    return sorted([r for r in recaps() if r["week"] not in have], key=lambda r: r["week"])

def auto():
    """Used by nightly.py: add each new week whose recap matches exactly one legal lineup, keep it only if
    milly_analysis.py verifies it, and return report lines."""
    import subprocess
    notes = []
    for r in new_recaps():
        p = propose(r)
        if not (p["players"] and p["winner"] and p["score"]):
            notes.append(f"Week {r['week']} recap found but no single matching lineup: add it by hand ({r['link']})"); continue
        before = open(WINNERS).read(); save(p)
        ok = subprocess.run([sys.executable, os.path.join(HERE, "milly_analysis.py")], capture_output=True, text=True)
        if ok.returncode != 0 or "PROBLEM" in ok.stdout:
            open(WINNERS, "w").write(before)
            notes.append(f"Week {r['week']} lineup did not verify against the published score; not added ({r['link']})"); continue
        notes.append(f"ADDED week {r['week']} winner {p['winner']} ({p['score']}): {', '.join(p['players'])}. "
                     "Commit research/milly_winners.json, research/milly_features.json and docs/milly.json.")
    return notes

def main():
    new = new_recaps()
    if not new:
        print("no new Millionaire recaps (latest on file: week %d)" % max(w["week"] for w in json.load(open(WINNERS)))); return 0
    proposals = [propose(r) for r in new]
    if "--add" in sys.argv:
        wk = int(sys.argv[sys.argv.index("--add") + 1])
        p = next((x for x in proposals if x["week"] == wk), None)
        if not p or not p["players"] or not p["winner"] or not p["score"]:
            print(f"week {wk}: no complete proposal to add; edit research/milly_winners.json by hand"); return 1
        save(p)
        print(f"added week {wk}; now run: python3 research/milly_analysis.py")
    return 0

if __name__ == "__main__":
    sys.exit(main())
