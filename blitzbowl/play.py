"""Human-vs-AI play.

The engine asks its agents for every choice from deep inside a turn, so a
human's answer cannot be awaited there. Instead a :class:`Session` records
every decision of both coaches; each time the human answers, the match is
replayed from its seed with the recorded decisions (fast: no AI search runs
during a replay) and continues live until the human must choose again.

Used by the browser page in ``web/`` (via Pyodide) and by the terminal
front end below::

    python -m blitzbowl.play dwarf woodElf --board s1b1
"""
from __future__ import annotations

import argparse
import json
import random
import re
from itertools import combinations

from .ai import HeuristicAgent
from .engine import PRONE, UP, Game, Player, load_boards, load_teams

HUMAN = 0
AI = 1

NAMES = {
    # challenge cards
    "getTheBall": "Get the Ball", "getTogether": "Get Together", "moveTheBall": "Move the Ball",
    "showboatForTheCrowd": "Showboat for the Crowd", "showUsACompletion": "Show Us a Completion",
    "spreadOut": "Spread Out", "getMoving": "Get Moving", "freeUpTheBall": "Free Up the Ball",
    "gangUp": "Gang Up", "makeARiskyPass": "Make a Risky Pass", "showNoFear": "Show No Fear",
    "takeThemDown": "Take Them Down", "tieThemUp": "Tie Them Up", "breakSomeBones": "Break Some Bones",
    # bonus plays
    "accuratePass": "Accurate Pass", "assistedPlay": "Assisted Play", "blitz": "Blitz",
    "distraction": "Distraction", "divingTackle": "Diving Tackle", "dodge": "Dodge",
    "inspiration": "Inspiration", "intervention": "Intervention", "jumpUp": "Jump Up",
    "longMark": "Long Mark", "multiBall": "Multi-ball", "passingPlay": "Passing Play",
    "rawTalent": "Raw Talent", "reserves": "Reserves", "rushingPlay": "Rushing Play",
    "shadow": "Shadow", "sprint": "Sprint", "stepAside": "Step Aside", "toughEnough": "Tough Enough",
    # skills
    "safeHands": "Safe Hands", "offensiveSpecialist": "Offensive Specialist", "frenzied": "Frenzied",
    "pickMeUp": "Pick-me-up", "hitAndRun": "Hit and Run", "defensive": "Defensive",
    "handlingSkills": "Handling Skills", "bloodlust": "Bloodlust", "minion": "Minion",
    "insignificant": "Insignificant", "bomber": "Bomber", "leap": "Leap", "warMachine": "War Machine",
    "expertPasser": "Expert Passer", "catchersInstincts": "Catcher's Instincts", "wardance": "Wardance",
    "elusive": "Elusive", "headbutt": "Headbutt", "hulkingBrute": "Hulking Brute",
    "hurlTeammate": "Throw Team-mate", "claws": "Claws", "enforcer": "Enforcer", "ethereal": "Ethereal",
    "standFirm": "Stand Firm", "titchy": "Titchy", "regenerate": "Regenerate", "mightyBlow": "Mighty Blow",
    "rush": "Rush", "litheCreature": "Lithe Creature", "woodlandAid": "Woodland Aid", "violent": "Violent",
    "dumpOff": "Dump-off", "runningPass": "Running Pass",
    # block dice
    "smash": "Smash!", "kerrunch": "Kerrunch!", "tackle": "Tackle", "miss": "Miss", "shove": "Shove",
}

CHALLENGE_TEXT = {
    "getTheBall": "Your team gains possession of a ball.",
    "getTogether": "A Run, Mark or Sidestep ends next to 2+ team-mates.",
    "moveTheBall": "A Run or Throw moves a ball you hold 4+ rows forward.",
    "showboatForTheCrowd": "Score a touchdown.",
    "showUsACompletion": "Complete a Throw (or Throw Team-mate).",
    "spreadOut": "After a Run or Sidestep, none of your players are adjacent.",
    "getMoving": "Make your third Run this turn.",
    "freeUpTheBall": "Make the opposing team lose a ball.",
    "gangUp": "Knock down a player with an assisted Block.",
    "makeARiskyPass": "Complete a Throw with a negative modifier.",
    "showNoFear": "Stand on a trapdoor while they hold a ball.",
    "takeThemDown": "Knock down a player with a Block.",
    "tieThemUp": "A Mark ties up 2+ opponents that only you mark.",
    "breakSomeBones": "Injure a player with a Block or Foul.",
}

