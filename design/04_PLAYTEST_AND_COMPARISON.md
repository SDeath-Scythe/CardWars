# Lane Rumble: playtest log and comparison with the original app

These notes are kept up to date with each improvement loop. The loop is: play several duels, compare with the original, add content, polish the UX, then repeat.

## How the playtests are run
- **Script:** `scripts/playtest_log.js` (outside the repo, at /home/user/scripts) drives the real game in headless Chromium, using the `?lite&fast` URL flags.
- **The test player:**
  - plays the highest-value affordable cards each turn and uses spells on threats;
  - floops whenever magic is left and uses the hero power when it's ready;
  - picks a random stance in every clash.
- **Logged each turn:** magic, hand size, cards played, floops, magic left over, unplayable cards, both heroes' health, and how many creatures are on the board.

## Loop 1 findings

| Duel | Deck vs opponent | Result | Notes |
|---|---|---|---|
| 1 | Harvest & Frost vs Fizzwater Shade (26 HP) | Won turn 5, 23 HP left | Good curve; all magic spent every turn |
| 2 | Harvest & Frost vs Cinder Tyrant (30 HP) | **Lost turn 4** (30 → 23 → 12 → 9 → 0) | Burn deck far too fast: Pop Rocket and Emberling free damage plus a full board by turn 3 |

**Changes made:**
- Hero health raised to 35 (opponents 28 / 30 / 34 / 38) so duels last longer and swing back and forth.
- The Cinder Tyrant deck was retuned: fewer free hero hits, more bodies, and one heal.
- New: a battle log, so it's clear what happened during the CPU's turn.

## Loop 2 findings (35 HP heroes, new realms)

| Duel | Deck vs opponent | Result | Notes |
|---|---|---|---|
| 1 | Harvest & Frost vs Fizzwater Shade | Won turn 5 (19/35 left) | Warm-up feels right |
| 2 | Ash & Fizz vs Cinder Tyrant | Lost turn 7, CPU on 6 | Close, swingy: good |
| 3 | Gloom & Stone vs Gloom Warden | Lost turn 7, CPU on 17 | Warden's healing too strong |
| 4 | Harvest & Frost vs Ember Wraith (boss) | **Won easily (29/35 left)** | Boss deck split over 4 realms, half its hand unplayable |
| 5 | Ash & Fizz vs Fizzwater Shade | Test stalled | BATTLE confirm timed out between the bot's presses on the slow renderer |

**Changes made:**
- **Boss:** now plays only Cinder and Gloom (all of its cards are playable), with 40 HP, +1 magic every turn and 3 starting Momentum.
- **Gloom Warden:** 32 HP and one shrine fewer.
- **BATTLE confirm:** now lasts 5 s; the test bot confirms it.
- **New this loop:**
  - a deck builder, a VS splash, enemy colour themes per opponent and a quest path that unlocks in order
  - synthesized sound effects and ambient music
  - a smarter, board-aware CPU stance choice
  - first-duel coaching tips

## The original vs Lane Rumble

| Area | Original app (2014) | Lane Rumble now | Verdict |
|---|---|---|---|
| Setup | Place 4 landscapes, swipe a spinner for who goes first | Same (drag lands, bone spinner) | ✅ same |
| Opening | Opening hand 5, draw 1 per turn, first player gets no battle on turn 1 | Same | ✅ same |
| Magic | Flat 5 per turn | Grows 3 → 10 (Classic 5 toggle in Settings) | Twist: bigger late game |
| Lanes | Creatures need a matching land; Rainbow cards go anywhere; replacing a creature allowed | Same (Prism goes anywhere) | ✅ same |
| Buildings | Go on any landscape | Need a matching land (Prism goes anywhere) | Small change, could revert |
| Floop | Pay magic, once per turn; padlock when disabled | Same, with a "No Floop" tag | ✅ same |
| Combat | Lane by lane; empty lane hits the hero | Same, with a camera close-up on each lane | ✅ same, more cinematic |
| Timing wheel | Tap timing: hit, critical or miss; defend wheel: block or counter; the CPU never crits | **Stance Clash + Momentum**: rock-paper-scissors mind game; the CPU learns your habits | Our twist (keeps the "player skill" feel without a reflex test) |
| Hero power | Charges over N turns, then "READY!" | Same (Soul Harvest / Ember Surge) | ✅ same |
| Loot | Chests drop on kills, kept only if you win | Same | ✅ same |
| Showing CPU actions | Banner with the card text | Card pop-up with art and text, plus the battle log | ✅ better |
| Unspent magic | "You have not spent all of your Magic Points, Battle anyway?" | Same idea (BATTLE button asks again) | ✅ same |
| Quest map / opponents | Map of levels, stars, hearts | Opponent ladder with star difficulty and remembered wins | Simplified for now |
| Deck building | Saved deck slots | 3 premade decks to choose from | To do: deck builder |
| Landscapes | 6 (Corn, Blue Plains, Sandy, Swamp, Nice, Rainbow) | 7 original realms (Gourdlands, Snowcone, Fizzmarsh, Grumblestone, Cinder Wastes, Gloomwood, Prism) | ✅ more |

## Next-loop backlog
- ✅ Deck builder. Next step: chests unlock new cards (a collection).
- ✅ Quest path that unlocks in order, plus a VS splash.
- ✅ Opponent colour themes. Next step: unique hero models per opponent.
- ✅ Synthesized sound effects and ambient music.
- ✅ Board-aware CPU stances. Next step: smarter floop timing and replacements.
- ✅ First-duel coaching tips.
- New:
  - card rarity and chest unlocks
  - daily challenge (seeded deck)
  - a "ghost" PvP mode against your saved decks
  - creature attack animations: hop, slash VFX
