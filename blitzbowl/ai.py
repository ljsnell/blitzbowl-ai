"""Coaching AI for the Blitz Bowl engine.

``HeuristicAgent`` chooses each Player Action by simulating every legal action
on a copy of the game (several dice samples for risky actions), scoring the
resulting position with ``evaluate`` and taking the best. Smaller in-action
choices (block die, follow-up, re-rolls, which card to claim...) use simple
rules. Look-ahead copies drop the opponent's hidden hand so the AI never
plans around cards it could not see.
"""
from __future__ import annotations

import math
import random

from .engine import PRONE, RES, UP, BLOCK_FACES

BONUS_RANK = {  # how much the AI likes keeping each Bonus Play (higher = keep)
    "inspiration": 9, "rawTalent": 8, "sprint": 8, "dodge": 7, "blitz": 7, "toughEnough": 6,
    "assistedPlay": 6, "accuratePass": 5, "longMark": 5, "intervention": 5, "stepAside": 5,
    "distraction": 4, "divingTackle": 4, "reserves": 4, "jumpUp": 3, "passingPlay": 3,
    "shadow": 3, "rushingPlay": 2, "multiBall": 1,
}
KD_FACES = sum(1 for f in BLOCK_FACES if f in ("smash", "kerrunch", "tackle")) / len(BLOCK_FACES)


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def dist(a, b):
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return max(dx, dy) + 0.4 * min(dx, dy)


def move_of(p):
    return 3.5 if p.spec.move == "D6" else p.spec.move


def armour_fail(p):
    a = p.spec.armour
    if a is None:
        return 1.0
    return min(5, max(1, a - 1)) / 6.0


# ---------------------------------------------------------------------- evaluation
W = {
    "hand": 0.55, "mat_up": 1.0, "mat_prone": 0.6, "mat_res": 0.25, "material": 1.3,
    "possess": 0.6, "carry_prog": 2.8, "carry_threat": 1.4, "loose": 0.9,
    "near_ball": 0.015, "risk_us": 0.22, "risk_them": 0.12, "trapdoor": 1.0,
}


def evaluate(g, t, w=W):
    o = 1 - t
    v = float(g.score[t] - g.score[o])
    v += w["hand"] * (min(3, len(g.hand[t])) - min(3, len(g.hand[o])))
    players = g.players
    up = [[], []]
    for p in players:
        if p.status == UP:
            up[p.team].append(p)
        m = w["mat_up"] if p.status == UP else w["mat_prone"] if p.status == PRONE else w["mat_res"]
        v += (1 if p.team == t else -1) * w["material"] * m * p.spec.value
    balls = []
    for p in players:
        if p.ball is not None:
            balls.append((p.pos, p))
    for s in g.loose:
        balls.append((s, None))
    for s, h in balls:
        if h is not None:
            c = carrier_value(g, h, up[1 - h.team], w)
            v += c if h.team == t else -c
        else:
            v += loose_value(g, s, t, up, w)
    if balls:
        for p in up[t]:
            v -= w["near_ball"] * min(dist(p.pos, s) for s, _ in balls)
        for p in up[o]:
            v += w["near_ball"] * min(dist(p.pos, s) for s, _ in balls)
    else:
        # a new ball will burst out of a random trapdoor next turn
        tds = g.board.trapdoors
        for s in tds:
            q = g.occ.get(s)
            if q is not None:
                v -= (1 if q.team == t else -1) * w["trapdoor"] * w["material"] * q.spec.value * (1 - w["mat_res"]) / len(tds)
    # blocking exposure between adjacent standing players
    occ = g.occ
    nb = g.board.nbrs
    for a in up[t]:
        for n in nb[a.pos]:
            b = occ.get(n)
            if b is None or b.team == t or b.status != UP:
                continue
            ka = 1 - (1 - KD_FACES) ** (b.spec.block + 0.5)
            kb = 1 - (1 - KD_FACES) ** (a.spec.block + 0.5)
            v -= w["risk_us"] * ka * (0.4 + armour_fail(a)) * a.spec.value
            v += w["risk_them"] * kb * (0.4 + armour_fail(b)) * b.spec.value
    return v


def p_check(target, mod=0):
    """Chance a D6 check against target+ succeeds (unmodified 1 fails, 6 succeeds)."""
    if target is None:
        return 0.0
    ok = sum(1 for r in range(1, 7) if r == 6 or (r != 1 and r + mod >= target and r + mod > 1))
    return ok / 6.0


def danger(h, enemies):
    threats = adj = 0
    for e in enemies:
        d = cheb(e.pos, h.pos)
        if d <= 1:
            adj += 1
        elif d <= move_of(e) + 1:
            threats += 1
    return threats, adj


