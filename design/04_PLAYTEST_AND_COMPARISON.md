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

## Loop 3 findings (boss retune, a 7th realm)

| Duel | Deck vs opponent | Result | Notes |
|---|---|---|---|
| 1 | Gloom & Stone vs Ember Wraith (40 HP, +1 magic every turn) | Lost, CPU 37/40 | Board wiped every turn: far too strong |
| 2 | Harvest & Frost vs Ember Wraith (36 HP, +1 magic from turn 3) | Lost turn 5, CPU 17 | Better, still a 16-damage turn |
| 3 | Ash & Fizz vs Tide Siren (new) | **Won turn 8, 15/35 left** | Long back-and-forth duel |
| 4 | Gloom & Stone vs Tide Siren | Lost turn 5, CPU 21 | Gloom deck lacked attack |
| 5 | Gloom & Stone (buffed) vs Ember Wraith (+1 magic from turn 5) | Lost, CPU **2**/36 | Very close: the tense finish we want |
| 6 | Ash & Fizz vs Ember Wraith | Lost turn 5, CPU 13 | — |

The test bot picks stances at random. A person who reads the CPU's habits wins far more clashes, so a boss that narrowly beats the bot is the right difficulty for a final duel.

**Changes made:**
- **Ember Wraith:**
  - 36 HP (was 40) and 2 starting Momentum (was 3).
  - Its +1 magic now starts on turn 5.
  - One Pyre Giant was swapped for a Grave Wisp.
- **Gloom & Stone:** a second Hollow Stag and Moss Mourner replace the Sand Shield and one Grave Wisp.
- **New realm, Coralreach (tides and washing foes away):**
  - Original art: 6 creature models, Riptide and Reef Lighthouse cards, and a land tile.
  - 8 cards: Drift Jelly, Shellback Crab, Volt Eel, Ink Octopus, Reef Tortoise, Abyss Kraken, Riptide, Reef Lighthouse.
  - New mechanic, **bounce**: Riptide and the Kraken send an enemy creature back to its owner's hand.
- **New player deck:** Reef & Stone.
- **New duel:** Tide Siren (2★, coral and frost), now Duel 4. The Ember Wraith is the final Duel 5.
- **UX:**
  - Creatures hop to attack, with squash and stretch; defenders recoil when hit.
  - End-of-duel stats: damage dealt and taken, creatures destroyed, clashes won, biggest hit, criticals.
  - A "New duel unlocked" notice after a first win.
  - The battle log and banners use the current opponent's name, not always "Wraith".
- **CPU:** skips floops that would do nothing (no target opposite, already at full health, no adjacent allies).
- **Opponent heroes:** every opponent now has its own original rigged, animated hero model (Idle, Attack, Hit, Death):
  - Fizzwater Shade: a soda-water swamp spirit
  - Cinder Tyrant: a lava-rock brute with a hammer
  - Gloom Warden: an antlered, moss-cloaked guardian with a lantern
  - Tide Siren: a coral-crowned sea witch with a trident
  - The Ember Wraith stays as the final boss.
  - Models load per duel, are scaled to match each other, and get a soft front key light.
- **Collection:**
  - 20 rare and epic cards start locked in the deck builder.
  - Chests won in a duel can reveal one (shown with a rarity glow), or give coins.
  - Coins are saved and buy locked cards (rare 120, epic 260).
  - Premade and opponent decks are unaffected.

## Loop 4 findings (mobile pass)

| Duel | Deck vs opponent | Result |
|---|---|---|
| 1 | Harvest & Frost vs Fizzwater Shade | Won turn 5, 25/35 left |
| 2 | Ash & Fizz vs Cinder Tyrant | Lost turn 8, CPU on 4 |
| 3 | Gloom & Stone vs Gloom Warden | Lost turn 8, CPU on 2 |
| 4 | Harvest & Frost vs Tide Siren | Won turn 6, 10/35 left |
| 5 | Ash & Fizz vs Fizzwater Shade | Lost turn 7, CPU on 8 |

Duels now usually go 6–8 turns and end within a few health points. That is the tension we were aiming for.

**Mobile:**
- Checked at 390×844 (portrait phone) and 844×390 (landscape phone) with touch emulation.
- Added a viewport meta tag. The page was laying out at desktop width and shrinking.
- **Portrait:**
  - compact hero panels (name, health bar, health, power countdown)
  - one bottom row: counters, Momentum and magic orb, BATTLE
  - the hand scrolls sideways
  - the camera pulls back so all four lanes fit
- **Landscape (short screens):**
  - smaller cards and HUD
  - the tip box moves to the top so it doesn't cover the lanes
  - the end-of-duel box scrolls and lays its stats out in one row

## Loop 5 findings (Reef & Stone vs every opponent)