BONUS_TEXT = {
    "accuratePass": "Throw ignores negative modifiers.",
    "assistedPlay": "Start of turn: assists count for more this turn.",
    "blitz": "After a Run then Mark, take a free Block.",
    "distraction": "When marked, the target may Sidestep away.",
    "divingTackle": "After a Mark, free Block, then your player is placed prone.",
    "dodge": "Run may leave and pass through marked squares.",
    "inspiration": "After your last action, take one more.",
    "intervention": "After an opponent's Run, Mark next to them.",
    "jumpUp": "Stand up without spending an action.",
    "longMark": "Mark up to 4 squares.",
    "multiBall": "Extra ball enters play (played on claim).",
    "passingPlay": "Start of turn: better throws this turn.",
    "rawTalent": "Re-roll a Throw, a block's dice, or an armour check.",
    "reserves": "Bring a player from Reserves for free.",
    "rushingPlay": "Start of turn: all players have Rush this turn.",
    "shadow": "When a marked opponent Sidesteps, follow them.",
    "sprint": "Run 2 extra squares.",
    "stepAside": "When marked, the target may Sidestep away.",
    "toughEnough": "Block result on your player becomes a shove.",
}

BOOL_PROMPT = {
    "raw_talent_armour": "Play Raw Talent to re-roll the failed armour check for {player}?",
    "reroll_throw": "Re-roll the throw (result: {res}) using {source}?",
    "block_reroll": "Re-roll the block dice {dice} using {source}?",
    "follow_up": "Follow up into the vacated square?",
    "tough_enough": "Play Tough Enough so {target} is only shoved?",
    "inspiration": "Play Inspiration to take one more action?",
}

PROMPT = {
    "setup": "Set up your team: place each player on a square of your End Zone.",
    "action": "Your turn: choose a player and an action ({left} left), or end the turn.",
    "block_pick": "{attacker} blocks {target}: pick the block dice result.",
    "safe_hands": "Safe Hands: choose where the ball bounces first.",
    "pump_run": "{player} rolled {move} for movement: choose where to Run.",
    "dump_off": "Dump-off: {player} may hand the ball to a team-mate before the block.",
    "minion": "Bloodlust: injure a Minion in place of {player}?",
    "running_pass": "Running Pass: {player} may make a free short Throw.",
    "free_run": "{player} may make a free Run.",
    "free_block": "{player} may Block ({source}).",
    "intervention": "Intervention: Mark next to {runner}?",
    "evade_mark": "{source}: Sidestep a player away from {marker}?",
    "shadow": "Shadow: follow {stepper} into the square they left?",
    "claim": "Claim a Challenge Card?",
    "emergency_reserves": "Emergency Reserves: bring a player onto the pitch.",
    "start_bonus": "Start of turn: play any of these Bonus Plays?",
    "wardance": "Wardance: {player} may Sidestep at the end of the turn.",
    "hand_discard": "You hold more than 3 Bonus Plays: discard one.",
    "refresh_discard": "All three Challenge Cards are face up: discard one to draw a new card.",
}


def nm(k):
    return NAMES.get(k, k)


VALUE_KINDS = ("start_bonus", "setup")     # recorded as the value itself, not an option index


class NeedInput(Exception):
    def __init__(self, kind, opts, info):
        super().__init__(kind)
        self.kind, self.opts, self.info = kind, opts, info


class Seat:
    """Agent stand-in: answers from the session's record, asks the AI, or stops for the human."""

    def __init__(self, sess, team, ai=None):
        self.sess, self.team, self.ai = sess, team, ai
        self.formation = HeuristicAgent(search=False)

    def setup(self, g, team, players, squares):
        suggested = self.formation.setup(g, team, players, squares)
        if team != HUMAN or not self.sess.cfg.get("custom_setup"):
            return suggested
        squares = [s for s in squares if s not in g.board.obstructed]
        info = {"players": [p.id for p in players], "squares": squares, "suggested": suggested}
        placed = self.sess.pick(g, team, "setup", [], info, None)
        return [tuple(s) if s is not None else None for s in placed]

    def choose_action(self, g, team, acts):
        opts = [None] + list(acts)

        def ai_fn():
            a = self.ai.choose_action(g, team, acts)
            return None if a is None or a[0] == "pass" else a
        return self.sess.pick(g, team, "action", opts, {}, ai_fn)

    def decide(self, g, team, kind, opts, info):
        if kind == "start_bonus":
            subsets = [list(c) for r in range(len(opts) + 1) for c in combinations(opts, r)]
            return self.sess.pick(g, team, kind, subsets, info,
                                  lambda: sorted(self.ai.decide(g, team, kind, opts, info) or [],
                                                 key=opts.index))
        return self.sess.pick(g, team, kind, list(opts), info,
                              lambda: self.ai.decide(g, team, kind, opts, info))


