# Third-party content and licences

Every outside asset, plugin, font and tool the game ships with or is built from, with its source and licence.
Add a row whenever something from outside comes in (roadmap 0.5). Release rule: nothing marked **VERIFY** ships.

## Ships with the game

| What | Where in the project | Source | Licence | Status |
|---|---|---|---|---|
| City Characters (cleaner bodies, outfits, clips) | `Content/WindowCleaning/Characters/Cleaner/` (built by `Tools/character/build_cleaners.py`) | ithappy "City Characters" pack, taken from the team's Tidy Pills repo (github.com/EYamanS/tidy-pills, `Assets/ithappy/City_Characters`) | The team's purchase of the ithappy pack (developer's call, 2026-11-07: "same team licence") | **VERIFY (narrowed 2026-12-21, see below)** |
| Lilita One font | `Content/WindowCleaning/UI/Fonts/` (from `Tools/ui/fonts/LilitaOne-Regular.ttf`) | Google Fonts, Juan Montoreano | SIL Open Font License 1.1 (`Tools/ui/fonts/OFL.txt`) | OK: ship OFL.txt with the game |
| Unreal Engine 5.8, Epic Online Services SDK | engine, `OnlineServicesEOSGS` / `SocketSubsystemEOS` plugins | Epic Games | Unreal Engine EULA, EOS terms | OK (royalty terms per the EULA) |

## Made for this project (ours)

| What | Made by |
|---|---|
| Glass dirt / brush textures | `Tools/textures/make_textures.py` |
| Mystery window drawings (T_MysteryAtlas) | `Tools/textures/make_mystery.py` |
| Sound effects (S_*) | `Tools/audio/make_sfx.py` (synthesised, no samples) |
| Music (M_*) | `Tools/audio/make_music.py` with ACE-Step 1.5 (see tools below); generated locally, instrumental, original prompts |
| UI art (buttons, panels, menu background, logo) | `Tools/ui/make_art.py` |
| City, tower, gondola, rig, entrance, rooms, cars, clouds meshes | `Tools/city/*.py`, `Tools/scad/*` (Blender / OpenSCAD scripts) |
| Story, notes, texts | `docs/story.md`, DT_Zones, DT_Mystery |

## Tools only (not shipped)

| Tool | Used for | Licence |
|---|---|---|
| VibeUE (vendored editor plugin, `Plugins/VibeUE`, @4b0486e) | building Blueprints / widgets / materials from `Tools/build` | MIT, Kevin Buckley / Buckley Builds LLC (`Plugins/VibeUE/LICENSE`). Editor-only: keep it out of shipping builds |
| ACE-Step 1.5 (github.com/ace-step/ACE-Step-1.5) | generating the music | MIT. The developer should still listen for unwanted likeness to existing songs before release |
| Blender, OpenSCAD | meshes | GPL (tools; their output is ours) |
| Python: numpy, cairocffi / cairo, Pillow | texture, drawing and sound scripts | BSD / LGPL / HPND (tools) |
| gitleaks, semgrep | release security scan | MIT / LGPL-2.1 (tools) |

## Looked at, not used

- Fab "Modern Casual Ui Pack" (34IB Studio, free personal licence): added to the Fab library on 2026-12-15 but never
  imported; the UI art is ours. If it is ever imported, its licence must allow a commercial release first.
- Kenney CC0 audio packs: the download needs a browser session; the sound effects were synthesised instead.

## ithappy City Characters: what was checked (2026-12-21)
- Engine and commercial use are fine under both places the pack is sold. Unity Asset Store standard EULA: Unity's own
  support article says Asset Store assets may be used with other engines; commercial games are allowed. ithappy's
  own licence (ithappystudios.com/one-time-purchase-licence-agreement): use in commercial games is allowed, no engine
  is named, 5 seats per purchase, no training AI models on the assets.
- Still open (needs the team, not the code): (1) which store the team bought it from + the receipt, kept here;
  (2) seats: ithappy sells 5 seats per purchase, count the people who work with the characters;
  (3) **the GitHub repo SaykQ1/WindowCleaning is public and contains the converted character assets.** Both licences
  forbid redistributing the assets as standalone files; a public repo with them very likely counts. Fix: make the repo
  private, or move `Content/WindowCleaning/Characters/Cleaner/` out of the public repo (the old commits still hold it).