| Duel | Opponent | Result |
|---|---|---|
| 1 | Fizzwater Shade | Won turn 6, 26/35 left |
| 2 | Cinder Tyrant | Lost turn 8, CPU on 10 |
| 3 | Gloom Warden | Won turn 7, 27/35 left |
| 4 | Tide Siren (with Undertow) | Won turn 7, 17/35 left |
| 5 | Ember Wraith | Lost turn 9, CPU on 8 |

Reef & Stone is about as strong as the other decks. It wins 3 of 5 against random-stance play, and its losses are long duels.

**Changes made:**
- **Signature hero powers:** each opponent has its own, used when it would actually do something.
  - Shade, Soda Spray: heals its creatures 3.
  - Tyrant, Magma Slam: 3 damage to your strongest creature.
  - Warden, Grove Mend: heals its hero 4 and its creatures 2.
  - Siren, Undertow: washes one of your creatures (cost 4 or less) back to your hand.
  - Wraith, Ember Surge: its creatures +2 attack this turn.
  - The power's name and rules show on the opponent's panel.
- **Bug fix:** input was not blocked while the next opponent's hero model loaded, so a quick tap could act on the previous duel. Input is now blocked during loading, with a "Summoning…" hint.

## Loop 6 (daily play, touch clarity)
- **Daily Duel:**
  - The date picks one deck (from the premade and opponent decks) and a non-boss opponent with +4 health. Everyone gets the same duel that day.
  - The first win each day adds a new card to your collection, or 150 coins if you own them all.
  - It doesn't count towards the quest path.
- **Touch clarity:** tap your portrait or the opponent's to read the hero power and how many turns until it's ready. Phones have no hover tooltips.
- **Menus:** the game HUD is hidden behind the start screen and the deck builder, so menus no longer show ghosted health bars.
- **Tested:** the daily flow end to end on a 390×844 touch phone: start tile, duel start, portrait tap, victory prize.

## Loop 7 (mirror match)
- **Ghost Reaper:** once you have saved a custom deck, a "Mirror match" opponent appears after the quest path. The CPU plays your own deck back at you (32 HP, Ember Surge), wearing a pale copy of your reaper. It doesn't unlock anything on the quest path.

## Loop 8 (gamer-POV UX pass)
**Method:** recorded a normal-speed session (a screenshot plus phase, banners and tips every 2 s) and reviewed it the way a player would.

**Bug:**
- The full-screen VS splash and the clash panel's matchup row shared the CSS class `.vs`.
- The splash's semi-transparent blue/red full-cover style leaked onto the clash panel and sat over the stance buttons, making them hard to read.
- The splash is now `.vsplash`. The stance buttons are fully readable again on desktop and phones.

**What felt bad as a player, and the fix:**
- **Big hero hits came out of nowhere.** An enemy creature facing an empty lane hits your hero, but nothing warned you.
  - Each open lane now shows a pulsing red "⚠ −N" on your empty tile, your portrait shows the total, and a one-time tip explains it.
- **Clashes were slow.** Every reveal needed a Continue tap, and clashes happen on every lane every turn.
  - The reveal now auto-continues after a short beat. It still waits if you can afford a Switch-up.
- **The mind game had no information.** The CPU learns your habits, but you got no read on it.
  - The clash panel now shows a "tell": "👁 Last time they defended with 🪨 Brace".
- **Winning clashes didn't feel rewarding.**
  - 3 clashes won in a row gives "HOT STREAK! +2 Momentum"; 5 gives "UNSTOPPABLE!".
- **Stance buttons were text-only.**
  - Each now has an icon (⚔️ 🔨 🎭 / 🛡️ 💨 🪨).
  - Desktop players get 1/2/3 hotkeys, Enter/Space to continue and B for BATTLE!. The hotkey hints are hidden on touch screens.
- **Balance check after the UX changes** (5 duels):

  | Deck | Opponent | Result |
  |---|---|---|
  | Harvest & Frost | Cinder Tyrant | Lost, CPU on 12 |
  | Ash & Fizz | Gloom Warden | Won, 16 left |
  | Gloom & Stone | Tide Siren | Won, 25 left |
  | Reef & Stone | Ember Wraith | **Won**, 23 left (first boss win) |
  | Harvest & Frost | Fizzwater Shade | Lost, CPU on 6 after 9 turns |

  - The warm-up lost twice in two loops now that it has Soda Spray, so the Fizzwater Shade drops to 25 HP.
  - The boss win is a single result, so the boss stays as it is for now.
- **Taking damage didn't sting.**
  - A red edge flash plays on every hit to your hero.
  - A slow red pulse runs while you're at 10 health or less.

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
| Loot | Chests drop on kills, kept only if you win | Same, and chests unlock rare/epic cards for the deck builder | ✅ same, with a purpose |
| Showing CPU actions | Banner with the card text | Card pop-up with art and text, plus the battle log | ✅ better |
| Unspent magic | "You have not spent all of your Magic Points, Battle anyway?" | Same idea (BATTLE button asks again) | ✅ same |
| Quest map / opponents | Map of levels, stars, hearts | Opponent ladder with star difficulty and remembered wins | Simplified for now |
| Deck building | Saved deck slots | 4 premade decks plus a deck builder (2 realms, 20 cards) | ✅ same |
| Landscapes | 6 (Corn, Blue Plains, Sandy, Swamp, Nice, Rainbow) | 8 original realms (Gourdlands, Snowcone, Fizzmarsh, Grumblestone, Cinder Wastes, Gloomwood, Coralreach, Prism) | ✅ more |