def carrier_value(g, h, enemies, w):
    """Worth of team h.team holding a ball with player h (ball progress, safety, scoring/pass threat)."""
    team = h.team

    def spot_value(q, adj):
        prog = g.progress(team, q.pos[1])
        v = w["carry_prog"] * prog / 14.0
        if 14 - prog <= move_of(q) and adj == 0:
            v += w["carry_threat"]
        return v

    threats, adj = danger(h, enemies)
    best = spot_value(h, adj)
    # pass threat: an Open team-mate in range can receive next turn
    if h.status == UP and adj == 0 and h.spec.throw is not None and "litheCreature" not in h.spec.skills:
        hp = g.progress(team, h.pos[1])
        for q in g.players:
            if q.team != team or q is h or q.status != UP or q.spec.throw is None:
                continue
            if g.progress(team, q.pos[1]) <= hp:
                continue
            d2 = (q.pos[0] - h.pos[0]) ** 2 + (q.pos[1] - h.pos[1]) ** 2
            if d2 > 79.21:
                continue
            qt, qa = danger(q, enemies)
            if qa:
                continue
            if d2 <= 2:
                ps = 1.0
            else:
                long_ = d2 > 24.01
                ps = p_check(h.spec.throw, -1 if long_ else 0)
            cand = ps * spot_value(q, 0) * (1.0 - min(0.5, 0.1 * qt)) + (1 - ps) * 0.3 * best
            best = max(best, cand)
    val = w["possess"] + best
    f = 1.0 - min(0.65, 0.12 * threats + 0.2 * adj)
    return val * f


def loose_value(g, s, t, up, w):
    def eta(team):
        best = 9.0
        for p in up[team]:
            if p.spec.throw is None:
                continue
            best = min(best, cheb(p.pos, s) / max(1.0, move_of(p)))
        return best
    return w["loose"] * math.tanh(eta(1 - t) - eta(t))


