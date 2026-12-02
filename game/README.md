# Lane Rumble prototype

Plays like the 2014 mobile card battler (3D table, lanes, spin, hand, floops, lane-by-lane battles, chests, K.O.),
with our twists: the Grave Reaper, Stance Clash + Momentum in place of the timing wheel, our own cards and art.

Play locally:
```
cd game
python3 -m http.server 8000
# open http://localhost:8000
```
(needs a local server because the page fetches `reaper.glb`)

## How a duel goes
1. Drag (or tap, then tap a lane) your 4 landscape cards onto your lanes.
2. A bone spins on the table to pick who goes first. The first player gets no battle on turn 1.
3. Start with 5 cards, draw 1 per turn. Magic: grows 3→10 (our rule) or Classic 5 (Settings).
4. Drag creatures onto matching lanes (Prism goes anywhere; dropping on an occupied lane replaces the creature),
   buildings behind them, spells onto targets. Tap FLOOP under a creature for its ability (once per turn; it still attacks).
5. Tap your portrait when it says READY! for Soul Harvest. Spend 10 Momentum for Hype.
6. BATTLE!: the camera zooms into each lane. Creature vs creature = Stance Clash; empty lane = hit the enemy hero.
   On the enemy turn you pick your defence stance the same way.
7. Kills can drop chests; win to open them. First hero to 0 loses.
