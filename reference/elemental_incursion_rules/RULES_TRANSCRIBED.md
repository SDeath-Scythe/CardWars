# "Elemental Incursion": fan-made Card Wars–style tabletop rules (reference only)
Shared by the owner: rules from someone recreating the game for fun on Tabletop Simulator. This is a work-in-progress alpha.
The original screenshots are `page_01.png` … `page_15.png` in this folder. This is a faithful typed summary, kept for reference;
our game does not have to follow it.

## Overview
- A strategic deckbuilding board game for 2 players. You control creatures and structures (cards played from your hand, represented on the
  board by pieces). **Goal: remove all of your opponent's pieces from the board.**
- Cards belong to **elements**, each with its own gimmick; elements can be mixed.
- **Unusual draw rule:** instead of drawing at the start of the turn, you **discard one card, then draw one**, so you rarely gain cards.
- If a card's text contradicts the rules, follow the card.

## The Board
- The board sits between the two players' active areas. It has **4 combat lanes** and is split horizontally into **two kingdoms**, each owned by the nearest player.
- Each player's **active area** (between them and the board) holds their played cards, in the same lane as the land they're in, in 3 rows:
  **lands, creatures, structures**.
- Beside the active area: **deck**, **discard pile**, **sideboard** (spawn cards / reference). The deck holds all cards except lands and setup cards.

## Card Types
Five main types: **creatures, structures, objects, spells, artifacts**. Creatures (and structures) have **attack** and **health**. Cards can have keywords.
- **Spawn cards** (marked *): live outside decks and are created by other cards. When removed, they go to the side, not the discard pile.
- Creatures also have an **unpredictability** stat and personality types (unused in this playtest).
- Cards are played from hand into **your own** active area, beneath one of your lands.
- **Creatures:** creature row, in the lane of the land they're in. They can **move between lanes**; a creature in the opposing kingdom is
  turned 180°. Any number of creatures per land.
- **Structures:** structure row; **only one non-basic structure per land**.
- **Objects:** structure row; unlimited.
- **Spells:** resolve, then discard. If no target is specified, any land.
- **Artifacts:** equipped to a creature; move and die with it; unlimited.

## Card States
- **Idle** (upright): can be flooped or activated.
- **Exhausted** (rotated 90°): keeps passive abilities, can't floop or activate; counts as battling if activated this turn.
- **Flooping** = exhausting a card to use its "Floop: ___" ability (only if its conditions can be met).
- **Activating** = exhausting a card to make it move and/or battle.

## Terms & Notation
- **Active / Opposing player.**
- **Floop / "Cost X Floop"**: exhaust this card plus X other cards you control.
- **Lands vs Land cards.** **Owned lands** = lands in your kingdom.
- **Heal** (up to original health) vs **gain health**. **Ignore damage** vs **cannot take damage**.
- **Placing vs entering a land**: playing from hand = placed; moving in = entering.
- **Here** = "in the land this card is in". Cards refer to themselves by acronym (e.g. "SFBC", "D").
- **Owned vs controlled creatures**; **enemy cards**; **allied cards**.
- **Reveal**: show a card from hand/deck/discard, then return it.
- **? stat**: a value defined elsewhere on the card.
- **Offering (Corn only):** when playing a card with Offering, you may discard **Husk** cards from hand equal to the number to trigger the bonus.

## Keywords (vestigial: area, profit, nonprofit, lazy = nothing)
- **Agile/Flying**: moves freely between adjacent lands, even into the enemy kingdom, if they don't contain enemy creatures.
- **Immobile**: can't voluntarily move. **Slow**: exhausts after moving (1 space per turn).
- **Berserk**: attack is 0 on the opponent's turn. **Blitz**: playable during your Command phase.
- **Restore**: health resets to base at the start of your turn.
- **Basic**: element-specific setup structure; has a negative **Pillage** effect when destroyed with an enemy creature present.
- **Husk**: on death (or after a spell resolves), add a *Husk spawn card to your hand.
- **Unique**: a duplicate played under your control is discarded.
- **Swarm**: can't move/floop/activate on its own; copies allied cards here that floop/activate/move.
- **Burrow X**: when it resets, return creatures from discard with total health ≤ X minus your creature count; they gain Swarm.

## Deck Building
- Choose **4 lands** (any elements). For each land, add **6 cards of that element** → a **24-card deck**.
- ~50 cards per element. **1 copy of each card** unless stated.
- Symbols: `*` spawn card · `>` **outcards** (added to setup or deck by the lands you chose, after building) · `<` land cards (start in play).
- **Basic structures**: many lands add their element's basic structure (keyword Basic), with a Pillage downside; they don't count toward the 1-structure limit.

## Setup & Turn 1
- Coin flip. The first player places their 4 land cards (one per lane, any order), then the second player does.
- Both place setup outcards from their lands. If you have no basic structures, place one of an element you play in any land of your kingdom.
- Both draw **5**. On turn 1 the first player doesn't discard/draw, can't activate creatures, and can't target the enemy kingdom.

## Turns: 6 phases (Reaction and Battle are skipped if no creatures were activated)
1. **Reset**: resolve start-of-turn effects; un-exhaust everything.
2. **Discard & Draw**: discard 1 card face down, then draw 1 (no discard = no draw).
3. **Command**: in any order: move non-exhausted creatures into adjacent lands in your kingdom (not into lands with enemy creatures; you may
   leave lands with enemies); crossing the kingdom divide exhausts; floop cards; play spells; **activate creatures** (exhaust; they act in Battle).
4. **Reaction** (opponent): play spells, floop, and **exhaust unexhausted creatures to defend**. Defenders must be targeted first in their land.
5. **Battle**: the active player may first trigger activate abilities of activated creatures. Each battling creature not already in a land
   with enemies must move: into an adjacent land with enemy pieces, into an adjacent land in the enemy kingdom, or across the divide.
   Then, land by land (active player chooses the order): the active player picks a battling creature and a target (defenders first); both deal
   their attack to each other; anything at 0 health dies. Then the opponent picks a defender to attack one of the active player's battlers.
   Players alternate until no battlers/defenders remain. With no defenders, battlers may freely hit any piece (the same target repeatedly).
6. **Main**: play spells; play creatures/structures/objects/artifacts onto lands in your kingdom (can't place structures where a non-basic one
   exists; can't place into lands with more enemy creatures/structures than your own); floop. Then end-of-turn effects; pass.

## Winning
- You win when the opponent has no creatures or structures left (objects alone = a loss). Ties are possible. The game also ends if a player
  can no longer take actions. Concede if the result is obvious.

## Stronghold (experimental alternative win condition)
- Each player places a **Stronghold (12 HP)** on one of their two middle lands (the second player opposite the first) and **two Settlements (3 HP)**
  on the edge lands (matching their majority elements), instead of basic structures.
- A destroyed settlement deals 2 damage to the stronghold and flips (untargetable) until the start of its owner's next turn.
- They can't move or be bounced. Structures are built **onto** them, adding health (max 3 structures).
- **Win by destroying the enemy Stronghold.**

## Tips (Tabletop Simulator)
- Colour structures/meeples with right-click states; save objects; doors/vault/lizard handling; activated/defending pieces go to the front of
  the land. Abilities lasting "until the card resets" also end if the card dies.
- Feedback form linked in the original: https://forms.gle/xSs1jGF9nZRcWyc77
