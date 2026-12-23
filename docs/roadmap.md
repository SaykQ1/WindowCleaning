# Roadmap

> Written 2026-12-19 after a full read of the project (PROGRESS.md, GDD, decisions, C++ online code, build scripts).
> This is the order of work, not a schedule. Each step is small, has a "done when", and is checked before the next
> one starts. Items marked **(decision)** need the developer's answer first; nothing there is invented silently.

## The goal we are building towards

**The Grand Opening** (developer, 2026-12-19). Skyline Tower has stood closed and filthy for years. Its owner will
hold the grand opening on the roof, and Skyline Clean Co. has the job of a lifetime: every window, street to roof.

Three layers give the player a reason to keep going:

| Horizon | Reason | What the player sees |
|---|---|---|
| Long | Reach the roof, hold the opening | The tower split into zones; the gondola cannot rise past a zone that is not clean enough |
| Medium | Finish this zone | Zone progress on the HUD; on completion: bonus, the zone's lights come on, a note from the owner, a new hazard / shop tier |
| Short | What is behind this pane? | Rooms appear as the dirt goes; a few panes hide something extra (mystery windows) |

Why it is needed (numbers from the build scripts' default tables): one player owns every tool and upgrade after
$32,000, which is about 1 % of the tower's glass at $25 / m2 (about 7 % with 8 players). After that money has no
use, and the gondola can ride straight to the roof from the first minute.

## How we work

- Blueprints are built by `Tools/build/*.py` inside the editor. Change the script, re-run it; never hand-edit a
  graph the scripts own. After `04_state_hud` or `07_menu`, re-run `Tools/ui/ui_step2.py` + `ui_step3.py` (the
  cartoon skin is reset by those two).
- `.uasset` / `.umap` files cannot be merged. Before touching a Blueprint, say so in the team chat; pull first,
  push right after. One person per asset at a time.
- Every gameplay step is tested in PIE with 2 players (listen server + client) before it counts as done.
- After a step works: PROGRESS.md entry, commit `[step]: what changed`.

## Phase 0 — The project runs on every teammate's PC

| Step | What | Done when |
|---|---|---|
| 0.1 | Build scripts find the project folder themselves (`WC_ROOT`) instead of `C:/Dev/Unreal/WindowCleaning` / `C:/WC` | `python -I Tools/run_build.py 00_tuning` prints "compiled" from a clone in another folder |
| 0.2 | Open + build on the new clone: UBT build of the game module and the vendored VibeUE (it carries the local RPC patch) | Editor opens, `Tools/mcp.py ping` answers, `05_character` reports `rpc flags ok` |
| 0.3 | `Tools/character/out/looks.json` is git-ignored but `05_character.py` reads it: a fresh clone cannot rebuild the character. Commit that one small file (un-ignore it) | `05_character` runs on a fresh clone |
| 0.4 | `Config/UserEngine.ini` (EOS Client ID / Secret) is git-ignored: share it inside the team outside git | Menu shows "Online" instead of LAN mode on every teammate's PC |
| 0.5 | `LICENSES.md`: ithappy City Characters, Lilita One (OFL), Fab "Modern Casual Ui Pack", any other outside asset | File exists, every outside asset has source + licence |

Status 2026-12-19: 0.1, 0.2 done; 0.3 solved without the ignored file (the three speeds are mirrored in the tracked
`Tools/character/clip_speeds.json`); 0.4 and 0.5 open.
Status 2026-12-20: 0.5 done (`LICENSES.md`, PROGRESS.md "R1"; the ithappy pack is still marked VERIFY); 0.4 open.

Left alone on purpose: `.mcp.json` (OpenSCAD paths are per machine), the generated VibeUE block at the end of
CLAUDE.md, and the scratch test scripts in `Tools/ui/` (`pie_*`, `pres_*`, `tail_uat`, `no_xge` still say `C:/WC`).

## Phase 1 — The goal: zones and the Grand Opening

| Step | What | Done when |
|---|---|---|
| 1.1 | `DT_Zones` (first row, last row, share of windows needed, bonus, owner's note) + GameState: windows finished per zone, `UnlockedZone` (replicated, server-owned) | 2-player PIE: finishing windows raises the zone count on both machines |
| 1.2 | Gondola stops at the top of the highest unlocked zone; holding R there shows "Zone N is locked: x more windows" | Cannot ride past a locked zone as host or client |
| 1.3 | HUD goal line: "Zone 2 · 87 / 120 windows · next zone at 102" | Correct on host and client, survives late join |
| 1.4 | Zone complete: team bonus, team notice with the owner's note, the zone's windows light up (one material parameter by height, set on every machine from `UnlockedZone`) | Lights visible from the street after a zone; bonus paid once |
| 1.5 | Finale: last zone done -> the gondola may reach the roof -> opening moment + end summary (time, windows, money), then free play | Reachable in a shortened test tower |
| 1.6 | Save and continue (host): money, tools / upgrades, zone state, the cleaned-pane pool. There is no save at all today and the game is tens of hours long | Quit, host again, continue from the same state |
| 1.7 | Start-of-game guidance: intro film (story hook + zone rule; replaced the welcome card 2026-12-23) and a step line that follows the player (foot / gondola / rope) | A new player knows the first three actions without asking |

Status 2026-12-20: 1.7 built (PROGRESS.md "G1"); 3.1 + 3.2 built (PROGRESS.md "M1", story in docs/story.md, pending review); 3.3 built (PROGRESS.md "M2"); 3.4 built (PROGRESS.md "M3"); 2.2 measured (PROGRESS.md "P2"); Phase 4 sound + wind + music built (A1, A2, A3). Status 2026-12-19: 1.1-1.6 built and AI-tested in PIE (PROGRESS.md "Z1", "Z2", "Z3"); the zone lights still need
a human look. Zone table and economy were revised (docs/decisions.md). The finale is a team notice only so far (no
ceremony scene on the roof); end summary = m2 cleaned.

Proposed, pending review:
- Progress counts finished windows (a pane at 98 % counts), not m2: "87 / 120 windows" reads at a glance.
- Zones are not equal. The first is 2-3 floors so the first unlock comes within minutes; they grow as tools
  improve. Rough estimate, to be measured: one pane takes about a minute with the sponge, so a floor (24 panes)
  is 20+ minutes for one player.
- Threshold 85 % of a zone's windows, in the table.

**(decision)** money after the first hour: more tool tiers up the tower (GDD 8.2 lists "electric cleaner" and
"futuristic tools"), unlocked by zone? Zone bonuses sized so the next tier is affordable when the zone opens?

## Phase 2 — It holds with 8 players

| Step | What | Done when |
|---|---|---|
| 2.1 | Batch cleaning strokes: today every frame of scrubbing sends a reliable `ServerStroke` and the server multicasts it (8 players at 60 fps = about 480 reliable RPCs / s). Send 15-20 batches / s instead | Same result on screen and in money, measured RPC rate down, no reliable-buffer overflow with 8 scrubbing clients |
| 2.2 | Measure panel CPU (`ApplyStroke`, `SyncFromServer`: 3,456 cells per pane looped in Blueprint) with 8 players; optimise only if it shows | Server frame time recorded in PROGRESS.md |
| 2.3 | `ServerBuyUpgrade` with an unknown row name loops (the pay node chains back into itself): end the branch chain instead | Unknown row -> "can't upgrade" notice, no hang |
| 2.4 | Tests that are still open: two-PC join (EOS and LAN), falls + gusts with 2 players, late join with 3+ | Each has a PROGRESS.md line with the result |

Status 2026-12-19: 2.1 and 2.3 built + tested (PROGRESS.md "N1", "F2"); a latent runaway-loop bug in pane
restoring was fixed on the way. 2.2 and 2.4 open.
Status 2026-12-20: 2.2 measured (PROGRESS.md "P2"; within budget, one change); 2.4 open (needs people and two PCs).

Already next on the team's own list and unchanged by this plan: rope tangling (T2), gondola sway.

## Phase 3 — The mystery

Wanted by the developer (2026-12-19): a good story, plus extra mysteries on some windows. It rides on Phase 1:
the owner's notes are the story beats, zones are the chapters, the roof is the reveal.

| Step | What | Done when |
|---|---|---|
| 3.1 | **(decision)** Story bible, one page: what happened to the tower, who writes the notes, what waits on the roof. Proposal below | Developer approves or rewrites it |
| 3.2 | Owner's notes: one short text per zone in `DT_Zones`, shown on zone completion | All notes written, readable in order |
| 3.3 | Mystery windows: a table of pane numbers -> a picture that sits behind the dirt on the inside of the glass (writing in the dust, a hand print, an arrow, a drawing). Cleaning the outside reveals it. One extra texture layer in `M_Glass`, set per pane; no new room scenes needed | Seen by every player on the same pane, kept after the pane streams out and back |
| 3.4 | Finds log: a small list of the mystery windows the team has uncovered ("7 / 30"), saved with the game | Count matches on host and clients |
| 3.5 | Special rooms (only if 3.3 lands well): a few new room scenes for key floors, through `build_rooms.py` -> `02e_rooms` | Appear only on their floors |

Story proposal for 3.1 (not decided): the tower was finished ten years ago and its opening was cancelled the night
before. The upper floors were sealed with the party still laid out. Someone has been leaving messages on the
inside of the glass ever since, and they get more recent the higher you go. On the roof the team finds out who,
and the opening that never happened finally does. Warm and a little funny, to fit the cartoon look; not horror.

## Phase 4 — Feel

| Step | What |
|---|---|
| 4.1 | Sound (the project has none): squeegee / sponge on glass, wind + gust warning, gondola motor, rope creak, UI clicks, zone-complete sting |
| 4.2 | Music (ACE-Step 1.5, MIT): calm loop at street level, opens up above the clouds |
| 4.3 | Wind made visible (Niagara streaks during a gust) and a screen cue for the warning |
| 4.4 | Zone hazards: stronger gusts higher up, low visibility inside the cloud deck **(decision)** |

## Phase 5 — Release

- Steam session-ticket login through EOS Connect (needs the Steam App ID), a Dev sandbox in the EOS portal, client
  credentials inside packaged builds.
- Security pass before any public build: `gitleaks detect`, `trufflehog git file://. --only-verified`,
  `semgrep scan --config auto`. No release with a high finding open.
- Bump `BuildIdOverride` on every network-breaking change. Full 8-player session on real PCs.

## Order

0.1 -> 0.2 -> (0.3, 0.4 need a teammate) -> 1.1 -> 1.2 -> 1.3 -> 1.4 -> 2.1 -> 1.6 -> 3.1 -> 3.2 -> 3.3 -> rest.
2.1 comes before saving and the mystery because every later test with more than two players depends on it.
