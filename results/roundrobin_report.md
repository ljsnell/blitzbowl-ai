# Blitz Bowl (4th edition) round robin: AI vs AI

Every team played every other team **50 times**: 12,650 matches between 23 teams, rotated through the 8 pitches (so each pitch gets 6 or 7 matches of every pairing). In each pairing the teams swap ends and who takes the first turn, so neither side keeps an advantage. Both teams are run by the same heuristic AI (search depth 1, the browser's "Quick" setting), so these figures show how each team does **when this AI plays it**. A human coach, or a stronger AI, may get more from some teams than others.

**How to read the numbers.** *Share* is wins plus half the draws, divided by matches played. 50% is an even record. *Rating* is a Bradley–Terry strength on an Elo-like scale: it accounts for who each team played. The average is 1500, and a 100-point gap means about a 64% expected share. With 50 matches in a single pairing, a 95% range on that pairing's share is roughly ±14 points. So single head-to-head cells are rough; the team totals (about 1,100 matches each) are much firmer.

## 1. Overall ranking

| # | Team | Rating | Share (95% range) | W | D | L | Points for | Points against | Avg margin |
|--:|---|--:|---|--:|--:|--:|--:|--:|--:|
| 1 | Norse | 1593 | 63% (61%–66%) | 671 | 54 | 375 | 13.2 | 10.7 | +2.5 |
| 2 | Dark Elf | 1575 | 61% (58%–64%) | 645 | 48 | 407 | 13.6 | 11.6 | +2.0 |
| 3 | Dwarf | 1551 | 57% (55%–60%) | 608 | 48 | 444 | 12.4 | 11.1 | +1.3 |
| 4 | Chaos Chosen | 1549 | 57% (54%–60%) | 606 | 45 | 449 | 12.3 | 11.0 | +1.3 |
| 5 | Imperial Nobility | 1537 | 55% (52%–58%) | 587 | 45 | 468 | 12.7 | 11.9 | +0.8 |
| 6 | Necromantic | 1526 | 54% (51%–57%) | 567 | 49 | 484 | 12.4 | 11.8 | +0.6 |
| 7 | Elven Union | 1518 | 53% (50%–56%) | 551 | 56 | 493 | 12.5 | 11.9 | +0.6 |
| 8 | Goblin | 1518 | 53% (50%–55%) | 554 | 48 | 498 | 13.6 | 13.3 | +0.2 |
| 9 | Orc | 1517 | 52% (49%–55%) | 546 | 62 | 492 | 12.7 | 12.1 | +0.6 |
| 10 | Lizardmen | 1512 | 52% (49%–55%) | 542 | 53 | 505 | 12.8 | 12.4 | +0.3 |
| 11 | Human | 1510 | 51% (48%–54%) | 538 | 54 | 508 | 13.0 | 12.7 | +0.3 |
| 12 | Amazon | 1509 | 51% (48%–54%) | 537 | 55 | 508 | 12.1 | 12.0 | +0.2 |
| 13 | Skaven | 1508 | 51% (48%–54%) | 546 | 33 | 521 | 13.3 | 12.9 | +0.5 |
| 14 | Black Orc | 1498 | 50% (47%–53%) | 525 | 44 | 531 | 13.5 | 13.6 | -0.1 |
| 15 | Shambling Undead | 1496 | 49% (46%–52%) | 517 | 53 | 530 | 11.7 | 11.9 | -0.1 |
| 16 | Khorne | 1493 | 49% (46%–52%) | 516 | 44 | 540 | 11.0 | 11.2 | -0.1 |
| 17 | Nurgle | 1478 | 47% (44%–50%) | 480 | 69 | 551 | 10.9 | 11.4 | -0.6 |
| 18 | Wood Elf | 1474 | 46% (43%–49%) | 483 | 50 | 567 | 12.7 | 13.4 | -0.7 |
| 19 | Vampire | 1470 | 46% (43%–49%) | 462 | 79 | 559 | 11.4 | 12.2 | -0.8 |
| 20 | Snotling | 1459 | 44% (41%–47%) | 463 | 42 | 595 | 11.7 | 12.8 | -1.1 |
| 21 | Gnome | 1431 | 40% (37%–43%) | 414 | 50 | 636 | 11.1 | 12.7 | -1.5 |
| 22 | Halfling | 1422 | 39% (36%–42%) | 404 | 41 | 655 | 11.0 | 13.1 | -2.1 |
| 23 | Ogre | 1355 | 30% (27%–32%) | 301 | 52 | 747 | 9.7 | 13.6 | -3.9 |

The spread from top to bottom is 238 rating points: the AI's Norse would expect about 80% against its Ogre.

## 2. Tiers

- **Strong (≥ 1600):** —
- **Above average (1530–1599):** Norse, Dark Elf, Dwarf, Chaos Chosen, Imperial Nobility
- **Average (1470–1529):** Necromantic, Elven Union, Goblin, Orc, Lizardmen, Human, Amazon, Skaven, Black Orc, Shambling Undead, Khorne, Nurgle, Wood Elf, Vampire
- **Below average (1400–1469):** Snotling, Gnome, Halfling
- **Weak (< 1400):** Ogre

## 3. Head to head

Each cell is the **row team's share** against the column team. Teams are in ranking order. **Bold** marks 70% or more, *italic* marks 30% or less.

| | NOR | DE | DWA | CC | IN | NEC | EU | GOB | ORC | LIZ | HUM | AMA | SKA | BO | SU | KHO | NUR | WE | VAM | SNO | GNO | HAL | OGR |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| NOR Norse | · | 55 | 58 | 61 | 57 | **70** | 56 | 55 | 64 | 65 | 62 | 57 | 53 | 66 | **75** | 69 | **70** | 66 | 67 | 66 | **70** | 67 | 67 |
| DE Dark Elf | 45 | · | 64 | 55 | 46 | 52 | 61 | 52 | 61 | 48 | 53 | 63 | 68 | 51 | 57 | 60 | **70** | 65 | **77** | **75** | 69 | **76** | **70** |
| DWA Dwarf | 42 | 36 | · | 62 | 48 | 38 | 48 | 45 | 48 | 67 | 61 | 45 | 50 | 57 | 52 | 62 | 64 | 62 | 63 | **71** | **86** | **78** | **79** |
| CC Chaos Chosen | 39 | 45 | 38 | · | 40 | 40 | 61 | 61 | 56 | 62 | 59 | 51 | 51 | 48 | 54 | 68 | 57 | 69 | **72** | **76** | **77** | 68 | 65 |
| IN Imperial Nobility | 43 | 54 | 52 | 60 | · | 51 | 56 | 62 | 46 | 58 | 42 | 43 | 58 | 55 | 62 | 61 | 54 | 51 | 49 | 64 | 64 | 63 | **71** |
| NEC Necromantic | *30* | 48 | 62 | 60 | 49 | · | 55 | 56 | 42 | 42 | 57 | 63 | 53 | 51 | 60 | 44 | 42 | 55 | 56 | 66 | 65 | 60 | 67 |
| EU Elven Union | 44 | 39 | 52 | 39 | 44 | 45 | · | 48 | 50 | 45 | 46 | 47 | 47 | 57 | 61 | 64 | 59 | 52 | 56 | 58 | 67 | 55 | **83** |
| GOB Goblin | 45 | 48 | 55 | 39 | 38 | 44 | 52 | · | 45 | 55 | 62 | 41 | 34 | 66 | 66 | 60 | 53 | 60 | 60 | 46 | 59 | 62 | 66 |
| ORC Orc | 36 | 39 | 52 | 44 | 54 | 58 | 50 | 55 | · | 53 | 48 | 50 | 48 | **72** | 36 | 46 | 55 | 61 | 45 | 54 | 52 | **74** | **72** |
| LIZ Lizardmen | 35 | 52 | 33 | 38 | 42 | 58 | 55 | 45 | 47 | · | 59 | 51 | 55 | 54 | 41 | 47 | 61 | 54 | 63 | 55 | 50 | **72** | **70** |
| HUM Human | 38 | 47 | 39 | 41 | 58 | 43 | 54 | 38 | 52 | 41 | · | 54 | 65 | 47 | 45 | 65 | 64 | 49 | 58 | 59 | 49 | 61 | 63 |
| AMA Amazon | 43 | 37 | 55 | 49 | 57 | 37 | 53 | 59 | 50 | 49 | 46 | · | 52 | 39 | 63 | 44 | 55 | 62 | 51 | 60 | 60 | 44 | 64 |
| SKA Skaven | 47 | 32 | 50 | 49 | 42 | 47 | 53 | 66 | 52 | 45 | 35 | 48 | · | 62 | 50 | 52 | 55 | 54 | 51 | 48 | 61 | 61 | 65 |
| BO Black Orc | 34 | 49 | 43 | 52 | 45 | 49 | 43 | 34 | *28* | 46 | 53 | 61 | 38 | · | 47 | 55 | 62 | 49 | 53 | 43 | 66 | 66 | **78** |
| SU Shambling Undead | *25* | 43 | 48 | 46 | 38 | 40 | 39 | 34 | 64 | 59 | 55 | 37 | 50 | 53 | · | 53 | 52 | 54 | 50 | 52 | 64 | 60 | **71** |
| KHO Khorne | 31 | 40 | 38 | 32 | 39 | 56 | 36 | 40 | 54 | 53 | 35 | 56 | 48 | 45 | 47 | · | 57 | 64 | 47 | 55 | 61 | **70** | **72** |
| NUR Nurgle | *30* | *30* | 36 | 43 | 46 | 58 | 41 | 47 | 45 | 39 | 36 | 45 | 45 | 38 | 48 | 43 | · | 47 | 51 | 55 | 62 | **72** | **72** |
| WE Wood Elf | 34 | 35 | 38 | 31 | 49 | 45 | 48 | 40 | 39 | 46 | 51 | 38 | 46 | 51 | 46 | 36 | 53 | · | 58 | 53 | 64 | 47 | 68 |
| VAM Vampire | 33 | *23* | 37 | *28* | 51 | 44 | 44 | 40 | 55 | 37 | 42 | 49 | 49 | 47 | 50 | 53 | 49 | 42 | · | 40 | 52 | 66 | **72** |
| SNO Snotling | 34 | *25* | *29* | *24* | 36 | 34 | 42 | 54 | 46 | 45 | 41 | 40 | 52 | 57 | 48 | 45 | 45 | 47 | 60 | · | 55 | 48 | 61 |
| GNO Gnome | *30* | 31 | *14* | *23* | 36 | 35 | 33 | 41 | 48 | 50 | 51 | 40 | 39 | 34 | 36 | 39 | 38 | 36 | 48 | 45 | · | 59 | **72** |
| HAL Halfling | 33 | *24* | *22* | 32 | 37 | 40 | 45 | 38 | *26* | *28* | 39 | 56 | 39 | 34 | 40 | *30* | *28* | 53 | 34 | 52 | 41 | · | **78** |
| OGR Ogre | 33 | *30* | *21* | 35 | *29* | 33 | *17* | 34 | *28* | *30* | 37 | 36 | 35 | *22* | *29* | *28* | *28* | 32 | *28* | 39 | *28* | *22* | · |

Codes: NOR = Norse; DE = Dark Elf; DWA = Dwarf; CC = Chaos Chosen; IN = Imperial Nobility; NEC = Necromantic; EU = Elven Union; GOB = Goblin; ORC = Orc; LIZ = Lizardmen; HUM = Human; AMA = Amazon; SKA = Skaven; BO = Black Orc; SU = Shambling Undead; KHO = Khorne; NUR = Nurgle; WE = Wood Elf; VAM = Vampire; SNO = Snotling; GNO = Gnome; HAL = Halfling; OGR = Ogre.

### Matchups that break the ranking

These are the pairings where the result differs most from what the two ratings predict. They hint at matchup effects: a team that is good in general but struggles against a particular style. With 50 matches a pairing, a gap under about 15 points may be chance.

| Team | vs | Expected share | Actual share | Gap |
|---|---|--:|--:|--:|
| Dwarf | Gnome | 67% | 86% | +19 |
| Orc | Black Orc | 53% | 72% | +19 |
| Halfling | Ogre | 59% | 78% | +19 |
| Halfling | Amazon | 38% | 56% | +18 |
| Skaven | Goblin | 49% | 66% | +17 |
| Shambling Undead | Orc | 47% | 64% | +17 |
| Necromantic | Dwarf | 46% | 62% | +16 |
| Nurgle | Necromantic | 43% | 58% | +15 |
| Human | Skaven | 50% | 65% | +15 |
| Nurgle | Halfling | 58% | 72% | +14 |
| Chaos Chosen | Snotling | 63% | 76% | +13 |
| Necromantic | Chaos Chosen | 47% | 60% | +13 |

## 4. Pitches

Each cell is the team's share on that pitch, against all opponents (about 137 matches a cell, so ±10 points is within chance). The last two columns name the team's best and worst pitch.

| Team | White Wolf Holm | Altdorf Shambles | Barak-Varr Crush | Ghrond Gridiron | Ogham Tor | Bilbali Harbour | NAF Stadium | Nehekhara Tombs | Best | Worst |
|---|--:|--:|--:|--:|--:|--:|--:|--:|---|---|
| Norse | 72 | 54 | 62 | 66 | 65 | 66 | 62 | 61 | White Wolf Holm | Altdorf Shambles |
| Dark Elf | 57 | 59 | 65 | 62 | 62 | 63 | 63 | 56 | Barak-Varr Crush | Nehekhara Tombs |
| Dwarf | 55 | 56 | 62 | 58 | 58 | 59 | 60 | 52 | Barak-Varr Crush | Nehekhara Tombs |
| Chaos Chosen | 55 | 57 | 59 | 55 | 61 | 58 | 57 | 56 | Ogham Tor | White Wolf Holm |
| Imperial Nobility | 60 | 50 | 61 | 51 | 58 | 52 | 57 | 55 | Barak-Varr Crush | Altdorf Shambles |
| Necromantic | 57 | 51 | 50 | 61 | 53 | 51 | 55 | 52 | Ghrond Gridiron | Barak-Varr Crush |
| Elven Union | 54 | 53 | 53 | 50 | 51 | 50 | 55 | 55 | NAF Stadium | Bilbali Harbour |
| Goblin | 53 | 49 | 58 | 51 | 45 | 56 | 60 | 48 | NAF Stadium | Ogham Tor |
| Orc | 49 | 54 | 50 | 61 | 51 | 53 | 54 | 48 | Ghrond Gridiron | Nehekhara Tombs |
| Lizardmen | 47 | 57 | 53 | 53 | 49 | 52 | 49 | 53 | Altdorf Shambles | White Wolf Holm |
| Human | 50 | 53 | 45 | 47 | 54 | 55 | 48 | 59 | Nehekhara Tombs | Barak-Varr Crush |
| Amazon | 46 | 50 | 58 | 50 | 55 | 50 | 48 | 55 | Barak-Varr Crush | White Wolf Holm |
| Skaven | 50 | 49 | 47 | 55 | 53 | 46 | 53 | 57 | Nehekhara Tombs | Bilbali Harbour |
| Black Orc | 48 | 52 | 49 | 43 | 52 | 49 | 63 | 42 | NAF Stadium | Nehekhara Tombs |
| Shambling Undead | 50 | 47 | 49 | 47 | 53 | 48 | 49 | 52 | Ogham Tor | Ghrond Gridiron |
| Khorne | 56 | 50 | 47 | 43 | 52 | 46 | 42 | 53 | White Wolf Holm | NAF Stadium |
| Nurgle | 49 | 50 | 43 | 50 | 42 | 48 | 41 | 50 | Altdorf Shambles | NAF Stadium |
| Wood Elf | 43 | 48 | 45 | 46 | 46 | 44 | 45 | 53 | Nehekhara Tombs | White Wolf Holm |
| Vampire | 42 | 44 | 45 | 46 | 44 | 51 | 50 | 43 | Bilbali Harbour | White Wolf Holm |
| Snotling | 50 | 50 | 35 | 44 | 42 | 42 | 44 | 43 | White Wolf Holm | Barak-Varr Crush |
| Gnome | 41 | 44 | 45 | 34 | 38 | 41 | 39 | 37 | Barak-Varr Crush | Ghrond Gridiron |
| Halfling | 35 | 41 | 42 | 35 | 38 | 43 | 36 | 39 | Bilbali Harbour | White Wolf Holm |
| Ogre | 30 | 33 | 28 | 41 | 27 | 28 | 20 | 30 | Ghrond Gridiron | NAF Stadium |

How each pitch plays, averaged over all its matches:

| Pitch | Matches | Points per team | TDs per team | Knockdowns per team | Injuries per team | Draws | Spread of team shares |
|---|--:|--:|--:|--:|--:|--:|--:|
| White Wolf Holm | 1,771 | 12.0 | 0.53 | 4.3 | 2.6 | 5% | 8.5 |
| Altdorf Shambles | 1,771 | 12.2 | 0.48 | 4.6 | 2.7 | 5% | 5.6 |
| Barak-Varr Crush | 1,518 | 11.9 | 0.47 | 4.3 | 2.6 | 5% | 9.0 |
| Ghrond Gridiron | 1,518 | 12.4 | 0.53 | 4.3 | 2.6 | 4% | 8.1 |
| Ogham Tor | 1,518 | 12.4 | 0.60 | 4.3 | 2.6 | 5% | 8.7 |
| Bilbali Harbour | 1,518 | 12.6 | 0.58 | 4.1 | 2.5 | 5% | 7.7 |
| NAF Stadium | 1,518 | 12.1 | 0.53 | 4.4 | 2.6 | 5% | 9.9 |
| Nehekhara Tombs | 1,518 | 12.3 | 0.52 | 4.4 | 2.6 | 4% | 7.6 |

*Spread of team shares* is the standard deviation of the teams' shares on that pitch, in points. A higher figure means team choice matters more there.

## 5. How each team plays

Averages per match for the team (not its opponent). *TD pts* and *Card pts* split its scoring between touchdowns and Challenge cards.

| Team | TD pts | Card pts | TDs | Knockdowns | Injuries | Blocks | Throws | Completed | Fumbles | Sent off | Conceded |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Norse | 2.1 | 11.0 | 0.52 | 6.0 | 3.6 | 7.8 | 1.3 | 0.60 | 0.34 | 0.17 | 10.7 |
| Dark Elf | 2.7 | 10.6 | 0.68 | 5.6 | 3.4 | 8.1 | 1.2 | 0.52 | 0.31 | 0.14 | 11.6 |
| Dwarf | 1.5 | 10.8 | 0.38 | 6.4 | 3.9 | 9.0 | 1.0 | 0.41 | 0.27 | 0.18 | 11.1 |
| Chaos Chosen | 1.8 | 10.3 | 0.46 | 5.9 | 3.5 | 8.1 | 0.80 | 0.35 | 0.20 | 0.14 | 11.0 |
| Imperial Nobility | 2.2 | 10.4 | 0.54 | 4.5 | 2.7 | 6.3 | 1.3 | 0.62 | 0.34 | 0.13 | 11.9 |
| Necromantic | 2.4 | 9.9 | 0.61 | 4.2 | 2.9 | 6.4 | 0.67 | 0.24 | 0.18 | 0.14 | 11.8 |
| Elven Union | 2.4 | 9.9 | 0.61 | 3.9 | 2.3 | 5.6 | 1.4 | 0.92 | 0.29 | 0.13 | 11.9 |
| Goblin | 3.2 | 10.2 | 0.80 | 3.2 | 1.9 | 4.8 | 1.1 | 0.47 | 0.29 | 0.09 | 13.3 |
| Orc | 1.7 | 10.9 | 0.43 | 4.9 | 3.0 | 6.6 | 1.2 | 0.63 | 0.25 | 0.13 | 12.1 |
| Lizardmen | 2.9 | 9.7 | 0.73 | 4.4 | 2.6 | 5.8 | 0.73 | 0.32 | 0.21 | 0.16 | 12.4 |
| Human | 2.8 | 10.1 | 0.70 | 4.2 | 2.5 | 6.1 | 0.97 | 0.45 | 0.26 | 0.13 | 12.7 |
| Amazon | 1.8 | 10.1 | 0.45 | 3.9 | 2.4 | 5.7 | 1.3 | 0.64 | 0.36 | 0.13 | 12.0 |
| Skaven | 3.5 | 9.7 | 0.87 | 3.9 | 2.3 | 5.5 | 0.68 | 0.31 | 0.20 | 0.15 | 12.9 |
| Black Orc | 3.0 | 10.3 | 0.75 | 3.8 | 2.2 | 5.2 | 1.3 | 0.56 | 0.33 | 0.10 | 13.6 |
| Shambling Undead | 1.9 | 9.7 | 0.48 | 4.3 | 2.6 | 5.9 | 1.4 | 0.44 | 0.35 | 0.15 | 11.9 |
| Khorne | 1.4 | 9.6 | 0.34 | 4.4 | 2.6 | 6.1 | 0.72 | 0.32 | 0.19 | 0.12 | 11.2 |
| Nurgle | 1.3 | 9.5 | 0.32 | 4.5 | 2.7 | 6.4 | 0.72 | 0.22 | 0.18 | 0.15 | 11.4 |
| Wood Elf | 3.0 | 9.5 | 0.75 | 3.6 | 2.0 | 5.3 | 0.82 | 0.43 | 0.23 | 0.12 | 13.4 |
| Vampire | 1.9 | 9.4 | 0.48 | 3.7 | 2.2 | 5.4 | 0.80 | 0.35 | 0.21 | 0.12 | 12.2 |
| Snotling | 1.9 | 9.7 | 0.48 | 4.1 | 2.3 | 6.7 | 1.6 | 0.50 | 0.42 | 0.10 | 12.8 |
| Gnome | 1.4 | 9.6 | 0.35 | 3.5 | 2.1 | 5.1 | 1.2 | 0.46 | 0.32 | 0.08 | 12.7 |
| Halfling | 1.0 | 9.8 | 0.26 | 3.8 | 2.2 | 5.5 | 1.1 | 0.48 | 0.26 | 0.11 | 13.1 |
| Ogre | 0.55 | 9.0 | 0.14 | 3.3 | 2.0 | 5.5 | 0.61 | 0.19 | 0.16 | 0.08 | 13.6 |

## 6. Strengths and weaknesses by team

Best and worst three opponents (share), best and worst pitch, and the stats where the team is furthest above or below the average team.

**Norse** (rating 1593, share 63%)
- Best against: Shambling Undead 75%, Nurgle 70%, Necromantic 70%
- Worst against: Skaven 53%, Dark Elf 55%, Goblin 55%
- Pitches: best White Wolf Holm (72%), worst Altdorf Shambles (54%)
- Well above average (10% or more): Knockdowns +38%, Injuries +37%, Completed +32%; well below: nothing
- Taking the first turn: 61%; second: 66%

**Dark Elf** (rating 1575, share 61%)
- Best against: Vampire 77%, Halfling 76%, Snotling 75%
- Worst against: Norse 45%, Imperial Nobility 46%, Lizardmen 48%
- Pitches: best Barak-Varr Crush (65%), worst Nehekhara Tombs (56%)
- Well above average (10% or more): Blocks +30%, TDs +30%, Injuries +29%; well below: nothing
- Taking the first turn: 59%; second: 63%

**Dwarf** (rating 1551, share 57%)
- Best against: Gnome 86%, Ogre 79%, Halfling 78%
- Worst against: Dark Elf 36%, Necromantic 38%, Norse 42%
- Pitches: best Barak-Varr Crush (62%), worst Nehekhara Tombs (52%)
- Well above average (10% or more): Injuries +49%, Knockdowns +47%, Blocks +44%; well below: TDs -28%
- Taking the first turn: 56%; second: 59%

**Chaos Chosen** (rating 1549, share 57%)
- Best against: Gnome 77%, Snotling 76%, Vampire 72%
- Worst against: Dwarf 38%, Norse 39%, Necromantic 40%
- Pitches: best Ogham Tor (61%), worst White Wolf Holm (55%)
- Well above average (10% or more): Injuries +36%, Knockdowns +35%, Blocks +31%; well below: Fumbles -26%, Completed -23%, Throws -23%
- Taking the first turn: 53%; second: 61%

**Imperial Nobility** (rating 1537, share 55%)
- Best against: Ogre 71%, Snotling 64%, Gnome 64%
- Worst against: Human 42%, Amazon 43%, Norse 43%
- Pitches: best Barak-Varr Crush (61%), worst Altdorf Shambles (50%)
- Well above average (10% or more): Completed +36%, Fumbles +26%, Throws +25%; well below: nothing
- Taking the first turn: 55%; second: 56%

**Necromantic** (rating 1526, share 54%)
- Best against: Ogre 67%, Snotling 66%, Gnome 65%
- Worst against: Norse 30%, Lizardmen 42%, Nurgle 42%
- Pitches: best Ghrond Gridiron (61%), worst Barak-Varr Crush (50%)
- Well above average (10% or more): TDs +16%, Injuries +12%; well below: Completed -47%, Throws -36%, Fumbles -32%
- Taking the first turn: 54%; second: 53%

**Elven Union** (rating 1518, share 53%)
- Best against: Ogre 83%, Gnome 67%, Khorne 64%
- Worst against: Chaos Chosen 39%, Dark Elf 39%, Imperial Nobility 44%
- Pitches: best NAF Stadium (55%), worst Bilbali Harbour (50%)
- Well above average (10% or more): Completed +103%, Throws +34%, TDs +16%; well below: Injuries -12%, Blocks -10%
- Taking the first turn: 53%; second: 53%

**Goblin** (rating 1518, share 53%)
- Best against: Shambling Undead 66%, Ogre 66%, Black Orc 66%
- Worst against: Skaven 34%, Imperial Nobility 38%, Chaos Chosen 39%
- Pitches: best NAF Stadium (60%), worst Ogham Tor (45%)
- Well above average (10% or more): TDs +51%; well below: Injuries -28%, Knockdowns -25%, Blocks -23%
- Taking the first turn: 51%; second: 54%

**Orc** (rating 1517, share 52%)
- Best against: Halfling 74%, Ogre 72%, Black Orc 72%
- Worst against: Norse 36%, Shambling Undead 36%, Dark Elf 39%
- Pitches: best Ghrond Gridiron (61%), worst Nehekhara Tombs (48%)
- Well above average (10% or more): Completed +38%, Injuries +15%, Throws +13%; well below: TDs -18%
- Taking the first turn: 51%; second: 54%

**Lizardmen** (rating 1512, share 52%)
- Best against: Halfling 72%, Ogre 70%, Vampire 63%
- Worst against: Dwarf 33%, Norse 35%, Chaos Chosen 38%
- Pitches: best Altdorf Shambles (57%), worst White Wolf Holm (47%)
- Well above average (10% or more): TDs +39%; well below: Throws -30%, Completed -29%, Fumbles -21%
- Taking the first turn: 51%; second: 53%

**Human** (rating 1510, share 51%)
- Best against: Skaven 65%, Khorne 65%, Nurgle 64%
- Worst against: Goblin 38%, Norse 38%, Dwarf 39%
- Pitches: best Nehekhara Tombs (59%), worst Barak-Varr Crush (45%)
- Well above average (10% or more): TDs +33%; well below: nothing
- Taking the first turn: 48%; second: 55%

**Amazon** (rating 1509, share 51%)
- Best against: Ogre 64%, Shambling Undead 63%, Wood Elf 62%
- Worst against: Dark Elf 37%, Necromantic 37%, Black Orc 39%
- Pitches: best Barak-Varr Crush (58%), worst White Wolf Holm (46%)
- Well above average (10% or more): Completed +41%, Fumbles +33%, Throws +29%; well below: TDs -15%, Knockdowns -11%
- Taking the first turn: 51%; second: 51%

**Skaven** (rating 1508, share 51%)
- Best against: Goblin 66%, Ogre 65%, Black Orc 62%
- Worst against: Dark Elf 32%, Human 35%, Imperial Nobility 42%
- Pitches: best Nehekhara Tombs (57%), worst Bilbali Harbour (46%)
- Well above average (10% or more): TDs +64%; well below: Throws -35%, Completed -33%, Fumbles -25%
- Taking the first turn: 52%; second: 51%

**Black Orc** (rating 1498, share 50%)
- Best against: Ogre 78%, Halfling 66%, Gnome 66%
- Worst against: Orc 28%, Goblin 34%, Norse 34%
- Pitches: best NAF Stadium (63%), worst Nehekhara Tombs (42%)
- Well above average (10% or more): TDs +41%, Throws +28%, Fumbles +25%; well below: Blocks -16%, Injuries -15%, Knockdowns -13%
- Taking the first turn: 46%; second: 54%

**Shambling Undead** (rating 1496, share 49%)
- Best against: Ogre 71%, Orc 64%, Gnome 64%
- Worst against: Norse 25%, Goblin 34%, Amazon 37%
- Pitches: best Ogham Tor (53%), worst Ghrond Gridiron (47%)
- Well above average (10% or more): Throws +32%, Fumbles +30%; well below: nothing
- Taking the first turn: 48%; second: 51%

**Khorne** (rating 1493, share 49%)
- Best against: Ogre 72%, Halfling 70%, Wood Elf 64%
- Worst against: Norse 31%, Chaos Chosen 32%, Human 35%
- Pitches: best White Wolf Holm (56%), worst NAF Stadium (42%)
- Well above average (10% or more): nothing; well below: TDs -36%, Throws -31%, Completed -30%
- Taking the first turn: 45%; second: 53%

**Nurgle** (rating 1478, share 47%)
- Best against: Ogre 72%, Halfling 72%, Gnome 62%
- Worst against: Dark Elf 30%, Norse 30%, Dwarf 36%
- Pitches: best Altdorf Shambles (50%), worst NAF Stadium (41%)
- Well above average (10% or more): nothing; well below: Completed -50%, TDs -40%, Fumbles -32%
- Taking the first turn: 46%; second: 47%

**Wood Elf** (rating 1474, share 46%)
- Best against: Ogre 68%, Gnome 64%, Vampire 58%
- Worst against: Chaos Chosen 31%, Norse 34%, Dark Elf 35%
- Pitches: best Nehekhara Tombs (53%), worst White Wolf Holm (43%)
- Well above average (10% or more): TDs +43%; well below: Injuries -22%, Throws -21%, Knockdowns -18%
- Taking the first turn: 46%; second: 46%

**Vampire** (rating 1470, share 46%)
- Best against: Ogre 72%, Halfling 66%, Orc 55%
- Worst against: Dark Elf 23%, Chaos Chosen 28%, Norse 33%
- Pitches: best Bilbali Harbour (51%), worst White Wolf Holm (42%)
- Well above average (10% or more): nothing; well below: Throws -23%, Completed -23%, Fumbles -20%
- Taking the first turn: 45%; second: 46%

**Snotling** (rating 1459, share 44%)
- Best against: Ogre 61%, Vampire 60%, Black Orc 57%
- Worst against: Chaos Chosen 24%, Dark Elf 25%, Dwarf 29%
- Pitches: best White Wolf Holm (50%), worst Barak-Varr Crush (35%)
- Well above average (10% or more): Fumbles +59%, Throws +54%, Completed +11%; well below: Injuries -11%
- Taking the first turn: 41%; second: 47%

**Gnome** (rating 1431, share 40%)
- Best against: Ogre 72%, Halfling 59%, Human 51%
- Worst against: Dwarf 14%, Chaos Chosen 23%, Norse 30%
- Pitches: best Barak-Varr Crush (45%), worst Ghrond Gridiron (34%)
- Well above average (10% or more): Fumbles +21%, Throws +19%; well below: TDs -33%, Knockdowns -20%, Injuries -18%
- Taking the first turn: 39%; second: 41%

**Halfling** (rating 1422, share 39%)
- Best against: Ogre 78%, Amazon 56%, Wood Elf 53%
- Worst against: Dwarf 22%, Dark Elf 24%, Orc 26%
- Pitches: best Bilbali Harbour (43%), worst White Wolf Holm (35%)
- Well above average (10% or more): nothing; well below: TDs -50%, Injuries -16%, Knockdowns -12%
- Taking the first turn: 35%; second: 42%

**Ogre** (rating 1355, share 30%)
- Best against: Snotling 39%, Human 37%, Amazon 36%
- Worst against: Elven Union 17%, Dwarf 21%, Black Orc 22%
- Pitches: best Ghrond Gridiron (41%), worst NAF Stadium (20%)
- Well above average (10% or more): nothing; well below: TDs -74%, Completed -58%, Throws -41%
- Taking the first turn: 28%; second: 31%

## 7. Across all matches

- The team that took the first turn scored a 48% share.
- Draws: 5% of matches.
- How matches ended: points 72%, sudden death 28%.
- Average turns per match: 20.1.

## Reproducing this

```bash
python -m blitzbowl.roundrobin --games 50 --depth 1 --out results/roundrobin.csv
python -m blitzbowl.report results/roundrobin.csv --out results/roundrobin_report.md
```

The CSV has one row per match with both teams' statistics. An interrupted run resumes where it stopped. `--depth 2` uses the stronger AI and takes about four times as long.