class PlayGame(Game):
    def take_action(self, t, act):
        super().take_action(t, act)
        s = self.session
        if s.live and t == AI:
            f = s.snapshot(self, None)
            f["log_len"] = len(f.pop("log"))
            s.frames.append(f)


class Session:
    def __init__(self, team_human, team_ai, board, seed=None, human_first=True, ai_depth=2, ai_samples=4):
        self.boards = load_boards()
        self.teams = load_teams()
        self.cfg = dict(team_human=team_human, team_ai=team_ai, board=board, custom_setup=True,
                        seed=random.randrange(1 << 30) if seed is None else seed,
                        human_first=human_first, ai_depth=ai_depth, ai_samples=ai_samples)
        self.record = []
        self.ai = HeuristicAgent(samples=ai_samples, depth=ai_depth, seed=self.cfg["seed"] + 1)

    # ---- persistence
    def save(self):
        return json.dumps({"cfg": self.cfg, "record": self.record})

    @classmethod
    def load(cls, text):
        d = json.loads(text)
        c = d["cfg"]
        s = cls(c["team_human"], c["team_ai"], c["board"], c["seed"], c["human_first"],
                c["ai_depth"], c["ai_samples"])
        s.cfg["custom_setup"] = c.get("custom_setup", False)   # saves from before custom setup
        s.record = d["record"]
        return s

    # ---- decision routing
    def pick(self, g, team, kind, opts, info, ai_fn):
        if self.cursor < len(self.record):
            if team == HUMAN:
                self.human_marks.append(self.cursor)     # for undo
            v = self.record[self.cursor]
            self.cursor += 1
            return v if kind in VALUE_KINDS else opts[v]
        if team == HUMAN:
            raise NeedInput(kind, opts, info)
        self.live = True
        res = ai_fn()
        v = res if kind in VALUE_KINDS else opts.index(res)
        self.record.append(v)
        self.cursor += 1
        return res

    def answer(self, i):
        q = self.question
        if q is None:
            raise ValueError("no question pending")
        if not (0 <= i < len(q["options"])):
            raise ValueError("bad option")
        self.record.append(q["subsets"][i] if q["kind"] == "start_bonus" else i)
        return self.advance()

    def answer_setup(self, placement):
        """placement: {player id: [x, y]} for the human's set-up (players left out stay in Reserves)."""
        q = self.question
        if q is None or q["kind"] != "setup":
            raise ValueError("no set-up pending")
        su = q["setup"]
        allowed = {tuple(s) for s in su["squares"]}
        placement = {int(k): (tuple(v) if v is not None else None) for k, v in dict(placement).items()}
        used = [s for s in placement.values() if s is not None]
        if any(s not in allowed for s in used):
            raise ValueError("players must be set up in your End Zone")
        if len(set(used)) != len(used):
            raise ValueError("two players on one square")
        if len(used) < min(len(su["players"]), len(allowed)):
            raise ValueError("place every player (or fill every square)")
        self.record.append([list(placement[p]) if placement.get(p) else None for p in su["players"]])
        return self.advance()

    def undo(self):
        """Take back the human's last decision (and the AI play that followed it)."""
        h = self.human_marks
        if not h:
            return self.advance()
        self.record = self.record[:h[-1]]
        return self.advance()

    def advance(self):
        c = self.cfg
        teams = [self.teams[c["team_human"]], self.teams[c["team_ai"]]]
        g = PlayGame(self.boards[c["board"]], teams, [Seat(self, 0), Seat(self, 1, self.ai)],
                     seed=c["seed"], coach_a=HUMAN if c["human_first"] else AI, log=True)
        g.aux_rng = random.Random(c["seed"] * 31 + len(self.record))
        g.session = self
        self.g = g
        self.cursor = 0
        self.live = False
        self.frames = []
        self.human_marks = []
        self.question = None
        try:
            g.play()
        except NeedInput as e:
            self.question = self.describe(g, e)
        return self.snapshot(g, self.question)

    def state_json(self):
        return json.dumps(self.snapshot(self.g, self.question))

    # ---- describing things for a front end
    def pname(self, g, p):
        return f"{g.tspec[p.team].name} {p.spec.position} #{p.id}"

    def snapshot(self, g, question):
        st = game_state(g)
        st.update({
            "question": question and {k: v for k, v in question.items() if k != "subsets"},
            "frames": list(self.frames) if question is not None or g.over else [],
            "can_undo": bool(self.human_marks),
        })
        return st

    def sq(self, s):
        return list(s) if s is not None else None

    def act_option(self, g, act):
        kind, pid, arg, bonus = act
        p = g.players[pid]
        extra = "".join(f" + {nm(b)}" for b in bonus if not b.startswith("@"))
        o = {"pid": pid, "kind": kind}
        if kind == "run":
            if arg is None:
                o.update(sq=None, label=f"Run (roll D6 movement){extra}")
            else:
                (dest, hb), path = arg
                pick = " and pick up the ball" if hb and p.ball is None else ""
                o.update(sq=self.sq(dest), path=[list(s) for s in path], label=f"Run to {fmt(dest)}{pick}{extra}")
        elif kind == "mark":
            dest, path = arg
            o.update(sq=self.sq(dest), path=[list(s) for s in path], label=f"Mark at {fmt(dest)}{extra}")
        elif kind == "sidestep":
            o.update(sq=self.sq(arg), label=f"Sidestep to {fmt(arg)}")
        elif kind == "standup":
            o.update(sq=self.sq(p.pos), label=f"Stand up{extra}")
        elif kind == "reserves":
            o.update(sq=self.sq(arg), label=f"Enter from Reserves at {fmt(arg)}{extra}")
        elif kind in ("block", "foul"):
            q = g.players[arg]
            verb = "Bomb" if "@bomber" in bonus else kind.capitalize()
            o.update(sq=self.sq(q.pos), target=arg, label=f"{verb} {q.spec.position} #{q.id}")
            if kind == "block" and "@bomber" not in bonus:
                o["label"] += " (assisted)" if g.is_assisted(p, q) else ""
        elif kind == "throw":
            q = g.players[arg]
            o.update(sq=self.sq(q.pos), target=arg, label=f"Throw to {q.spec.position} #{q.id}{extra}")
            if max(abs(q.pos[0] - p.pos[0]), abs(q.pos[1] - p.pos[1])) <= 1:
                o["label"] = f"Hand off to {q.spec.position} #{q.id}"
            else:
                long_, obs, _ = g.throw_mods(p, q.pos, p.team, target=q)
                need = 2 if "accuratePass" in bonus else p.spec.throw
                why = ", ".join(w for w, f in (("long", long_), ("obstructed", obs)) if f)
                o["label"] += f" ({need}+{', -1 ' + why if why else ''})"
        elif kind == "hurl":
            qid, s = arg
            q = g.players[qid]
            o.update(sq=self.sq(s), target=qid, label=f"Throw team-mate {q.spec.position} #{qid} to {fmt(s)}")
        else:
            o.update(sq=None, label=kind)
        return o

    def option(self, g, kind, o, info):
        if o is None:
            return {"label": "End turn" if kind == "action" else "Decline", "sq": None, "none": True}
        if kind == "action":
            return self.act_option(g, o)
        if isinstance(o, bool):
            return {"label": "Yes" if o else "No", "sq": None}
        if isinstance(o, Player):
            return {"label": f"{o.spec.position} #{o.id}", "sq": self.sq(o.pos), "pid": o.id}
        if kind in ("pump_run", "free_run"):
            (dest, hb), path = o
            return {"label": f"Run to {fmt(dest)}", "sq": self.sq(dest), "path": [list(s) for s in path]}
        if kind in ("safe_hands", "wardance"):
            return {"label": fmt(o), "sq": self.sq(o)}
        if kind == "intervention":
            q = g.players[o[0]]
            return {"label": f"{q.spec.position} #{q.id} marks at {fmt(o[1])}", "sq": self.sq(o[1]), "pid": q.id,
                    "path": [list(s) for s in o[2]]}
        if kind == "evade_mark":
            q = g.players[o[0]]
            return {"label": f"{q.spec.position} #{q.id} to {fmt(o[1])}", "sq": self.sq(o[1]), "pid": q.id}
        if kind == "emergency_reserves":
            return self.act_option(g, o)
        if kind in ("claim", "refresh_discard"):
            ch, pts, bonus = g.active[o]
            return {"label": f"{nm(ch)} ({pts} pt{'s' if pts != 1 else ''}, {nm(bonus)})", "sq": None, "card": o}
        if kind == "start_bonus":
            return {"label": " + ".join(nm(b) for b in o) or "None", "sq": None}
        if kind == "block_pick":
            return {"label": nm(o), "sq": None}
        if isinstance(o, str):
            return {"label": nm(o), "sq": None}
        return {"label": str(o), "sq": None}

    def describe(self, g, e):
        if e.kind == "setup":
            e.info = dict(e.info)
        info = {}
        for k, v in e.info.items():
            if isinstance(v, Player):
                info[k] = f"{v.spec.position} #{v.id}"
            elif isinstance(v, (list, tuple)):
                info[k] = ", ".join(nm(x) if isinstance(x, str) else str(x) for x in v)
            elif isinstance(v, str):
                info[k] = nm(v)
            else:
                info[k] = v
        info["left"] = g.actions_left
        tmpl = BOOL_PROMPT.get(e.kind) or PROMPT.get(e.kind) or e.kind
        try:
            prompt = tmpl.format(**info)
        except (KeyError, IndexError):
            prompt = tmpl
        if e.kind == "setup":
            return {"kind": "setup", "prompt": prompt, "options": [],
                    "setup": {"players": e.info["players"], "squares": [list(s) for s in e.info["squares"]],
                              "suggested": {pid: (list(s) if s else None)
                                            for pid, s in zip(e.info["players"], e.info["suggested"])}}}
        q = {"kind": e.kind, "prompt": prompt,
             "options": [self.option(g, e.kind, o, e.info) for o in e.opts]}
        if e.kind == "start_bonus":
            q["subsets"] = e.opts
        return q


