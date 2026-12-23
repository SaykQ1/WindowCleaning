# Progress

> **PLAN (2026-12-19):** the order of work is now in `docs/roadmap.md` (goal: the Grand Opening, zones, then the
> mystery). Phase 0, zones 1.1-1.6, 2.1 (stroke batching) and 2.3 (shop loop) built + AI-tested in PIE (developer to
> play-test and to LOOK at the zone lights). Next: 2.4 open tests (two PCs, 3+ players), then Phase 3 (mystery: story
> text first). The test save was deleted: a fresh "Host" starts at zone 1.
> 0.4 (`Config/UserEngine.ini`) needs a teammate. Developer (2026-12-19): the AI decides and keeps going; decisions
> are logged as "(AI, pending review)".

## 2026-12-24 — P6: last text overflows, found while filming the submission video — AI-checked in PIE
- June's four-line notes (zone 1 and the finale) ran out of the note card: 50 px taller (08_goal_hud NoteBg / NoteBox).
- "Zone 14 / 14: 0 / 2877 windows" and "Skyline Tower is open! Free play" ran out of the info panel: goal line 28 -> 26.
- Whole shift played in PIE through the real input actions (IA_*): menu, Settings, Host, film, board, zone lock, rope,
  sponge on the pane with the first drawing (98 % clean counts), zone 1 clean, shop, zone 2, rotating brush in zone 9, foam
  jet in zone 14, ride to the roof, Grand Opening. Zones 2-8 and 9-13 were skipped with DebugFinishZone, the long rides
  with DebugFastLift; the crew's other panes of zone 1 were cleaned through ServerStroke. The video says so on screen.

## 2026-12-23 — P5: packaged Windows build from this PC (Tools/package_build.py) — tested by running it
- `python Tools/package_build.py <engine folder> <output .zip> [--shipping]` compiles, cooks, stages and zips in one go
  (about 3 minutes on the developer's PC); stops if Config/UserEngine.ini would be shipped. No EOS secret on this PC, so
  builds made here are LAN only.
- Development build run from the staged folder, 1080p, first-start settings (Medium, 60 fps limit), csvprofile over 12,000
  frames: menu 60 fps; tower level steady 60 fps (GPU ~5.3 ms, game thread ~3.2 ms, no frame over 33 ms after loading).
  Only the start (2.1 s) and the level load (1.1 s) stall; five 100 ms waits for shader pipelines in the menu on the first run.
- Found in the build and fixed: Settings marked no graphics option on a first start (GetOverallScalabilityLevel is -1
  when one group differs from the preset; it now reads the shadow group). The Medium defaults themselves did apply.

## 2026-12-23 — P4: intro film instead of the text card (developer: "it starts straight into the game with a lot of text; make an animation or a clip that shows its purpose") — AI-checked in PIE
- New `Tools/build/15_intro.py`: BP_Intro (local actor, one per screen, spawned by WBP_HUD.EnsureIntro), WBP_Intro (fade,
  film bars, title, one caption line) and DT_Intro (one row per shot: seconds, camera and aim from / to, field of view,
  lights, texts). 20.5 s, played by the engine, no video file. Space or Enter skips it.
  1 the dirty tower from the street; 2 a cleaner on the rope wipes a pane, the drawing "OPENING SOON!" appears and the
  lights come on; 3 the camera climbs while the floors light up (MPC_Stylize.LitZ); 4 the roof with the GRAND OPENING banner.
- The long welcome card is off while BP_Intro exists (08_goal_hud: bWelcomeDone); the one-line next step stays.
- The nine panes of shot 2 are stand-ins (not replicated, no collision): no money, no save, no effect on the real glass.
- Also fixed: the ceremony banner hung behind the facade columns, which cut through the "O" of OPENING (12_ceremony BX);
  "Saved tower loaded" was printed on the player's screen, now it only goes to the log (04b_glass).
- Checked in PIE: whole film photographed second by second, back to the player's view with the HUD on; Space skips it and
  W walks afterwards (real keys); 2 players (listen server): each has their own film, the client skipped while the host
  watched on, the stand-in panes stayed off the network. The film plays on every entry to the tower (also with a save).

## 2026-12-23 — P3: Settings menu, SHOP sign, lighter defaults (developer: "make the settings menu quickly, then fix the visual bug at the shop sign") — AI-checked in PIE
- New Settings menu (Tools/build/14_settings.py), opened from the main menu and from the in-game menu (M): Graphics
  Low / Medium / High, Frame limit 30 / 60 / No limit, Full screen On / Off, Volume -/+. Graphics, frame limit and full
  screen are stored by GameUserSettings; volume in save slot "Settings" (BP_SettingsSave), applied through Mix_User on
  the Master sound class. Both player controllers apply the stored values on BeginPlay (BP_SettingsLib.ApplyStored).
- Virtual shadow maps are only on at High: r.Shadow.Virtual.Enable=1 in DefaultEngine outranks scalability, so
  ApplyShadows sets it from the Blueprint.
- New Config/DefaultGameUserSettings.ini: a first start is Medium, 60 fps (was the highest quality with no frame limit).
  Reaches players only with a NEW packaged build.
- SHOP sign: the label hung at Z 176, half inside the yellow hood, over an empty screen. Now "SHOP / Press E" is centred
  on the screen (04_state_hud LabelScreen).
- Also fixed: the dimmer behind the in-game menu left a strip uncovered on the right and at the bottom (ui_step3), and
  "Mysteries found" ran out of the HUD info panel (ui_step2, 08_goal_hud: 286 high).
- Checked in PIE: every settings button changes its value (read back from GameUserSettings and the cvars), volume is
  kept after closing and reopening the menu, the sign and both menus seen on screen.
- Measured in PIE on the developer's PC (street view, 1080p, stat unit / dumpframe): GPU 7.1 ms at the old default ->
  5.4 ms at Medium; the game's own world tick ~3.7 ms, spread over several Blueprints. Both fit in 16.7 ms, so this does
  NOT explain the lag the developer sees in the packaged build: measure there.
- NOT tested: the Settings menu in a packaged build. The developer's save was restored afterwards.

## 2026-12-21 — P2: everything left from P1 (developer: "do everything you suggested, you have full permission")
- Editor leak fixed: ui_step2's widget preview ran WBP_HUD's Construct in the editor world and left BP_WindStreaks /
  BP_Ceremony / BP_CloudMist in the open level; finish() now removes them. Checked: level empty after a full rebuild.
- Music measured (ebur128): -13.9 .. -16.4 LUFS, no clipping. 09_audio now gains every track to -17 LUFS, a -4 dB shelf
  above 6 kHz on M_Theme (26 % of its energy was up there; -2 dB on M_Opening), loops fade in over 2 s (M_High jumped
  from -46 to -17 dB at each lap). Re-imported.
- Checked in PIE: Buy buttons enabled only when affordable (and unlocked); S_RopeCreak fires on landing (CreakNext set)
  and S_Buy on a purchase (SeenBuy 0 -> 2).
- Tool rest pose: a thin squeegee sat just below the view (the large one was invisible) and the 1.1 big-tool drop hid
  the Electric cleaner completely. New tuning: ToolRestBladeLift 8 (blade tools under ToolRestBladeMaxRadius 40 rest
  higher, no big drop), ToolRestBigDrop 1.1 -> 0.15. Checked in PIE with the large squeegee and the electric cleaner
  (values tried live, then built).
- Rope landing: RopeLandOffset 60 cm to the gondola's right (the boarding spot faces a mullion). Built, NOT re-checked
  in PIE (developer asked to skip long steps).
- C++: LAN status text now "friends join with your crew code (top right in game)" (WCOnlineSubsystem.cpp). Source
  only: NOT compiled (needs the editor closed); shows after the next C++ build.
- LICENSES.md: ithappy check narrowed; engine + commercial use OK under both stores' terms. Open for the team: receipt,
  seat count, and the public GitHub repo holding the converted character assets (redistribution).
- docs/decisions.md: the 26 "(AI, pending review)" entries relabelled as approved under the developer's delegation
  (noted as delegated, not the developer's own review).
- The developer's save was restored again afterwards.

## 2026-12-21 — P1: short play-through as a new player (30 min) + small fixes — AI-checked in PIE
- Played with real keyboard/mouse in the editor viewport (Play > Selected Viewport; injected clicks do NOT reach a
  separate PIE window, nor UMG buttons, so menu buttons were pressed from Python): Host -> street -> walk to the
  gondola -> E -> R up to the zone-1 lock -> hold E onto the rope -> A/D -> scrub (money went up) -> DebugFinishZone
  (zone bonus + owner note) -> shop (7 tools, unlock zones, Buy buttons disabled at $151). Higher zones, ceremony and
  mist were checked in C1/D1 and not replayed.
- Fixed: E on the street too far from the boarding spot did nothing -> now "Walk up to the front of the gondola, then
  press E" (05_character Interact, only while bOnFoot). Checked: the notice shows.
- Fixed: every player who climbed off the gondola landed on the rope at the gondola's centre (stacked, and in zone 1
  facing a mullion, so scrubbing did nothing) -> DoUnboard now uses the rope point nearest the player. Checked: stepped
  sideways on the gondola, landed at y 150 in front of a panel.
- Zone-clear notice adds "The gondola can go higher now." (04b_glass); rope step line adds "E by the gondola: get back
  on" and is shorter so it fits on one line (08_goal_hud); join box hint "ABC123 or host IP" (07_menu, set directly
  in WBP_MainMenu: 07 itself is NOT re-run).
- Noticed, not changed: the "LAN mode ... join with your IP" status text is C++ (WCOnlineSubsystem.cpp), left for a
  C++ build; build scripts (12/13 Ensure*) left BP_Ceremony/BP_CloudMist/BP_WindStreaks actors in the open editor
  level (deleted, map not saved); money and Tower clean % use "." grouping in a Turkish-language editor.
- The developer's save was restored afterwards; PIE settings back to Standalone 1 player; editor language back to tr.

## 2026-12-20 — A6: every sound made for a relaxing game (developer: "think like a sound artist: would I enjoy these while playing to relax?")
- Brief, now at the top of `Tools/audio/make_sfx.py`: warm and rounded, nothing sustained above ~5 kHz, no buzzers or
  growls, consonant (pentatonic) notes, soft attacks.
- Measured all 11 sounds (spectral centroid, share above 6 kHz, 20-80 Hz envelope roughness) and remade the harsh ones:
  S_Scrub (loops while cleaning: centroid 7.3 kHz -> 1.6 kHz, >6 kHz 45 % -> 2 %, no squeaks), S_GondolaMotor (12 Hz
  rattle gone: roughness 0.58 -> 0.03, smooth hum + slow wobble), S_GondolaStop (padded thud + wooden knock, no
  clank), S_Locked (square-wave boops -> two marimba notes G4 -> D4), S_WindGust (no whistle, broad whoosh), S_Find
  (pentatonic harp-like run, hiss -> almost none). Kept: S_ZoneClear, S_Note, S_Buy, S_UIClick, the new S_RopeCreak.
- Mix (WBP_HUD): gust 0.8 -> 0.6, locked 0.8 -> 0.6, buy 0.7 -> 0.55. Listening tour sent to the developer.

## 2026-12-20 — A5: rope sound fixed (developer: "sounds like a zombie growl, it disturbs instead of relaxing")
- S_RopeCreak was a low stick-slip creak through a 480 Hz wood resonator and fired on every fast swing, so all the way
  down a rappel. Now: a 0.45 s light zip (band-passed noise 1.2-6 kHz, nothing below 800 Hz) + a small two-tone
  carabiner clink, volume 0.35, only when your feet land on the glass, at most every 2.5-4 s (WBP_HUD.UpdateFeel).

## 2026-12-20 — D1: late-game money + zone hazards + security rescan — BUILT, partly AI-checked in PIE
- Decisions (docs/decisions.md, AI pending review). Money: tools unlock zone by zone (DT_Tools UnlockZone: large
  squeegee zone 2, double 4, brush 6) and two new tiers: Electric cleaner ($25,000, 110 cm roller, zone 8) and
  Foam-jet prototype ($70,000, 140 cm, zone 10). Meshes from `Tools/city/build_tools.py`, imported by the new
  `02h_tool_meshes.py` (the city .glb tiles are not needed). Shop: one row per DT_Tools row (04_state_hud re-orders the
  list), "unlocks in zone N", grouped prices, Buy buttons only enabled when the buy can go through, compact rows (panel
  870 px; it ran off a 720p screen). Server: ServerBuyTool also checks the zone.
- Hazards: gust push x1 at 15 m .. x2 at the roof (GustHighMult / GustHeightRamp, CheckWind); cloud mist inside the
  deck (13_cloud_mist.py: BP_CloudMist, a 2 m translucent sphere on the camera; SceneDepth ramp 18 -> 120 m, Mist* in
  DA_Tuning, spawned by WBP_HUD.EnsureMist).
- Big tools resting in front of the camera filled the view (foam-jet: the whole screen) -> they rest lower and a bit
  further out (ToolRestBigDrop 1.1 cm per cm of radius above 20).
- PIE: all zones finished with DebugFinishZone, fast lift to 1.14 km -> mist Amount 1.0, tower and gondola fade with
  distance (outside shot); shop shows the 7 tools with their zones; bought Electric cleaner (ToolIndex 5, radius 55,
  scale 1.1) and Foam-jet (6, radius 70, scale 1.4). NOT yet seen in PIE: the lower rest pose, the enabled/disabled Buy
  buttons, the stronger high gusts (left for the play-through).
