# Window Cleaning Co-op · Agent Front Door

1-8 player co-op, first-person window cleaners hanging on ropes outside a skyscraper. UE 5.8.

## Read first (every session)
- `PROGRESS.md`: the banner and the top entry only (= where we stopped). Older entries are history; search them when
  a step touches the same system.
- `docs/roadmap.md` (the plan: phases, order, what "done" means for each step)
- When the work touches design: `docs/gdd.md` (living GDD v0.3; provisional unless marked confirmed) and
  `docs/decisions.md` (decisions made with the developer).

## Rules
- Talk to the user in Turkish; code, asset names and docs in English.
- **C++ only for online/EOS** (sessions, login, invites). Everything else is Blueprint, under `/Game/WindowCleaning/`.
- Small, testable steps. Ask before major design decisions; never silently invent answers to GDD open questions.
- Multiplayer from day one: every gameplay BP must be written with server authority / replication in mind.
- Tuning numbers in DataTables / data assets, not hard-coded in graphs.
- After a step works: update PROGRESS.md, commit (`[step]: what changed`).

## Paths & build
- The project may live in any folder whose full path is plain ASCII (e.g. `C:\Dev\Unreal\WindowCleaning`, `D:\DGD727\WindowCleaning`) — NOT under a user profile or folder with non-ASCII letters: MSVC fails on the `Ö` in `C:\Users\Ömer` or the `ü` in `Masaüstü` (C1083 on PCH paths). Keep all C++ work on ASCII paths.
- Build scripts find the project folder themselves (`WC_ROOT`, from `unreal.Paths.project_dir()`); never hard-code a machine path in `Tools/`.
- Build: `UnrealBuildTool.exe WindowCleaningEditor Win64 Development -Project=<ProjectDir>\WindowCleaning.uproject -WaitMutex` (from PowerShell; Bash cannot call the .bat with spaces).

## Editor access
- Unreal native MCP at `http://127.0.0.1:8000/mcp` (`.mcp.json`) + VibeUE (vendored copy of github.com/kevinpbuckley/VibeUE @4b0486e, 2026-10-31). Auto-starts via `Config/DefaultEditorPerProjectUserSettings.ini`.
- Fallback from any session: `python -I Tools/mcp.py ping|list|py file.py|call tool '{json}'`.
- Prefer `execute_python_code` batches; load VibeUE skills via ListSkills/GetSkills before using a domain.
- VibeUE's own agent guide is `Plugins/VibeUE/Content/samples/AGENTS.md.sample` (334 lines): read it before the
  first VibeUE service call of a session, not every session. Do not re-run `VibeUE.GenerateAgentConfig`: it writes
  an absolute machine path back into this file.
- Optional personal MCP servers (e.g. OpenSCAD for `Tools/scad/`) go in your user scope
  (`claude mcp add --scope user ...`), not in `.mcp.json`: their paths differ per machine.

## Checks
- `python Tools/check.py` (seconds): compiles every `Tools/` script, validates the JSON configs, rejects hard-coded
  machine paths in `Tools/` and a tracked `Config/UserEngine.ini`. Runs as a Stop hook (`.claude/settings.json`).
- Gameplay changes are proven in PIE: see the `verify-in-editor` skill (`.claude/skills/`).
- `Config/UserEngine.ini` holds the EOS client secret: agents may not read it (deny rule), and it must stay
  git-ignored, because a leaked secret cannot be taken back.
