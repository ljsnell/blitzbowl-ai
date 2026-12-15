"""Human-vs-AI session: replay determinism, undo and a full game."""
import random

from blitzbowl.play import Session


def test_session_full_game_replays_identically():
    s = Session("dwarf", "woodElf", "s1b1", seed=11, ai_depth=1, ai_samples=2)
    st = s.advance()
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
    first = s.advance()
    after = s.answer(1)
    back = s.undo()
    assert back["question"] == first["question"]
    assert back["log"] == first["log"]
    assert after["log"] != first["log"] or after["question"] != first["question"]
