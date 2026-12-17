# Blitz Bowl AI-vs-AI simulator (4th edition)

A local rules engine for Blitz Bowl 4th edition (the 2024 "Ultimate Edition, Season 2" rules that
[avalon.football](https://avalon.football) implements), an AI coach, and a match runner that plays
many AI-vs-AI games per pitch to compare teams.

Pure Python 3.8+ with no dependencies.

## Quick start

```bash
python -m blitzbowl.simulate --list                       # teams and pitches
python -m blitzbowl.simulate dwarf woodElf --games 50     # 50 games on each of the 8 pitches
python -m blitzbowl.simulate dwarf woodElf --games 50 --out results/dwarf_vs_woodElf
python -m blitzbowl.simulate dwarf woodElf --boards s1b1 s4b2 --games 100
python -m blitzbowl.simulate dwarf woodElf --boards s3b2 --log-game 7     # play-by-play of one game
```

Each pitch gets `--games` games. Team A takes the first turn in half of them, and the teams swap
ends of the pitch every other game. Runs use all CPU cores (`--workers` to change). A 400-game
matchup takes about 7 minutes on 4 cores.

Output per pitch: win/draw percentages, Team A's points share (wins + half of draws) with a 95%
confidence interval, and per-game averages of score, Touchdowns, Challenge Card points, injuries
caused and how often the game ended by Sudden Death (10-point lead). `--out` writes one CSV row per
game (every stat for both teams) and a JSON summary.

**Sample size:** with 50 games on a pitch the 95% interval is about ±13 percentage points, so
per-pitch differences smaller than that are noise. Use `--games 200` or more to compare pitches
reliably. The all-pitch total (400 games) is about ±5 points.

| Option | Meaning |
|---|---|
| `--games N` | games per pitch (default 50) |
| `--boards ...` | pitch keys (`s1b1` … `s4b2`) or `all` |
| `--depth-a/--depth-b` | AI strength: `2` (default) plans the rest of its turn, `1` is greedy |
| `--samples N` | dice samples per risky action in the AI's look-ahead (default 6) |
| `--ai-a/--ai-b random` | use a random coach (baseline / testing) |
| `--seed N` | reproducible runs |

## Play against the AI

**In the browser.** `web/index.html` runs the same Python engine and AI in the browser through
Pyodide, inside a Web Worker. Serve the repository root and open the page:

```bash
python -m http.server 8000
```

Then open http://localhost:8000/web/index.html. Pick both teams, the pitch, who takes the first
turn and the AI's strength. You coach the blue team at the bottom of the pitch.

- **Set-up:** before kick-off, place each of your players on a square of your End Zone. Click a
  player, then a gold square; clicking a team-mate's square swaps the two. "Use suggested formation"
  fills in the AI's layout. If the AI takes the first turn, its team is already on the pitch.

- Click one of your players with a gold ring, then click a highlighted square (hover to see the
  route). Buttons in the side panel cover actions that have no square, plus End turn.
- Block dice, re-rolls, Challenge Card claims and Bonus Plays come up as questions in the side panel.
- The AI's moves are replayed one action at a time.
- Undo takes back your last choice, including dice rolled after it.
- The match is saved in the browser, so "Resume saved match" picks up where you left off.

**On GitHub Pages:** `.github/workflows/pages.yml` runs the play tests, runs `web/build.py` and
publishes `web/dist/` on every push to `main`. To turn it on once, go to the repository's
Settings → Pages → Build and deployment, and set Source to "GitHub Actions". Then push, or run the
workflow from the Actions tab. The game appears at `https://<user>.github.io/<repo>/`. GitHub Pages
on a private repository needs a paid GitHub plan, and the site itself is public even when the
repository is private.

**Publishing the page** somewhere sandboxed, like a claude.ai artifact: run `python web/build.py`
and publish `web/dist/`. The sandbox only lets a page download data from its own address and
won't serve `.zip` or `.py` files. So the build ships the Pyodide runtime, the standard-library
modules the game uses (listed in `web/stdlib_files.txt`) and the game's sources as JSON, and the
worker packs the library back into the archive Python expects. If the game starts importing a
new library module, add it to that list.

**Watching AI vs AI:** on the start screen, choose two teams, a pitch (or all 8 in turn), the AI's
strength, and how many matches (1–100). Then press "Watch AI vs AI". Matches play out on the pitch,
or set "Results only" to run them as fast as possible: about 2 seconds a match with the Quick AI.
The results panel updates after every match. It shows wins, draws and losses, team A's share with
a 95% range, averages per match (points, touchdowns, card points, knockdowns, injuries, completed
throws), how matches ended, a table per pitch, and the latest scores. "Copy results (CSV)" copies
every match's figures in the simulator's CSV format. Teams swap ends and kick-off from match to
match. With all pitches, each round of 8 is balanced, and over four rounds each pitch sees every
combination.

**In a terminal:**

```bash
python -m blitzbowl.play dwarf woodElf --board s1b1      # you are the first team
```

**How it works** (`blitzbowl/play.py`): the engine asks its agents for decisions from deep
inside a turn, so it can't stop and wait for a person. `Session` records every decision from both
coaches. When you answer, it replays the match from its seed with the recorded decisions (no AI
search runs during a replay) and then plays on until you have to choose again. A replay takes
milliseconds. The AI's look-ahead copies get their dice from a separate random-number generator
(`Game.aux_rng`), so the AI's thinking never shifts the match dice.

In the terminal, type one square per player (for example `A1 C1 E1 G1 I1 K1`), or leave it blank
for the suggested formation. The engine offers a Bonus Play only where it can be
used (for example, "Run + Sprint" shows up as its own option).

## Pitches

The eight avalon.football pitches, parsed from the site's board-plan images (11×15 squares):

| key | name | trapdoors | obstructed squares |
|---|---|---|---|
| s1b1 | White Wolf Holm | 1 | 16 |
| s1b2 | Altdorf Shambles | 2 | 12 |
| s2b1 | Barak-Varr Crush | 1 | 12 |
| s2b2 | Ghrond Gridiron | 2 | 16 |
| s3b1 | Ogham Tor | 1 | 8 |
| s3b2 | Bilbali Harbour | 2 | 10 |
| s4b1 | NAF Stadium | 1 | 16 |
| s4b2 | Nehekhara Tombs | 2 | 11 |

The grids are in `blitzbowl/data/boards.json` (`plan` shows each layout: `#` obstruction, `T`
trapdoor, `B`/`R` End Zones).

## How the AI plays

For every Player Action it lists every legal action: each Run destination (with and without
picking up the ball), Mark, Sidestep, Block, Foul, Throw, Throw Team-mate, Stand Up, Reserves, and
variants that use a Bonus Play from hand (Sprint, Dodge, Aggressive Mark, Accurate Throw, Jump Up,
Reserves). It plays each one out on a copy of the game, sampling the dice several times for risky
actions, and scores the result with a position evaluator. For the best few, it also plays out the
rest of the turn and judges the end-of-turn position. Look-ahead copies drop the opponent's hand, so
the AI never plans around cards it could not see.

The evaluator counts: score difference; Bonus Plays in hand; players standing, prone or in Reserves
(weighted by stats and skills); ball possession, how far the ball has advanced, whether the
carrier can score next turn, open receivers in throwing range, and how many enemies can reach the
carrier; who is closer to a loose ball; block exposure between adjacent players; and the risk of
standing on a trapdoor when a new ball is due.

In-action choices (which block die to keep, follow-up, re-rolls, which card to claim or discard,
reactive Bonus Plays) use simple rules in `blitzbowl/ai.py`.

Checks: the AI beats a random coach in every game tried, mirror matches come out at about 50%, and
the turn-planning AI beats the greedy one 62.5% of the time (120 games, 95% CI 54–71%).

## Where the data comes from

**Core rules:** the official Blitz Bowl 4th-edition rulebook (mirrored on avalon.football).
Pitch size and throw ranges (short ≤ 4.9 squares, long ≤ 8.9, centre to centre) come from
avalon.football's client code.

**Team cards** (`blitzbowl/data/teams.json`, each team records its source):

- **Verified 4E cards** (printed in the 4E rulebook): Dwarf, Norse, Amazon, Vampire, Snotling, Elven Union.
- **Orc:** 3rd-edition numbers that match the 4E rulebook's description (the 4E card itself isn't printed).
- **Everyone else, including Wood Elf:** 3rd-edition (Ultimate Edition) cards from the community
  [Blitz Bowl team-value spreadsheet](https://docs.google.com/spreadsheets/d/1XwVMjE_FbpyfT3f6vIeIUGfp3zmOvmAnxRQfjKjtikM).
  **These are not verified for 4E.** Several teams changed between editions: compare 3E vs 4E
  Norse or Elven Union. For Wood Elf, the Wardancer was given 4E's *Wardance* (free Sidestep)
  instead of 3E's *Rush*. Its stat lines are still 3E. Gnome's Illusionist and Fox abilities aren't modelled.

If you have the 4E cards, edit `teams.json` (stats are the numbers on the card; `null` means `-`)
and rerun. Skills use avalon.football's skill names; `python -m blitzbowl.simulate --list`
fails loudly on any skill the engine doesn't implement.

**Challenge deck** (`blitzbowl/data/deck.json`): the 24 standard cards and the Bonus Play on the
back of each (40 points in total), from the same spreadsheet (3rd-edition deck). Bonus Plays use
their 4E wording. The 4E box has 26 cards; the 2 extra cards (and any 4E changes to which Bonus
Play is on which card) are unknown, so add them if you have the deck. Random Event cards and the
optional rules (Arenas, special balls) are not included.

## Rule interpretations

Where the rulebook is silent or ambiguous, the engine does this:

- **Foul results** use the block die: Miss → Spotted, Tackle → Take That, Shove → Slipped, Smash/Kerrunch → Got 'Em.
- **Bounce chart:** D8 results 1–8 run clockwise starting from "north". If a direction is off the
  pitch or obstructed, the ball tries the next one clockwise.
- **Obstructed throws:** the straight line between square centres crosses an obstruction or an
  Open opponent, or the receiver is Marked. Modifiers are capped at −1.
- **Intervention, Distraction, Step Aside and Shadow** resolve after the Touchdown check and before the Claim step.
- **Enforcer** applies all results in the order Shove → knockdown → Tackle/Miss.
- **Wardance** is offered at the end of the Wood Elf coach's own turn (as on avalon.football).
- **Emergency Reserves** are mandatory, as the glossary says.
- **Multi-Ball** takes effect as soon as the card is claimed.
- **Movement:** Run and Mark avoid stepping onto loose balls they can't pick up. Sidesteps never
  step onto a ball unless the player has Handling Skills.

## Limitations

- The AI is a heuristic look-ahead player, not a strong human. Touchdowns make up about 20% of
  its points, while the spreadsheet author's log of ~90 human games put Touchdowns at about a third
  of points. Results therefore measure *how teams do when this AI coaches them*, and probably
  favour bashing teams over passing and dodging teams compared with expert human play.
- The AI's setup is fixed: the most valuable players start in the middle of the End Zone.
- It never plays Blocking Play (move adjacent to opponents, ending the run).

## Tests

```bash
python tests/test_engine.py        # or: python -m pytest -q
```

Includes state-invariant checks after every action across all 23 teams with both random and AI
coaches, plus targeted rule tests (bounces, movement restrictions, assists, Defensive,
Touchdowns, Armour modifiers, Challenge Cards).

## Layout

```
blitzbowl/engine.py     rules engine (Game, legal_actions, perform, turn sequence, cards)
blitzbowl/ai.py         HeuristicAgent (AI coach), RandomAgent, evaluate()
blitzbowl/simulate.py   CLI match runner and statistics
blitzbowl/play.py       human-vs-AI session (replay-based) and terminal front end
blitzbowl/roundrobin.py every team vs every other team (resumable), CSV out
blitzbowl/report.py     Markdown report from a round-robin CSV
blitzbowl/match.py      one AI-vs-AI match (used by simulate.py and the browser's watch mode)
web/                    browser front end (index.html + worker.js, runs the engine via Pyodide);
                        build.py makes web/dist/ for publishing
blitzbowl/data/         boards.json, teams.json, deck.json
tests/test_engine.py, tests/test_play.py
```
