"""Human-vs-AI session: replay determinism, undo and a full game."""
import random

from blitzbowl.play import Session


def start(s):
    """Advance past the set-up question using the suggested formation."""
    st = s.advance()
    if st["question"]["kind"] == "setup":
        st = s.answer_setup(st["question"]["setup"]["suggested"])
    return st


def test_session_full_game_replays_identically():
    s = Session("dwarf", "woodElf", "s1b1", seed=11, ai_depth=1, ai_samples=2)
    st = start(s)
    rng = random.Random(0)
    n = 0
    while not st["over"] and n < 300:
        q = st["question"]
        assert q and q["options"], q
        st = s.answer(rng.randrange(len(q["options"])))
        n += 1
    assert st["over"]
    again = Session.load(s.save()).advance()
    assert again["log"] == st["log"] and again["score"] == st["score"]


def test_undo_returns_to_previous_question():
    s = Session("orc", "elf", "s2b1", seed=3, ai_depth=1, ai_samples=2)
    first = start(s)
    after = s.answer(1)
    back = s.undo()
    assert back["question"] == first["question"]
    assert back["log"] == first["log"]
    assert after["log"] != first["log"] or after["question"] != first["question"]


def test_custom_setup_is_validated_and_used():
    import pytest
    s = Session("dwarf", "woodElf", "s1b1", seed=4, human_first=False, ai_depth=1, ai_samples=2)
    st = s.advance()
    su = st["question"]["setup"]
    assert st["question"]["kind"] == "setup"
    assert sum(1 for p in st["players"] if p["team"] == 1 and p["pos"]) > 0   # AI set up first
    ids = su["players"]
    with pytest.raises(ValueError):
        s.answer_setup({ids[0]: [0, 0]})                       # not everyone placed
    with pytest.raises(ValueError):
        s.answer_setup({i: [0, 5] for i in ids})               # outside the End Zone
    place = {i: [10 - k, 0] for k, i in enumerate(ids)}
    st = s.answer_setup(place)
    assert {tuple(st["players"][i]["pos"]) for i in ids} <= {tuple(v) for v in place.values()} | {None}
    assert s.undo()["question"]["kind"] == "setup"
    old = Session.load('{"cfg": {"team_human": "dwarf", "team_ai": "woodElf", "board": "s1b1", "seed": 4,'
                       ' "human_first": true, "ai_depth": 1, "ai_samples": 2}, "record": []}')
    assert old.advance()["question"]["kind"] == "action"          # saves from before keep auto set-up
