"""Blitz Bowl 4th-edition rules engine.

Coordinates are (x, y) with x in 0..10 and y in 0..14. Team 0's End Zone is
row 0 and it scores in row 14; team 1's End Zone is row 14 and it scores in
row 0.

Every choice a coach makes is routed through ``Game.ask`` to the team's agent,
so the same engine serves real matches and the AI's look-ahead simulations.
"""
from __future__ import annotations

import json
import math
import os
import random

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

# Bounce chart directions for D8 results 1..8, clockwise from "north" (toward row 0).
DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
BLOCK_FACES = ("smash", "kerrunch", "tackle", "miss", "shove", "shove")
FOUL_RESULT = {"miss": "spotted", "tackle": "takeThat", "shove": "slipped",
               "smash": "gotThem", "kerrunch": "gotThem"}
SHORT_RANGE = 4.9
LONG_RANGE = 8.9

UP, PRONE, RES = "up", "prone", "res"

IMPLEMENTED_SKILLS = {
    "safeHands", "offensiveSpecialist", "frenzied", "pickMeUp", "hitAndRun", "defensive",
    "handlingSkills", "bloodlust", "minion", "insignificant", "bomber", "leap", "warMachine",
    "expertPasser", "catchersInstincts", "wardance", "elusive", "headbutt", "hulkingBrute",
    "hurlTeammate", "claws", "enforcer", "ethereal", "standFirm", "titchy", "regenerate",
    "mightyBlow", "rush", "litheCreature", "woodlandAid", "violent", "dumpOff", "runningPass",
}

START_OF_TURN_BONUS = ("assistedPlay", "rushingPlay", "passingPlay")


def load_json(name):
    with open(os.path.join(DATA_DIR, name)) as f:
        return json.load(f)


class Board:
    def __init__(self, key, d):
        self.key = key
        self.name = d["name"]
        self.W = d["width"]
        self.H = d["height"]
        self.obstructed = frozenset(tuple(s) for s in d["obstructed"])
        self.trapdoors = [tuple(t) for t in d["trapdoors"]]
        self.trapset = frozenset(self.trapdoors)
        self.squares = [(x, y) for y in range(self.H) for x in range(self.W)]
        self.nbrs = {}
        for s in self.squares:
            self.nbrs[s] = [(s[0] + dx, s[1] + dy) for dx, dy in DIRS
                            if 0 <= s[0] + dx < self.W and 0 <= s[1] + dy < self.H]
        self._line = {}

    def inb(self, s):
        return 0 <= s[0] < self.W and 0 <= s[1] < self.H

    def walkable(self, s):
        return 0 <= s[0] < self.W and 0 <= s[1] < self.H and s not in self.obstructed

    def line_squares(self, a, b):
        """Squares (excluding a and b) crossed by the straight line between square centres."""
        key = (a, b)
        r = self._line.get(key)
        if r is None:
            ax, ay = a[0] + 0.5, a[1] + 0.5
            bx, by = b[0] + 0.5, b[1] + 0.5
            n = int(max(abs(bx - ax), abs(by - ay)) * 8) + 1
            out = set()
            for i in range(1, n):
                t = i / n
                # nudge off exact grid corners so the result is deterministic
                px = ax + (bx - ax) * t + 1e-7
                py = ay + (by - ay) * t + 2e-7
                s = (int(math.floor(px)), int(math.floor(py)))
                if s != a and s != b:
                    out.add(s)
            r = frozenset(out)
            self._line[key] = r
        return r


def straightest(start, dest, alts):
    """Among the equally short routes to ``dest`` (``alts``: node -> every parent one step
    nearer the start), the one that keeps closest to the straight line start -> dest.
    Nodes are squares, or (square, flag) pairs. Returns the nodes after the start, in order."""
    sq = (lambda n: n[0]) if isinstance(dest[0], tuple) else (lambda n: n)
    (x0, y0), (x1, y1) = start, sq(dest)
    dx, dy = x1 - x0, y1 - y0

    def dev(n):
        x, y = sq(n)
        return (dx * (y - y0) - dy * (x - x0)) ** 2

    memo = {}

    def best(n):                       # (cost, route) from the start to n
        if n in memo:
            return memo[n]
        ps = alts.get(n)
        if not ps:                     # the start
            r = (0, [])
        else:
            c, route = min((best(p) for p in ps), key=lambda t: t[0])
            r = (c + dev(n), route + [n])
        memo[n] = r
        return r
    return [sq(n) for n in best(dest)[1]]


def load_boards():
    return {k: Board(k, v) for k, v in load_json("boards.json").items()}


class PlayerSpec:
    __slots__ = ("position", "move", "block", "throw", "armour", "skills", "value")

    def __init__(self, d):
        self.position = d["position"]
        self.move = d["move"]          # int or "D6"
        self.block = d["block"]
        self.throw = d["throw"]        # int or None ('-')
        self.armour = d["armour"]      # int or None ('-')
        self.skills = frozenset(d["skills"])
        unknown = self.skills - IMPLEMENTED_SKILLS
        if unknown:
            raise ValueError(f"{self.position}: unimplemented skills {sorted(unknown)}")
        mv = 3.5 if self.move == "D6" else self.move
        arm = 7 if self.armour is None else self.armour
        thr = 7 if self.throw is None else self.throw
        # rough "how much is this player worth on the pitch" used by the AI
        self.value = (0.55 + 0.06 * (mv - 5) + 0.28 * (self.block - 1)
                      + 0.05 * (5 - arm) + 0.02 * (5 - thr) + 0.06 * len(self.skills))

    def has(self, sk):
        return sk in self.skills


class TeamSpec:
    def __init__(self, key, d):
        self.key = key
        self.name = d["name"]
        self.er = d["er"]
        self.source = d.get("source", "")
        self.roster = []
        for p in d["players"]:
            spec = PlayerSpec(p)
            for _ in range(p["count"]):
                self.roster.append(spec)


def load_teams():
    return {k: TeamSpec(k, v) for k, v in load_json("teams.json").items()}


def load_deck():
    return [(c["challenge"], c["points"], c["bonus"]) for c in load_json("deck.json")["cards"]]


class Player:
    __slots__ = ("id", "team", "spec", "pos", "status", "ball", "acts", "done")

    def __init__(self, pid, team, spec):
        self.id = pid
        self.team = team
        self.spec = spec
        self.pos = None
        self.status = RES
        self.ball = None
        self.acts = set()
        self.done = False

    def copy(self):
        p = Player.__new__(Player)
        p.id = self.id
        p.team = self.team
        p.spec = self.spec
        p.pos = self.pos
        p.status = self.status
        p.ball = self.ball
        p.acts = set(self.acts)
        p.done = self.done
        return p

    def __repr__(self):
        return f"<{self.team}:{self.spec.position}#{self.id}@{self.pos} {self.status}{' B' if self.ball is not None else ''}>"


class ActionCtx:
    """Facts about one Player Action, used for Touchdowns and Challenge Cards."""
    __slots__ = ("kind", "pid", "free", "assisted", "knocked_down", "injured", "throw_ok",
                 "throw_negmod", "tds", "pre_holder", "pre_ball_pos", "followups",
                 "bloodlust", "end_pos", "pre_possessed", "vacated")

    def __init__(self, kind, pid, free):
        self.kind = kind
        self.pid = pid
        self.free = free
        self.assisted = False
        self.knocked_down = False
        self.injured = False
        self.throw_ok = False
        self.throw_negmod = False
        self.tds = 0
        self.pre_holder = {}
        self.pre_ball_pos = {}
        self.followups = []
        self.bloodlust = False
        self.end_pos = None
        self.pre_possessed = frozenset()
        self.vacated = None