## Next-loop backlog
- ✅ Deck builder. Next step: chests unlock new cards (a collection).
- ✅ Quest path that unlocks in order, plus a VS splash.
- ✅ Opponent colour themes. Next step: unique hero models per opponent.
- ✅ Synthesized sound effects and ambient music.
- ✅ Board-aware CPU stances. Next step: smarter floop timing and replacements.
- ✅ First-duel coaching tips.
- ✅ Card rarity and chest unlocks; ✅ unique hero models per opponent; ✅ signature hero powers; ✅ mobile layouts.
- New:
  - creature attack animations: hop, slash VFX

## Loop 9: playing with friends, and duels that survive a refresh
- **Save and resume.** The duel is saved to the device after every move, before each lane fight and before the CPU's turn. Reloading the page drops you back into the same duel: board, hands, decks, momentum and log. The board is rebuilt from the saved data.
- **Pass & Play (one device).**
  - Player 1 uses the selected deck; Player 2 picks theirs from a dropdown.
  - Each player places their own lands.
  - The active player always sits at the near seat, so the board flips between turns behind a full-screen "pass the device" cover that hides the hand.
  - In each clash the attacker picks a stance while the defender looks away, then the defender picks. The defender's Read shows the attacker's pick; Pump works for both; there is no Switch-up.
- **Online duels (room capability).**
  - Create a room to get a 4-letter code; the friend opens the same page and joins with it.
  - Both pages run the same game: decks are shuffled from a shared seed, and every move (play card, floop, hero power, hype, battle, stance pick) travels as a small numbered message.
  - The receiver applies moves in order and acks them; anything not acked is re-sent every 1.2 s, because room messages can drop.
  - Stance picks are secret until both sides have locked in. Read waits for the friend's pick.
  - A refresh mid-duel resumes, rejoins the room and replays the message backlog.
  - Rematch starts when both players press it.
- Original: the 2014 app had online play only through its own servers. Here it's peer-to-peer over the artifact room, so no server is needed.
- **Online from any link (loop 9b).** The room capability only works for signed-in people the artifact is shared with, and not for public-link visitors. So the main online mode is now a direct browser-to-browser link (WebRTC data channel):
  - The host taps "Invite a friend" and sends the invite code (about 600 characters) through any chat app.
  - The friend pastes it into "I have an invite" and sends back a reply code.
  - Once the host pastes the reply, the two browsers are linked. No sign-in or server is needed; public STUN servers handle NAT traversal.
  - The same numbered-move protocol runs over the link.
  - If either side refreshes, the host gets a fresh invite and the duel carries on after relinking.
  - Received moves are saved before they're acknowledged, so a refresh can't lose one.
  - Room codes stay available for signed-in teammates.
  - Known limit: with no relay (TURN) server, a few strict networks can't link directly. Switching one player to mobile data usually fixes it.

## Loop 10: simple rooms, host hand-off, audio and VFX

**Rooms.** The invite-code exchange is gone. Online play now works like most party games:
- One player taps **Create room** and gets a 4-digit number. The other types it and taps **Join**.
- Moves travel through a small Netlify Function (`/api/room`, backed by Netlify Blobs mailboxes).
- In the background the two browsers try a direct WebRTC link (signalled through the same mailbox). While it's open, moves skip the server.
- **Disconnects:** if one player leaves, the other is told they're now the host of the room and that their friend can rejoin with the same code.
  - Rejoining on the same device resumes from the local save.
  - Rejoining on a new device gets a mirrored snapshot of the duel from whoever stayed.
- Tested:
  - Two browsers against the real function code: 12 turns and 22 clashes after a mid-duel rejoin from a fresh browser, with no desyncs.
  - The live site: a room linked, then upgraded to direct.

**Audio.** A new synth engine:
- Mix bus with a compressor and a generated hall reverb.
- Layered one-shots: body, transient and tail for hits, crits, blocks, deaths, spells, heals, hype, chests and land drops.
- Stereo position follows the lane.
- A procedural minor-key soundtrack (pad, arpeggio, bass) adds drums during battles and when a hero is low.

**VFX.** A render-loop effects kit:
- Impact flashes, shockwave rings, sparks with gravity, and camera kicks.
- Light pillars when a card lands.
- Rising soul wisps and debris on deaths.
- Spiral motes for spells, heals, floops and hype.
- Screen flashes for crits, hero hits and hype.
- Punchier pop-up damage numbers, bigger for heavy hits.
