"""Run AI-vs-AI Blitz Bowl matches and summarise team strengths per pitch.

Examples
--------
    python -m blitzbowl.simulate dwarf woodElf --games 50
    python -m blitzbowl.simulate dwarf woodElf --games 50 --boards s1b1 s4b2 --out results/dw_we
    python -m blitzbowl.simulate --list
    python -m blitzbowl.simulate dwarf woodElf --log-game 3 --boards s1b1   # print one game's play-by-play
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from multiprocessing import Pool

from .ai import HeuristicAgent, RandomAgent
from .engine import Game, load_boards, load_teams

_BOARDS = None
_TEAMS = None


def _init():
    global _BOARDS, _TEAMS
    _BOARDS = load_boards()
    _TEAMS = load_teams()


def make_agent(kind, seed, samples, depth=2):
    if kind == "random":
        return RandomAgent(seed)
    return HeuristicAgent(samples=samples, seed=seed, depth=depth)


def play_one(job):
    """job: (board, team_a, team_b, game_index, seed, ai_a, ai_b, samples, log)"""
    if _BOARDS is None:
        _init()
    board, ta, tb, i, seed, ai_a, ai_b, samples, log = job[:9]
    depth_a, depth_b = job[9] if len(job) > 9 else (2, 2)
    # alternate which side of the pitch each team uses and who kicks off
    swap = i % 2 == 1
    first = (i // 2) % 2
    teams = [_TEAMS[tb], _TEAMS[ta]] if swap else [_TEAMS[ta], _TEAMS[tb]]
    ag_a = make_agent(ai_a, seed, samples, depth_a)
    ag_b = make_agent(ai_b, seed + 1, samples, depth_b)
    agents = [ag_b, ag_a] if swap else [ag_a, ag_b]
    g = Game(_BOARDS[board], teams, agents, seed=seed, coach_a=first, log=log)
    g.play()
    r = g.result()
    ia, ib = (1, 0) if swap else (0, 1)        # index of team A / team B inside the game
    out = {
        "board": board, "game": i, "seed": seed, "team_a": ta, "team_b": tb,
        "a_first": int(first == ia),
        "score_a": r["score"][ia], "score_b": r["score"][ib],
        "result": "A" if r["winner"] == ia else "B" if r["winner"] == ib else "draw",
        "end_reason": r["end_reason"], "turns": sum(r["turns"]),
    }
    for side, idx in (("a", ia), ("b", ib)):
        for k, v in r["stats"][idx].items():
            out[f"{k}_{side}"] = v
    if log:
        out["log"] = g.log_lines
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def summarise(rows):
    n = len(rows)
    if not n:
        return {}
    a = sum(1 for r in rows if r["result"] == "A")
    b = sum(1 for r in rows if r["result"] == "B")
    d = n - a - b
    mean = lambda k: sum(r[k] for r in rows) / n
    lo, hi = wilson(a + 0.5 * d, n)
    first = [r for r in rows if r["a_first"]]
    second = [r for r in rows if not r["a_first"]]
    pts = lambda rs: (sum(1 for r in rs if r["result"] == "A") + 0.5 * sum(1 for r in rs if r["result"] == "draw")) / len(rs) if rs else float("nan")
    return {
        "games": n, "a_wins": a, "b_wins": b, "draws": d,
        "a_win_pct": 100 * a / n, "b_win_pct": 100 * b / n, "draw_pct": 100 * d / n,
        "a_points_share": 100 * (a + 0.5 * d) / n, "ci_low": 100 * lo, "ci_high": 100 * hi,
        "a_share_when_first": 100 * pts(first), "a_share_when_second": 100 * pts(second),
        "score_a": mean("score_a"), "score_b": mean("score_b"),
        "tds_a": mean("tds_a"), "tds_b": mean("tds_b"),
        "card_pts_a": mean("card_points_a"), "card_pts_b": mean("card_points_b"),
        "inj_by_a": mean("injuries_caused_a"), "inj_by_b": mean("injuries_caused_b"),
        "kd_by_a": mean("knockdowns_caused_a"), "kd_by_b": mean("knockdowns_caused_b"),
        "sudden_death_pct": 100 * sum(1 for r in rows if r["end_reason"] == "sudden_death") / n,
        "turns": mean("turns"),
    }


def fmt_table(ta, tb, per_board, overall, board_names):
    na, nb = ta, tb
    lines = []
    hdr = (f"{'Pitch':<18}{'N':>4} {na[:9]+' W%':>12} {nb[:9]+' W%':>12} {'Draw%':>6}  "
           f"{'A share (95% CI)':>18}  {'Score':>11}  {'TDs':>9}  {'Card pts':>10}  {'Injuries':>9}  {'SD%':>4}")
    lines.append(hdr)
    lines.append("-" * len(hdr))

    def row(label, s):
        return (f"{label:<18}{s['games']:>4} {s['a_win_pct']:>12.1f} {s['b_win_pct']:>12.1f} {s['draw_pct']:>6.1f}  "
                f"{s['a_points_share']:>6.1f} ({s['ci_low']:>4.0f}-{s['ci_high']:<4.0f})  "
                f"{s['score_a']:>5.1f}-{s['score_b']:<5.1f}  {s['tds_a']:>4.2f}-{s['tds_b']:<4.2f}  "
                f"{s['card_pts_a']:>4.1f}-{s['card_pts_b']:<5.1f}  {s['inj_by_a']:>4.1f}-{s['inj_by_b']:<4.1f}  {s['sudden_death_pct']:>4.0f}")

    for b, s in per_board.items():
        lines.append(row(board_names[b][:17], s))
    lines.append("-" * len(hdr))
    lines.append(row("ALL PITCHES", overall))
    lines.append("")
    lines.append(f"'A share' = {na} wins + half of draws. Score/TDs/Card pts/Injuries are per-game averages, shown {na}-{nb}.")
    lines.append(f"{na} share when kicking off first: {overall['a_share_when_first']:.1f}%   when second: {overall['a_share_when_second']:.1f}%")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("team_a", nargs="?")
    ap.add_argument("team_b", nargs="?")
    ap.add_argument("--games", type=int, default=50, help="games per pitch (default 50)")
    ap.add_argument("--boards", nargs="*", default=["all"], help="pitch keys (s1b1..s4b2) or 'all'")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--samples", type=int, default=6, help="dice samples per risky action in AI look-ahead")
    ap.add_argument("--ai-a", default="heuristic", choices=["heuristic", "random"])
    ap.add_argument("--ai-b", default="heuristic", choices=["heuristic", "random"])
    ap.add_argument("--depth-a", type=int, default=2, help="AI search depth for team A: 1 = greedy per action, 2 = plans the rest of the turn (default)")
    ap.add_argument("--depth-b", type=int, default=2, help="AI search depth for team B")
    ap.add_argument("--out", help="write <out>.csv (one row per game) and <out>.json (summary)")
    ap.add_argument("--log-game", type=int, help="play only game number N on the first pitch and print its log")
    ap.add_argument("--list", action="store_true", help="list teams and pitches")
    args = ap.parse_args(argv)

    boards = load_boards()
    teams = load_teams()
    if args.list or not args.team_a:
        print("Teams:")
        for k, t in sorted(teams.items()):
            print(f"  {k:<12} {t.name:<18} ({len(t.roster)} players, ER {t.er}) - {t.source}")
        print("Pitches:")
        for k, b in boards.items():
            print(f"  {k}  {b.name:<18} {len(b.trapdoors)} trapdoor(s), {len(b.obstructed)} obstructed squares")
        return
    for t in (args.team_a, args.team_b):
        if t not in teams:
            sys.exit(f"unknown team '{t}' (use --list)")
    blist = list(boards) if args.boards == ["all"] else args.boards
    for b in blist:
        if b not in boards:
            sys.exit(f"unknown pitch '{b}' (use --list)")

    if args.log_game is not None:
        r = play_one((blist[0], args.team_a, args.team_b, args.log_game,
                      args.seed * 100003 + args.log_game, args.ai_a, args.ai_b, args.samples, True,
                      (args.depth_a, args.depth_b)))
        print("\n".join(r.pop("log")))
        print(json.dumps(r, indent=1))
        return

    jobs = []
    for bi, b in enumerate(blist):
        for i in range(args.games):
            seed = args.seed * 1000003 + bi * 10007 + i
            jobs.append((b, args.team_a, args.team_b, i, seed, args.ai_a, args.ai_b, args.samples, False,
                         (args.depth_a, args.depth_b)))
    t0 = time.time()
    rows = []
    with Pool(args.workers, initializer=_init) as pool:
        for k, r in enumerate(pool.imap_unordered(play_one, jobs, chunksize=2), 1):
            rows.append(r)
            if k % max(1, len(jobs) // 20) == 0 or k == len(jobs):
                print(f"\r  {k}/{len(jobs)} games ({time.time() - t0:.0f}s)", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    rows.sort(key=lambda r: (blist.index(r["board"]), r["game"]))
    per_board = {b: summarise([r for r in rows if r["board"] == b]) for b in blist}
    overall = summarise(rows)
    names = {k: v.name for k, v in boards.items()}
    ta, tb = teams[args.team_a], teams[args.team_b]
    print(f"\n{ta.name} (A) vs {tb.name} (B): {args.games} games per pitch, "
          f"AI {args.ai_a}/depth {args.depth_a} vs {args.ai_b}/depth {args.depth_b}\n")
    for side in ("a", "b"):
        print(f"  {(ta if side == 'a' else tb).name:<16} throws {sum(r['throws_' + side] for r in rows) / len(rows):.2f}/game, "
              f"TDs {sum(r['tds_' + side] for r in rows) / len(rows):.2f}/game, blocks {sum(r['blocks_' + side] for r in rows) / len(rows):.1f}/game")
    print()
    print(fmt_table(ta.name, tb.name, per_board, overall, names))
    for t in (ta, tb):
        if "verified" not in t.source:
            print(f"Note: {t.name} roster source: {t.source}")
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out + ".csv", "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader()
            wr.writerows(rows)
        with open(args.out + ".json", "w") as f:
            json.dump({"team_a": args.team_a, "team_b": args.team_b, "games_per_pitch": args.games,
                       "per_board": per_board, "overall": overall,
                       "board_names": {b: names[b] for b in blist}}, f, indent=1)
        print(f"\nWrote {args.out}.csv and {args.out}.json")


if __name__ == "__main__":
    main()