# ---------------------------------------------------------------------- agents
class RandomAgent:
    """Uniformly random coach; useful as a baseline and for engine tests."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def setup(self, g, team, players, squares):
        sq = list(squares)
        self.rng.shuffle(sq)
        return sq[:len(players)] + [None] * max(0, len(players) - len(sq))

    def choose_action(self, g, team, acts):
        return self.rng.choice(acts) if acts else None

    def decide(self, g, team, kind, opts, info):
        if kind == "start_bonus":
            return [b for b in opts if self.rng.random() < 0.5]
        return self.rng.choice(opts)


class HeuristicAgent:
    """depth=1: greedy one action at a time. depth=2: for the best ``beam`` actions,
    also play out the rest of the turn greedily and judge the end-of-turn position."""

    def __init__(self, samples=6, search=True, weights=None, seed=None, depth=2, beam=4, rollouts=2):
        self.samples = samples
        self.search = search
        self.w = weights or W
        self.rng = random.Random(seed)
        self.depth = depth
        self.beam = beam
        self.rollouts = rollouts
        self._fast = None
        self._greedy = None

    @property
    def fast(self):
        if self._fast is None:
            self._fast = HeuristicAgent(samples=1, search=False, weights=self.w)
        return self._fast

    # ---- setup
    def setup(self, g, team, players, squares):
        order = [5, 4, 6, 3, 7, 2, 8, 1, 9, 0, 10]
        ranked = sorted(players, key=lambda p: -p.spec.value)
        assign = {}
        for p, x in zip(ranked, order):
            assign[p.id] = squares[x]
        return [assign.get(p.id) for p in players]

    # ---- main decision
    def sim_copy(self, g, team):
        c = g.clone()
        c.sim = True
        c.agents = [self.fast, self.fast]
        c.hand[1 - team] = []       # hidden information
        return c

    def stochastic(self, g, act):
        kind, pid, arg, bonus = act
        if kind in ("block", "foul", "hurl"):
            return True
        if kind == "throw":
            p = g.players[pid]
            q = g.players[arg]
            return cheb(p.pos, q.pos) > 1
        if kind == "run" and arg is None:
            return True
        if kind == "mark":
            p = g.players[pid]
            if p.spec.has("frenzied") or p.spec.has("headbutt"):
                return True
            if g.can_play(p.team, "blitz") or g.can_play(p.team, "divingTackle"):
                return True
        return False

    @property
    def greedy(self):
        if self._greedy is None:
            self._greedy = HeuristicAgent(samples=2, search=True, weights=self.w, depth=1)
        return self._greedy

    def one_ply(self, g, team, acts, samples):
        base = self.sim_copy(g, team)
        scored = [(evaluate(base, team, self.w), ("pass", None, None, ()))]
        for act in acts:
            n = samples if self.stochastic(g, act) else 1
            tot = 0.0
            for _ in range(n):
                c = base.clone()
                c.take_action(team, act)
                tot += evaluate(c, team, self.w)
            scored.append((tot / n, act))
        return base, scored

    def choose_action(self, g, team, acts):
        if not acts:
            return None
        base, scored = self.one_ply(g, team, acts, self.samples)
        scored.sort(key=lambda x: -x[0])
        if self.depth < 2 or g.actions_left <= 1:
            return scored[0][1]
        best, best_v = scored[0][1], -1e18
        for v1, act in scored[:self.beam]:
            if act[0] == "pass":
                val = v1
            else:
                n = self.rollouts if self.stochastic(g, act) else 1
                tot = 0.0
                for _ in range(n):
                    c = base.clone()
                    c.take_action(team, act)
                    self.finish_turn(c, team)
                    tot += evaluate(c, team, self.w)
                val = tot / n
            if val > best_v:
                best, best_v = act, val
        return best

    def finish_turn(self, c, team):
        """Greedily play the rest of the turn on a look-ahead copy."""
        gr = self.greedy
        guard = 0
        while c.actions_left > 0 and guard < 6:
            guard += 1
            acts = c.legal_actions(team)
            if not acts:
                break
            _, scored = gr.one_ply(c, team, acts, gr.samples)
            v, act = max(scored, key=lambda x: x[0])
            if act[0] == "pass":
                break
            c.take_action(team, act)

    # ---- small decisions
    def decide(self, g, team, kind, opts, info):
        fn = getattr(self, "d_" + kind, None)
        if fn is None:
            return opts[0]
        return fn(g, team, opts, info)

    def _eval_moves(self, g, team, pid, opts, pickup=True):
        """Pick the best (state, path) option by evaluating the move on a copy."""
        best, best_v = None, -1e9
        for o in opts:
            if o is None:
                c = self.sim_copy(g, team)
            else:
                c = self.sim_copy(g, team)
                path = o[1] if isinstance(o, tuple) and len(o) == 2 and isinstance(o[1], list) else [o]
                c.move_along(c.players[pid], path, pickup)
            v = evaluate(c, team, self.w)
            if v > best_v:
                best, best_v = o, v
        return best

    def _heur_move(self, g, team, p, opts):
        def score(o):
            if o is None:
                dest, hb = p.pos, p.ball is not None
            elif isinstance(o, tuple) and len(o) == 2 and isinstance(o[1], list):
                dest, hb = o[0]
            else:
                dest, hb = o, p.ball is not None
            s = 0.0
            if hb:
                s += 10 + g.progress(team, dest[1])
                s -= 3 * len(g.standing_opps_adj(dest, team, exclude=p))
            else:
                targets = list(g.loose.keys()) + [q.pos for q in g.players if q.ball is not None and q.team != team]
                if targets:
                    s -= min(cheb(dest, x) for x in targets)
            return s
        return max(opts, key=score)

    def d_free_run(self, g, team, opts, info):
        p = info["player"]
        if self.search and not g.sim:
            return self._eval_moves(g, team, p.id, opts)
        return self._heur_move(g, team, p, opts)

    d_pump_run = d_free_run

    def d_wardance(self, g, team, opts, info):
        p = info["player"]
        if self.search and not g.sim:
            return self._eval_moves(g, team, p.id, opts, pickup=False)
        return self._heur_move(g, team, p, [o for o in opts if o is not None])

    def d_block_reroll(self, g, team, opts, info):
        dice = info["dice"]
        good = any(d in ("smash", "kerrunch", "tackle") for d in dice)
        if info["source"] == "offensiveSpecialist":
            return not good
        return all(d == "miss" for d in dice)

    def d_block_pick(self, g, team, opts, info):
        att, tgt = info["attacker"], info["target"]
        dx = tgt.pos[0] - att.pos[0]
        dy = tgt.pos[1] - att.pos[1]
        dest = (tgt.pos[0] + (dx > 0) - (dx < 0), tgt.pos[1] + (dy > 0) - (dy < 0))
        shove_kd = not g.board.walkable(dest) or dest in g.occ
        rank = {"kerrunch": 5, "smash": 4, "tackle": 3, "shove": 4.5 if shove_kd else 2, "miss": 0}
        if "shove" in opts and not shove_kd and g.progress(tgt.team, dest[1]) < g.progress(tgt.team, tgt.pos[1]) and tgt.ball is not None:
            rank["shove"] = 2.5
        return max(opts, key=lambda r: rank[r])

    def d_follow_up(self, g, team, opts, info):
        return info["attacker"].ball is None

    def d_reroll_throw(self, g, team, opts, info):
        return True

    def d_raw_talent_armour(self, g, team, opts, info):
        return True

    def d_claim(self, g, team, opts, info):
        cands = [i for i in opts if i is not None]
        return max(cands, key=lambda i: (g.active[i][1], BONUS_RANK.get(g.active[i][2], 0)))

    def card_chance(self, g, team, ch):
        """Very rough chance this team can claim a card this turn."""
        opp = 1 - team
        ours = [p for p in g.players if p.team == team and p.status == UP]
        holder = next((p for p in g.players if p.ball is not None), None)
        we_hold = holder is not None and holder.team == team
        they_hold = holder is not None and holder.team == opp
        adj = any(g.standing_opps_adj(p.pos, team) for p in ours)
        if ch in ("takeThemDown",):
            return 0.6 if adj else 0.35
        if ch == "gangUp":
            return 0.4 if adj else 0.15
        if ch == "breakSomeBones":
            return 0.3 if adj else 0.1
        if ch == "showboatForTheCrowd":
            return 0.6 if we_hold and 14 - g.progress(team, holder.pos[1]) <= move_of(holder) else 0.05
        if ch in ("showUsACompletion", "makeARiskyPass", "moveTheBall"):
            return 0.5 if we_hold else 0.15
        if ch == "getTheBall":
            return 0.7 if g.loose else 0.3 if they_hold else 0.05
        if ch == "freeUpTheBall":
            return 0.35 if they_hold else 0.0
        if ch == "showNoFear":
            return 0.4 if they_hold else 0.0
        if ch == "getMoving":
            return 0.7 if sum(1 for p in ours if g.is_open(p)) >= 3 else 0.2
        return 0.4

    def d_refresh_discard(self, g, team, opts, info):
        def keep_value(i):
            ch, pts, _ = g.active[i]
            return pts * (self.card_chance(g, team, ch) - 0.5 * self.card_chance(g, 1 - team, ch))
        return min(opts, key=keep_value)

    def d_hand_discard(self, g, team, opts, info):
        return min(opts, key=lambda b: BONUS_RANK.get(b, 0))

    def d_free_block(self, g, team, opts, info):
        tg = [t for t in opts if t is not None]
        if not tg:
            return None
        if info["source"] == "divingTackle" and not any(t.ball is not None for t in tg):
            return None
        p = info["player"]
        if p.spec.has("bloodlust") and not any(t.ball is not None for t in tg) and p.spec.block < 2:
            return None
        return max(tg, key=lambda t: (t.ball is not None, armour_fail(t), t.spec.value))

    def d_safe_hands(self, g, team, opts, info):
        def score(s):
            q = g.occ.get(s)
            if q is not None and q.team == team and q.status == UP and g.is_open(q) and q.spec.throw is not None:
                return 10
            if q is not None:
                return -5
            return -len(g.standing_opps_adj(s, team))
        return max(opts, key=score)

    def d_minion(self, g, team, opts, info):
        m = [q for q in opts if q is not None]
        return min(m, key=lambda q: q.spec.value) if m else None

    def d_dump_off(self, g, team, opts, info):
        tg = [q for q in opts if q is not None and g.is_open(q)]
        if not tg:
            return None
        return max(tg, key=lambda q: g.progress(team, q.pos[1]))

    def d_running_pass(self, g, team, opts, info):
        p = info["player"]
        tg = [q for q in opts if q is not None and g.is_open(q)
              and g.progress(team, q.pos[1]) >= g.progress(team, p.pos[1]) + 3]
        return max(tg, key=lambda q: g.progress(team, q.pos[1])) if tg else None

    def d_tough_enough(self, g, team, opts, info):
        t = info["target"]
        return t.ball is not None or t.spec.value >= 0.8

    def d_intervention(self, g, team, opts, info):
        if info["runner"].ball is None:
            return None
        c = [o for o in opts if o is not None]
        return c[0] if c else None

    def d_evade_mark(self, g, team, opts, info):
        c = [o for o in opts if o is not None and g.players[o[0]].ball is not None]
        if not c:
            return None
        return max(c, key=lambda o: g.progress(team, o[1][1]))

    def d_shadow(self, g, team, opts, info):
        if info["stepper"].ball is None:
            return None
        c = [o for o in opts if o is not None]
        return c[0] if c else None

    def d_emergency_reserves(self, g, team, opts, info):
        return max(opts, key=lambda a: (g.players[a[1]].spec.value, -abs(a[2][0] - 5)))

    def d_start_bonus(self, g, team, opts, info):
        out = []
        ours = [p for p in g.players if p.team == team and p.status == UP]
        if "assistedPlay" in opts and any(g.standing_opps_adj(p.pos, team) for p in ours):
            out.append("assistedPlay")
        if "passingPlay" in opts:
            h = next((p for p in ours if p.ball is not None), None)
            if h is not None and g.is_open(h) and any(cheb(q.pos, h.pos) > 1 for q in g.throw_targets(h)):
                out.append("passingPlay")
        return out

    def d_inspiration(self, g, team, opts, info):
        return True
