"""Every team plays every other team, N matches a pairing, spread over the pitches.

    python -m blitzbowl.roundrobin --games 50 --depth 1 --out results/roundrobin.csv
    python -m blitzbowl.report results/roundrobin.csv            # writes the report

Rows are appended as matches finish, so an interrupted run resumes where it stopped."""
from __future__ import annotations

import argparse
import csv
import itertools
import os
import sys
import time
from multiprocessing import Pool

from .match import data, play_match

ARGS = {}


def one(job):
    ta, tb, i = job
    boards = sorted(data()[0])
    nb = len(boards)
    board = boards[i % nb]
    j = i + i // nb                      # each pitch cycles through every side / first-turn combination
    pair = sorted(data()[1]).index(ta) * 100 + sorted(data()[1]).index(tb)
    r = play_match(board, ta, tb, j, ARGS["seed"] + pair * 1000 + i, samples=ARGS["samples"],
                   depth=(ARGS["depth"],) * 2)
    r.pop("_game"), r.pop("_swap")
    r["game"] = i
    return r


def init(args):
    ARGS.update(args)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--games", type=int, default=50, help="matches per pairing")
    ap.add_argument("--depth", type=int, default=1, help="AI search depth (1 quick, 2 strong)")
    ap.add_argument("--samples", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--teams", nargs="*", help="team keys (default: all)")
    ap.add_argument("--out", default="results/roundrobin.csv")
    a = ap.parse_args(argv)
    teams = a.teams or sorted(data()[1])
    jobs = [(x, y, i) for x, y in itertools.combinations(teams, 2) for i in range(a.games)]
    done = set()
    exists = os.path.exists(a.out) and os.path.getsize(a.out) > 0
    if exists:
        with open(a.out) as f:
            for row in csv.DictReader(f):
                done.add((row["team_a"], row["team_b"], int(row["game"])))
    todo = [j for j in jobs if j not in done]
    print(f"{len(jobs)} matches, {len(done)} already done, {len(todo)} to play", flush=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    f = open(a.out, "a", newline="")
    w = None
    t0 = time.time()
    with Pool(a.workers, initializer=init, initargs=(vars(a),)) as pool:
        for n, r in enumerate(pool.imap_unordered(one, todo, chunksize=1), 1):
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(r))
                if not exists:
                    w.writeheader()
            w.writerow(r)
            f.flush()
            if n % 100 == 0 or n == len(todo):
                el = time.time() - t0
                print(f"{n}/{len(todo)}  {el/60:.1f} min, about {el/n*(len(todo)-n)/60:.0f} min left", flush=True)
    f.close()


if __name__ == "__main__":
    sys.exit(main())