def game_state(g, flip=False, hand_team=HUMAN):
    """The match as plain data for a front end. ``flip`` swaps the two teams and mirrors the
    pitch top to bottom, so that game team 1 is drawn as team 0 at the bottom."""
    H = g.board.H
    fy = (lambda s: [s[0], H - 1 - s[1]]) if flip else (lambda s: list(s))
    ft = (lambda t: 1 - t) if flip else (lambda t: t)
    pair = (lambda v: [v[1], v[0]]) if flip else (lambda v: list(v))
    players = []
    for p in g.players:
        s = p.spec
        players.append({
            "id": p.id, "team": ft(p.team), "pos": fy(p.pos) if p.pos else None, "status": p.status,
            "ball": p.ball is not None, "position": s.position, "move": s.move, "block": s.block,
            "throw": s.throw, "armour": s.armour, "skills": [nm(k) for k in sorted(s.skills)],
            "acts": sorted(p.acts), "done": p.done,
        })
    cards = []
    for a in g.active:
        cards.append(None if a is None else {"challenge": nm(a[0]), "text": CHALLENGE_TEXT.get(a[0], ""),
                                              "points": a[1], "bonus": nm(a[2]),
                                              "bonus_text": BONUS_TEXT.get(a[2], "")})
    b = g.board
    return {
        "board": {"name": b.name, "W": b.W, "H": b.H, "obstructed": [fy(s) for s in b.obstructed],
                  "trapdoors": [fy(s) for s in b.trapdoors]},
        "teams": pair([g.tspec[0].name, g.tspec[1].name]),
        "players": players,
        "loose": [fy(s) for s in g.loose],
        "score": pair(g.score), "turn": pair(g.turn_no), "cur": ft(g.cur),
        "actions_left": g.actions_left,
        "hand": [{"key": k, "name": nm(k), "text": BONUS_TEXT.get(k, "")} for k in g.hand[hand_team]],
        "used": sorted(g.used_bonus[hand_team]),
        "ai_hand": len(g.hand[1 - hand_team]),
        "cards": cards, "deck": len(g.deck), "final_turns": g.final_turns,
        "over": g.over, "winner": None if g.winner is None else ft(g.winner), "end_reason": g.end_reason,
        "log": [tidy(x) for x in g.log_lines],
        "question": None, "frames": [], "can_undo": False,
        "stats": pair(g.stats),
    }


