"""Play one AI-vs-AI match. Shared by the command-line simulator and the browser page."""
from __future__ import annotations

from .ai import HeuristicAgent, RandomAgent
from .engine import Game, load_boards, load_teams

_DATA = {}


def data():
    if not _DATA:
        _DATA["boards"] = load_boards()
        _DATA["teams"] = load_teams()
    return _DATA["boards"], _DATA["teams"]


def make_agent(kind, seed, samples, depth=2):
    if kind == "random":
        return RandomAgent(seed)
    return HeuristicAgent(samples=samples, seed=seed, depth=depth)


class ObservedGame(Game):
    """Calls ``observer(game)`` after every Player Action (the browser animates with it)."""
    observer = None

    def take_action(self, t, act):
        super().take_action(t, act)
        if self.observer is not None:
            self.observer(self)


def play_match(board, ta, tb, i, seed, ai_a="ai", ai_b="ai", samples=6, depth=(2, 2), log=False,
               observer=None):
    """Match ``i`` between team keys ``ta`` and ``tb`` on board key ``board``.

    Sides alternate with ``i`` (odd: B takes the row-0 End Zone) and so does who kicks off
    (by ``i // 2``), so a run of matches is balanced. Returns a flat dict of the result and both
    teams' statistics, with ``swap`` saying whether team A was game team 1."""
    boards, teams = data()
    swap = i % 2 == 1
    first = (i // 2) % 2
    specs = [teams[tb], teams[ta]] if swap else [teams[ta], teams[tb]]
    ag_a = make_agent(ai_a, seed, samples, depth[0])
    ag_b = make_agent(ai_b, seed + 1, samples, depth[1])
    agents = [ag_b, ag_a] if swap else [ag_a, ag_b]
    g = ObservedGame(boards[board], specs, agents, seed=seed, coach_a=first, log=log)
    if observer is not None:
        g.observer = lambda game: observer(game, swap)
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
    out["_game"] = g
    out["_swap"] = swap
    return out
