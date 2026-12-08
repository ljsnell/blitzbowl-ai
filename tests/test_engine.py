"""Engine tests: run with  python -m pytest -q  (or  python tests/test_engine.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from blitzbowl.ai import HeuristicAgent, RandomAgent  # noqa: E402
from blitzbowl.engine import (PRONE, RES, UP, ActionCtx, Game, check_invariants,  # noqa: E402
                              load_boards, load_teams)

BOARDS = load_boards()
TEAMS = load_teams()


class Scripted:
    """Agent that answers decisions from a dict, defaulting to the first option."""

    def __init__(self, answers=None):
        self.answers = answers or {}

    def setup(self, g, team, players, squares):
        return [None] * len(players)

    def choose_action(self, g, team, acts):
        return None

    def decide(self, g, team, kind, opts, info):
        a = self.answers.get(kind)
        if callable(a):
            return a(opts, info)
        return a if a is not None else opts[0]


def empty_game(board="s1b1", ta="human", tb="orc", answers=None):
    g = Game(BOARDS[board], [TEAMS[ta], TEAMS[tb]], [Scripted(answers), Scripted(answers)], seed=1)
    g.cur = 0
    g.turn_no = [2, 2]
    return g


def put(g, team, idx, sq, status=UP):
    p = [q for q in g.players if q.team == team][idx]
    g.place(p, sq)
    p.status = status
    return p


def checked_perform(orig):
    def perform(self, act, free=False):
        r = orig(self, act, free)
        check_invariants(self)
        return r
    return perform


def test_invariants_random_and_ai():
    orig = Game.perform
    Game.perform = checked_perform(orig)
    try:
        keys = sorted(TEAMS)
        for i, k in enumerate(keys):
            b = list(BOARDS)[i % len(BOARDS)]
            opp = keys[(i * 5 + 3) % len(keys)]
            Game(BOARDS[b], [TEAMS[k], TEAMS[opp]], [RandomAgent(i), RandomAgent(i + 1)], seed=i).play()
            g = Game(BOARDS[b], [TEAMS[k], TEAMS[opp]], [HeuristicAgent(seed=i), HeuristicAgent(seed=i + 1)],
                     seed=i, coach_a=i % 2)
            g.play()
            assert g.over and g.end_reason in ("points", "sudden_death", "turn_limit")
    finally:
        Game.perform = orig


def test_bounce_goes_clockwise_around_obstruction():
    g = empty_game()
    # D8 "1" = north. From (1,5) on White Wolf Holm, N (1,4) and NE (2,4) are obstructed,
    # so working clockwise the ball lands East on (2,5).
    g.rng.randint = lambda a, b: a
    assert g.bounce((1, 5), 99) == (2, 5)


def test_run_cannot_enter_squares_next_to_standing_opponent():
    g = empty_game()
    runner = put(g, 0, 0, (5, 3))
    put(g, 1, 0, (5, 6))
    dests = {st[0] for st in g.run_paths(runner, 6)}
    assert (5, 5) not in dests and (4, 5) not in dests
    assert (5, 4) in dests


def test_insignificant_does_not_block_running():
    g = empty_game(ta="human", tb="snotling")
    runner = put(g, 0, 0, (5, 3))
    put(g, 1, 0, (5, 6))  # a Snotling
    dests = {st[0] for st in g.run_paths(runner, 6)}
    assert (5, 5) in dests


def test_assisted_block_and_defensive():
    g = empty_game(ta="human", tb="amazon")
    att = put(g, 0, 0, (5, 5))
    helper = put(g, 0, 1, (6, 6))
    tgt = put(g, 1, 0, (5, 6))
    assert g.is_assisted(att, tgt)
    # Jaguar Blocker (Defensive) next to the helper cancels the assist
    jag = [q for q in g.players if q.team == 1 and q.spec.has("defensive")][0]
    g.place(jag, (7, 7))
    assert not g.is_assisted(att, tgt)


def test_touchdown_scores_four_and_sends_player_to_dugout():
    g = empty_game()
    p = put(g, 0, 0, (5, 13))
    g.loose[(5, 14)] = 7
    ctx = g.perform(("run", p.id, (((5, 14), True), [(5, 14)]), ()))
    assert ctx.tds == 1
    assert g.score[0] >= 4
    assert p.status == RES and p.ball is None


def test_marked_ball_carrier_does_not_score():
    g = empty_game()
    p = put(g, 0, 0, (5, 13))
    p.ball = 3
    put(g, 1, 0, (6, 14))
    ctx = ActionCtx("run", p.id, False)
    g.check_touchdowns(0, ctx)
    assert ctx.tds == 0 and p.status == UP


def test_injured_ball_carrier_never_keeps_ball():
    g = empty_game()
    p = put(g, 0, 0, (5, 5))
    p.ball = 5
    for _ in range(50):
        g2 = g.clone()
        q = g2.players[p.id]
        g2.injure(q, by_team=1)
        check_invariants(g2)
        assert q.ball is None and q.status == RES


def test_kerrunch_armour_modifier_capped():
    g = empty_game(ta="orc", tb="orc")
    p = put(g, 1, 0, (5, 5))   # Orc Lineman armour 2+
    rolls = iter([2])
    g.d6 = lambda: next(rolls)
    # 2 - 1 = 1 -> fails against 2+ (modifier applied, result min 1)
    assert g.armour_check(p, -1) is False


def test_challenge_get_moving_needs_three_runs():
    g = empty_game()
    ps = [put(g, 0, i, (1 + 2 * i, 3)) for i in range(3)]
    for i, p in enumerate(ps):
        ctx = ActionCtx("run", p.id, False)
        g.runs = i + 1
        assert g.card_met("getMoving", 0, ctx) == (i == 2)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
