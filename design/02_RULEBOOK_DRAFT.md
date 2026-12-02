# LANE RUMBLE — Draft Rulebook v0.2 (working title)
A goofy 4-lane card battler for the browser. Built from what was fun in the 2014 app and the "Elemental Incursion" fan rules,
plus our fixes (see `01_WHAT_WE_CHANGE.md`). Original world and characters. Everything here is up for change.

**Where each idea came from:** [APP] the 2014 mobile game · [EI] Elemental Incursion fan rules · [NEW] new for us

---
## 1. The World: "The Scramble" [NEW]
A cartoon world that got shaken like a snow globe a thousand years ago. Now farms float next to fizzy swamps, and five realms
squabble over everything by playing a card game called **Rumble**.

| Realm (landscape) | Colour | Play style | Signature gimmick |
|---|---|---|---|
| **Gourdlands** (pumpkin & gourd farms) | Orange | Aggro: big attack, cheap boosts | **Harvest**: discard Seed tokens to power cards up (our take on EI's Offering/Husk) |
| **Fizzmarsh** (soda swamp) | Teal | High attack, low health, discard-pile tricks | **Bubble up**: effects grow with your discard pile |
| **Snowcone Steppes** (icy plains) | Blue | Defensive, freezes and stops floops | **Chill**: exhaust enemies; frozen creatures can't attack |
| **Pillow Peaks** (soft pink cloud hills) | Pink | Tanky healers | **Snuggle**: healing adjacent lanes; overheal becomes shields |
| **Grumblestone Desert** (talking rocks) | Tan | Balanced, buildings and swarms | **Rubble**: buildings that leave tokens when destroyed |
| **Prism** (wild) | Rainbow | Goes in any lane, weaker for its cost | — |

## 2. Heroes: starter cast of 8 [NEW]
Every hero has 30 HP in ranked play (no level-based HP [fix]) and a **Charge Power** that becomes READY after N turns [APP].

| Hero | Who they are | Charge Power |
|---|---|---|
| **Pip Thunderboots** | A tiny, fearless kid knight who charges at everything with a wooden sword and a helmet three sizes too big | (3) Every creature that attacks this turn gets +2 attack and must attack |
| **Mugsy** | A lazy, shapeshifting giant hamster who naps through everything until snacks appear | (4) Stretch: move any one creature to any lane, then it gains +3 health |
| **Duchess Gumdrop** | A brilliant, bossy jelly scientist who rules Pillow Peaks and invents terrible gadgets | (4) Build a free Gadget structure in an empty lane |
| **Vex** | A 900-year-old moody ghost bass player who just wants everyone to leave her alone | (3) Return a creature from your discard pile to your hand |
| **Sir Cranky** | The self-declared "Ice Baron", a grumpy old snowman who loses every year and never gives up | (3) Chill every enemy creature in one lane |
| **Beep** | A tiny sentient vending machine who plays every game with total seriousness | (2) Gain 2 magic this turn |
| **The Sludgefather** | A soda-swamp mob boss frog | (4) Discard 2 cards: deal 6 damage split between enemy creatures |
| **Rocko & Pebble** | Twin talking rocks who disagree about everything | (3) Choose one: draw 2, or give a building +5 health |

**Rivalries (just for fun) [APP-style]:** Beep refuses to play against Mugsy ("Beep does not rumble… with Mugsy"). Sir Cranky has unique
taunts for every hero. The winner and loser get unique lines, and the loser drinks from the **Dweeb Mug** (cosmetic gross-drink mini-scene).

## 3. Components
- **Board:** 4 lanes, split into **your kingdom** (near half) and **their kingdom** [APP + EI].
- **Hero** with 30 HP. **Deck** of 24 cards. **Discard pile.** **Spawn tokens** (created by cards, never in decks) [EI].

## 4. Card types
| Type | Notes |
|---|---|
| **Creature** | Cost, attack, health, landscape, an optional **Floop** ability. **Max 1 creature per lane per side** [APP], so placement matters |
| **Building** | Goes in a lane under your creature; passive buff; **max 1 per lane**; survives when the creature dies [APP/EI] |
| **Spell** | Resolve, then discard. **Quick** spells can also be cast on the opponent's turn [EI reaction idea] |
| **Gear** | Attached to a creature; dies with it [EI artifacts] |
| **Land** | 4 per deck; set at the start, defines lane colours [APP] |

## 5. Deckbuilding [EI, adapted]
- Pick **4 land cards** (any realms, repeats allowed).
- For each land, add **6 cards of that realm** (Prism cards count as any realm) → a **24-card deck**.
- **Max 2 copies** of any card (EI used 1; the app allowed 4). Legendaries: 1 copy.
- Small decks and an early land choice give strong identity and quick games.

## 6. Setup
1. Each player secretly chooses the order of their 4 lands; both reveal [fix: no first-player info advantage].
2. Coin flip (animated with a random goofy object [APP]). **Second player gets a 1-use "Spare Change" token: +1 magic once** [fix].
3. Both draw **5 cards**. One free **mulligan** (shuffle any cards back, redraw that many) [fix: the app's "can't redraw a bad hand" complaint].

## 7. A turn
1. **Ready**: un-exhaust your cards; start-of-turn effects. Charge counters tick down.
2. **Magic**: you get magic equal to the turn number: **3 on your first turn, +1 each turn, max 10** [owner's choice]. Unused magic is lost.
3. **Draw** 1 card. Then you may **Swap** once: discard 1 card to draw 1 [from EI's discard-and-draw, made optional].
4. **Main**: in any order:
   - play creatures, buildings, gear and spells into **your** lanes;
   - **Floop**: pay its magic cost and exhaust a creature to use its ability; once per turn per card, even if it's bounced and replayed [fix];
   - **Shift**: move one of your creatures 1 lane sideways (to an empty slot of yours), costs 1 magic [EI movement, simplified];
   - use your hero's Charge Power when READY.
5. **Rumble** (battle): every **idle (non-exhausted)** creature of yours attacks the lane in front, left to right [APP]:
   - an enemy creature there → both hit each other (**the defender hits back**, simultaneously [EI]);
   - empty enemy slot but an enemy building → it hits the building;
   - nothing → it hits the **enemy hero**.
   - Each creature-vs-creature fight is a **Stance Clash** (§8). Exhausted creatures (used for floops) don't attack: **floop or fight** is a real choice [EI states].
6. **End**: end-of-turn effects; pass. **The first player skips Rumble on turn 1** [APP/EI].

**Fatigue** [fix]: drawing from an empty deck deals 1, then 2, then 3… damage to your hero.

## 8. Stance Clash + Momentum (replaces the Timing Wheel) [NEW]

### 8.1 When a Clash happens
During Rumble, whenever an attacking creature meets an **enemy creature** in its lane, a **Stance Clash** happens.
Attacks into a building or the enemy hero have no clash: they deal normal damage (Strike).

### 8.2 Picking stances
Both players **secretly** pick one stance (5-second timer in live PvP; no timer vs CPU), then both reveal at once.
- **Attacker:** **Strike** (steady) · **Smash** (all-in heavy blow) · **Feint** (trick)
- **Defender:** **Guard** (block) · **Dodge** (evade) · **Brace** (take it and hit back hard)

### 8.3 Results (A = attacker's attack, D = defender's attack; halves round up)
| Attacker \ Defender | **Guard** | **Dodge** | **Brace** |
|---|---|---|---|
| **Strike** | Attacker deals A/2 · defender hits back D · *defender wins* | Attacker deals A · no hit back · *attacker wins* | Attacker deals A · defender hits back **D+2** · *defender wins* |
| **Smash** | **Blocked**: attacker deals 0, takes D and is **Staggered** (can't attack next Rumble) · *defender wins* | **CRIT**: attacker deals **A×2** · no hit back · *attacker wins* | Attacker deals **A×2** · defender hits back D · *draw* |
| **Feint** | **Guard broken**: attacker deals A+1 · no hit back · *attacker wins* | **Whiff**: nobody deals damage · *defender wins* | Attacker deals A/2 · defender hits back D · attacker **steals 1 magic** (+1 for them next turn, −1 for the defender) · *attacker wins* |

The idea: **Brace** beats a plain Strike, **Guard** shuts down Smash, **Dodge** baits Feint. Smash is the big gamble.

### 8.4 Personalities (card trait)
Some creatures have a personality that bends the clash:
| Trait | Effect |
|---|---|
| **Reckless** | Its Smash can't be Staggered |
| **Sneaky** | Its Feint never whiffs (Feint vs Dodge = A/2) |
| **Stubborn** | Its Guard also reduces Feint damage to A/2 |
| **Coward** | Once per game, it may Dodge after seeing the attacker's stance |
| **Show-off** | Gains +1 Momentum when it wins a clash, loses 1 when it loses |
Cards can also bend the rules ("The opponent must reveal their stance first", "This creature's Strike counts as a Smash").

### 8.5 Momentum Meter
Each player has a Momentum meter **0–10** (starts at 0, carries over between turns).
**Gain:**
- +1 for every clash you **win** (a draw gives nothing)
- +1 when your creature destroys an enemy creature
- +2, once per game, the first time your hero drops to 10 HP or below (comeback)

**Spend** (on your turn, or during a clash before stances are revealed, unless noted):
| Cost | Ability | Effect |
|---|---|---|
| 2 | **Read** | Before stances are picked, the opponent must pick first, and you see their stance |
| 3 | **Pump** | +3 attack to one creature for one clash |
| 4 | **Switch-up** | After the reveal, change your stance once (the opponent can't respond) |
| 6 | **Surge** | Your hero's Charge Power is READY now |
| 10 | **Hype Moment** | All your creatures get +2/+2 and can't be Staggered until end of turn; big hero animation |
Only one Momentum ability per clash.

### 8.6 The CPU
Each CPU hero has a **style**: weights for its picks plus a learning rule.
- *Hothead*: Smash 50% / Strike 30% / Feint 20%; defends with Brace.
- *Trickster*: loves Feint and Dodge.
- *Turtle*: Guards whenever its creature would die.
- **Hard** difficulty tracks your last 5 picks and counters your favourite. **Easy** picks randomly.
A tooltip after each game ("Sir Cranky Smashed 7 times!") helps you learn their habits.

### 8.7 Quick Fights setting
To keep turns fast, you can set auto-picks (attack: Strike, defend: Guard) and only clash manually in the lane you tap,
or turn manual clashes on for every lane.

## 9. Winning
- Reduce the enemy hero to **0 HP**. [APP]
- **Alternate mode, "Stronghold" [EI]:** each hero has a Stronghold (15 HP) in a middle lane and two Outposts (4 HP) on the edges. Destroying an
  Outpost deals 2 to the Stronghold. Destroy the Stronghold to win.

## 10. Keywords (first set)
| Keyword | Meaning | From |
|---|---|---|
| **Swift** | Can attack the turn it's played | NEW |
| **Flying** | Ignores enemy creatures; hits the hero/building directly unless the enemy has Flying/Reach here | EI Agile |
| **Reach** | Can block Flying | NEW |
| **Rooted** | Can't Shift or be moved | EI Immobile |
| **Berserk** | 0 attack on the opponent's turn (doesn't hit back) | EI |
| **Restore** | Heals to full at the start of your turn | EI |
| **Unique** | Only one in play under your control | EI |
| **Swarm** | Copies floops/shifts of an allied creature next to it | EI |
| **Seed X** | When it dies, give you X Seed tokens (Gourdlands Harvest fuel) | EI Husk |
| **Harvest X** | When played, you may spend X Seeds for the bonus | EI Offering |
| **Chill** | Exhaust the target; it can't attack next Rumble | APP Blue Plains |
| **Quick** | Spell castable on the opponent's turn | EI Reaction |

## 11. First sample cards
| Card | Realm | Cost | Stats | Text |
|---|---|---|---|---|
| **Gourd Goon** | Gourd | 1 | 2/3 | Floop (1): +1 attack this turn |
| **Hay Knight** | Gourd | 3 | 3/? | ? = 2 + number of your Gourdlands lanes |
| **The Muncher** | Prism | 2 | 1/4 | Floop (1): every enemy Gourdlands creature gets −1 attack this turn (a crop-eating pig nod) |
| **Pumpkin Colossus** | Gourd | 7 | 10/8 | Harvest 3: Swift |
| **Fizzling Imp** | Fizz | 2 | 4/1 | When it dies, deal 2 to the creature that killed it |
| **Burp Witch** | Fizz | 4 | 3/3 | Floop (2): deal damage equal to the number of cards in your discard pile ÷ 3 |
| **Frost Pup** | Snow | 2 | 2/6 | Floop (1): Chill the creature opposite |
| **Glacier Scholar** | Snow | 4 | 2/9 | Floop (2): return a creature from your discard pile to your hand |
| **Marshmallow Guard** | Pillow | 3 | 1/10 | Restore |
| **Nap Cloud** | Pillow | 2 | Spell | Quick. Heal a creature 6; it can't attack next turn |
| **Rock Pile** | Grumble | 1 | Building | +3 health to the creature here. When destroyed, make a 1/1 Pebble token |
| **Lava Burp Volcano** | Grumble | 6 | Spell | Destroy everything in one lane, both sides (the app's volcano) |
| **Shuffle-Tron** | Prism | 2 | Spell | Shuffle your hand into your deck, draw that many +1 |

## 12. Modes (planned)
1. **Quest**: an offline story map, boss fights with special rules, the CPU plays Stance Clash with its own style.
2. **Ghost Rumble**: fight other players' saved decks played by the CPU (like the 2014 PvP) [APP].
3. **Live Rumble**: real-time 1v1 with a turn timer and Timing Duels [NEW].
4. **Hot-seat**: 2 players on one device [NEW].
5. **Draft**: build a deck from random picks [NEW].

## 13. Monetisation
None: a personal project. All cards unlock by playing; no hearts/energy timers [fix].
