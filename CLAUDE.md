# Window Cleaning Co-op · Agent Front Door

1-8 player co-op, first-person window cleaners hanging on ropes outside a skyscraper. UE 5.8.

## Read first (every session)
- `PROGRESS.md` (top entry = where we stopped)
- `docs/gdd.md` (living GDD v0.3; provisional unless marked confirmed)
- `docs/decisions.md` (decisions made with the developer)

## Rules
- Talk to the user in Turkish; code, asset names and docs in English.
- **C++ only for online/EOS** (sessions, login, invites). Everything else is Blueprint, under `/Game/WindowCleaning/`.
- Small, testable steps. Ask before major design decisions; never silently invent answers to GDD open questions.
- Multiplayer from day one: every gameplay BP must be written with server authority / replication in mind.
- Tuning numbers in DataTables / data assets, not hard-coded in graphs.
- After a step works: update PROGRESS.md, commit (`[step]: what changed`).

## Paths & build
- Project lives at `C:\Dev\Unreal\WindowCleaning` — NOT under the user profile: MSVC fails on the `Ö` in `C:\Users\Ömer` (C1083 on PCH paths). Keep all C++ work on ASCII paths.
- Build: `UnrealBuildTool.exe WindowCleaningEditor Win64 Development -Project=C:\Dev\Unreal\WindowCleaning\WindowCleaning.uproject -WaitMutex` (from PowerShell; Bash cannot call the .bat with spaces).

## Editor access
- Unreal native MCP at `http://127.0.0.1:8000/mcp` (`.mcp.json`) + VibeUE (vendored copy of github.com/kevinpbuckley/VibeUE @4b0486e, 2026-10-31). Auto-starts via `Config/DefaultEditorPerProjectUserSettings.ini`.
- Fallback from any session: `python -I Tools/mcp.py ping|list|py file.py|call tool '{json}'`.
- Prefer `execute_python_code` batches; load VibeUE skills via ListSkills/GetSkills before using a domain.