def tidy(line):
    line = re.sub(r"\((\d+), (\d+)\)", lambda m: fmt((int(m.group(1)), int(m.group(2)))), line)
    return re.sub(r"'(\w+)'", lambda m: nm(m.group(1)), line)


COLS = "ABCDEFGHIJK"


def fmt(s):
    return f"{'ABCDEFGHIJK'[s[0]]}{s[1] + 1}"


# ---------------------------------------------------------------- terminal front end
def draw(st):
    W, H = st["board"]["W"], st["board"]["H"]
    obst = {tuple(s) for s in st["board"]["obstructed"]}
    traps = {tuple(s) for s in st["board"]["trapdoors"]}
    loose = {tuple(s) for s in st["loose"]}
    occ = {tuple(p["pos"]): p for p in st["players"] if p["pos"]}
    rows = []
    for y in range(H - 1, -1, -1):
        cells = []
        for x in range(W):
            p = occ.get((x, y))
            if p:
                c = (str(p["id"]) + ("*" if p["ball"] else ("_" if p["status"] == PRONE else ""))).rjust(3)
                c = ("\033[94m" if p["team"] == HUMAN else "\033[91m") + c + "\033[0m"
            elif (x, y) in loose:
                c = "  o"
            elif (x, y) in obst:
                c = "  #"
            elif (x, y) in traps:
                c = "  T"
            else:
                c = "  ."
            cells.append(c)
        rows.append(f"{y + 1:>2} " + "".join(cells))
    rows.append("   " + "".join(f"  {ch}" for ch in "ABCDEFGHIJK"[:W]))
    return "\n".join(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Play Blitz Bowl against the AI in the terminal.")
    ap.add_argument("you")
    ap.add_argument("ai")
    ap.add_argument("--board", default="s1b1")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--ai-first", action="store_true")
    ap.add_argument("--depth", type=int, default=2)
    a = ap.parse_args(argv)
    s = Session(a.you, a.ai, a.board, a.seed, not a.ai_first, a.depth)
    st = s.advance()
    seen = 0
    while True:
        for line in st["log"][seen:]:
            print(line)
        seen = len(st["log"])
        print(draw(st))
        print(f"Score  you {st['score'][0]} - {st['score'][1]} AI   cards left {st['deck']}   "
              f"your hand: {', '.join(h['name'] for h in st['hand']) or '-'}")
        for c in st["cards"]:
            if c:
                print(f"   [{c['points']}] {c['challenge']}: {c['text']}  -> {c['bonus']}")
        if st["over"]:
            w = st["winner"]
            print("Game over:", "you win!" if w == HUMAN else "AI wins." if w == AI else "draw.", st["end_reason"])
            return
        q = st["question"]
        print("\n" + q["prompt"])
        if q["kind"] == "setup":
            su = q["setup"]
            print("Squares:", " ".join(fmt(x) for x in su["squares"]))
            for pid in su["players"]:
                p = st["players"][pid]
                print(f"  #{pid} {p['position']}  (suggested {fmt(su['suggested'][pid]) if su['suggested'][pid] else '-'})")
            while True:
                r = input("one square per player in that order, e.g. 'F1 G1 ...' (blank = suggested)> ").split()
                try:
                    if not r:
                        place = su["suggested"]
                    else:
                        place = {pid: [COLS.index(t[0].upper()), int(t[1:]) - 1] for pid, t in zip(su["players"], r)}
                    st = s.answer_setup(place)
                    break
                except (ValueError, IndexError) as ex:
                    print("  ", ex)
            continue
        for i, o in enumerate(q["options"]):
            who = f"#{o['pid']} " if o.get("pid") is not None and q["kind"] == "action" else ""
            print(f"  {i:>3}: {who}{o['label']}")
        while True:
            r = input("choice (u = undo)> ").strip()
            if r == "u":
                st = s.undo()
                seen = 0
                break
            if r.isdigit() and int(r) < len(q["options"]):
                st = s.answer(int(r))
                break


if __name__ == "__main__":
    main()
