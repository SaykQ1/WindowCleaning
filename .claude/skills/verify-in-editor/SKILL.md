---
name: verify-in-editor
description: Prove a WindowCleaning gameplay, Blueprint or HUD change in the running UE 5.8 editor (PIE) with logs and screenshots before saying it works. Use after running a Tools/build script, and before updating PROGRESS.md.
---

# Verify in the editor

`python Tools/check.py` only proves the scripts compile. A Blueprint change is done when PIE shows it working,
with evidence (printed values, a screenshot) written into the PROGRESS.md entry.

## 1. Reach the editor
- **Same PC as the editor (normal case):** `python -I Tools/mcp.py ping`, then `python -I Tools/mcp.py py file.py`
  runs a file inside the editor (`execute_python_code`) and prints its output.
- **No MCP port (e.g. a cloud session that only shares files with the PC):** start the job runner once per editor
  session from the editor console (Cmd box at the bottom):
  `py exec(open(unreal.Paths.project_dir() + "Tools/agent/watch.py", encoding="utf-8").read())`
  It prints `WCCHECK watcher on ...`. Then write `Saved/claude/job.py`; it runs when the file ends with the line
  `# END-OF-JOB` (so a half-written file never runs), and the output lands in `Saved/claude/out.txt` (first line
  `# JOB <id>`, second `OK`/`FAIL` + seconds). Give every job a new id so you never read a stale result.

## 2. Build
- Run build scripts with `WC_ROOT` set, e.g. `exec(open(WC_ROOT + "/Tools/build/08_goal_hud.py", encoding="utf-8").read())`.
- Read every `[Graph] nodes a/b conns c/d ... success=` line: `success=False` or a missing connection is a failure,
  except the two known mid-run lines of `05_character` (see PROGRESS.md "F2").
- bpkit switches the editor language to English for the run (node titles are looked up by their English names).
  Switch back at the end: `unreal.InternationalizationLibrary.set_current_language("tr", True)`.

## 3. Play
- `unreal.WidgetService.start_pie()` / `stop_pie()`. Stopping is asynchronous: rebuild in the NEXT job, or bpkit's
  PIE guard stops the build.
- Two players: `unreal.EngineSettingsService.set_pie_settings("ListenServer", 2, True)`; put back
  `("Standalone", 1, True)` afterwards.
- One world: `unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()`. Host and client:
  `exec` `Tools/agent/pie_kit.py` first, then `server_world()`, `client_world()`, `report(tag)` (zone, money, gondola,
  HUD goal line on each world), `clean_panes(first, count)` (cleans panes through the real `ServerStroke`).
- Blueprint variables cannot be set from Python on instances ("cannot be edited on instances"); call the
  Blueprint's own function instead (`pawn.call_method("SpawnInGondola")`).
- Input: `input_sub(world).inject_input_vector_for_action(ia("IA_Clean"), unreal.Vector(1, 0, 0), [], [])`, called
  every tick from `unreal.register_slate_post_tick_callback` while the test runs.

## 4. Evidence
- Values: print them from the server AND the client world; replicated state must match.
- Screen: a screenshot of the PIE window (the editor must not be minimised: a minimised viewport does not redraw).
- Log: look for `Infinite loop`, `Accessed None` and `Runaway` in `Saved/Logs/WindowCleaning.log` after the run.

## 5. Leave it clean
PIE stopped, PIE settings back to Standalone, editor language back, no unsaved packages
(`unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()` empty), test saves deleted or restored.