- trufflehog 3.100.2 over the whole history: 0 verified secrets, 2 unverified matches that are not secrets (EOS
  SandboxId, an example GUID in VibeUE's docs) -> docs/security.md.

## 2026-12-20 — C1: the Grand Opening on the roof (roadmap 1.5 "opening moment") — BUILT + AI-checked in PIE (screenshots)
- `12_ceremony.py`: BP_Ceremony (local, one per screen, spawned by WBP_HUD.EnsureCeremony) parks at the top of the
  gondola's run and reads the replicated GameState.OpenedAt (04b_glass: 0 not yet, server time of the opening, -1 opened
  in an earlier session, set by LoadGame from the saved bOpened). Before: red "GRAND OPENING / SKYLINE TOWER" banner on
  the facade above the cradle and a blue ribbon with a bow across the glass. Opening: the ribbon halves swing down, 48
  party lights along the roof edge come on, 320 confetti cards fall for 45 s (M_Confetti: unlit, party palette per
  instance, GPU fall + flutter), every player's view cuts to an outside shot (ShowCam) for 8 s and blends back.
- CheckOpening stamps OpenedAt; the team notice is shorter ("SKYLINE TOWER IS OPEN! Your crew cleaned N m2 of glass.").
  The goal line says "Skyline Tower is open! Free play" once OpenedAt != 0.
- UI fixes found on the way: the notice line (one 1000 px line) ran off both screen edges -> wraps in a 780 px column
  that clears the info panel, note card moved below it (y 232); the step line wrapped into the key help line -> bar
  1360 px wide and shorter step texts.
- Test helper: `ke * DebugFastLift` on BP_Gondola (lift 50x faster this session; 11_gondola_sway.py). Checked: all
  zones finished with DebugFinishZone, fast lift to the top -> OpenedAt set, NoteKind 2, M_Opening (music stage 3),
  ribbon roll -78, lights and confetti visible, outside shot then back to the player's eyes. Save restored afterwards.

## 2026-12-20 — G4: gondola sway (visual only) — BUILT + AI-checked in 2-player PIE
- `11_gondola_sway.py`: BP_Gondola.SwayPivot (on the Root, identity) now carries what you see: Body, BtnUp, BtnDown,
  Screen, their labels, NamePlate. The hidden collision (Floor, walls, Console), HoistCable and BoardPoint stay on the
  Root, so the floor players stand on never tilts (decision: sway only on the visual mesh).
- UpdateSway (every machine, every frame, from replicated values only): idle drift SwayIdleDeg 0.35, a lagging pitch
  kick when the lift starts / stops (SwayLiftDeg 1.2, SwayLiftLag 1.5), roll towards GustDir during a gust
  (SwayGustDeg 1.8, fades 1.5 s after). Rotates about the cable's lifting eye. Numbers in DA_Tuning ("Gondola").
- 2-player PIE: host and client read the same roll / pitch within 0.01 deg at idle, while lifting, riding down and
  after stopping. 04_state_hud keeps the UpdateSway hook in the tick when it is re-run.

## 2026-12-20 — A4: rope creak, button click, purchase ding, music above the clouds — BUILT + AI-checked in PIE
- `make_sfx.py`: S_RopeCreak (stick-slip clicks through a two-pole wood resonator), S_UIClick (60 ms tick), S_Buy (two
  coins + ding). WBP_HUD.UpdateFeel (08_goal_hud.py, every 0.25 s with the other HUD updates, local only): creak when
  your rope lands on the glass or swings faster than CreakSpeed 300 cm/s (1.2-2.5 s cool-down, pitch 0.85-1.15); ding
  when your tool / trolley / winch / push levels or the team lift level go up. Every styled button (ui_step2) has
  S_UIClick as its pressed sound (checked on Btn_Host, Btn_Close, Btn_Resume).
- Roadmap 4.2 as written: M_High (ACE-Step, same key as M_Work, loops). UpdateMusic cross-fades (MusicFade 3 s) the
  work loop to M_High above MusicHighZ 700 m (cloud base) and back below 650 m. PIE: stage 2 M_Work -> threshold
  lowered under the player -> stage 4 M_High playing -> threshold back -> stage 2 M_Work; no runtime errors.
