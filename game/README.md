# Lane Rumble prototype (Grave Reaper vs Ember Wraith)

Play locally:
```
cd game
python3 -m http.server 8000
# open http://localhost:8000
```
(The page loads `reaper.glb` with fetch, so it needs a local server; double-clicking index.html won't load the model.)

- `index.html`: the whole game (three.js from a CDN + game logic, rules from `design/02_RULEBOOK_DRAFT.md` v0.2)
- `reaper.glb`: exported by `assets/characters/reaper/build_reaper.py` (rig + Idle/Attack/Hit/Death)

Simplifications vs the rulebook: buildings can't be attacked (only Volcano removes them); one CPU style ("Hothead" that learns your habits); 2 decks of 20.
