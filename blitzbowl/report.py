"""Turn a round-robin CSV (from blitzbowl.roundrobin) into a Markdown report.

    python -m blitzbowl.report results/roundrobin.csv --out results/roundrobin_report.md
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import Counter, defaultdict

from .engine import load_boards, load_teams


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def bradley_terry(games, teams, iters=500):
    """Ratings on an Elo-like scale (a 100-point gap is about a 64% expected share). Draws count half."""
    w = defaultdict(float)
    n = defaultdict(float)
    for a, b, s in games:
        w[a] += s
        w[b] += 1 - s
        n[(a, b)] += 1
        n[(b, a)] += 1
    p = {t: 1.0 for t in teams}
    for _ in range(iters):
        new = {}
        for t in teams:
            den = sum(n[(t, u)] / (p[t] + p[u]) for u in teams if u != t and n[(t, u)])
            new[t] = (w[t] + 0.5) / den if den else p[t]   # +0.5 keeps an all-loss team finite
        g = math.exp(sum(math.log(v) for v in new.values()) / len(new))
        p = {t: v / g for t, v in new.items()}
    return {t: 1500 + 400 * math.log10(v) for t, v in p.items()}


def pct(x):
    return f"{100 * x:.0f}%"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.csv)))
    teams_meta, boards_meta = load_teams(), load_boards()
    name = {k: teams_meta[k].name for k in teams_meta}
    pitch = {k: boards_meta[k].name if not isinstance(boards_meta[k], dict) else boards_meta[k]["name"]
             for k in boards_meta}
    teams = sorted({r["team_a"] for r in rows} | {r["team_b"] for r in rows}, key=lambda t: name[t])
    boards = sorted({r["board"] for r in rows})

    # per-team perspective records
    rec = defaultdict(list)          # team -> list of dict(opp, board, share, pf, pa, stats, first)
    games = []
    ends = Counter()
    first_share = []
    for r in rows:
        s = {"A": 1.0, "B": 0.0, "draw": 0.5}[r["result"]]
        games.append((r["team_a"], r["team_b"], s))
        ends[r["end_reason"]] += 1
        first_share.append(s if r["a_first"] == "1" else 1 - s)
        for side, other, sh in (("a", "b", s), ("b", "a", 1 - s)):
            t = r[f"team_{side}"]
            st = {k[:-2]: float(v) for k, v in r.items() if k.endswith("_" + side) and k not in ("team_a", "team_b", "score_a", "score_b")}
            rec[t].append({"opp": r[f"team_{other}"], "board": r["board"], "share": sh,
                           "pf": int(r[f"score_{side}"]), "pa": int(r[f"score_{other}"]),
                           "win": sh == 1.0, "draw": sh == 0.5, "stats": st,
                           "first": (r["a_first"] == "1") == (side == "a")})
    bt = bradley_terry(games, teams)
    order = sorted(teams, key=lambda t: -bt[t])
    per_pair = len(rows) // max(1, len(teams) * (len(teams) - 1) // 2)

    L = []
    out = L.append
    out("# Blitz Bowl (4th edition) round robin: AI vs AI")
    out("")
    out(f"Every team played every other team **{per_pair} times**: {len(rows):,} matches between {len(teams)} teams, "
        f"rotated through the {len(boards)} pitches (so each pitch gets 6 or 7 matches of every pairing). In each pairing the teams swap ends and who takes the first turn, "
        "so neither side keeps an advantage. Both teams are run by the same heuristic AI (search depth "
        "1, the browser's \"Quick\" setting), so these figures show how each team does **when this AI plays it**. "
        "A human coach, or a stronger AI, may get more from some teams than others.")
    out("")
    out("**How to read the numbers.** *Share* is wins plus half the draws, divided by matches played. "
        "50% is an even record. *Rating* is a Bradley–Terry strength on an Elo-like scale: it accounts for who each team played. "
        "The average is 1500, and a 100-point gap means about a 64% expected share. "
        f"With {per_pair} matches in a single pairing, a 95% range on that pairing's share is roughly ±14 points. "
        "So single head-to-head cells are rough; the team totals (about "
        f"{per_pair * (len(teams) - 1):,} matches each) are much firmer.")
    out("")

    # 1. Ranking
    out("## 1. Overall ranking")
    out("")
    out("| # | Team | Rating | Share (95% range) | W | D | L | Points for | Points against | Avg margin |")
    out("|--:|---|--:|---|--:|--:|--:|--:|--:|--:|")
    for i, t in enumerate(order, 1):
        R = rec[t]
        n = len(R)
        sh = sum(x["share"] for x in R)
        lo, hi = wilson(sh, n)
        w = sum(x["win"] for x in R)
        d = sum(x["draw"] for x in R)
        pf = sum(x["pf"] for x in R) / n
        pa = sum(x["pa"] for x in R) / n
        out(f"| {i} | {name[t]} | {bt[t]:.0f} | {pct(sh / n)} ({pct(lo)}–{pct(hi)}) | {w} | {d} | {n - w - d} | "
            f"{pf:.1f} | {pa:.1f} | {pf - pa:+.1f} |")
    out("")
    top, bot = order[0], order[-1]
    out(f"The spread from top to bottom is {bt[top] - bt[bot]:.0f} rating points: the AI's {name[top]} would expect about "
        f"{pct(1 / (1 + 10 ** ((bt[bot] - bt[top]) / 400)))} against its {name[bot]}.")
    out("")

    # 2. Tiers
    out("## 2. Tiers")
    out("")
    tiers = [("Strong (≥ 1600)", lambda v: v >= 1600), ("Above average (1530–1599)", lambda v: 1530 <= v < 1600),
             ("Average (1470–1529)", lambda v: 1470 <= v < 1530), ("Below average (1400–1469)", lambda v: 1400 <= v < 1470),
             ("Weak (< 1400)", lambda v: v < 1400)]
    for label, f in tiers:
        ts = [name[t] for t in order if f(bt[t])]
        out(f"- **{label}:** {', '.join(ts) if ts else '—'}")
    out("")

    # 3. Head-to-head
    out("## 3. Head to head")
    out("")
    out("Each cell is the **row team's share** against the column team. Teams are in ranking order. "
        "**Bold** marks 70% or more, *italic* marks 30% or less.")
    out("")
    abbr = {t: "".join(w[0] for w in name[t].split())[:3].upper() if len(name[t].split()) > 1 else name[t][:3].upper()
            for t in teams}
    # make codes unique
    seen = Counter(abbr.values())
    for t in teams:
        if seen[abbr[t]] > 1:
            abbr[t] = name[t][:4].upper()
    pair = defaultdict(lambda: [0.0, 0])
    for a_, b_, s in games:
        pair[(a_, b_)][0] += s
        pair[(a_, b_)][1] += 1
        pair[(b_, a_)][0] += 1 - s
        pair[(b_, a_)][1] += 1
    out("| | " + " | ".join(abbr[t] for t in order) + " |")
    out("|---|" + "--:|" * len(order))
    for t in order:
        cells = []
        for u in order:
            if t == u:
                cells.append("·")
                continue
            s, n = pair[(t, u)]
            if not n:
                cells.append("–")
                continue
            v = s / n
            c = f"{100 * v:.0f}"
            cells.append(f"**{c}**" if v >= 0.7 else f"*{c}*" if v <= 0.3 else c)
        out(f"| {abbr[t]} {name[t]} | " + " | ".join(cells) + " |")
    out("")
    out("Codes: " + "; ".join(f"{abbr[t]} = {name[t]}" for t in order) + ".")
    out("")

    # Upsets: results that differ most from rating expectation
    out("### Matchups that break the ranking")
    out("")
    out("These are the pairings where the result differs most from what the two ratings predict. "
        "They hint at matchup effects: a team that is good in general but struggles against a particular style. "
        f"With {per_pair} matches a pairing, a gap under about 15 points may be chance.")
    out("")
    out("| Team | vs | Expected share | Actual share | Gap |")
    out("|---|---|--:|--:|--:|")
    gaps = []
    for t, u in ((t, u) for t in teams for u in teams if name[t] < name[u]):
        s, n = pair[(t, u)]
        if not n:
            continue
        exp = 1 / (1 + 10 ** ((bt[u] - bt[t]) / 400))
        gaps.append((abs(s / n - exp), t, u, exp, s / n))
    for g, t, u, exp, act in sorted(gaps, reverse=True)[:12]:
        if act < exp:
            t, u, exp, act = u, t, 1 - exp, 1 - act
        out(f"| {name[t]} | {name[u]} | {pct(exp)} | {pct(act)} | {100 * (act - exp):+.0f} |")
    out("")

    # 4. Pitches
    out("## 4. Pitches")
    out("")
    out("Each cell is the team's share on that pitch, against all opponents "
        f"(about {per_pair * (len(teams) - 1) // len(boards)} matches a cell, so ±10 points is within chance). "
        "The last two columns name the team's best and worst pitch.")
    out("")
    out("| Team | " + " | ".join(pitch[b] for b in boards) + " | Best | Worst |")
    out("|---|" + "--:|" * len(boards) + "---|---|")
    pb_all = defaultdict(list)
    for t in order:
        cells = []
        vals = {}
        for b in boards:
            R = [x for x in rec[t] if x["board"] == b]
            v = sum(x["share"] for x in R) / len(R) if R else 0
            vals[b] = v
            cells.append(f"{100 * v:.0f}")
        best = max(vals, key=vals.get)
        worst = min(vals, key=vals.get)
        out(f"| {name[t]} | " + " | ".join(cells) + f" | {pitch[best]} | {pitch[worst]} |")
    out("")
    out("How each pitch plays, averaged over all its matches:")
    out("")
    out("| Pitch | Matches | Points per team | TDs per team | Knockdowns per team | Injuries per team | Draws | Spread of team shares |")
    out("|---|--:|--:|--:|--:|--:|--:|--:|")
    for b in boards:
        B = [r for r in rows if r["board"] == b]
        nb = len(B)
        ppt = sum(int(r["score_a"]) + int(r["score_b"]) for r in B) / (2 * nb)
        tds = sum(float(r["tds_a"]) + float(r["tds_b"]) for r in B) / (2 * nb)
        kd = sum(float(r["knockdowns_caused_a"]) + float(r["knockdowns_caused_b"]) for r in B) / (2 * nb)
        inj = sum(float(r["injuries_caused_a"]) + float(r["injuries_caused_b"]) for r in B) / (2 * nb)
        dr = sum(r["result"] == "draw" for r in B) / nb
        shares = []
        for t in teams:
            R = [x for x in rec[t] if x["board"] == b]
            if R:
                shares.append(sum(x["share"] for x in R) / len(R))
        sd = math.sqrt(sum((v - 0.5) ** 2 for v in shares) / len(shares))
        out(f"| {pitch[b]} | {nb:,} | {ppt:.1f} | {tds:.2f} | {kd:.1f} | {inj:.1f} | {pct(dr)} | {100 * sd:.1f} |")
    out("")
    out("*Spread of team shares* is the standard deviation of the teams' shares on that pitch, in points. "
        "A higher figure means team choice matters more there.")
    out("")

    # 5. Style
    out("## 5. How each team plays")
    out("")
    out("Averages per match for the team (not its opponent). *TD pts* and *Card pts* split its scoring between "
        "touchdowns and Challenge cards.")
    out("")
    cols = [("td_points", "TD pts"), ("card_points", "Card pts"), ("tds", "TDs"), ("knockdowns_caused", "Knockdowns"),
            ("injuries_caused", "Injuries"), ("blocks", "Blocks"), ("throws", "Throws"), ("throws_ok", "Completed"),
            ("fumbles", "Fumbles"), ("sent_off", "Sent off")]
    out("| Team | " + " | ".join(c[1] for c in cols) + " | Conceded |")
    out("|---|" + "--:|" * (len(cols) + 1))
    for t in order:
        R = rec[t]
        n = len(R)
        vals = [sum(x["stats"].get(k, 0) for x in R) / n for k, _ in cols]
        out(f"| {name[t]} | " + " | ".join(f"{v:.1f}" if v >= 1 or v == 0 else f"{v:.2f}" for v in vals)
            + f" | {sum(x['pa'] for x in R) / n:.1f} |")
    out("")

    # 6. Strengths & weaknesses
    out("## 6. Strengths and weaknesses by team")
    out("")
    out("Best and worst three opponents (share), best and worst pitch, and the stats where the team is furthest "
        "above or below the average team.")
    out("")
    stat_keys = [k for k, _ in cols if k not in ("sent_off", "td_points")]
    avg = {k: sum(x["stats"].get(k, 0) for t in teams for x in rec[t]) / sum(len(rec[t]) for t in teams) for k in stat_keys}
    label = dict(cols)
    for t in order:
        R = rec[t]
        n = len(R)
        opp = sorted(((pair[(t, u)][0] / pair[(t, u)][1], u) for u in teams if u != t and pair[(t, u)][1]), reverse=True)
        pv = {b: sum(x["share"] for x in R if x["board"] == b) / sum(1 for x in R if x["board"] == b)
              for b in boards if any(x["board"] == b for x in R)}
        rel = {k: (sum(x["stats"].get(k, 0) for x in R) / n) / avg[k] - 1 for k in stat_keys if avg[k] > 0}
        hi = [k for k in sorted(rel, key=rel.get, reverse=True) if rel[k] >= 0.1][:3]
        lo = [k for k in sorted(rel, key=rel.get) if rel[k] <= -0.1][:3]
        fs = [x["share"] for x in R if x["first"]] or [0]
        ss = [x["share"] for x in R if not x["first"]] or [0]
        out(f"**{name[t]}** (rating {bt[t]:.0f}, share {pct(sum(x['share'] for x in R) / n)})")
        out(f"- Best against: " + ", ".join(f"{name[u]} {pct(v)}" for v, u in opp[:3]))
        out(f"- Worst against: " + ", ".join(f"{name[u]} {pct(v)}" for v, u in opp[-3:][::-1]))
        out(f"- Pitches: best {pitch[max(pv, key=pv.get)]} ({pct(max(pv.values()))}), "
            f"worst {pitch[min(pv, key=pv.get)]} ({pct(min(pv.values()))})")
        out(f"- Well above average (10% or more): " + (", ".join(f"{label[k]} {rel[k]:+.0%}" for k in hi) or "nothing")
            + "; well below: " + (", ".join(f"{label[k]} {rel[k]:+.0%}" for k in lo) or "nothing"))
        out(f"- Taking the first turn: {pct(sum(fs) / len(fs))}; second: {pct(sum(ss) / len(ss))}")
        out("")

    # 7. General
    out("## 7. Across all matches")
    out("")
    n = len(rows)
    out(f"- The team that took the first turn scored a {pct(sum(first_share) / n)} share.")
    out(f"- Draws: {pct(sum(r['result'] == 'draw' for r in rows) / n)} of matches.")
    out("- How matches ended: " + ", ".join(f"{k.replace('_', ' ')} {pct(v / n)}" for k, v in ends.most_common()) + ".")
    out(f"- Average turns per match: {sum(int(r['turns']) for r in rows) / n:.1f}.")
    out("")
    out("## Reproducing this")
    out("")
    out("```bash")
    out(f"python -m blitzbowl.roundrobin --games {per_pair} --depth 1 --out results/roundrobin.csv")
    out("python -m blitzbowl.report results/roundrobin.csv --out results/roundrobin_report.md")
    out("```")
    out("")
    out("The CSV has one row per match with both teams' statistics. An interrupted run resumes where it stopped. "
        "`--depth 2` uses the stronger AI and takes about four times as long.")
    text = "\n".join(L) + "\n"
    if a.out:
        open(a.out, "w").write(text)
        print(f"wrote {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