- Editor crashed twice running ui_step2 after 08_goal_hud in one session: ui_step2 re-imported the Lilita One
  composite font while it was loaded (dangling font faces: a thumbnail paint, then "Cast of K2Node_CallFunction to
  FontFaceInterface failed"). ui_step2 now leaves the font alone when it is already set up.
- 09_audio: ffmpeg runs with -nostdin in its own hidden console (from the editor it sometimes died with 0xC000013A).
- Creak and purchase sounds are compiled and run without errors but were not triggered yet (next: the play-through).

## 2026-12-20 — A3: music (roadmap 4.2, ACE-Step 1.5) — BUILT + AI-checked in PIE (nobody has listened yet)
- Three instrumental tracks from `Tools/audio/make_music.py` (fixed seeds, bpm and key; ACE-Step's language model off):
  M_Theme 85 s (plays once at the start), M_Work 115 s (loops after the theme), M_Opening 43 s (the Grand Opening:
  the work loop fades out over 2 s). WBP_HUD.UpdateMusic / UpdateNote (08_goal_hud.py), MusicVolume 0.35.
  Not what 4.2 first said (street-level loop that "opens up above the clouds"): there is no height-based music yet.
- `09_audio.py` cuts the ~5 s of silence ACE-Step leaves at the end of a track and fades 30 ms in / 1.5 s out, so
  the M_Work loop and the theme -> work hand-over have no gap or click.
- PIE (standalone): stage 1, M_Theme playing at 0.35; the test stopped the theme and the next tick switched to stage 2,
  M_Work playing and looping. The opening path (stage 3) is compiled but was not triggered in PIE.
- Generating on this PC (RTX 4070 laptop, 8 GB): only with the Unreal editor closed (the model needs ~4.7 GB), and
  with the VAE decode on the GPU: on the CPU (ACESTEP_VAE_ON_CPU) a 120 s track did not finish in 20 minutes; on the
  GPU all three took 35 s. Launcher: `Saved/claude/run_acestep_api.bat` (machine-local, model in D:\AI\ACE-Step-1.5).
  The FLAC sources stay in `Saved/music` (git-ignored); the imported WAV assets are in the repo.

## 2026-12-20 — R1: LICENSES.md (0.5) + release security scan (Phase 5) — DONE
- `LICENSES.md`: what ships (ithappy City Characters, Lilita One OFL, UE / EOS), what is ours (textures, mystery
  drawings, sound, music, UI art, meshes, texts) and tools only (VibeUE MIT editor-only, ACE-Step MIT, Blender,
  OpenSCAD, Python libs, gitleaks, semgrep). **Open: VERIFY the ithappy pack's licence covers an Unreal game and a
  commercial release** (it came through the team's Unity repo); nothing marked VERIFY may ship.
- gitleaks 8.30.1 (winget) over 105 commits: 1 finding, the Android File Server SecurityToken in DefaultEngine.ini
  (editor-generated LAN token, not shipped): accepted in `.gitleaksignore`, rescan clean. The EOS secret
  (Config/UserEngine.ini) was never committed. semgrep (p/default, metrics off): 12 findings, all in dev tools
  (exec in the job runner, globals in test scripts, http to 127.0.0.1); none in Source/. Report: `docs/security.md`.

## 2026-12-20 — P2: panel CPU measured (roadmap 2.2) — MEASURED in PIE, one change
- Server side, Blueprint, timed from Python around single calls (median of 5; RTX 4070 laptop, editor + PIE running):
  ApplyStroke sponge 20 cm 0.40 ms, squeegee 80 cm 1.33 ms; SyncFromServer (whole pane, 3000 cells) 7.55 ms;
  BP_GlassManager UpdateWindow 0.02 ms, CountDone 0.07 ms, ApplyCap 0.01 ms with 24 active panes (both loops scale
  with the active panes: ~600 in the full streaming window -> ~2 ms at 2 Hz, fine). Editor+PIE frame 33 ms median.
- Reading: 8 players scrubbing with squeegees at 20 batches/s = ~210 ms of ApplyStroke per second on the host
  (~3.5 ms per frame at 60 fps) plus the same replay on each client for the others' strokes: heavy for Blueprint but
  inside budget; a C++ ApplyStroke would be the fix if 8-player tests show it (rule: C++ only for EOS, so only with
  the developer's yes). The one real hitch was restoring saved panes at 2 per frame (15 ms frames while a save loads):
  `SyncPerFrame` 2 -> 1 (04b_glass.py).

## 2026-12-20 — A2: wind gust streaks (roadmap Phase 4, "Niagara wind") — BUILT + AI-checked in PIE (screenshots)
- Not Niagara: this project has no engine NiagaraToolsets and VibeUE's Niagara services only tune existing systems,
  so a system cannot be built from scripts. `10_wind_fx.py` instead: M_WindStreak (unlit translucent; the sliding is
  World Position Offset on the GPU, per-instance phase from PerInstanceRandom; GustAmount / GustDir / Travel /
  StreakOpacity parameters) + BP_WindStreaks (local only, 120 thin planes in an instanced mesh in front of the camera;
  Tick follows the camera and eases GustAmount from the replicated GustStartAt / GustEndAt / GustDir, so everyone
  sees the same gust). WBP_HUD.EnsureWind spawns one per player screen.
- Checked with timed HighResShot during gusts: first nothing (3 cm streaks vanish at range), then a single line: a pure
  MakeRandomStream node is rebuilt on every read, so all "FromStream" randoms were equal and all 120 streaks sat on one
  spot; plain RandomFloatInRange fixed it. Final shot: streaks across the whole view, sliding to the gust side.

## 2026-12-20 — A1: sound effects (roadmap Phase 4) — BUILT + AI-checked in PIE (by state, not by ear)
- Kenney's CC0 packs refuse scripted downloads (download-link answers 403 without a browser session), so the sounds
  are synthesised: `Tools/audio/make_sfx.py` (numpy) -> 8 WAVs in `Tools/audio/out/`, ours, no licence questions.
  S_Scrub (loop), S_GondolaMotor (loop), S_GondolaStop, S_ZoneClear, S_Note, S_Find, S_WindGust, S_Locked.
- `09_audio.py` imports them to /Game/WindowCleaning/Audio, marks the loops, makes SA_World (full volume within
  15 m, silent at 75 m). Run it before 04_state_hud / 08_goal_hud (both skip their sound parts without the assets).
- BP_Gondola (`04_state_hud.py`): MotorAudio + UpdateMotor from the replicated LiftVel, so every player hears it:
  loop while moving, pitch 0.75-1.25 with speed, S_GondolaStop clunk on stop. Sound and attenuation are also set in
  code before Play: the placed gondola kept an empty Sound override (same trap as HoistCable).
- WBP_HUD (`08_goal_hud.py`): note card sound by GameState.NoteKind (0 zone / 2 opening -> fanfare, 1 find ->
  sparkle; set in 04b_glass Advance / CheckFind / CheckOpening); UpdateSounds: S_Scrub loop paused unless the owning
  cleaner scrubs with the tool on the glass, S_WindGust when GustStartAt passes (server clock), S_Locked with the
  "gondola is locked" notice. Only your own scrubbing is heard (other players' scrub: later, from the stroke multicast).
- Checked: lift up -> MotorAudio playing, pitch 1.25, stops when the lift stops; a 2D sound plays in PIE. Nobody has
  listened yet: volumes / taste need the developer's ears.

## 2026-12-20 — M3: finds log, "Mysteries found: N / 7" (roadmap 3.4) — BUILT + AI-tested in 2-player PIE
- `04b_glass.py`: LoadMystery (DT_Mystery -> MysPanel / MysTitle, GameState.FoundTotal); CheckFind runs from CountDone
  for every newly finished pane: a mystery pane not found yet joins GameState.FoundList (replicated, and saved: it is
  in GS_SAVE) and puts "Found on the inside of the glass - N / 7" + its title on every HUD's note card.
- `08_goal_hud.py`: FindsText, a fifth info line "Mysteries found: N / 7" (hidden when DT_Mystery is empty); the info
  box grew to 236 px (`ui_step2.py` knows the new line too).
- Checked (ListenServer, 2 players): pane 4 cleaned on the host -> FoundList [0] on host and client, card + "1 / 7" on
  both HUDs; stopped and restarted: [0] restored on both, no old card replayed. The player's save was backed up and
  restored. The finds list is the count + the card; a browsable list of titles is left for the pause menu.

## 2026-12-20 — M2: mystery windows, Victor's dust drawings behind the dirt (roadmap 3.3) — BUILT + AI-checked in PIE
- `Tools/textures/make_mystery.py` -> `T_MysteryAtlas.png` (2048 x 1024, 4 x 2 cells, sRGB + alpha): a child's tower
  drawing "OPENING SOON!", a crossed-out fish "NO FISH", tally marks, a hand print, a girl with a blue ribbon,
  "I'M SORRY", "SOON" + heart. Own single-stroke finger alphabet, dusty broken strokes, squeezed 1 / 1.2 for the pane.
- `00_mystery_data.py`: FMysteryRow (PanelIndex, Image, Title) + DT_Mystery, 7 panes from zone 1 to the roof
  (zone 1: pane 4 = Front face, col 4, beside the parked gondola; col 3 is hidden behind it).
- `02_material.py` (M_Glass): `MysteryIdx` (-1 none) picks the atlas cell (Custom node), drawn on the inside of the
  glass under the dirt (so cleaning reveals it, a faint hint shows through gaps), `MysteryGlow` keeps it readable in
  dark zones, `MysteryFlipU` spare (not needed: text reads right from outside).
- `03_panel.py`: PanelIndex replicates (RepNotify) so clients know which pane they hold; `ApplyMystery` looks the
  pane up in DT_Mystery and sets MysteryIdx on its MID; called from InitPanel, OnRep_PanelIndex and the manager's
  SpawnRow (04b_glass.py, the index is set after the spawn). Same pane = same drawing on every machine, again after
  streaming out and back.
- Checked in PIE: pane 4 MysteryIdx 0, others -1; after a real swipe the pane is clean and the drawing reads well
  ("OPENING SOON!" left to right from outside). Not checked: a client (the index now replicates; same lookup).
- Two lessons: (1) a zero-length test stroke (From == To) cleans the grid but paints nothing on the mask, because the
  mask is stamped along the stroke: `Tools/agent/pie_kit.py` clean_panes now swipes. Earlier "clean" checks by
  number were right, their pictures would not have been. (2) Deleting DT_Mystery to refill it broke BP_GlassPanel's
  Get Data Table Row (reference cleared) and PIE asked to play with compile errors: refill tables in place instead.

## 2026-12-20 — M1: story bible + owner's notes per zone + note card (roadmap 3.1, 3.2) — BUILT + AI-checked in PIE
- `docs/story.md` (AI, pending review): Victor Lund built the tower, the opening was called off the night before,
  his daughter June (now the owner) hires the crew; her notes are the chapters; the writing on the glass (3.3) is
  Victor, who never left; the roof reveal is the opening. Warm, a little funny (he hates fish), not horror.
- `00_zone_data.py`: 14 notes, written into DT_Zones only while its Note column is empty (numbers kept as they are).
- `04b_glass.py`: GameState NoteTitle / NoteText / NoteSerial (replicated). Advance sets them from the zone's note
  (the bonus notice no longer carries the note); CheckOpening sets the finale (`FinaleText`, editable on the manager).
- `08_goal_hud.py`: note card under the notice line, shown `NoteSeconds` (18) on every HUD when NoteSerial changes;
  a late joiner does not get an old note (SeenNote syncs on the first update).
- Checked in PIE (one player): DebugFinishZone -> "A note from the owner - zone 1 clean" + June's first note on the
  card, bonus line above it, zone 2 / 14. First try overlapped the notice line: card moved down. The player's
  save was backed up before and restored after. Not checked: a client (same replicated path as the goal line).

## 2026-12-20 — G2: hoist cable to the roof, clearer gondola hint, VSM banner hidden — BUILT + AI-checked in PIE
- Developer play-test questions: (1) the gondola does not move sideways: by design (decisions 2026-11-03: vertical lift
  + shop; sideways is the rope's job, A/D slides the hook along the roof rail around the tower). The HUD said
  "A/D: sideways", which read as the gondola: now "A/D: slide along the rail", and the gondola step line says
  "lift only goes up / down". (2) Nothing held the gondola up: `04_state_hud.py` adds `HoistCable` (engine
  cylinder, 8 cm, M_Metal, no shadow, no collision) from the yoke's lifting eye (`CableBaseZ` 427) to `CableTopZ`
  (191380 = roof, 06_level `top`); `UpdateCable` stretches it every frame and in the construction script. The mesh
  and material are also set in code: the gondola placed in L_P0_Facade kept an empty mesh override from before the
  component existed. (3) The yellow "[VSM] Non-Nanite Marking Job Queue overflow" editor banner covered the HUD:
  `r.Shadow.Virtual.AllowScreenOverflowMessages=0` in DefaultEngine.ini [SystemSettings]. The cause (many non-Nanite
  shadow casters) is still there: a perf item for roadmap 2.2.
- Checked in PIE: cable mesh Cylinder / M_Metal, length 1909 m, visible above the gondola from the street; HUD without
  the banner. A 3.5 cm first try was sub-pixel from 25 m, hence 8 cm.
- Lesson: do not switch git branches while the editor is open: it keeps some .uasset files locked ("unable to unlink")
  and the switch half-fails. Merge with `git update-ref` / `git reset --soft` instead, or close the editor first.
- Only the rope-anchor / rail / gondola part of `04_state_hud.py` was run (the file up to BP_CleaningGameState).

## 2026-12-20 — G1: start-of-game guidance (welcome card + step line) — BUILT + AI-checked in PIE
- Developer play-test: gondola stops at floor 1 (zone lock works), but nothing told the player what to do, and the
  top-left zone line sat under the editor's yellow "[VSM] ... Job Queue overflow" debug message (editor-only on-screen
  message, not our HUD; not shown in a packaged build; hide it in the editor with `DisableAllScreenMessages`).
- `08_goal_hud.py` (WBP_HUD): welcome card in the centre (title, two-line story hook, the zone rule, first step),
  shown for `WelcomeSeconds` (16, editable) or until the player is on the gondola; a step line above the key help
  that follows the character: on foot -> walk to the gondola and press E; on the gondola -> hold E on UP / E
  elsewhere for the rope; on the rope -> hold left mouse on the glass, W/S, A/D. Local only (owning pawn), no network.
  Gondola is checked before on-foot (SpawnInGondola leaves bOnFoot set). Step text wraps inside its bar.
- Checked in PIE (screenshots): card + "walk" line at start; card gone and the gondola line shown after
  SpawnInGondola. The rope line was not seen on screen (same SelectString branch).

## 2026-12-19 — F2: restored panes no longer trip the runaway-loop guard; unknown upgrade row no longer loops — FIXED + AI-tested in PIE
- Found while testing the save: loading a tower with 25 touched panes stopped PIE's scripts with "Infinite loop
  detected ... BP_GlassPanel" (log: runaway loop over 1,000,000 iterations in `SyncFromServer`). Every restored pane
  rebuilt its mask inside the same script call as the manager's spawn, and the iterations add up. This was already
  latent before saving: coming back to a fully cleaned floor restores 24 panes at once.
  Fix (`04b_glass.py`): SpawnRow queues restored panes (`SyncQueue`) and the manager's Tick rebuilds `SyncPerFrame`
  (2) per frame (`PopSync`); LoadGame recounts zones over the saved panes only (was all 16,896). Clients were never
  affected (each pane syncs in its own OnRep). Checked: the same save loads, 23 full + 2 partial panes come back
  right, queue empty within a second, no runaway warning.
- 2.3 (`05_character.py`): `ServerBuyUpgrade` only accepts Trolley / Winch / Push / Lift; the last branch no longer
  leads back into the pay chain. Checked: "Bogus" -> money unchanged, nothing set; "Trolley" -> -$300, level 1.
- The rebuild prints two "success=False" lines half-way (the EventGraph is cleared while FlushStroke still calls
  ServerStroke); the final compile is clean. Harmless, expected on every re-run of 05_character.

## 2026-12-19 — N1: cleaning strokes batched (20 / s instead of every frame) — BUILT + AI-tested in 2-player PIE
- `05_character.py`: the owner still predicts every frame, but `ServerStroke` (reliable) now goes out at most every
  `StrokeSendInterval` (DA_Tuning, Network, 0.05 s) as one swept stroke over the batch's chord, plus when the panel
  changes, scrubbing stops or the tool leaves the glass (`FlushStroke`). Amount = CleanPower x min(1, chord / tool
  diameter), the same rule as per frame. Before: one reliable RPC per frame per scrubbing player, each multicast again
  (8 players at 60 fps ~ 480 / s); now at most 20 per player. The host batches too (it does not predict; ~50 ms delay).
- First full run of `00_tuning` + `05_character` + `05b_shop_ui` on this PC: 49 graphs, no errors, `rpc flags ok 15`;
  WBP_Shop, WBP_HUD, BP_CleanerPC, BP_GlassManager recompile clean. Backup of the old BP_CleanerCharacter.uasset in
  `Saved/claude/backup/`. One warning that came with the script as it was: `IsBoneHiddenByName` pruned (UpdateAvatar).
- AI test (2-player PIE, scripted input on the CLIENT: IA_Clean held + IA_Look swinging for 6 s, from the gondola):
  two panes partly cleaned, CleanSum server 67.0 / 43.2 = client 67.0 / 43.2, money identical on both. The RPC rate
  itself was not measured (it follows from the code: one send per 0.05 s).
- Test kit note: input can be injected from Python with `EnhancedInputLocalPlayerSubsystem.inject_input_vector_for_action`
  every tick from a slate post-tick callback (find the subsystem with `unreal.ObjectIterator`, match `get_world()`).

## 2026-12-19 — Z3: saving + the Grand Opening finale — BUILT + AI-tested in PIE (2 players for saving)
- All in `04b_glass.py` (BP_GlassManager, server) + new `BP_TowerSave` (SaveGame), slot "Tower" (host's
  `Saved/SaveGames/Tower.sav`, ~90 kB after one floor; grows ~3 kB per touched pane).
- Saved: Money, TotalCleanedM2, LiftLvl, PaidSections, SectionDone (GameState); CurZone, bOpened, PaneDone, the
  cleaned-pane pool (SaveIndex / SaveDone / SavePool, live panes stashed first) and every player's tool / Trolley /
  Winch / Push levels by player name. When: every 60 s, right after a zone is finished, at the Grand Opening, and at
  the host's EndPlay (leave to menu, quit, PIE stop). Nothing is written before anything was earned or cleaned.
- Loaded once at BeginPlay after LoadZones; zone counts are recounted from PaneDone, so a changed DT_Zones keeps the
  save usable; the lift level is re-applied to the gondola. `RestorePlayers` (2 Hz) gives a player their saved
  loadout the first time they appear, then keeps their record current (PlayerStates are already gone at EndPlay).
- Console: `ke * WipeSave` deletes the save and stops saving for this session (start over next time);
  `ke * DebugFinishZone` counts the current zone as done (tests).
- Finale (1.5): every zone done -> "The whole tower is clean! Ride to the roof ..." and the lift cap is the real top;
  the gondola at the top -> `CheckOpening`: "THE GRAND OPENING! Skyline Tower is open ... N m2 of glass cleaned.",
  bOpened saved, free play goes on. AI test: `DebugFinishZone` x14 -> "The whole tower is clean!", lift cap 1907 m,
  gondola held UP (about 9 minutes) -> at 1907 m the Grand Opening notice appeared. (The real save was backed up
  before and put back after.)
- AI test (2-player PIE): cleaned 23 panes + bought a squeegee -> stop -> `Tower.sav` written -> new PIE session:
  Money 440, zone 2, 23 panes clean (fraction 1.0, pane 24 at 0), on host and client. Player loadout: recorded
  (PTool 1 for the buyer) but the restore itself cannot be shown in PIE, where player names change every session
  (261, 263, 265 ...); in a real game the name is the PC / account name. Finale: see the line below.
- Known: one save per PC (the host's); a client's purchases are saved on the host. PIE runs leave names in the save.
## 2026-12-19 — Z2: zone lights, "locked" notice, zone table v2, economy pass — BUILT + AI-tested in PIE (values); lights NOT judged by eye
- Build order: `02_material` -> `02b_environment` (only its M_Building part was run here: header + the materials
  section up to `m_ground`) -> `04b_glass`. Data edits were applied to the assets by hand-run Python (below).
- Zone lights (1.4): `interior.py zone_light(mat, inner, wp)` -> (shown, glow). Behind every tower window: dimmed to
  `LitDark` (0.32) above `MPC_Stylize.LitZ`, full brightness + warm emissive `LitGlow` (0.9) below it. Used by M_Glass
  (glow through the clean part of the pane only) and M_Building (after the distance fade, behind UseInterior, so only
  our tower; `stylize(..., extra_emissive=)`). The manager publishes `GameState.LitZ` (replicated) = top of the last
  finished zone and every machine copies it into the collection in `ApplyCap`. The tower starts dark and lights up
  from the street. Knobs: MPC_Stylize LitDark / LitGlow.
  Checked: both materials compile; in PIE after zone 1 GameState.LitZ = 820 and the collection reads 820. One editor
  view with LitZ 2440 showed bright floors 1-7 and darker floors above; the matching dark frame could not be captured
  (editor window minimised, viewport not redrawn), so brightness / colour still need a human look.
- "Locked" notice (rest of 1.2): `NagLocked` (server, 2 Hz): UP held at the cap of a locked zone -> team notice "The
  gondola is locked above zone N: clean X more windows here first", at most every 5 s. The last zone's completion says
  "The whole tower is clean! Ride to the roof ...". Checked in PIE.
- Zone table v2 (`DT_Zones` refilled): 14 zones of 1 / 2 / 3 / 5 / 8 / 12 / 20 / 32 / 48 / 64 / 96 / 128 / 144 / 141
  floors, bonus $150 .. $25,000. Zone 1 = one floor, 21 of 24 windows (the 3-floor first zone was about an hour solo).
- Economy (`DA_Tuning`, `DT_Tools` edited + script defaults): PricePerM2 25 -> 4, SectionBonus 500 -> 120; Double
  squeegee Radius 25 -> 35, Rotating brush 30 -> 45 (the Double had the Large's width and a blade already cleans in
  one pass, so it cleaned no faster). At $4 / m2 a floor pays $612; one player's full kit ($32,000) lasts to about
  zone 7-8. Checked in PIE: zone 1 = 21 panes x 7.5 m2 x $4 + $150 = $780.
- Not done: tool tiers beyond the brush (money has no use again once everything is bought), finale, saving.

## 2026-12-19 — Z1: zones lock the tower (goal: the Grand Opening) — BUILT + AI-tested in 2-player PIE (developer to play-test)
- Design: docs/decisions.md 2026-12-19. The tower is cleaned zone by zone; the gondola and the glass stop at the top
  of the zone being worked until enough of its windows are clean.
- Build order for this step: `00_zone_data` -> `04b_glass` -> `08_goal_hud` (after `07_menu`; it styles its own line,
  `Tools/ui/ui_step2.py` knows it too). Nothing in the character, 03_panel, 04_state_hud or 07_menu changed.
- `00_zone_data.py`: `FZoneRow` (Floors, Share, Bonus, Note) + `DT_Zones`, 12 zones of 3 / 5 / 8 / 12 / 20 / 32 / 48 /
  64 / 96 / 128 / 144 / 144 floors, Share 0.85, bonus $300 .. $25,000. Provisional (AI, pending review): edit the
  table. The last row always runs to the roof.
- `04b_glass.py`, BP_GlassManager (it already owns every pane's lifetime): `LoadZones` (table -> ZoneLast / ZoneNeed /
  ZoneTotal / ZoneBonus / ZoneNote), `CountDone` (server, 2 Hz: panes that just became bCompleted, remembered in
  PaneDone[PanelIndex] so a pane streamed out and back is not counted twice), `Advance` (zone done: bonus to the pool,
  team notice "Zone N is clean!", next zone), `Publish` (goal state onto the GameState, replicated: GoalZone / GoalZones /
  GoalDone / GoalNeed / GoalTotal / LiftCap), `ApplyCap` (every machine copies LiftCap onto its gondola's MaxOffset).
  `UpdateWindow` never spawns rows above the zone being worked (HiCap), so locked glass does not exist.
- `08_goal_hud.py`: WBP_HUD gets a fourth info line `GoalText` ("Zone 2 / 12:  41 / 103 windows") from `UpdateGoal`,
  refreshed 4 Hz by the widget's own timer; reads only the replicated GameState values.
- AI test, PIE listen server + 1 client, values read on both worlds: start "Zone 1 / 12: 0 / 62 windows", LiftCap 1360,
  only rows 0-2 exist; lift held UP stops at 1350 (one frame step under the cap; the test ran at 3 fps unfocused).
  61 panes cleaned through the character's real ServerStroke -> "61 / 62", still locked. 62nd pane -> zone 2 on both
  ("Zone 2 / 12: 0 / 103 windows"), +$300 bonus, notice on the GameState, LiftCap 2710, the held lift rises to 2707 and
  stops, rows 0-7 exist. Not tested by hand; not tested: late join, 3+ players, the last zone / roof.
- Not in this step: "Zone locked" notice when R is held at the cap (the goal line shows what is missing), zone lights
  (1.4), finale (1.5), saving (1.6): zone progress is lost when the session ends.
- Seen in the test: one 3-floor zone pays about $13,500 at $25 / m2, more than every tool for one player. The
  economy question in docs/roadmap.md Phase 1 is real.

## 2026-12-19 — P0.3: character script runs on a fresh clone; build scripts work in a non-English editor — DONE (not run: 05_character itself)
- `05_character.py` read three clip speeds from the git-ignored `Tools/character/out/looks.json`. They are now mirrored
  in the tracked `Tools/character/clip_speeds.json` (Run_F_H 272.2, Walk_F_H 157.3, Walk_L_H 80.8, read back from the
  existing Blueprint's graph); the script uses looks.json when it is there and refreshes the mirror, else the mirror.
- `bpkit.py` switches the editor to English for the session (not saved): node spawner keys such as
  "SPAWN K2Node_GetArrayItem|Get (a copy)" and titles such as "Executes On Server" are display names and were not
  found with the editor in Turkish (04b_glass failed on its first array node). Restart the editor to get the old
  language back, or `unreal.InternationalizationLibrary.set_current_language("tr", False)`.
- Editor access without a shell on the PC (this session): `Saved/claude/watch.py`, started once from the editor
  console, runs `Saved/claude/job.py` when one appears and writes its prints to `Saved/claude/out.txt`.

## 2026-12-19 — P0.2: fresh clone opens and builds on a second PC (UE 5.8.4) — DONE
- Clone at `D:\DGD727\WindowCleaning` (GitHub Desktop, Git LFS initialised), UE 5.8.4 installed next to 5.9 from the
  Epic Games Launcher (`D:\UE_5.8`). Opening the project built the game module + the vendored VibeUE from source
  (about 2.5 minutes) and the editor came up on L_P0_Facade.
- Checked in the editor console (read-only): `WC_ROOT` = `D:/DGD727/WindowCleaning`, bpkit loads through it, VibeUE
  `BlueprintService` is there; BP_CleanerCharacter's EventGraph has 15 custom events, the 12 RPCs carry their
  replication flags (RefreshRemote / RefreshHUD / DebugFall are plain events, as intended).
- Not run on this PC: any full build script. `05_character` would stop at the missing `looks.json` after its first
  edits, so it must not be run on a clone without that file. No EOS credentials here (LAN mode).
- The team stays on 5.8: assets saved in 5.9 do not open in 5.8, and 5.8 / 5.9 builds cannot join each other.

## 2026-12-19 — P0.1: build scripts find the project folder themselves — BUILT (path lookup + bpkit load verified in the editor; no full script run yet)
- Every `Tools/build/*.py` that named `C:/Dev/Unreal/WindowCleaning` (17 files) now starts with
  `WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")` and builds its
  paths from it (bpkit / tuning / interior / stylize loads, city + character + texture + scad source folders).
  `Tools/ui/ui_step1.py` and `ui_step3.py` (were `C:/WC`) do the same. No logic changed.
- To check on any machine: editor open, `python -I Tools/run_build.py 00_tuning` -> "compiled".
- Found while reading, not fixed here: `Tools/character/out/looks.json` is git-ignored but `05_character.py` needs
  it (a fresh clone cannot rebuild the character); no save game exists; `ServerBuyUpgrade` loops on an unknown row
  name. All three are steps in docs/roadmap.md.
- CLAUDE.md "Paths & build" and docs/decisions.md updated (any plain-ASCII path); docs/roadmap.md added.

> Earlier note:
> **STOPPED HERE (2026-11-09):** W1 wind gusts + F1 fall / safety line / gondola rescue BUILT + AI-tested (single
> player). Next: rope tangling (T2), then a 2-player test of falls and gusts. R1 soft rope: developer to feel-test.
> **C++ was patched with Live Coding only: run the UBT build the next time the editor is closed**, otherwise the
> restarted editor loads the old DLL (list search / stale-session fixes gone). Then the falling chain (decisions.md
> 2026-11-09): wind gusts, rope tangling, backup safety line, gondola rescue. Online: two-PC join test still open. Open items: Steam session-ticket login for release,
> Dev sandbox in the portal, client credentials in packaged builds (UserEngine.ini is git-ignored).

## 2026-12-16 — O4: LAN fallback + facade map in the package — BUILT (host tested in the packaged build)
- Packaged build failed to open the game: `L_P0_Facade` was never cooked (only the default map was). Fix:
  `Config/DefaultGame.ini` `+MapsToCook` for L_MainMenu and L_P0_Facade.
- No EOS Client ID / Secret on a machine (UserEngine.ini missing) = no login, so Host / Join failed with
  "Not logged in". `UWCOnlineSubsystem` now falls back to LAN: `HostSession` without a login opens the map as a
  plain listen server (IpNetDriver, port 7777) and reports this PC's LAN IPv4 as the crew code; `JoinByCode` with an
  IPv4 address (optional :port) travels straight to it; `LeaveSession` just clears a LAN session. The login error
  text tells the player about LAN mode. Build.cs: + Sockets. With EOS credentials the flow is unchanged.
- Tested (packaged, one PC): Host -> facade as listen server, crew code shows the IP; Leave -> menu; Join with an
  IP -> "Joining...". Real two-PC LAN join still to test.

## 2026-12-15 — U1: cartoon UI skin + Windows package — BUILT (previews AI-checked; developer to play-test)
- New art in `/Game/WindowCleaning/UI/Art` (generated by `Tools/ui/make_art.py`, PNG sources in `Tools/ui/tex/`):
  glossy candy buttons (Orange/Teal/Red/Blue/Green x normal/hover/pressed, 9-slice Box), cream/sky/dark panels,
  text field, 1920x1080 menu background (city + our tower with gondola and cleaner), WINDOW CLEANING CO-OP logo.
- Font: Lilita One (SIL OFL, `Tools/ui/fonts/OFL.txt`) -> FontFace + `F_LilitaOne` (runtime cache) in `/Game/WindowCleaning/UI/Fonts`.
- `Tools/ui/ui_step2.py` restyles WBP_MainMenu (background, logo Image, panel moved right, "CREW LOBBY"),
  WBP_SessionRow, WBP_GameMenu ("PAUSED"), WBP_Shop, WBP_HUD (dark InfoBg Border behind InfoBox). Appearance and
  layout only: widget names, variables and graphs unchanged. Re-running 07_menu / 04_state_hud resets the look:
  run `Tools/ui/ui_step2.py` + `ui_step3.py` after them.
- Fab: "Modern Casual Ui Pack" (34IB Studio, free personal licence) was added to the Fab library, but could not be
  pulled into the project from this session (launcher/Fab popups not reachable, FabService: EOS_Auth_ExchangeCodeNotFound).
- This PC: the project folder is under `...\Masaüstü\...` -> MSVC C1083 on the PCH path. Fix used: junction
  `C:\WC` -> project folder; open/package `C:\WC\WindowCleaning.uproject`. Package output: GITHUB\Windows\.

## 2026-11-09 — W1: wind gusts — BUILT (AI-tested in PIE, single player)
- Build order now: 00_tuning, 04_state_hud (gust schedule on the GameState), 05_character, 05b_shop_ui, 07_menu.
- GameState (server): every `GustIntervalMin`..`Max` s (40-80) publishes replicated GustWarnAt / GustStartAt /
  GustEndAt (`GustWarnTime` 3 s warning, `GustDuration` 2 s) and GustDir (+-1, random side).
- Character `CheckWind` (owner, on the rope, above `GustMinHeight` 15 m, not fallen): HUD notice "WIND GUST! Keep
  your feet on the glass!" once per gust; while it blows `S_GustPush` (+-`GustAccel` 350) is added to the sideways
  acceleration in the rope substeps; more than `GustGrace` (0.35 s) off the glass during the gust -> StartFall.
- AI PIE test: feet on the glass -> notice, pushed ~1.3 m sideways, swung back, no fall. Pushed off with Space during
  a (lengthened) gust -> slipped, caught by the safety line 24 m lower.
- No wind sound / screen effect yet (no audio in the project); the warning is the HUD notice only.

## 2026-11-09 — F1: fall onto the safety line + gondola rescue — BUILT (AI-tested in PIE, single player)
- Design: docs/decisions.md 2026-11-09 (24 m catch, dangling player presses E, no money penalty; AI: the line hangs
  from a fixed height because the hooks ride the gondola).
- BP_CleanerCharacter: `bFallen` (RepNotify) + `FallZ` (replicated). `StartFall` (owner; wind will call it, test with
  `ke * DebugFall` in the PIE console): FallZ = hook height, RopeLength = distance + `FallDrop` (2400), Notify, then
  `ServerFall(Z)`. `RopeAnchor()` (pure) = the hook, or (hook x/y, FallZ) while fallen: UpdateRope and the cable use
  it; `FallPoint` (absolute scene component, moved every tick by `UpdateFallPoint` on every machine) is the cable's far
  end while fallen (`OnRep_bFallen` switches the cable end). While fallen: no winch, no cleaning, A/D slides the hook
  at `FallSideMult` (0.5) so you can get to the gondola's side; E boards within `RescueReach` (600) of the boarding
  spot instead of BoardDistance; boarding clears bFallen (owner + ServerBoard).
- AI PIE test: gondola 28 m up, on the rope, DebugFall -> dropped 24 m (z 2589 -> 186) and was caught; gondola lowered
  to 1.8 m from the player -> E -> on the gondola, bFallen false, cable back on the hook.
- Known: the descending gondola pushes the dangling player down a little (capsule collision). Not yet tested with 2
  players (remote rope end / FallPoint replication).

## 2026-11-09 — R1: smoother rope (soft rope physics, cable look, other players' ropes) — BUILT (compiles; developer to test)
- Developer: rope swing felt stiff / robotic, the rope and other players looked jumpy.
- UpdateRope: the rigid "snap the velocity onto the rope sphere" step is replaced by fixed substeps (`RopeSubstepHz`
  120, max 8 per frame) of gravity + A/D + a one-sided spring-damper along the rope (pulls only while longer than
  RopeLength: `RopeStiffness` 400, `RopeStretchDamping` 30 ~ critical, so no bounce), hard cap at
  `RopeMaxStretch` 40 cm. The movement component gets the frame's average velocity (still sweeps into the glass).
  Push-offs, landings back on the glass, winch and trolley moves now ease in through the rope's stretch.
- Cable: 24 segments, 12 iterations, substepped at 120 Hz, bending stiffness; length = max(distance, RopeLength) so a
  slack rope sags instead of always being a straight bar.
- Other players: rope start + bosun chair follow the mesh's network-smoothing offset (they sat on the raw capsule
  and jumped on every update while the body glided).
- All four numbers are in DA_Tuning (Rope category) for hands-on tuning.
- Tension is solved implicitly along the rope (vr' = (vr - hK*stretch) / (1 + hC + h^2K)): the first explicit
  version gained energy at long substeps (unfocused PIE runs at ~3 fps) and flung the body up on A/D.
- AI PIE test (menu -> Host -> board -> R up 12 m -> hold E onto the rope): rests at 0.3-3 cm stretch; D for 2 s
  moves ~6 m, max 20 cm slack, one damped pendulum swing after stopping; Space pushes ~3.4 m out and eases back.

## 2026-11-09 — O3 fixes found while testing in PIE — DONE (AI-tested)
- Developer could not get into the game after Host: the menu's UI-only input mode + cursor live on the game viewport
  and survived the travel. `BP_CleanerPC` BeginPlay now sets Game-only input and hides the cursor.
- Session list search failed (EOS_InvalidParameters: EOS rejects a search with no filter). Hosted sessions now carry
  GAME = "wc" and the list search filters on it.
- After a stopped PIE the EOS session stayed open and the next Host failed with invalid_state: HostSession and
  JoinFoundSession first leave/destroy any session the account still has (LeaveStaleThen).

## 2026-11-09 — O3: main menu + in-game menu — DONE (developer-tested on one PC; real join still needs a second PC)
- `Tools/build/07_menu.py` (run after 01_input, 04_state_hud, 06_level). `L_MainMenu` (empty map, World Settings game
  mode `BP_MenuGameMode`: no pawn, `BP_MenuPC` adds `WBP_MainMenu`, UI-only input) is now GameDefaultMap; the editor
  startup map stays L_P0_Facade.
- `WBP_MainMenu`: on Construct caches the online subsystem, binds OnLogin/OnHost/OnFind/OnJoin, leaves a stale
  session (a client kicked back to the menu), logs in (or lists sessions if already logged in). Host (HostSession
  L_P0_Facade, 8 players), join-code box (trimmed, upper-cased -> JoinByCode), session list of `WBP_SessionRow`
  ("CODE  n / 8 players" + Join -> JoinFoundSession), Refresh, Quit; a status line shows progress and errors.
- In game: `BP_CleanerPC` (now BP_CleanerGameMode's controller) opens `WBP_GameMenu` on `IA_Menu` (M; Escape too, but
  in PIE Esc stops PIE): crew code, Resume, Leave to main menu (LeaveSession + OpenLevel L_MainMenu). WBP_HUD shows
  "Crew code: XXXXXX" top right while in a session; help line mentions M.
- C++: OnFindComplete is now (bSuccess, Count, Error) - Blueprint custom events cannot take array params; rows come
  from the new BlueprintPure GetFoundSessions(); also IsInSession().
- Test: open L_MainMenu, Play (Standalone is closest to the real game; PIE works too) -> "Online..." -> Host -> lands
  on the facade with the code top right -> M -> Leave -> back on the menu. Joining still needs a second PC.

## 2026-11-08 — O1 + O2: EOS login (device id) + sessions with join codes — BUILT + AI-tested (login, host, find)
- Online = Epic Online Services only, game ships on Steam (docs/decisions.md). UE Online Services v2 +
  OnlineServicesEOSGS (EOS Connect, no Epic account); plugins OnlineServicesEOSGS, SocketSubsystemEOS, EOSShared,
  OnlineSubsystemUtils.
- Config/DefaultEngine.ini: OnlineServicesEngine, DefaultServices=Epic, [EOSSDK.Platform.WindowCleaning] Product /
  Sandbox (Live) / Deployment ids, GameNetDriver = NetDriverEOS (P2P) with IpNetDriver fallback. Client ID + Secret in
  Config/UserEngine.ini (git-ignored; a fresh clone needs it recreated; packaging will need them in the build).
- C++ `UWCOnlineSubsystem` (GameInstanceSubsystem, Source/WindowCleaning): Login() = EOS_Connect_CreateDeviceId
  (DuplicateNotAllowed = exists) -> IAuth::Login ExternalAuth DeviceIdAccessToken; BP: Login, GetLoginState,
  GetLocalUserId, OnLoginComplete. Tested: PIE -> logged in, product user id 00029d48..., Stomp messaging connected.
- Known: device id is per machine, so two windows on one PC are the same EOS user -> join tests need a second PC.
  Only the Live sandbox exists in the portal (Dev sandbox advisable before release testing).
- O2 sessions (BUILT, partly AI-tested): HostSession(MapPath, MaxPlayers) = public EOS session with a 6-character
  JOINCODE attribute (no 0/O/1/I/L), then OpenLevel ?listen on NetDriverEOS; FindSessions(Code) (empty = list, up to
  20) -> FWCSessionResult rows (code, players incl. host, max); JoinFoundSession(Index) / JoinByCode(Code) -> JoinSession
  -> GetResolvedConnectString ("EOS:<host product user id>") -> ClientTravel; LeaveSession(). Delegates OnHostComplete /
  OnFindComplete / OnJoinComplete. Test console commands (log in first if needed): wc.Login, wc.Host, wc.Find [CODE],
  wc.Join CODE, e.g. `UnrealEditor.exe WindowCleaning.uproject -game -log -ExecCmds="wc.Host"`.
  [OnlineServices] bUseBuildIdOverride / BuildIdOverride=1 (sessions only match the same build id; bump on net breaks).
  Tested (standalone -game): host logged in, session CS7MDZ created, map opened ?listen, EOS P2P listener bound; a
  second process (-nullrhi) found it by code. NOT tested: the actual join + travel (needs a second PC: same machine =
  same device id = same EOS user). Two full-render game processes on this PC crashed the renderer once (memory);
  use -nullrhi for the second one.
- Next (O3): Blueprint main menu (login on start, Host shows the code, Join box, session list), back-to-menu calls
  LeaveSession; then a two-PC join test.

## 2026-11-08 — C6: first-person body + tool in hand — BUILT (compiles; developer to test)
- `ABP_Cleaner` (`Tools/build/02g_anim.py`): 11 clip players -> Blend Poses by Int (ClipId, 0.15 s blends, replaces
  the old PlayAnimation switching) -> Two Bone IK RightHand (world effector HandLoc, stretch up to 1.25, pole = the
  animated elbow) -> Modify Bone RightHand rotation (world HandRot); IKAlpha gates both.
- BP_CleanerCharacter: the avatar is visible to its owner too; UpdateAvatar hides the owner's own Head bone (hat and
  hair go with it), puts the camera at the eyes (`CAM_WALK` (8,0,70) / `CAM_SIT` (-39,0,56)) and, owner only, sets
  IKAlpha 1 with the hand target = the equipped tool's DT_Tools Grip point (scaled) on the Tool holder, rotated with
  the tool (same palm frame as the remote tool attachment). Other players: IKAlpha 0, tool attached to the hand.
  Play rate is the mesh's GlobalAnimRateScale.
- On the rope the body moved back so the soles meet the glass (`MESH_SIT` X -40, chair + rope (-45,0,30); before,
  the feet were ~30 cm inside the glass).
- Developer test feedback, fixed (2026-11-08, compiles; to re-test):
  1. Body now turns with the look on the gondola / street (mesh yaw = -90 + look yaw, camera position turns too;
     walk clip directions are relative to the body). On the rope the seated body still faces the glass.
  2. Mesh tearing with the hand near the body: the IK target is kept `AvatarHandMin` 30 cm from the shoulder and
     `AvatarHandFwd` 15 cm in front of the body (DA_Tuning).
  3. Sponge held "like a cup": new DT_Tools `GripRot` column (tool rotation in the palm frame); the sponge has the
     palm flat on its back (Yaw -90, Roll 90), squeegees / brush stay in line with the forearm.
  4. Client sliding on ice: WalkMove puts the character back to Walking whenever it finds Flying (the default land
     mode, re-applied on a client restart, has no gravity and no braking).
  5. Look direction now shows on other players: ABP_Cleaner `HeadDelta` turns the Head bone (pitch, plus yaw while
     seated; `AvatarHeadPitchMax` / `AvatarHeadYawMax`), bodies turn with RepLook, and ServerPose also sends the tool
     rotation (`RepToolRot`): other players' tools follow RepToolLoc/Rot and their hand IK holds them (no more
     attaching the tool to the hand).
- Developer test feedback round 2, fixed (2026-11-08, compiles; to re-test):
  1. Heads snapped up / to the side ~1 s after the mouse stopped: replicated RepLook arrives as 0..360 (pitch -14 ->
     346) and the smoothing settles onto that value, which the head clamps turned into +50 / +70. Look pitch / yaw are
     NormalizeAxis'd before every clamp (UpdateAvatar).
  2. Hand broke when turning the head: the rest tool followed the camera only (looking right pulled it 31 cm from
     the shoulder into the face, looking up pushed it 75 cm away, looking left crossed the arm over the chest).
     UpdateTool now keeps the rest tool in the right arm's reach cone from the shoulder in the chest frame
     (`ToolRestYawMin/Max` -30/70, `ToolRestPitchMin/Max` -60/35, `ToolRestReachMin/Max` 32/45 cm, DA_Tuning) and
     clamps its rotation to the same cone. Scrubbing on the glass is unchanged (tool = crosshair hit, ArmReach).
  3. Seated upper body twists towards the look on the rope: ABP_Cleaner `SpineDelta` (Spine1, world yaw, before the
     hand IK) = look yaw x `AvatarTwistK` 0.5, max `AvatarTwistMax` 35; head yaw is the rest. `S_TorsoYaw` (chest
     frame) is shared by the head nod, the IK forward clamp and the tool reach cone.
- Developer test feedback round 3, fixed and AI-tested in 2-player PIE (2026-11-08; developer handed PIE over):
  1. Looking down showed the inside of the shirt collar: the first-person eye now turns about the Neck bone like a
     real head (`NECK_*` + `EYE_*` rotated by the look, measured with AnimPose); looking down carries it ~20 cm
     forward over the chest. Checked: -80 deg shows legs / belly / feet on the glass.
  2. Sponge held like a claw: new DT_Tools `HandOpen` column (sponge 1, others 0) -> ABP_Cleaner Layered Blend per
     Bone blends the right fingers to the Local Space Ref Pose (straight). Sponge `Grip` moved to (-11.8,-0.7,0.6) so
     the palm is centred on the sponge back (measured in PIE). Checked by screenshot: flat open hand on the sponge.
  3. Hand IK stuttering while walking / riding the gondola: (a) the hand target was world space, computed in the
     actor tick before movement / gondola base / network smoothing moved the body; now the character hands the pose
     over in the tool's own space (`HandToolLoc/Rot`, `ToolComp`) and ABP_Cleaner's BlueprintUpdateAnimation turns it
     into component space during the mesh tick; (b) the rest tool and the IK reach clamp hung from the animated
     shoulder socket, so the run bob shook them; both now use a fixed rest-pose shoulder (`SH_SIT`/`SH_WALK`, turned
     with the chest); (c) owner tool smoothing and the ServerPose tool transform are in actor space; (d) the mesh offset
     goes through `CacheInitialMeshOffset` (only the owner writes the mesh directly), so other players' network
     smoothing works. Tuning: `AvatarHandMin` 30 -> 20, `ToolRestReachMin/Max` 42 / 52 (sponge grip sits 12 cm behind
     the tool origin). Measured per frame (hand bone in tool space), 4 views (owner + remote, server + client):
     running 0.00 cm jitter (was up to 6.7 owner / 16 remote), gondola lift 7 m 0.00 cm.
  4. Client saw the host with the sponge at the chin and the arm folded (host looking up on the gondola): the rest
     tool followed the view up to 35 deg above the shoulder, and on this big-headed rig shoulder height is chin
     height. `ToolRestPitchMax` 35 -> 0: looking up keeps the level-view carry, only the head tilts (checked from the
     client's view at +30 / +60 deg). In first person the tool leaves the view when looking up.
  5. Client gondola stuttered (AI-measured): LiftZ reached the client only ~once a second (priority 1, starved by the
     replicated city traffic), the cradle stood still ~50 frames then jumped up to 60 cm. BP_Gondola: NetPriority 4,
     NetUpdateFrequency 30, MinNetUpdateFrequency 15; LiftVel + LiftStamp (server world time) replicated, the client
     predicts (moves at LiftVel, eases to LiftZ + LiftVel x age). Measured: client follows the server step for step,
     ~2.5 cm behind (was 100-300 cm).
  6. Tool cuff rings removed (cream wrist band of the unused glove meshes, left floating by the hand): build_tools.py
     -> 02c_city re-import -> 05_character (re-points the Tool_* meshes). Sponge is now 8 cm deep (bounds were the cuff).
  7. Gloves one flat red-orange: build_cleaners.py `orange_solid` recolour (every glove face on one atlas texel, no
     white finger tips) -> Blender -> 02f_characters (slow: ~11 s per old clip deleted) -> 02g_anim rebuilt against the
     re-imported clips. Checked by screenshot, owner and remote.
  - Test kit (scratchpad, not in the repo): Python slate-tick recorder + AddMovementInput / IA_Look injection /
    DoBoard / ServerLift / DoUnboard / HighResShot. PIE in the background needs the editor's
    bThrottleCPUWhenNotForeground off (restored afterwards).
  - 02g_anim: node objects are found by diffing before/after each add (deleted nodes linger under the graph and
    the old "newest index" lookup picked a stale BlendListByInt).

## 2026-11-07 — C4: cleaner characters (ithappy City Characters) — BUILT (compiles; developer to test with 2+ players)
- Source: the ithappy City Characters pack from the Tidy Pills repo (developer's call: same team licence), sparse clone at
  `C:\Dev\SourceArt\tidy-pills` (clone commands in the script docstring). Developer picked a company uniform look,
  outfits A (cleaner shirt), B (overall + lamp helmet), C (hi-vis vest), D (apron, female).
- `Tools/character/build_cleaners.py` (Blender 4.5 headless): 8 looks (one per hook number) merged into one skinned mesh
  each, recoloured to GondolaTeal / GondolaOrange by moving UVs on the pack's gradient atlas; rig converted to cm (no
  x100 Root in UE); 19 clips in place: pack Idle / Walk / Run / Jump / Fall / Climb, the same with the right arm holding
  the tool forward (`*_H`), plus authored `Sit_Rope` (bosun chair, feet to the glass, left hand on the rope) and
  `Sit_Scrub` (right arm circles). Render check: `Tools/character/out/preview.png`.
- `Tools/build/02f_characters.py` -> `/Game/WindowCleaning/Characters/Cleaner/`: SKEL_Cleaner, SK_Cleaner_0..7,
  A_Cleaner_<clip>, M_Cleaner (atlas through the stylize layer).
- BP_CleanerCharacter: placeholder Body cylinder removed; the Character `Mesh` is the avatar (owner never sees it).
  `UpdateAvatar` (every machine, Tick): look = SK_Cleaner_<HookIndex % 8> (matches the hook colour/number); clip =
  Idle_H / Walk_F/B/L/R_H by velocity on the gondola or street, Sit_Rope / Sit_Scrub on the rope (scrub when the
  replicated RepToolLoc moves faster than `AvatarScrubMin` 20 cm/s; walk above `AvatarWalkMin` 30 cm/s, both DA_Tuning).
  Other players' `Tool` holder is attached to the avatar's RightHand (palm frame measured from A_Cleaner_Idle_H) and
  each tool mesh is shifted by its new DT_Tools `Grip` column (glove centre on SM_Tool_*), so the tool sits in the hand.
- Follow-up (developer): faces are `Face_Usual` (open eyes, small smile; Face_Happy had closed crescent eyes). No glove on
  the tools at all any more, first person included (`build_tools.py` exports it apart as `SM_Tool_*_Glove`, unused).
  Hold pose is a relaxed carry (elbow bent, tool at waist height; also in Sit_Rope); only Sit_Scrub reaches to the
  glass. Hand frame is bone-relative (fingers = +X, pinky->index = +Z).
- Not done / known: no AnimBP (clips switch without blending); chair seat offset (`MESH_SIT`) is a first guess from
  the chair geometry; 02c_city parked the replaced tool meshes in `Environment/City/_old` (06_level cleans it).

## 2026-11-03 — Where we stopped (agents stopped at the usage limit)
**Developer tested OK:** gondola (lift / controls).
**Untested by the developer** (test these first): C5 tool follows scrub direction, L2 toon clouds, L1 stylized look, C3 held tool meshes (entry below), G4 whole-tower glass streaming (panes appear as the gondola rises, cleaned panes kept when you come back), tool rest pose, rope rig (rail arcs, coloured + numbered trolley hooks, bosun chair, rope trolley->chair), city variety + landscape.

**Agent team (Fable 5.1)** — LEAD reviews/approves, workers never touch the editor; main agent merges, runs `python Tools/city/build_city.py` -> 02b_environment -> 02c_city (until "remaining 0") -> 06_level, screenshots to the lead.
- Worker C (gondola/rig): C3 hand tools imported + wired (see C3 entry). Next: C4 cleaner body (coveralls, helmet, harness).
- Worker A (buildings): task A2 (1-1.5 km feather, colour balance <= 15 % pale, cantilever undersides, landmark PROPOSAL text for the developer) — stopped mid-way; WIP committed on branch `worktree-agent-ac5c87d4983475bd7` (unreviewed, do not merge blindly; resume the agent or redo).
- Worker B (landscape): task B2 (fixes + scaffolding sheds, construction site, steam stacks, manholes, curb ramps, Bryant carousel/library steps) — stopped mid-way; WIP on `worktree-agent-a4b359d1e3dca42e8` (it was merging master when stopped).
- Lead's open notes: an idle hook looked edge-on (rig_3); confirm in PIE that the parked gondola footprint is free of landscape pieces and PlayerStarts spawn; pale facades near clipping -> maybe exposure bias -0.5 after A2.
- Remote: origin = https://github.com/SaykQ1/WindowCleaning (private). master + both WIP agent branches pushed (LFS).

## 2026-11-03 — C5: held tool turns with the scrub direction — BUILT (compiles; developer to test)
- UpdateTool: while scrubbing, the tool's up axis follows a smoothed stroke direction `S_StrokeDir` (MakeRotFromXZ(-Normal, dir)); squeegee blades sit across the stroke. Sign-free (direction flipped into the current hemisphere) so back-and-forth scrubbing does not flip the tool 180 deg; turns only when moved > `StrokeTurnMin` 1 cm/frame, at `StrokeTurnSpeed` 8 (DA_Tuning). Owner view only (remote players see the tool at its replicated location, unrotated).

## 2026-11-03 — L2: stylized toon clouds — BUILT (AI checked editor views: above the roof, street, inside the deck by the facade)
- Volumetric cloud deck replaced by mesh cumulus: `Tools/city/build_clouds.py` -> `SM_Cloud_0..5` (rings of fine icosphere puffs on a flat base + smaller puffs on top, 3.8-5.8 k tris, Nanite). meshkit `sphere(..., fine=True, flat_below=z)`.
- `M_ToonCloud` (stylize.py `toon_cloud_material`): unlit, two-tone sun / shade split from the atmosphere sun direction (white / pale lavender-blue), bright silhouette rim, masked with a screen dither that removes puffs 30-120 m from the camera (gondola rides through the deck, glass stays visible). Knobs: MPC_Stylize Cloud* (CloudBright 2.6, CloudThreshold, CloudSoft, CloudRim, CloudNear/Far, CloudLit, CloudShade).
- `BP_CloudField` (05d_clouds.py, one ISM per variant, no collision / shadows, not replicated); 06_level scatters 1500 clusters (seed 7) within 25 km at 0.7-1.3 km base height, bigger with distance so the deck closes up towards the horizon. Roof (1.9 km) stays above.

## 2026-11-03 — L1: stylized (Fortnite-like) look, first pass — BUILT (AI checked editor views street / 250 m / above the deck; developer to judge)
- `Tools/build/stylize.py` `stylize(mat, src)`: every environment material (flat palette slots, M_Building incl. our tower, M_DistantCity, M_CarBody) gets a shared stylized base colour (saturation boost, top-light / bottom-shade by world normal, slow large-scale tint variation) + a soft sky-blue fresnel rim in emissive that fades out by 250 m. Knobs in `MPC_Stylize` (Saturation 1.18, ShadeBottom 0.78, ShadeTop 1.08, TintVar 0.06, RimStrength 0.35, RimPower 3, RimFade 25000, RimColor).
- Lighting (06_level): slightly warm sun, cloud_scattered_luminance_scale 3 (clouds were brown/grey), sky light 1.0 with blue lower hemisphere (2.4 washed out every shadow), sky_luminance_factor 1.7/1.8/2.0, aerial perspective 0.5, fog 0.003. Post: exposure bias -0.7, contrast 1.05, cool shadow gain / warm highlight gain, bloom 0.6, vignette 0.25, AO 0.6.
- Clouds: patchier deck (coverage 0.25, Layout_CloudGlobalScale 48, white albedo, more multiscatter, no sky-light bottom occlusion): blue gaps from the street, cloud sea from the roof.
- Lumen GI tried and dropped: it needs mesh distance fields (project setting + editor restart + DF build for the 6 M tri city). Possible later step if the developer wants bounce light.

## 2026-11-03 — C3: held tool meshes wired — BUILT (compiles; developer to test)
- `SM_Tool_*` (Tools/city/build_tools.py) imported via 02c_city. BP_CleanerCharacter: `Tool` is now an empty holder (contact point, +X to the glass) with children `Tool_0..Tool_4` (sponge, small / large / double squeegee, brush body) and `ToolDisc` under Tool_4.
- ApplyLoadout shows only the equipped tool (ToolIndex from PlayerState) at uniform scale Radius / nominal (12/15/25/25/30); runs for remote players too (RefreshRemote).
- UpdateTool: tool turns to face the glass (MakeRotFromX(-Normal)) while scrubbing, otherwise follows the camera (RInterp 18); brush disc spins about X (`BrushSpin` 720 deg/s in DA_Tuning, 60 idle).

## 2026-11-03 — A4: city variety + landscape (Fable workers) — BUILT (AI checked editor views; lead review pending)
- Worker A `Tools/city/buildings.py` (+56 palette slots): every lot within 1 km gets its own seeded look — setback / podium / prism / ribbon / fin / twin+skybridge / terraced / piloti towers, five mid-rise types, 14 crown types, bases, cornices, balconies, bands, billboards, roof gardens. Layout outside 1 km byte-identical.
- Worker B `Tools/city/landscape.py` (+45 slots): curbs, paving, ~3.4 k trees in pits, benches, planters, bike racks, cafes, kiosks, bus shelters, carts; tower plaza (fountain, seating steps, totem, pocket park), Bryant Park (lawn, gravel, fountain, chairs), Broadway paving + TKTS steps, Park Ave medians. Keep-clear zones asserted by the generator.
- City now 6.4 M triangles (139 tiles). Rig pack wired: rail ring = SM_RailStraight runs + SM_RailCorner arcs (attached to the rail, ride with the gondola), BP_RopeAnchor shows SM_TrolleyHook turned to face the facade (character sets location + MakeRotFromX(Inward)), bosun chair on every character while on the rope.

## 2026-11-03 — A3: gondola art — BUILT (AI checked editor views; developer to test)
- `Tools/city/build_gondola.py` (Fable worker): `SM_GondolaBody`, chunky toon BMU cradle (teal/orange/cream, hazard bands, two orange masts with hoist housings + amber beacons, wire ropes, work lights, water tank, buckets, squeegee rack, hose reel, first-aid box, extinguisher, lockers + pump under the floor, bumper rollers on the building side), 5.5 k tris, palette_gondola.json. Open +X side and the walkway are asserted clear by the generator.
- BP_Gondola: `Body` (no collision) shows it; the placeholder cubes stay as hidden collision; buttons / screen re-seated in the body's bezels (buttons z 78, screen 110 x 80); "SKYLINE CLEAN CO." name plate text.

## 2026-11-03 — C2: gondola controls + tool rest pose — BUILT (developer to test)
- Lift: `IA_Lift` (R = up, F = down, Axis1D) held anywhere on the gondola -> ServerLift (same hold counting); the panel buttons no longer react to E (labels now "R: UP" / "F: DOWN").
- Leaving: `IA_Leave` = E with a 1 s Hold trigger (rope when raised, street when parked, hint in between); a short E on the gondola only shows "R / F: gondola up / down  Hold E: leave". Shop screen still opens with E.
- Tool: rests at the lower right of the view (`ToolRestRight` 26 / `ToolRestDown` 22 cm, DA_Tuning) and only goes onto the glass while LMB is held; eased (VInterp 28) instead of snapping.
- Gondola art: a Fable worker is designing `SM_GondolaBody` (Tools/city/build_gondola.py); will be attached to BP_Gondola when approved.

## 2026-11-03 — G4: whole-tower glass, streamed around the gondola — BUILT, NOT RUN (compiles; developer to test in PIE)
- 16,896 panes (704 rows x 6 cols x 4 faces) now cover the 1.9 km tower. `04b_glass.py` -> `BP_GlassManager` (placed by 06_level with the facade layout; server only): every 0.5 s it keeps panel actors for rows from 62 m below the rope rail (max rope) to 4 rows above it (+2 rows hysteresis), spawning `BP_GlassPanel` (now `PanelIndex`, always relevant) and destroying rows that leave.
- Touched panes are saved on despawn: CleanBytes copied into a flat byte pool (`SaveIndex` / `SaveDone` / `SavePool`), restored + `SyncFromServer` on respawn, so cleaned glass stays clean when you come back.
- Sections: `SectionId = (row/8)*8 + face*2 + half` (24 panes); GameState counts finished panes per section (`SectionDone`, `PanelsPerSection` 24) instead of scanning actors; bonus once per section as before.
- HUD "Tower clean: x.xx %" = replicated `TotalCleanedM2 / TotalGlassM2` (~126,700 m2 of glass).
- Level: the 192 placed panes are gone (the manager spawns them). Risks to watch: spawn hitch when a row comes in (24 actors), memory of the save pool (3 kB per touched pane), panes appearing late if the gondola outruns the 0.5 s update.

## 2026-11-03 — D10: grand entrance + lobby floors without rooms — BUILT (AI checked editor views; developer to test)
- `Tools/city/build_entrance.py` -> `SM_TowerEntranceGrand` (replaces the small portal): two five-floor granite pylons with gold reveals, deep canopy with gold fascia + soffit lights + tie rods, two revolving door drums and a glass door wall, three granite steps, tree planters, bollards, three flag poles; gold "SKYLINE TOWER" lettering on the fascia. Kept left of the gondola strip; the frame column on y = -640 now starts above the five lobby floors. PlayerStarts moved to x -10..-11.5 m (clear of the bollards).
- Interior mapping off below `InteriorMinZ` = 18.9 m (first five floors = lobby glazing) on panes and shaft.

## 2026-11-03 — D9: outline jitter + street stripes + gloomy city — BUILT (AI checked editor stills; jitter only visible in motion, developer to test)
- Ink pass back before DOF / TSR (jitter after TSR returned; the earlier "grey before TSR" was really the stationary sky light).
- No depth ink between two up-facing surfaces (lane paint, crosswalks, curbs are a few cm tall and striped the street at grazing angles); silhouettes of buildings, trees, poles keep their ink.
- Brighter: sun no longer casts cloud shadows (the deck now sits over the city), sky light 2.0, exposure bias -0.3, saturation 1.2.

## 2026-11-03 — D8: cloud deck below the roof, clear bubble inside — BUILT (AI checked editor views from above / inside / below; developer to test)
- Deck 0.6-1.6 km (tower roof 1.9 km pierces it), coverage 0.45, density 0.03.
- `M_Clouds` = copy of the engine simple volumetric cloud with extinction faded to 0 around the camera (`CloudClearRadius` 30 m, `CloudClearFade` 120 m); `MI_CloudsBase` carries the engine instance's settings, `MI_Clouds` the project values. Inside the deck the facade, panes and rooms stay readable; the cloud closes in beyond.
- (The old "decks thinner than 2 km render nothing" note was a coverage issue: 1 km renders fine at coverage 0.45.)

## 2026-11-03 — D7: half-height tower, one pane per bay, faces aligned, z-fight fixes, outlines only — BUILT (AI checked editor views; developer to test)
- Tower roof 3.83 km -> 1.91 km (`top = 191380`); frame segments and the shaft follow `top`.
- Frame: a column on every pane joint and a beam on every floor, so each square holds exactly one pane / one room (was 2 x 2). The entrance stays open (base column starts above the doors).
- Faces: `M_Building` horizontal window coordinate now follows each face's own axis (Y on X-facing faces, X on Y-facing faces) with `BayOffset` / `BayOffsetX`; tower interior grid offset (-200, 0, 0) puts rooms behind the side-face panes too (was X+Y: only the front lined up).
- City z-fighting: cornice tops sat flush with roofs (now 6 cm lower), supertall shafts shared walls with their podium (now start on top of it / inset).
- Look: cel bands removed (developer: everything too flat). `M_ToonPost` now only blends ink outlines over the scene, after tonemapping (the before-TSR variants returned grey / black scene colour in 5.8). Sky light made Movable (stationary + no baked lighting left every shadow black), fixed exposure bias -1 in the ToonPost volume.
- Editor crashed once in D3D12 while the post material recompiled during rendering; relaunched, nothing lost.

## 2026-11-03 — D6: final vehicles — BUILT (AI checked a preview line-up in the editor; traffic behaviour developer to test)
- `Tools/city/build_cars.py` v2: side-profile bodies extruded across the width (hood, raked windscreen, trunk), glass greenhouse + pillars, cylinder wheels with hub caps, head/tail lights, grille, bumpers, plates, mirrors, door/sill lines. Five types: sedan, NYC cab (yellow, roof sign, checker band), SUV (roof rails, cladding), delivery van, city bus (window band, stripe, destination sign).
- `BP_Traffic`: `CarType` (+ `Meshes` ISM array, one ISM per type), `CarHalf` half lengths so following distance is bumper-to-bumper (MinGap 2.5 m) and cars stop with the front bumper at the line; buses only in one avenue lane. Mix ~45 % sedans, 30 % cabs, 20 % SUVs, 10 % vans, buses.

## 2026-11-03 — D5: tower columns + beams, 18 room types — BUILT (AI checked editor views; developer to test)
- `Tools/city/build_tower_frame.py`: corner piers, columns every 2nd bay, beams every 2nd floor, all exactly one pane-joint wide (20 cm) and 30 cm proud, so no cleanable glass is hidden and ropes (rail 40 cm, players ~70 cm out) stay clear. Two 97.2 m segment meshes (base / repeat) stacked up the shaft by 06_level (`TowerFrame_00..`), `M_TowerPier` / `M_TowerBeam`.
- Rooms: 18 types now (+ executive office, reception, cafeteria, server room, kids room, dining, gym, library, laundry, music room with grand piano, game room with pool table + arcades, renovation). 02e bakes 256 px 8-bit cubemaps and packs them into one `TCA_Rooms` TextureCubeArray (one sampler, any number of rooms); the shader picks a slice per room + mirror + slight tint + lights off.
- 02c asserts slot materials exist (frame first imported before its materials -> default checker).

## 2026-11-03 — D4: pre-rendered room cubemaps behind OUR tower's windows — BUILT (AI checked editor views; developer to test)
- Developer: interiors only on the tower we clean, and much more detailed (office, home, bathroom...).
- `Tools/city/build_rooms.py` builds 6 vertex-coloured toon rooms (open office, meeting room, living room, bedroom, bathroom with tiles, kitchen) in a 320 x 320 x 270 cm room space; `02e_rooms.py` imports them (unlit materials with baked toon shading), captures each from its centre with a SceneCaptureCube (show-only list, no fog/post) and bakes static `TC_Room_*` cubemaps (run twice: capture, then bake).
- `interior.py` now traces the view ray through the unit-cube room and samples the room's cubemap (Spider-Man technique): per room one of 6 types, mirrored or not, 18 % lights off. Used by `M_Glass` (panes) and by `M_Building` only behind the `UseInterior` static switch, which only `MI_TowerShaft` turns on; city buildings are back to plain windows (no interior shader cost).

## 2026-11-03 — D2+D3: street detail + traffic — BUILT (street detail AI-checked in editor views; traffic NOT run yet, developer to test)
- Within 450 m of the tower (`build_city.py` STREET_R, separate rng2 so the building layout did not change): lane dashes + parking lines, zebra crosswalks on all four sides of every intersection, stop lines, NYC-style signal poles on the far-right corner with a mast arm and heads facing the approaching traffic (avenue + street groups), cobra street lamps, street trees on cross streets, hydrants and bins on corners, a subway entrance across 6th Ave, shop awnings + sign boards on the ground floor of non-residential lots.
- Directions follow NYC: avenues alternate one-way from 6th Ave northbound, even-numbered streets eastbound, odd westbound.
- Signals: `M_Sig{Red,Yel,Grn}{A,S}` light up from material Time: 30 s cycle, avenue green 0-13 s, yellow 13-15 s, red 15-30 s; streets half a cycle later.
- Traffic: `05c_traffic.py` -> `BP_Traffic` (not replicated, cosmetic, runs locally on every machine), sedans (`SM_Car`, paint colour via per-instance custom data, `M_CarBody`) and yellow cabs (`SM_Taxi`) from `Tools/city/build_cars.py`; 38 lanes / 124 cars from `traffic.json` set on the placed actor by 06_level. StepCar: follow the car ahead (fixed cyclic order), brake for the next stop line on red/yellow (runs a yellow when too close), wrap at lane end (~500 m out).
- 02c stamps tiles by content crc32 (unchanged tiles are not re-imported); tiles the map still uses are parked in City/_old and cleaned by 06_level. A tile left half-imported by the earlier editor crash needed an editor restart.

## 2026-11-03 — D1: interior mapping (fake rooms behind windows) — BUILT (AI checked editor views; developer to test)
- `Tools/build/interior.py`: world-space interior mapping in a Custom node shared by `M_Building` (all city + tower shaft windows, fades to the flat window colour beyond ~60-300 m) and `M_Glass` (rooms behind the dirty panes, appear as you clean). Room grid = bay x bay x floor; per-room hashed wall colours, wood/carpet floor + rug, ceiling light panel, furniture band, wall picture, blinds, lights on/off. Params: `InteriorAmount`, `InteriorOffset`, `GlassTint`.

## 2026-11-03 — A2: tower + toon fixes — BUILT (AI checked editor views; developer to test)
- Tower vanished up close ("building looks buggy"): the single 3.8 km box had bounds centred 190 km up and occlusion culling hid it, leaving the glass panes as an empty cage. Shaft is now 39 boxes of 100 m (`Tower_00..38`); confirmed by toggling `r.AllowOcclusionQueries`.
- Building windows no longer metallic/glossy (they mirrored the opposite panes, which also read as see-through).
- Toon: single shadow band (the upper band drew curved contour lines across walls where fog shifts the light ratio); creases only up close, higher depth threshold (less dotted ink on thin parts).
- Glass frames flush with the pane front, no caps/sill lips; toon dirt (two flat tones, blobby crisp edges).
- Ground stripes (developer screenshot): ink used the 2nd derivative of depth, which is non-zero on flat ground in perspective; now uses inverse depth (linear across planes), `InkDepth` 0.06.
- "Everything jitters" in game: the toon pass ran after TSR on per-frame jittered depth/normals; it now runs before DOF (before TSR, which stabilises ink + bands) and the ToonPost volume fixes exposure (manual, bias 0) because flat toon colours made auto exposure pump per view.
- Tower shaft material uses the pane grid (320 x 270, frame colour, glass-blue windows) with `FloorOffset` / `BayOffset` params so it continues the curtain wall above the glass block.

## 2026-11-03 — A1: toon look + lollipop trees + spawn fix — BUILT (developer to test; AI checked editor views only)
- Spawn fix: the glTF importer gave every city tile one convex hull (the land tile's spans 300 km), so every PlayerStart was encroached and pawns spawned nowhere ("game does not start"). `02c_city.py` now strips hulls and uses complex-as-simple collision.
- Toon: `02d_toon.py` -> `M_ToonPost` (after tonemapping, unbound `ToonPost` volume): 3 soft cel bands from the lighting ratio on the flat base colour + ink outlines (depth 2nd derivative + normal creases), both fading with distance so the far haze stays. Tuning via the material's scalar parameters.
- Palette: brighter, saturated city / tower / glass / park colours, light sky-tinted windows, rougher surfaces; window pattern and distant-city street grid fade to flat colour with distance (no shimmer / moire).
- Trees: smooth "lollipop" trees (trunk + icosphere canopy, smooth normals, two greens, some with a second blob) in all parks.
- Editor note: `consolidate_assets` crashed the editor's Python after ~100 re-imported tiles; 02c now deletes the old tile actors + asset instead (06_level re-places them).

## 2026-11-03 — G3: textured glass cleaning + New York city — BUILT (developer to test; AI checked editor views only, no PIE)
- Glass: `M_Glass` rebuilt as coated curtain-wall glass under a dirt layer from `T_GlassDirt` (procedural, `Tools/textures/make_textures.py`: rain streaks, water-spot rings, dust, edge-breakup noise, extra grime along each pane's bottom). Per-pane U offset from world position so panes differ.
- Wiping: `ApplyStroke` keeps the gameplay grid (5 cm cells, replication unchanged) but paints the visual mask with soft brush stamps (`T_BrushRound` / `T_BrushBlade`, additive) every half radius along the stroke into a 4x finer mask (`VisScale`). Material uses a noise threshold so the clean border is ragged and half-clean areas show wipe smears. Late-join sync draws cells as 4x4 px blocks.
- Panes get an aluminium curtain-wall frame (`SM_GlassFrame`, OpenSCAD, `M_Mullion`), which also closes the gaps between panes.
- City: `Tools/city/build_city.py` generates New York on Manhattan's real plan: 1811 grid (80 m streets, real avenue spacing), Broadway diagonal, rotated downtown grids, district-based buildings (deco setback towers with spires, glass towers, 57th St supertalls, Hudson Yards, pre-war apartments with water tanks, brownstone rows with rear yards, tenements with fire escapes near the tower, SoHo lofts, Harlem projects), Central Park + other parks, piers, Roosevelt/Governors Island, 5 bridges, boroughs + NJ as 3D low-rise to 9 km, then `M_DistantCity` (procedural city texture) on land to 150 km + ocean. 139 Nanite glTF tiles, 2.8 M triangles; `02c_city.py` imports them incrementally (run until `remaining 0`), slots map to the project materials.
- Tower sits on 42nd St / 6th Ave, Bryant Park + library next door. Old OpenSCAD city blocks and the ground box are gone (water slab at -3.5 m under the land).
- Gotchas: the Interchange OBJ importer can crash the editor on faces without UVs (OBJ writer now emits UVs); glTF needs a Y mirror + flipped winding to land in Unreal axes (meshkit.AXIS); new BP components may not reach already-placed actors until the level is rebuilt.

## 2026-11-03 — S1: shift starts on the street, gondola rises from the entrance — BUILT (developer to test)
- Players spawn on the street in front of a new entrance portal on the front face (8 `PlayerStart_*`, `SM_TowerEntrance` from OpenSCAD replaces the podium). New replicated state `bOnFoot` (RepNotify, walking, rope hidden) next to `bOnGondola`.
- Gondola parks at street level (floor z = 5 cm) beside the entrance; lift range is now 0 (street) .. `MaxOffset` (6 m under the roof, ~3.82 km). The rail ring, its beams and all 8 hooks ride with it.
- Hooks are still assigned on join, but nobody is teleported to the rope any more: board the gondola with E, raise it, E again = step onto your rope. Needs the gondola `RopeMinHeight` (DA_Tuning, 6 m) above the street; lower -> hint notice; parked at the street (< 1 m) -> E steps out onto the street. Walking off the gondola onto the ground also switches to the street state; falling off a raised one puts you on your rope (as before).
- Late joiners: the first `ServerBoard` sets GameState `bWorkStarted`; anyone joining after that spawns inside the gondola (spread by hook index).
- New RPC `ServerOnFoot` (Server, Reliable); build asserts 13 RPC events.
- Glass block (8 rows) moved down to start just above the entrance (z 5.5 m). Glass up the whole height is the next step (needs streaming, the tower is 3.8 km).

## 2026-11-03 — Session summary (developer away; AI ran PIE checks)
Done since G2: T1 squeegee + swept strokes, RPC regression fix, E1 city/clouds/3.8 km tower, V1 visible players, C1 notices + smooth hooks. Every step has a PIE check in its entry below.
**Developer to review (AI choices, see decisions.md "pending review"):** squeegee shape/thickness, cleaning-amount rule, 3.8 km height / cloud deck / city size.
Next candidates: hands-on tuning (DA_Tuning, DT_Tools, DT_Upgrades), gondola visual sway, real art for character/tools, late-join test of 3+ players.

## 2026-11-03 — C1: notices + smooth remote hooks — DONE (AI-tested in 2-player PIE)
- HUD `NoticeText` line (4 s): `Notify(Msg)`; `UpdateNotice` runs in the owner's 5 Hz HUD refresh (chain: ApplyLoadout -> UpdateNotice -> ServerPose).
- Purchases: server answers the buyer with `ClientNotice` (Client, Reliable): "Purchased: X" / "Upgraded: X" / can't-buy reasons.
- Section bonus: GameState `LastNotice` + `NoticeSerial` (Replicated) replace the server-only PrintString; every HUD shows it once.
- Other players' hooks ease along the rail (`DispRailS`, shortest way round the loop, x10/s) instead of jumping at replication rate.
- PIE checks: broke client upgrade -> notice only on that client; after +$1000 -> Trolley Lv1, speed 300 -> 375, "Upgraded" notice; 24 panels of section 0 cleaned by client RPCs -> money 4500 + 500 bonus on both, notice on both HUDs, gone after 4 s; client trolley moved 4.5 m, host sees the same hook position.
- Not done: gondola sway (needs visual-only meshes split from collision to honour the "sway only on visual mesh" decision).

## 2026-11-03 — V1: other players visible (body, head look, tool) — DONE (AI-tested in 2-player PIE)
- `BP_CleanerCharacter`: placeholder `Body` (leaning cylinder) + `Head` (sphere), `bOwnerNoSee` so your own camera is clear.
- Owner sends `ServerPose(ToolLoc, Look)` (Server, Unreliable) from the 5 Hz HUD timer -> `RepToolLoc`/`RepLook` (Replicated). Non-owner copies ease the tool (VInterp 12) and head (RInterp 12) to it.
- Remote copies run `ApplyLoadout` every 0.5 s (`RefreshRemote`), so everyone sees each player's real tool size/shape.
- PIE check: client bought Large squeegee -> its tool scale 0.5 on both worlds while the host's stays 0.22; tool positions and look rotators match across worlds.

## 2026-11-03 — E1: city, clouds, 3.8 km tower (OpenSCAD) — DONE (AI-checked visually in PIE while developer away)
- OpenSCAD sources in `Tools/scad/`: `city_block.scad` (100 m plot, 3x3 lots, seeded massing with setbacks + plant rooms; 6 variants), `tower_parts.scad` (crown with setbacks/fins + 150 m mast; podium). `python Tools/scad/build_meshes.py` renders STL with `openscad.com` and writes flat-shaded OBJ (cm, Z up) to `Tools/scad/out/`; `02b_environment.py` imports them to `/Game/WindowCleaning/Environment/Meshes`.
- OpenSCAD MCP server added to `.mcp.json` (same server as the developer's other projects); not loadable mid-session, so this pass used the same `openscad.com` CLI directly.
- Materials: `M_Building` (world-aligned floor bands + window bays, so any stretched box gets right-sized windows), instances `MI_TowerShaft`, `MI_City_Concrete/Brick/Glass`; `M_Ground`; `MI_Clouds` (child of the engine cloud instance, coverage 0.12).
- Level: work zone moved from 210 m to **3.8 km** (`BASE_Z = 380000`), tower shaft from the ground, crown + mast on the roof, podium at the base; 720 city blocks on a 120 m grid (~3.2 km square, plaza around the tower), 400 km ground, cloud deck 1.5-3.5 km, haze over the city.
- Checked in PIE: both players still get hooks and hang at 3819 m; captures show clouds below with gaps and the city through them.
Gotchas: a VolumetricCloud layer thinner than ~2 km renders nothing with the engine cloud material; a cloud MI parented to `m_SimpleVolumetricCloud` (not `_Inst`) renders nothing; a 1000 km ground box is culled (400 km is fine).

## 2026-11-03 — T1: squeegee strip + swept strokes — DONE (AI-tested in 2-player PIE while developer away)
- `ApplyStroke(From, To, Radius, HalfWidth, Amount)`: every cell within a horizontal stadium swept along last->current contact point gains Amount (no more skipped cells on fast moves). Owner sends From/To/Radius/HalfWidth via ServerStroke/MC_Stroke.
- `DT_Tools.Thickness` (new column; migrated once): >0 = squeegee blade, Radius = half blade length (Small 15/3, Large 25/3, Double 25/6); Sponge/Brush stay round. Amount = CleanPower x min(1, moved / (2 x stamp radius)). Tool mesh becomes a thin blade for squeegees.
- PIE checks: direct strokes -> horizontal blade 37 cells (1 row), vertical 217 (7 x 31), sponge dab 21; client bought Small squeegee via RPC (server money 5000 -> 4600, client PlayerState ToolIndex 1, stamp 3/12 on client); client LMB + mouse look scrubbed 149.6 cells, identical on server and client, money +$9.35.
- **Regression found + fixed:** after the 09:41 editor restart the VibeUE RPC patch (Live Coding only) was gone, so every rebuilt RPC (ServerStroke, MC_Stroke, ServerRail, ServerBoard/Unboard/Lift, ServerBuy*) was a plain local event — client actions never reached the server since P1e. Re-applied via Live Coding and rebuilt; flags are stored in the BP asset now. `05_character.py` asserts the RPC flags ("rpc flags ok"). Plugin rebuilt with UBT (editor closed, relaunched): after the restart `05_character.py` again reports `rpc flags ok 12`, so the patch is permanent.

## 2026-11-03 — G2: gondola shop (tools + upgrades) — DONE (user-tested)
- Data: `DT_Tools` (FToolRow: Sponge free, Small squeegee $400, Large $1500, Double-headed $4000, Rotating brush $9000; Radius/Power) and `DT_Upgrades` (FUpgradeRow: Trolley/Winch/Push $300/900/2500, Lift $500/1500/4000, x1.25/1.5/1.75). Provisional numbers; edit the tables. `00_shop_data.py` only fills new tables.
- Ownership: tool + Trolley/Winch/Push levels per buyer on `BP_CleanerPlayerState` (replicated); gondola Lift level team-wide on `BP_CleaningGameState.LiftLvl`. Money is the shared pool.
- `BP_ShopLib` (function library): `ToolInfo(Index)`, `UpgradeInfo(Row, Level)`.
- Character: E on the gondola screen -> `OpenShop` (`WBP_Shop`, UI-only input + cursor); `ServerBuyTool` / `ServerBuyUpgrade` (server checks money and order); `ApplyLoadout` (owner, 5 Hz) applies tool radius/power + sponge size and upgrade multipliers over `Base_*` tuned values; Lift purchase calls `BP_Gondola.ApplyLiftLevel`.
- `WBP_Shop`: labels refresh every tick (price / EQUIPPED / Lv x/3 / MAX), Buy buttons, Close. Built by `05b_shop_ui.py`.
Known gaps: tools all stamp round marks (no squeegee strip shape yet); no purchase feedback sound/message; others don't see your tool model change.
Fix: GameMode PlayerStateClass was set on the generated-class CDO via Python -> PIE still used the engine PlayerState (shop tool rows empty, purchases went nowhere). Set class defaults with `BS.set_property(bp, ...)` + save. Gotchas: `EnumStructService.create_struct` prefixes F unless the name starts with F; use `BlueprintFunctionLibraryFactory` for function libraries (BlueprintFactory pops a modal); never run build scripts during PIE (bpkit now refuses). Build order: 00_*, 01..04, 05, 05b, 06.

## 2026-11-03 — G1: gondola ride (lift + board/leave) — DONE (user-tested)
- `BP_Gondola` (front face, open side to the glass): floor, low walls, console with UP/DOWN buttons, shop screen (placeholder). `BP_RoofRail` is attached to it and the hooks to the rail, so the whole ring + everyone's trolley rides with the gondola.
- Lift: server sums held buttons (`ChangeHold`, opposite presses cancel), accelerates `LiftVel` (`LiftSpeed`/`LiftAccel` in DA_Tuning), clamps to [MinOffset (-19.1 m), 0], replicates `LiftZ`; clients ease to it (FInterpTo 8).
- Player: E near the gondola (`BoardDistance` 4 m) boards -> `bOnGondola` (RepNotify: rope hidden, Walking, `WalkSpeed`), WASD relative to camera. E while looking at UP/DOWN holds that button (`ServerLift`). E elsewhere on the gondola leaves: trolley jumps next to the gondola, you hang 4 m below it. Falling >4 m below the floor auto-returns you to the rope.
- Screen + E prints a placeholder; shop menu is the next step (G2).
Known gaps: no visual sway yet; clients' gondola lags the server slightly (interp); trolleys/players pass through the gondola.

## 2026-11-03 — P1e: roof rail trolleys + 4-face tower — DONE (user-tested)
Problem: A/D only pushed the body, the hook was fixed, so the rope always pulled you back.
- Level: square tower (23.2 m faces), glass on all 4 faces (192 panels, 8 sections = 2 per face). `BP_RoofRail` (closed linear spline from `RailPoints`, 40 cm outside every face, quarter arcs at corners, 95 m loop) + visual beams.
- Hooks are now trolleys: 8 `BP_RopeAnchor` start on the front rail. A/D drives `RailS` (`TrolleySpeed`/`TrolleyAccel` in DA_Tuning), the hook follows the rail, the body swings after it on the rope and turns to face the wall under the hook (`TurnSpeed`) — corners wrap onto the next face.
- Net: owner simulates `RailS`, sends `ServerRail` (Server, Unreliable) -> `RepRailS` (Replicated); other machines place that hook from `RepRailS`. `AssignHook`/`OnRep_Anchor` start the trolley where the hook sits.
- Gondola placeholder only marks the start; its role vs. rail is an open design question.
Known gaps: remote hooks move at replication rate (no smoothing yet); trolleys pass through each other; rail is cubes, no art.

## 2026-11-03 — P1d: tuning data asset — DONE
- `/Game/WindowCleaning/Data/DA_Tuning` (class `BP_TuningData`, PrimaryDataAsset): rope, movement, look, tool (sponge), economy numbers, grouped by category. **Edit numbers there.**
- `BP_CleanerCharacter` / `BP_CleaningGameState` have `Tuning` (defaults to DA_Tuning) and `LoadTuning` at BeginPlay, copying into same-named runtime vars; BP var defaults are only fallbacks.
- Field list lives in `Tools/build/tuning.py`; `00_tuning.py` creates the class/asset once and never overwrites tuned values. Build order: 00, 01, 02, 03, 04, 05, 06.
Not moved yet: panel CellSize (per-instance), 98% completion threshold (2 graphs), section layout. Tool stats will move to a per-equipment table when upgrades start.

## 2026-11-03 — P1c: glass state catch-up (late join / lost strokes) — DONE (user-tested, PIE late join)
- `BP_GlassPanel.CleanBytes` (byte per cell, 0..255) written by the server inside `ApplyStroke`, replicated RepNotify at NetUpdateFrequency 2 Hz.
- `SyncFromServer` (OnRep + end of client `InitPanel`) merges with max(local, server) — cleaning only goes up, so the owner's predicted strokes never flicker back. Redraws only cells that changed.
- Strokes still go RPC + multicast for instant feedback; CleanBytes is the eventual-consistency backstop.
- Note: UE 5.8 has no 2048-element rep array cap (Iris limit 65535), so 60x50 = 3000 cells is fine.
PIE late join: Editor Preferences > General > Experimental > PIE > Allow late joining (`bAllowLateJoinInPIE` on `/Script/UnrealEd.EditorExperimentalSettings`), then toolbar "Add Client".
Gotcha: `unreal.SystemLibrary.execute_console_command(None, ...)` for a net cvar asserted (invalid world context) and killed the editor's Python interpreter until restart. Don't pass None world for world-dependent commands.

## 2026-11-03 — P1b: per-player rope hooks + mouse look — DONE (user-tested)
- Gondola has 8 `BP_RopeAnchor` hooks (`RopeHook_0..7`, 60 cm apart, `HookIndex`). Server `AssignHook` (BeginPlay) gives the lowest free hook, marks `bTaken`, teleports the player under it; EndPlay frees it. 9th player gets a warning, no rope.
- `Anchor` is RepNotify → `OnRep_Anchor` attaches the cable + inits rope length on every machine. Remote players' cable length follows their distance each tick (only the owner simulates the rope).
- Controls changed (developer decision): mouse = camera look (yaw unlimited 360°, pitch ±80°, body keeps facing the facade); hold LMB = scrub where the crosshair hits glass within `ArmReach` 220 cm. Sponge hovers 10 cm off glass when LMB is up and is held in front of the camera when not aiming at glass. HUD crosshair added. `IA_Tool`/`IA_FreeLook` replaced by `IA_Look`/`IA_Clean`.
Known gaps: other players' sponge and head direction are not replicated (they see your body + rope only); no rope collision between players.

## 2026-11-03 — P1a: networked cleaning — DONE (user-tested, 2 players listen server)
Bug: cleaning was local only (UpdateTool called ApplyStroke directly; no RPC; Money not replicated).
- `BP_CleanerCharacter`: owning client predicts the stroke locally (skipped on authority), then `ServerStroke` (Server, Reliable) applies it on the server: grid, money, panel/section completion. Server then calls `MC_Stroke` (Multicast, Unreliable), which replays the stroke on every machine except the server and the owner.
- `BP_CleaningGameState.Money` replicated; `BP_GlassPanel` bReplicates=true (so RPCs can reference placed panels).
- VibeUE local patch: `build_graph` `custom_event` accepts `replication` (server|multicast|client) + `reliable` params (`UBlueprintService.cpp`, marked `[WindowCleaning local patch]`). Hot-reloaded via Live Coding.
- Test (user): PIE, 2 players, Listen Server. Clean as client → host sees it, money rises on both; clean as host → client sees it.
Known gaps: late joiners don't get past cleaning (no grid snapshot yet); dropped MC packets → small visual divergence on remote clients only (server grid stays correct); section bonus message prints on server only; stroke RPC per tick (batch to ~15 Hz later).

## 2026-11-03 — P0: rope + cleaning prototype (single player) — DONE, needs hands-on feel test
Map: `/Game/WindowCleaning/Maps/L_P0_Facade` (startup map). All gameplay is Blueprint; built by scripts in `Tools/build/0*.py` (re-runnable).
- `BP_CleanerCharacter`: hangs on a rope from `BP_RopeAnchor`. Movement = Flying CMC + BP pendulum in `UpdateRope` (gravity, A/D accel, damping, rope-length constraint by velocity correction). W/S winch, Space push-off (only when feet on glass), RMB free look. CMC client-authoritative flags set for later MP.
- Mouse moves the sponge (`ToolOffset`, clamped to view); `UpdateTool` traces to glass and calls `BP_GlassPanel.ApplyStroke` with amount ∝ distance moved.
- `BP_GlassPanel`: 5 cm cell grid (`Clean` float array) + R8 render target mask drawn per changed cell → `M_Glass` lerps dirt ↔ reflective glass.
- `BP_CleaningGameState`: shared `Money` ($25/m²), `PanelCompleted` pays `SectionBonus` ($500) once when every panel of a section is ≥98% clean. Level has 6×8 panels, 2 sections.
- `WBP_HUD`: money, facade %, rope length; refreshed 5 Hz.
Verified in PIE (scripted input): hanging rest on glass, winch 5→10 m, sideways swing, push-off ~4 m and return, cleaning visible, money accrues, section bonus once.
Known gaps / next: real hands-on tuning (push strength, wall accel, mouse sensitivity); fast mouse moves skip cells (stamp per tick, no swept stroke); camera edge-pan not done (RMB look only); no body/legs; rope has no collision; P1 = 2-player listen-server test.
Gotchas: first SCS component becomes root (gave panel an unscaled `Root`); build_graph can't bind function locals (use `S_*` scratch members); Set node output pin is `Output_Get`; harmless "ReturnNode Exec pin" compile warnings.

## 2026-11-03 — Step 0: project setup
- Created C++ project `WindowCleaning` (blank module, UE 5.8) at `C:\Dev\Unreal\WindowCleaning`.
- Plugins: Unreal MCP, ToolsetRegistry, EditorToolset, Python, VibeUE (fresh clone), EnhancedInput, CableComponent.
- Editor build OK (VS 2022 14.44). MCP autostart configured.
- Next: P0 — test level (gray facade), BP character hanging on rope (winch W/S, A/D, Space push), mouse cleaning tool + cleaning grid, HUD %.