class GameOver(Exception):
    pass


class Game:
    def __init__(self, board, team_specs, agents, seed=None, deck=None, log=False,
                 coach_a=0, max_turns=60):
        self.board = board
        self.tspec = team_specs            # [TeamSpec, TeamSpec]
        self.agents = agents
        self.rng = random.Random(seed)
        self.logging = log
        self.log_lines = []
        self.sim = False                   # True inside AI look-ahead copies
        self.players = []
        for t in (0, 1):
            for spec in team_specs[t].roster:
                self.players.append(Player(len(self.players), t, spec))
        self.occ = {}
        self.loose = {}                    # square -> ball id
        self.next_ball = 0
        self.score = [0, 0]
        self.hand = [[], []]
        deck = list(deck if deck is not None else load_deck())
        self.rng.shuffle(deck)
        self.deck = deck
        self.active = [None, None, None]
        self.discard = []
        self.coach_a = coach_a
        self.cur = coach_a
        self.turn_no = [0, 0]
        self.actions_left = 0
        self.runs = 0
        self.used_bonus = [set(), set()]
        self.flags = set()
        self.possessed = set()
        self.claims_turn = 0
        self.final_turns = None
        self.over = False
        self.winner = None
        self.end_reason = None
        self.max_turns = max_turns
        self.stats = [self._blank_stats(), self._blank_stats()]
        # if set, seeds look-ahead copies so AI search never consumes the match dice
        self.aux_rng = None

    @staticmethod
    def _blank_stats():
        return {"tds": 0, "td_points": 0, "cards": 0, "card_points": 0, "bonus_points": 0,
                "injuries_caused": 0, "knockdowns_caused": 0, "blocks": 0, "throws": 0,
                "throws_ok": 0, "fumbles": 0, "bonus_played": 0, "sent_off": 0}

    # ------------------------------------------------------------------ copying
    def clone(self):
        g = Game.__new__(Game)
        g.board = self.board
        g.tspec = self.tspec
        g.agents = self.agents
        g.rng = random.Random((self.aux_rng or self.rng).random())
        g.aux_rng = None
        g.logging = False
        g.log_lines = []
        g.sim = self.sim
        g.players = [p.copy() for p in self.players]
        g.occ = {s: g.players[p.id] for s, p in self.occ.items()}
        g.loose = dict(self.loose)
        g.next_ball = self.next_ball
        g.score = list(self.score)
        g.hand = [list(self.hand[0]), list(self.hand[1])]
        g.deck = list(self.deck)
        g.active = list(self.active)
        g.discard = list(self.discard)
        g.coach_a = self.coach_a
        g.cur = self.cur
        g.turn_no = list(self.turn_no)
        g.actions_left = self.actions_left
        g.runs = self.runs
        g.used_bonus = [set(self.used_bonus[0]), set(self.used_bonus[1])]
        g.flags = set(self.flags)
        g.possessed = set(self.possessed)
        g.claims_turn = self.claims_turn
        g.inspired = getattr(self, "inspired", False)
        g.final_turns = self.final_turns
        g.over = self.over
        g.winner = self.winner
        g.end_reason = self.end_reason
        g.max_turns = self.max_turns
        g.stats = [dict(self.stats[0]), dict(self.stats[1])]
        return g

    # ------------------------------------------------------------------ utilities
    def log(self, msg):
        if self.logging:
            self.log_lines.append(f"[T{self.turn_no[self.cur]} {self.tspec[self.cur].name}] {msg}")

    def ask(self, team, kind, options, **info):
        return self.agents[team].decide(self, team, kind, options, info)

    def d6(self):
        return self.rng.randint(1, 6)

    def name(self, p):
        return f"{self.tspec[p.team].name} {p.spec.position} #{p.id}"

    @staticmethod
    def own_row(team):
        return 0 if team == 0 else 14

    @staticmethod
    def score_row(team):
        return 14 if team == 0 else 0

    @staticmethod
    def progress(team, y):
        """Rows advanced from own End Zone (0..14)."""
        return y if team == 0 else 14 - y

    def team_players(self, t):
        return [p for p in self.players if p.team == t]

    def standing_opps_adj(self, sq, team, exclude=None):
        out = []
        for n in self.board.nbrs[sq]:
            q = self.occ.get(n)
            if q is not None and q.team != team and q.status == UP and q is not exclude:
                out.append(q)
        return out

    def is_open(self, p):
        return p.status == UP and not self.standing_opps_adj(p.pos, p.team)

    def is_marked(self, p):
        return p.status == UP and bool(self.standing_opps_adj(p.pos, p.team))

    def holder_of(self, bid):
        for p in self.players:
            if p.ball == bid:
                return p
        return None

    def ball_positions(self):
        """ball id -> (square, holder or None)"""
        out = {bid: (s, None) for s, bid in self.loose.items()}
        for p in self.players:
            if p.ball is not None:
                out[p.ball] = (p.pos, p)
        return out

    def balls_in_play(self):
        return len(self.loose) + sum(1 for p in self.players if p.ball is not None)

    def can_hold(self, p):
        return p.spec.throw is not None

    # ------------------------------------------------------------------ setup
    def setup(self):
        board = self.board
        for t in (self.coach_a, 1 - self.coach_a):
            row = self.own_row(t)
            plist = self.team_players(t)
            squares = self.agents[t].setup(self, t, plist, [(x, row) for x in range(board.W)])
            for p, s in zip(plist, squares):
                if s is None:
                    continue
                self.place(p, s)
        for i in range(3):
            self.active[i] = self.deck.pop(0)
        td = self.rng.choice(board.trapdoors)
        self.loose[td] = self.new_ball_id()
        self.log(f"Kick-off on {board.name}; ball on trapdoor {td}")

    def new_ball_id(self):
        self.next_ball += 1
        return self.next_ball

    def place(self, p, sq):
        p.pos = sq
        p.status = UP
        self.occ[sq] = p

    def send_to_dugout(self, p):
        """Remove a player from the pitch; any ball they held bounces from their square."""
        sq = p.pos
        bid = p.ball
        p.ball = None
        self.remove_from_pitch(p)
        if bid is not None:
            self.bounce(sq, bid)

    def remove_from_pitch(self, p):
        if p.pos is not None and self.occ.get(p.pos) is p:
            del self.occ[p.pos]
        p.pos = None
        p.status = RES

    # ------------------------------------------------------------------ balls
    def give_ball(self, p, bid):
        p.ball = bid
        if p.team == self.cur:
            self.possessed.add(bid)

    def bounce(self, frm, bid, chooser=None):
        """Bounce ball ``bid`` from square ``frm``. ``chooser``: team picking the first square (Safe Hands)."""
        board = self.board
        for i in range(40):
            if i == 0 and chooser is not None:
                opts = [n for n in board.nbrs[frm] if n not in board.obstructed]
                n = self.ask(chooser, "safe_hands", opts, frm=frm)
            else:
                d = self.rng.randint(0, 7)
                n = None
                for k in range(8):
                    dx, dy = DIRS[(d + k) % 8]
                    c = (frm[0] + dx, frm[1] + dy)
                    if board.walkable(c):
                        n = c
                        break
            if n in self.loose:
                frm = n
                continue
            q = self.occ.get(n)
            if q is None:
                self.loose[n] = bid
                return n
            if q.status == UP and q.ball is None and self.can_hold(q) and self.is_open(q):
                self.give_ball(q, bid)
                self.log(f"ball bounces to {self.name(q)}")
                return n
            frm = n
        # pathological: drop on nearest empty square
        for s in sorted(board.squares, key=lambda s: abs(s[0] - frm[0]) + abs(s[1] - frm[1])):
            if s not in board.obstructed and s not in self.occ and s not in self.loose:
                self.loose[s] = bid
                return s
        return None

    def drop_ball(self, p, chooser=None):
        if p.ball is not None:
            bid = p.ball
            p.ball = None
            self.bounce(p.pos, bid, chooser)

    def new_ball(self):
        td = self.rng.choice(self.board.trapdoors)
        q = self.occ.get(td)
        if q is not None:
            self.log(f"{self.name(q)} falls down the trapdoor!")
            if q.ball is not None:
                q.ball = None           # removed from play with them
            self.injure(q, by_team=None)
        if td in self.loose:
            del self.loose[td]
        bid = self.new_ball_id()
        self.log(f"new ball from trapdoor {td}")
        self.bounce(td, bid)

    def enter_square_with_ball(self, p, sq, pickup):
        """Player has just moved into sq. Handle a loose ball there."""
        bid = self.loose.get(sq)
        if bid is None:
            return
        if pickup and p.ball is None and self.can_hold(p):
            del self.loose[sq]
            self.give_ball(p, bid)
            self.log(f"{self.name(p)} picks up the ball")
        else:
            del self.loose[sq]
            self.bounce(sq, bid)

    # ------------------------------------------------------------------ injuries
    def injure(self, p, by_team):
        if p.status == RES:
            return
        self.log(f"{self.name(p)} is injured")
        self.send_to_dugout(p)
        if by_team is not None and by_team != p.team:
            self.stats[by_team]["injuries_caused"] += 1

    def armour_check(self, p, mod):
        """Returns True if the player survives."""
        if p.spec.armour is None:
            return False
        mod = max(-1, min(1, mod))

        def roll():
            r = self.d6()
            if r == 1:
                return False
            if r == 6:
                return True
            return max(1, r + mod) >= p.spec.armour

        ok = roll()
        self.log(f"  armour check for {self.name(p)} ({p.spec.armour}+, mod {mod:+d}): {'holds' if ok else 'fails'}")
        if not ok and self.can_play(p.team, "rawTalent"):
            if self.ask(p.team, "raw_talent_armour", [True, False], player=p):
                self.play_bonus(p.team, "rawTalent")
                ok = roll()
                self.log(f"  re-rolled armour check: {'holds' if ok else 'fails'}")
        return ok

    def knock_down(self, p, mod, by_team):
        """Place prone, bounce ball, Armour check. Returns True if injured."""
        p.status = PRONE
        if p.ball is not None:
            self.drop_ball(p, chooser=p.team if p.spec.has("safeHands") else None)
        if by_team is not None and by_team != p.team:
            self.stats[by_team]["knockdowns_caused"] += 1
        if not self.armour_check(p, mod):
            self.injure(p, by_team)
            return True
        return False

    # ------------------------------------------------------------------ bonus plays
    def can_play(self, team, bonus):
        return bonus in self.hand[team] and bonus not in self.used_bonus[team]

    def play_bonus(self, team, bonus):
        self.hand[team].remove(bonus)
        self.used_bonus[team].add(bonus)
        self.discard.append(bonus)
        self.stats[team]["bonus_played"] += 1
        self.log(f"{self.tspec[team].name} plays Bonus Play '{bonus}'")

    # ------------------------------------------------------------------ movement
    def run_paths(self, p, maxmove, *, dodge=False, from_marked=False):
        """All Run destinations. Returns {(dest, holds_ball): path}."""
        board = self.board
        sk = p.spec.skills
        ethereal = "ethereal" in sk
        leap = "leap" in sk
        warm = "warMachine" in sk
        evasive = dodge or ethereal or leap or "elusive" in sk or "litheCreature" in sk
        rushy = "rush" in sk or "rushingPlay" in self.flags and p.team == self.cur
        team = p.team
        start = p.pos
        start_ball = p.ball is not None
        canhold = self.can_hold(p)
        occ = self.occ
        loose = self.loose
        # adjacency classification for each square
        adj_cache = {}

        def adjclass(sq):
            c = adj_cache.get(sq)
            if c is None:
                hard = titchy = False
                for n in board.nbrs[sq]:
                    q = occ.get(n)
                    if q is None or q.team == team or q.status != UP or q is p:
                        continue
                    qs = q.spec.skills
                    if "insignificant" in qs:
                        continue
                    if "titchy" in qs:
                        titchy = True
                    else:
                        hard = True
                c = (hard, titchy)
                adj_cache[sq] = c
            return c

        def is_open_at(sq):
            for n in board.nbrs[sq]:
                q = occ.get(n)
                if q is not None and q.team != team and q.status == UP and q is not p:
                    return False
            return True

        frontier = [(start, start_ball)]
        parent = {(start, start_ball): None}
        smooth = not self.sim              # straight-looking routes for real moves, not look-ahead
        alts = {}                          # node -> every parent one step nearer the start
        layer = {(start, start_ball): 0}
        terminal = set()
        for _step in range(maxmove):
            nxt = []
            for st in frontier:
                if st in terminal:
                    continue
                sq, hb = st
                for n in board.nbrs[sq]:
                    if n in board.obstructed and not ethereal:
                        continue
                    q = occ.get(n)
                    if q is not None and q is not p and not leap:
                        continue
                    nhb = hb
                    if n in loose:
                        if hb or not canhold:
                            continue
                        nhb = True
                    hard, titchy = adjclass(n)
                    stop = False
                    if hard:
                        if warm or evasive:
                            pass
                        elif rushy:
                            stop = True
                        else:
                            continue
                    elif titchy:
                        if not (warm or evasive):
                            stop = True
                    ns = (n, nhb)
                    if ns in parent:
                        if smooth and layer.get(ns) == _step + 1:
                            alts[ns].append(st)
                        continue
                    if smooth:
                        alts[ns] = [st]
                        layer[ns] = _step + 1
                    parent[ns] = st
                    if stop:
                        terminal.add(ns)
                    nxt.append(ns)
            frontier = nxt
        out = {}
        for st in parent:
            sq, hb = st
            if sq == start:
                continue
            if sq in board.obstructed:
                continue
            q = occ.get(sq)
            if q is not None and q is not p:
                continue
            if evasive and not warm and st not in terminal and not is_open_at(sq):
                continue
            if evasive and not warm and st in terminal:
                continue
            if smooth:
                out[st] = straightest(start, st, alts)
                continue
            path = []
            cur = st
            while cur is not None and cur[0] != start:
                path.append(cur[0])
                cur = parent[cur]
            path.reverse()
            out[st] = path
        return out

    def mark_paths(self, p, maxmove):
        """Mark destinations: {dest: path}; must finish Marking an opponent."""
        board = self.board
        team = p.team
        start = p.pos
        hand = p.spec.has("handlingSkills") and p.ball is None
        parent = {start: None}
        frontier = [start]
        finals = set()
        smooth = not self.sim
        alts, layer = {}, {start: 0}
        for _step in range(maxmove):
            nxt = []
            for sq in frontier:
                if sq in finals:
                    continue
                for n in board.nbrs[sq]:
                    if n in parent:
                        if smooth and layer.get(n) == _step + 1:
                            alts[n].append(sq)
                        continue
                    if not board.walkable(n):
                        continue
                    q = self.occ.get(n)
                    if q is not None and q is not p:
                        continue
                    if n in self.loose and not hand:
                        continue
                    parent[n] = sq
                    if smooth:
                        alts[n], layer[n] = [sq], _step + 1
                    if self.standing_opps_adj(n, team, exclude=p):
                        finals.add(n)
                    else:
                        nxt.append(n)
            frontier = nxt
        out = {}
        for f in finals:
            if smooth:
                out[f] = straightest(start, f, alts)
                continue
            path = []
            c = f
            while c is not None and c != start:
                path.append(c)
                c = parent[c]
            path.reverse()
            out[f] = path
        return out

    def sidestep_squares(self, p):
        hand = p.spec.has("handlingSkills") and p.ball is None
        out = []
        for n in self.board.nbrs[p.pos]:
            if not self.board.walkable(n) or n in self.occ:
                continue
            if n in self.loose and not hand:
                continue
            if self.standing_opps_adj(n, p.team, exclude=p):
                continue
            out.append(n)
        return out

    def move_along(self, p, path, pickup):
        for sq in path:
            if self.occ.get(p.pos) is p:
                del self.occ[p.pos]
            p.pos = sq
            if sq not in self.occ:          # Leap passes over occupied squares
                self.occ[sq] = p
            if sq in self.loose:
                self.enter_square_with_ball(p, sq, pickup or p.spec.has("handlingSkills"))

    # ------------------------------------------------------------------ throwing
    def throw_targets(self, p):
        out = []
        for q in self.players:
            if q.team != p.team or q is p or q.status != UP or q.ball is not None or not self.can_hold(q):
                continue
            dx = q.pos[0] - p.pos[0]
            dy = q.pos[1] - p.pos[1]
            if dx * dx + dy * dy <= LONG_RANGE * LONG_RANGE:
                out.append(q)
        return out

    def throw_mods(self, p, q_pos, team, target=None):
        dx = q_pos[0] - p.pos[0]
        dy = q_pos[1] - p.pos[1]
        dist = math.sqrt(dx * dx + dy * dy)
        long_ = dist > SHORT_RANGE
        obstructed = False
        if target is not None and self.is_marked(target):
            obstructed = True
        if not obstructed:
            for s in self.board.line_squares(p.pos, q_pos):
                if s in self.board.obstructed:
                    obstructed = True
                    break
                o = self.occ.get(s)
                if o is not None and o.team != team and o.status == UP and self.is_open(o):
                    obstructed = True
                    break
        return long_, obstructed, dist

    def throw_check(self, p, value, mod, passing_play, can_reroll_expert):
        """Returns (result, raw, modded) with result in 'ok','fail','fumble'."""
        mod = max(-1, min(1, mod))

        def roll():
            die = 8 if passing_play else 6
            r = self.rng.randint(1, die)
            m = r + mod
            if r == 1 or m <= 1:
                return "fumble", r, m
            if passing_play and (r >= 6 or m >= 6):
                return "ok", r, m
            if r == 6 or m >= value:
                return "ok", r, m
            return "fail", r, m

        res = roll()
        if res[0] != "ok":
            if can_reroll_expert and self.ask(p.team, "reroll_throw", [True, False], source="expertPasser", res=res[0]):
                return roll()
            if self.can_play(p.team, "rawTalent") and self.ask(p.team, "reroll_throw", [True, False], source="rawTalent", res=res[0]):
                self.play_bonus(p.team, "rawTalent")
                return roll()
        return res

    # ------------------------------------------------------------------ legal actions
    def legal_actions(self, team, free_reserves_ok=True):
        acts = []
        for p in self.players:
            if p.team != team or p.done:
                continue
            if p.status == RES:
                if "reserves" not in p.acts:
                    for s in self.reserve_squares(p):
                        acts.append(("reserves", p.id, s, ()))
                        if free_reserves_ok and self.can_play(team, "reserves"):
                            acts.append(("reserves", p.id, s, ("reserves",)))
                continue
            if p.status == PRONE:
                if "standup" not in p.acts:
                    acts.append(("standup", p.id, None, ()))
                    if self.can_play(team, "jumpUp"):
                        acts.append(("standup", p.id, None, ("jumpUp",)))
                continue
            open_ = self.is_open(p)
            sk = p.spec.skills
            if (open_ or "warMachine" in sk) and "run" not in p.acts:
                if p.spec.move == "D6":
                    acts.append(("run", p.id, None, ()))
                else:
                    base = self.run_paths(p, p.spec.move)
                    for st, path in base.items():
                        acts.append(("run", p.id, (st, path), ()))
                    extra = []
                    if self.can_play(team, "sprint"):
                        extra.append(("sprint", self.run_paths(p, p.spec.move + 2)))
                    if self.can_play(team, "dodge"):
                        extra.append(("dodge", self.run_paths(p, p.spec.move, dodge=True)))
                    for bonus, paths in extra:
                        for st, path in paths.items():
                            if st not in base:
                                acts.append(("run", p.id, (st, path), (bonus,)))
            if open_:
                if "mark" not in p.acts:
                    for dest, path in self.mark_paths(p, 2).items():
                        acts.append(("mark", p.id, (dest, path), ()))
                    if self.can_play(team, "longMark"):
                        short = self.mark_paths(p, 2)
                        for dest, path in self.mark_paths(p, 4).items():
                            if dest not in short:
                                acts.append(("mark", p.id, (dest, path), ("longMark",)))
                if p.ball is not None and "throw" not in p.acts and self.can_hold(p) and "litheCreature" not in sk:
                    for q in self.throw_targets(p):
                        acts.append(("throw", p.id, q.id, ()))
                        if self.can_play(team, "accuratePass") and max(abs(q.pos[0] - p.pos[0]), abs(q.pos[1] - p.pos[1])) > 1:
                            acts.append(("throw", p.id, q.id, ("accuratePass",)))
                if "foul" not in p.acts:
                    for n in self.board.nbrs[p.pos]:
                        q = self.occ.get(n)
                        if q is not None and q.team != team and q.status == PRONE:
                            acts.append(("foul", p.id, q.id, ()))
                if "hurlTeammate" in sk and p.ball is None and "throw" not in p.acts:
                    for n in self.board.nbrs[p.pos]:
                        q = self.occ.get(n)
                        if (q is not None and q.team == team and q.status == UP
                                and q.spec.position != p.spec.position and "hurlTeammate" not in q.spec.skills):
                            for s in self.hurl_squares(p):
                                acts.append(("hurl", p.id, (q.id, s), ()))
                if "bomber" in sk and "block" not in p.acts:
                    for q in self.players:
                        if (q.team != team and q.status == UP
                                and max(abs(q.pos[0] - p.pos[0]), abs(q.pos[1] - p.pos[1])) <= 3):
                            acts.append(("block", p.id, q.id, ("@bomber",)))
            else:
                if "block" not in p.acts:
                    for q in self.standing_opps_adj(p.pos, team):
                        acts.append(("block", p.id, q.id, ()))
                if "sidestep" not in p.acts:
                    for s in self.sidestep_squares(p):
                        acts.append(("sidestep", p.id, s, ()))
        return acts

    def hurl_squares(self, p):
        out = []
        team = p.team
        for s in self.board.squares:
            if s in self.board.obstructed or s in self.occ:
                continue
            dx = s[0] - p.pos[0]
            dy = s[1] - p.pos[1]
            d2 = dx * dx + dy * dy
            if d2 <= 2 or d2 > LONG_RANGE * LONG_RANGE:
                continue
            # only consider throwing forward (toward the scoring End Zone)
            if self.progress(team, s[1]) < self.progress(team, p.pos[1]) + 2:
                continue
            out.append(s)
        return out

    def reserve_squares(self, p):
        row = self.own_row(p.team)
        free = [(x, row) for x in range(self.board.W)
                if (x, row) not in self.occ and (x, row) not in self.board.obstructed]
        if not free:
            return []
        good = [s for s in free if s not in self.loose and not self.standing_opps_adj(s, p.team)]
        if good:
            return good
        good = [s for s in free if s not in self.loose]
        return good or free

    # ------------------------------------------------------------------ action execution
    def snapshot(self, ctx):
        for bid, (sq, h) in self.ball_positions().items():
            ctx.pre_holder[bid] = h.team if h is not None else None
            ctx.pre_ball_pos[bid] = sq

    def perform(self, act, free=False):
        """Execute a Player Action (or free action). Handles TD + Claim steps."""
        kind, pid, arg, bonus = act
        p = self.players[pid]
        for b in bonus:
            if not b.startswith("@"):
                self.play_bonus(p.team, b)
        ctx = ActionCtx(kind, pid, free)
        self.snapshot(ctx)
        ctx.pre_possessed = frozenset(self.possessed)
        ctx.vacated = p.pos
        team = p.team
        pre_adj = None
        if kind == "sidestep":
            pre_adj = [q.id for q in self.standing_opps_adj(p.pos, team)]
        if kind != "reserves":
            p.acts.add(kind if kind != "hurl" else "throw")
        else:
            p.acts.add("reserves")
        if kind == "run":
            self.runs += 1
            self.do_run(p, arg, ctx)
        elif kind == "mark":
            dest, path = arg
            self.log(f"{self.name(p)} Marks to {dest}")
            self.move_along(p, path, pickup=False)
        elif kind == "sidestep":
            self.log(f"{self.name(p)} Sidesteps to {arg}")
            self.move_along(p, [arg], pickup=False)
        elif kind == "standup":
            p.status = UP
            self.log(f"{self.name(p)} stands up")
        elif kind == "reserves":
            self.log(f"{self.name(p)} returns from Reserves to {arg}")
            self.place(p, arg)
            if arg in self.loose:
                self.enter_square_with_ball(p, arg, pickup=False)
        elif kind == "block":
            self.do_block(p, self.players[arg], ctx, bomber="@bomber" in bonus)
        elif kind == "foul":
            self.do_foul(p, self.players[arg], ctx)
        elif kind == "throw":
            self.do_throw(p, self.players[arg], ctx, accurate="accuratePass" in bonus)
        elif kind == "hurl":
            self.do_hurl(p, self.players[arg[0]], arg[1], ctx)
        elif kind == "pass":
            return ctx
        else:
            raise ValueError(kind)
        ctx.end_pos = p.pos
        self.after_action(p, ctx, pre_adj)
        return ctx

    def do_run(self, p, arg, ctx):
        if arg is None:  # D6 move: roll then choose destination
            mv = self.d6()
            paths = self.run_paths(p, mv)
            opts = list(paths.items())
            if not opts:
                self.log(f"{self.name(p)} rolls {mv} for movement and stays put")
                return
            st, path = self.ask(p.team, "pump_run", opts, player=p, move=mv)
        else:
            st, path = arg
        self.log(f"{self.name(p)} Runs to {st[0]}")
        self.move_along(p, path, pickup=True)

    # -- blocks
    def assist_ok(self, att, tgt, bomber):
        if bomber or att.spec.has("warMachine") or tgt.spec.has("woodlandAid"):
            return False
        return True

    def is_assisted(self, att, tgt):
        for n in self.board.nbrs[tgt.pos]:
            q = self.occ.get(n)
            if q is None or q is att or q.team != att.team or q.status != UP:
                continue
            # Defensive: opponents adjacent to a Defensive player can never assist
            blocked = False
            for m in self.board.nbrs[q.pos]:
                d = self.occ.get(m)
                if d is not None and d.team != q.team and d.status == UP and d.spec.has("defensive"):
                    blocked = True
                    break
            if not blocked:
                return True
        return False

    def do_block(self, att, tgt, ctx, bomber=False):
        team = att.team
        self.stats[team]["blocks"] += 1
        self.log(f"{self.name(att)} Blocks {self.name(tgt)}")
        # Dump-Off interrupt
        if tgt.ball is not None and tgt.spec.has("dumpOff"):
            opts = [q for q in self.throw_targets(tgt)
                    if (q.pos[0] - tgt.pos[0]) ** 2 + (q.pos[1] - tgt.pos[1]) ** 2 <= SHORT_RANGE ** 2]
            if opts:
                q = self.ask(tgt.team, "dump_off", opts + [None], player=tgt)
                if q is not None:
                    self.log(f"  {self.name(tgt)} dumps off to {self.name(q)}")
                    if max(abs(q.pos[0] - tgt.pos[0]), abs(q.pos[1] - tgt.pos[1])) <= 1:
                        b = tgt.ball
                        tgt.ball = None
                        self.give_ball(q, b)
                    else:
                        self.resolve_pass(tgt, q, mod=0, value=tgt.spec.throw, ctx=None, nomods=True)
        tough = False
        if self.can_play(tgt.team, "toughEnough"):
            if self.ask(tgt.team, "tough_enough", [True, False], target=tgt, attacker=att):
                self.play_bonus(tgt.team, "toughEnough")
                tough = True
        assisted = False
        if self.assist_ok(att, tgt, bomber) and not tough:
            assisted = ("assistedPlay" in self.flags and att.team == self.cur) or self.is_assisted(att, tgt)
        ctx.assisted = assisted
        ndice = att.spec.block + (1 if assisted else 0)
        sk = att.spec.skills
        # Claws / Violent: automatic injury on a 6
        auto = False
        if "claws" in sk or "violent" in sk:
            auto = self.d6() == 6
        dice = [self.rng.choice(BLOCK_FACES) for _ in range(ndice)]
        if auto:
            self.log("  claws! target automatically injured")
            self.injure(tgt, team)
            ctx.injured = True
            return
        if "offensiveSpecialist" in sk and self.ask(team, "block_reroll", [True, False], dice=dice, source="offensiveSpecialist", attacker=att, target=tgt):
            dice = [self.rng.choice(BLOCK_FACES) for _ in range(ndice)]
        elif self.can_play(team, "rawTalent") and self.ask(team, "block_reroll", [True, False], dice=dice, source="rawTalent", attacker=att, target=tgt):
            self.play_bonus(team, "rawTalent")
            dice = [self.rng.choice(BLOCK_FACES) for _ in range(ndice)]
        if "miss" in dice and att.spec.has("bloodlust"):
            ctx.bloodlust = True

        def modify(r):
            if att.spec.has("hulkingBrute") and r in ("tackle", "smash"):
                r = "kerrunch"
            if att.spec.has("mightyBlow") and r == "smash":
                r = "kerrunch"
            if (att.spec.has("insignificant") or att.spec.has("titchy")) and r == "tackle":
                r = "miss"
            if r == "shove" and (bomber or tough or tgt.spec.has("hulkingBrute") or tgt.spec.has("standFirm")):
                r = "miss"
            return r

        results = [modify(r) for r in dice]
        self.log(f"  block dice {dice} -> {results}")
        if att.spec.has("enforcer"):
            order = sorted(set(results), key=lambda r: ("shove", "kerrunch", "smash", "tackle", "miss").index(r))
            down = False
            for r in order:
                if r == "shove" and not down:
                    self.apply_shove(att, tgt, ctx)
                elif r in ("smash", "kerrunch") and not down and tgt.status == UP:
                    down = True
                    ctx.knocked_down = True
                    kerrunch = "kerrunch" in results
                    if self.knock_down(tgt, -1 if kerrunch else 0, team):
                        ctx.injured = True
                elif r == "tackle":
                    if not down and tgt.status == UP:
                        down = True
                        ctx.knocked_down = True
                        if self.knock_down(tgt, 0, team):
                            ctx.injured = True
                    att.done = True
                elif r == "miss":
                    att.done = True
            return
        r = self.ask(team, "block_pick", sorted(set(results)), attacker=att, target=tgt)
        if r == "miss":
            att.done = True
        elif r == "tackle":
            ctx.knocked_down = True
            if self.knock_down(tgt, 0, team):
                ctx.injured = True
            att.done = True
        elif r == "shove":
            self.apply_shove(att, tgt, ctx)
        elif r in ("smash", "kerrunch"):
            ctx.knocked_down = True
            if self.knock_down(tgt, -1 if r == "kerrunch" else 0, team):
                ctx.injured = True

    def apply_shove(self, att, tgt, ctx):
        dx = tgt.pos[0] - att.pos[0]
        dy = tgt.pos[1] - att.pos[1]
        dx = (dx > 0) - (dx < 0)
        dy = (dy > 0) - (dy < 0)
        dest = (tgt.pos[0] + dx, tgt.pos[1] + dy)
        if not self.board.walkable(dest) or dest in self.occ:
            self.log("  shove blocked -> knocked down")
            ctx.knocked_down = True
            if self.knock_down(tgt, 0, att.team):
                ctx.injured = True
            return
        vacated = tgt.pos
        del self.occ[tgt.pos]
        tgt.pos = dest
        self.occ[dest] = tgt
        if dest in self.loose:
            self.enter_square_with_ball(tgt, dest, pickup=tgt.spec.has("handlingSkills"))
        self.log(f"  {self.name(tgt)} shoved to {dest}")
        if (abs(att.pos[0] - vacated[0]) <= 1 and abs(att.pos[1] - vacated[1]) <= 1
                and self.ask(att.team, "follow_up", [True, False], attacker=att, target=tgt, square=vacated)):
            self.move_along(att, [vacated], pickup=False)

    def do_foul(self, att, tgt, ctx):
        team = att.team
        self.log(f"{self.name(att)} Fouls {self.name(tgt)}")
        if att.spec.has("violent") and self.d6() == 6:
            self.injure(tgt, team)
            ctx.injured = True
            return
        r = FOUL_RESULT[self.rng.choice(BLOCK_FACES)]
        self.log(f"  foul result {r}")
        if r in ("gotThem", "takeThat"):
            self.injure(tgt, team)
            ctx.injured = True
        if r in ("spotted", "takeThat"):
            self.stats[team]["sent_off"] += 1
            self.send_to_dugout(att)
            att.done = True
        if r == "slipped":
            att.done = True

    # -- throws
    def do_throw(self, p, q, ctx, accurate=False):
        team = p.team
        handoff = max(abs(q.pos[0] - p.pos[0]), abs(q.pos[1] - p.pos[1])) <= 1
        if handoff:
            self.log(f"{self.name(p)} hands off to {self.name(q)}")
            bid = p.ball
            p.ball = None
            self.give_ball(q, bid)
            return
        value = 2 if accurate else p.spec.throw
        long_, obs, _ = self.throw_mods(p, q.pos, team, target=q)
        mod = -1 if (long_ or obs) else 0
        self.resolve_pass(p, q, mod, value, ctx)

    def resolve_pass(self, p, q, mod, value, ctx, nomods=False):
        team = p.team
        if nomods:
            mod = 0
        self.stats[team]["throws"] += 1
        res, raw, m = self.throw_check(p, value, mod, "passingPlay" in self.flags and team == self.cur,
                                       p.spec.has("expertPasser"))
        bid = p.ball
        self.log(f"{self.name(p)} throws to {self.name(q)} (mod {mod}): roll {raw} -> {res}")
        if res == "fumble":
            self.stats[team]["fumbles"] += 1
            p.ball = None
            self.bounce(p.pos, bid)
        elif res == "fail":
            p.ball = None
            self.bounce(q.pos, bid)
        else:
            self.stats[team]["throws_ok"] += 1
            p.ball = None
            self.give_ball(q, bid)
            if ctx is not None:
                ctx.throw_ok = True
                ctx.throw_negmod = mod < 0
                if q.spec.has("catchersInstincts") and self.is_open(q) and "run" not in q.acts and not q.done:
                    ctx.followups.append(("catchersInstincts", q.id))

    def do_hurl(self, p, q, sq, ctx):
        team = p.team
        long_, obs, _ = self.throw_mods(p, sq, team)
        mod = -1 if (long_ or obs) else 0
        self.log(f"{self.name(p)} throws team-mate {self.name(q)} toward {sq}")
        res, raw, m = self.throw_check(p, p.spec.throw, mod, False, p.spec.has("expertPasser"))
        if res == "fumble":
            bid = q.ball
            q.ball = None
            self.injure(q, None)
            if bid is not None:
                self.bounce(p.pos, bid)
            return
        occupant = self.occ.get(sq)
        bid = q.ball
        del self.occ[q.pos]
        if occupant is not None:
            q.pos = sq
            occupant.status = PRONE
            if occupant.ball is not None:
                self.drop_ball(occupant)
            if not self.armour_check(occupant, -1 if res == "ok" else 0):
                self.injure(occupant, team if occupant.team != team else None)
            q.ball = None
            q.pos = None
            q.status = RES
            if bid is not None:
                self.bounce(sq, bid)
            return
        q.pos = sq
        self.occ[sq] = q
        if res == "ok":
            ctx.throw_ok = True
            if sq in self.loose:
                self.enter_square_with_ball(q, sq, pickup=q.spec.has("handlingSkills"))
        else:
            q.status = PRONE
            if bid is not None:
                q.ball = None
                self.bounce(sq, bid)
            if sq in self.loose:
                b2 = self.loose.pop(sq)
                self.bounce(sq, b2)

    # ------------------------------------------------------------------ after an action
    def after_action(self, p, ctx, pre_adj):
        team = p.team
        opp = 1 - team
        # touchdowns (only on your own turn)
        if team == self.cur:
            self.check_touchdowns(team, ctx)
        # reactive opponent bonus plays (between the action and the Claim step)
        if team == self.cur and not self.over:
            self.reactive_plays(p, ctx, pre_adj)
        # claim challenge card
        if team == self.cur and not (self.turn_no[team] == 1 and team == self.coach_a):
            self.claim_step(team, ctx)
        # post-claim effects
        if ctx.bloodlust and p.status != RES:
            minions = [q for q in self.players if q.team == team and q.status != RES
                       and q.spec.has("minion") and q.pos and max(abs(q.pos[0] - p.pos[0]), abs(q.pos[1] - p.pos[1])) <= 1]
            sub = self.ask(team, "minion", minions + [None], player=p) if minions else None
            self.injure(sub if sub is not None else p, None)
        if p.spec.has("pickMeUp") and p.status == UP:
            for n in self.board.nbrs[p.pos]:
                q = self.occ.get(n)
                if q is not None and q.team == team and q.status == PRONE and "standup" not in q.acts:
                    self.perform(("standup", q.id, None, ()), free=True)
        # free actions granted by skills / bonus plays
        for fu, pid in ctx.followups:
            q = self.players[pid]
            if fu == "catchersInstincts" and q.status == UP and self.is_open(q) and "run" not in q.acts and not q.done:
                self.offer_free_run(q, q.spec.move if q.spec.move != "D6" else 3)
        if ctx.kind == "block" and p.spec.has("hitAndRun") and p.status == UP and not p.done and "run" not in p.acts:
            self.offer_free_run(p, 2, from_marked=True)
        if ctx.kind == "run" and p.spec.has("runningPass") and p.status == UP and p.ball is not None and self.is_open(p) and "throw" not in p.acts:
            opts = [q for q in self.throw_targets(p) if (q.pos[0] - p.pos[0]) ** 2 + (q.pos[1] - p.pos[1]) ** 2 <= SHORT_RANGE ** 2]
            if opts:
                q = self.ask(team, "running_pass", opts + [None], player=p)
                if q is not None:
                    self.perform(("throw", p.id, q.id, ()), free=True)
        if ctx.kind == "mark" and p.status == UP and not p.done and "block" not in p.acts:
            self.offer_free_block_after_mark(p)

    def offer_free_run(self, p, maxmove, from_marked=False):
        paths = self.run_paths(p, maxmove, from_marked=from_marked)
        if not paths:
            return
        opts = list(paths.items())
        ch = self.ask(p.team, "free_run", opts + [None], player=p)
        if ch is not None:
            self.perform(("run", p.id, ch, ()), free=True)

    def offer_free_block_after_mark(self, p):
        team = p.team
        targets = self.standing_opps_adj(p.pos, team)
        if not targets:
            return
        sources = []
        if p.spec.has("frenzied"):
            sources.append("frenzied")
        if p.spec.has("headbutt") and "run" in p.acts:
            sources.append("headbutt")
        if team == self.cur:
            if "run" in p.acts and self.can_play(team, "blitz"):
                sources.append("blitz")
            if self.can_play(team, "divingTackle"):
                sources.append("divingTackle")
        for src in sources:
            tgt = self.ask(team, "free_block", targets + [None], player=p, source=src)
            if tgt is None:
                continue
            if src in ("blitz", "divingTackle"):
                self.play_bonus(team, src)
            self.perform(("block", p.id, tgt.id, ()), free=True)
            if src == "divingTackle" and p.status == UP:
                p.status = PRONE
                if p.ball is not None:
                    self.drop_ball(p)
            return

    def reactive_plays(self, p, ctx, pre_adj):
        opp = 1 - p.team
        if ctx.kind == "run" and p.status == UP and self.can_play(opp, "intervention"):
            cands = []
            for q in self.players:
                if q.team == opp and q.status == UP and self.is_open(q) and "mark" not in q.acts:
                    for dest, path in self.mark_paths(q, 2).items():
                        if max(abs(dest[0] - p.pos[0]), abs(dest[1] - p.pos[1])) <= 1:
                            cands.append((q.id, dest, path))
            if cands:
                ch = self.ask(opp, "intervention", cands + [None], runner=p)
                if ch is not None:
                    self.play_bonus(opp, "intervention")
                    q = self.players[ch[0]]
                    self.perform(("mark", q.id, (ch[1], ch[2]), ()), free=True)
        if ctx.kind == "mark" and p.status == UP:
            for bonus in ("stepAside", "distraction"):
                if not self.can_play(opp, bonus):
                    continue
                cands = []
                for q in self.standing_opps_adj(p.pos, p.team):
                    if "sidestep" in q.acts:
                        continue
                    for s in self.sidestep_squares(q):
                        cands.append((q.id, s))
                if cands:
                    ch = self.ask(opp, "evade_mark", cands + [None], marker=p, source=bonus)
                    if ch is not None:
                        self.play_bonus(opp, bonus)
                        self.perform(("sidestep", ch[0], ch[1], ()), free=True)
                        break
        if ctx.kind == "sidestep" and pre_adj and self.can_play(opp, "shadow"):
            cands = [self.players[i] for i in pre_adj if self.players[i].status == UP]
            vac = None
            # the square the sidestepper moved out of
            vac = ctx.vacated
            if cands and vac is not None and vac not in self.occ:
                cands = [q for q in cands if max(abs(q.pos[0] - vac[0]), abs(q.pos[1] - vac[1])) <= 1]
                if cands:
                    q = self.ask(opp, "shadow", cands + [None], stepper=p)
                    if q is not None:
                        self.play_bonus(opp, "shadow")
                        self.move_along(q, [vac], pickup=False)

    def check_touchdowns(self, team, ctx):
        row = self.score_row(team)
        for q in self.players:
            if q.team == team and q.status == UP and q.ball is not None and q.pos[1] == row and self.is_open(q):
                self.log(f"TOUCHDOWN by {self.name(q)}!")
                q.ball = None
                self.score[team] += 4
                self.stats[team]["tds"] += 1
                self.stats[team]["td_points"] += 4
                ctx.tds += 1
                self.remove_from_pitch(q)
                q.acts = set()       # a "new version" of the player
                q.done = False

    # ------------------------------------------------------------------ challenge cards
    def card_met(self, ch, team, ctx):
        p = self.players[ctx.pid]
        kind = ctx.kind
        opp = 1 - team
        if ch == "getTheBall":
            return bool(self.possessed - ctx.pre_possessed)
        if ch == "getTogether":
            if kind not in ("run", "mark", "sidestep") or p.status != UP:
                return False
            return sum(1 for n in self.board.nbrs[p.pos]
                       if (q := self.occ.get(n)) is not None and q.team == team) >= 2
        if ch == "moveTheBall":
            if kind not in ("run", "throw"):
                return False
            for q in self.players:
                if q.team == team and q.ball is not None:
                    pre = ctx.pre_ball_pos.get(q.ball)
                    if pre is not None and self.progress(team, q.pos[1]) - self.progress(team, pre[1]) >= 4:
                        return True
            return False
        if ch == "showboatForTheCrowd":
            return ctx.tds > 0
        if ch == "showUsACompletion":
            return ctx.throw_ok and kind in ("throw", "hurl")
        if ch == "spreadOut":
            if kind not in ("run", "sidestep"):
                return False
            ours = [q for q in self.players if q.team == team and q.pos is not None]
            for i, a in enumerate(ours):
                for b in ours[i + 1:]:
                    if max(abs(a.pos[0] - b.pos[0]), abs(a.pos[1] - b.pos[1])) <= 1:
                        return False
            return True
        if ch == "getMoving":
            return kind == "run" and self.runs >= 3
        if ch == "freeUpTheBall":
            for bid, h in ctx.pre_holder.items():
                if h == opp:
                    hq = self.holder_of(bid)
                    if hq is None or hq.team != opp:
                        return True
            return False
        if ch == "gangUp":
            return kind == "block" and ctx.assisted and ctx.knocked_down
        if ch == "makeARiskyPass":
            return kind == "throw" and ctx.throw_ok and ctx.throw_negmod
        if ch == "showNoFear":
            if p.pos is None or p.pos not in self.board.trapset:
                return False
            return any(q.team == opp and q.ball is not None for q in self.players)
        if ch == "takeThemDown":
            return kind == "block" and ctx.knocked_down
        if ch == "tieThemUp":
            if kind != "mark" or p.status != UP:
                return False
            n = 0
            for q in self.standing_opps_adj(p.pos, team):
                others = [m for m in self.standing_opps_adj(q.pos, opp) if m is not p]
                if not others:
                    n += 1
            return n >= 2
        if ch == "breakSomeBones":
            return kind in ("block", "foul") and ctx.injured
        return False

    def claim_step(self, team, ctx):
        met = [i for i, c in enumerate(self.active) if c is not None and self.card_met(c[0], team, ctx)]
        if not met:
            return
        i = self.ask(team, "claim", met + [None])
        if i is None:
            return
        ch, pts, bonus = self.active[i]
        self.active[i] = None
        self.score[team] += pts
        self.stats[team]["cards"] += 1
        self.stats[team]["card_points"] += pts
        self.claims_turn += 1
        self.log(f"{self.tspec[team].name} claims '{ch}' (+{pts}), Bonus Play '{bonus}'")
        if bonus == "multiBall":
            self.discard.append(bonus)
            n = 1 if self.balls_in_play() > 0 else 2
            for _ in range(n):
                self.new_ball()
        else:
            self.hand[team].append(bonus)
        if self.claims_turn == 3:
            self.score[team] += 2
            self.stats[team]["bonus_points"] += 2
            self.log("Clean Sweep! +2")

    # ------------------------------------------------------------------ turn sequence
    def end_game(self, reason):
        self.over = True
        self.end_reason = reason
        if self.score[0] > self.score[1]:
            self.winner = 0
        elif self.score[1] > self.score[0]:
            self.winner = 1
        else:
            self.winner = None
        raise GameOver

    def play(self):
        self.setup()
        try:
            while True:
                self.play_turn()
        except GameOver:
            pass
        return self

    def play_turn(self):
        t = self.cur
        o = 1 - t
        if self.score[t] - self.score[o] >= 10:
            self.end_game("sudden_death")
        if self.turn_no[t] >= self.max_turns:
            self.end_game("turn_limit")
        self.turn_no[t] += 1
        first = self.turn_no[t] == 1
        for p in self.players:
            p.acts = set()
            p.done = False
        self.used_bonus = [set(), set()]
        self.flags = set()
        self.runs = 0
        self.claims_turn = 0
        self.possessed = {p.ball for p in self.players if p.team == t and p.ball is not None}
        if not first:
            self.refresh_cards(t)
            if self.balls_in_play() == 0:
                self.new_ball()
            res = [p for p in self.players if p.team == t and p.status == RES]
            if len(res) >= self.tspec[t].er:
                opts = [("reserves", p.id, s, ()) for p in res for s in self.reserve_squares(p)]
                if opts:
                    ch = self.ask(t, "emergency_reserves", opts)
                    self.perform(ch, free=True)
        # start-of-turn Bonus Plays
        avail = [b for b in START_OF_TURN_BONUS if self.can_play(t, b)]
        if avail:
            for b in self.ask(t, "start_bonus", avail) or []:
                self.play_bonus(t, b)
                self.flags.add(b)
        for p in self.players:
            if p.team == t and p.status == PRONE and p.spec.has("regenerate"):
                self.perform(("standup", p.id, None, ()), free=True)
        self.actions_left = 3
        self.inspired = False
        while self.actions_left > 0:
            acts = self.legal_actions(t)
            act = self.agents[t].choose_action(self, t, acts)
            if act is None or act[0] == "pass":
                break
            self.take_action(t, act)
        # end of turn: Wardance
        for p in self.players:
            if p.team == t and p.status == UP and p.spec.has("wardance") and "sidestep" not in p.acts and not p.done and self.is_marked(p):
                opts = self.sidestep_squares(p)
                if opts:
                    s = self.ask(t, "wardance", opts + [None], player=p)
                    if s is not None:
                        self.perform(("sidestep", p.id, s, ()), free=True)
        while len(self.hand[t]) > 3:
            b = self.ask(t, "hand_discard", list(self.hand[t]))
            self.hand[t].remove(b)
            self.discard.append(b)
        if self.final_turns is not None:
            self.final_turns -= 1
            if self.final_turns <= 0:
                self.end_game("points")
        self.cur = o

    def take_action(self, t, act):
        """Spend a Player Action (unless a Bonus Play makes it free) and perform it."""
        if not (act[0] == "reserves" and "reserves" in act[3]) and not (act[0] == "standup" and "jumpUp" in act[3]):
            self.actions_left -= 1
        self.perform(act)
        if self.actions_left == 0 and not getattr(self, "inspired", False) and self.can_play(t, "inspiration"):
            if self.ask(t, "inspiration", [True, False]):
                self.play_bonus(t, "inspiration")
                self.actions_left = 1
                self.inspired = True

    def refresh_cards(self, t):
        if all(c is not None for c in self.active) and self.deck:
            i = self.ask(t, "refresh_discard", [0, 1, 2])
            self.discard.append(self.active[i][2])
            self.active[i] = self.deck.pop(0)
            if not self.deck and self.final_turns is None:
                self.final_turns = 2
            return
        for i in range(3):
            if self.active[i] is None and self.deck:
                self.active[i] = self.deck.pop(0)
                if not self.deck and self.final_turns is None:
                    self.final_turns = 2
        if not self.deck and all(c is None for c in self.active) and self.final_turns is None:
            self.final_turns = 2

    # ------------------------------------------------------------------ result
    def result(self):
        return {
            "board": self.board.key, "teams": [self.tspec[0].key, self.tspec[1].key],
            "coach_a": self.coach_a, "score": list(self.score), "winner": self.winner,
            "end_reason": self.end_reason, "turns": list(self.turn_no),
            "stats": [dict(self.stats[0]), dict(self.stats[1])],
        }




def check_invariants(g):
    """Raise AssertionError if the game state is inconsistent (used by tests)."""
    seen = {}
    for p in g.players:
        if p.status == RES:
            assert p.pos is None, p
            assert p.ball is None, p
        else:
            assert p.pos is not None and g.board.inb(p.pos), p
            assert g.occ.get(p.pos) is p, (p, g.occ.get(p.pos))
            assert p.pos not in g.board.obstructed, p
            assert p.pos not in g.loose, ("player on loose ball", p)
            if p.status == PRONE:
                assert p.ball is None, ("prone with ball", p)
            if p.ball is not None:
                assert p.ball not in seen, "ball held twice"
                seen[p.ball] = p
    assert len(g.occ) == sum(1 for p in g.players if p.status != RES), "occ size"
    for s, b in g.loose.items():
        assert b not in seen, "ball loose and held"
        assert s not in g.board.obstructed
        seen[b] = s
