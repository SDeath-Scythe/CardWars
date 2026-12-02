# Reference Analysis: Ember Wraith (character 2, enemy hero)
No concept art: built from the written brief, deliberately contrasted with the Grave Reaper
(`../reaper/renders/reaper_hero.png`). Method follows `.claude/skills/references/reference-image-match.md`.

| Category | Target |
|---|---|
| Subject | Burning spirit of a fallen warlord. Enemy hero, faces -Y (towards the player in game). |
| Silhouette | Tapering flame: very wide burning shoulders + flame crown on top, narrow waist, a skirt of obsidian blades, tattered robe tongues, a twisting smoke tail ending in a point ~0.25 m above the ground. No legs. Reaper = legged knight with a flared cloak, so the two read differently at a glance. |
| Proportions | ~2.1 m to the crown tips, slightly hunched (head forward of the chest), long gaunt arms (claws reach mid-robe), head scaled 1.15x for a stylised read. |
| Weapon | Jagged cleaver-glaive: iron shaft, black serrated blade with a molten crack, glowing teeth, hooked tip, back hook, ember charm. Held in `hand.R`. |
| Materials | Cracked glassy obsidian (coat + noise bump in Cycles), charcoal sinew, ash-grey cloth, smoke-dark tail, magma veins as real geometry (iso-line cut grooves with emissive material slots). |
| Palette | obsidian #18151a · trim #2e2a2c · charcoal #1f1b1a · ash #57524d / #38332f · smoke #2a2523 · ember #ff5a1f · hot ember #ffb347 · flame #ff8c1a |
| Lighting | Cold moonlit graveyard (teal fog, cool key + teal rim) vs the warm emissive body, ember rim from behind, point lights for heart, shoulders, glaive and ground glow. |
| Mood | Dark fantasy, menacing, molten. |

## Fix passes (renders in `renders/`)
1. **Silhouette / proportions** (after the first front/side preview): the robe read as a straight box and the hem glow
   as random squares -> robe narrowed at the belt with a bulge then a strong taper, pointed flame-tongue strip ends
   (smouldering tips), shorter robe so the smoke tail shows; fauld blades lengthened over the cloth; head group scaled
   1.15x; glaive blade looked like a flag -> redesigned as a serrated cleaver with a hooked tip and a crack inlay.
2. **Materials / lighting**: veins covered everything and blew out to pink-white -> thinner, clustered by a
   low-frequency mask, emission lowered (ember 2.6, hot 3.2), flames re-coloured towards yellow-orange; voxel
   stair-stepping on the cracks fixed by cutting the mesh along the crack iso-lines; eyes made into slanted slits and the
   face void made pure black; key light raised; AgX Punchy look keeps the oranges saturated.
3. **Animation poses**: Attack slerped the glaive sideways through the body -> added a `grip()` helper that keeps
   the hand/shaft frame rigid (shaft angle in the YZ plane) plus a mid-swing key so the slam arcs over the head;
   reduced the impact forward bend (was folding over like a quadruped); wider camera for pose previews.

## Remaining ideas (not done)
- The face plate could use a sharper sculpted brow/cheek rim in close-ups.
- Flames are alpha-blended meshes; the game may prefer its own shader flames (the existing aura planes work with the `head` bone).
