"""UI step 3: menu backgrounds and dimmers fill the screen (stretched canvas slot: Position/Size map to the offsets;
the default size 100x30 left an uncovered strip on the right and at the bottom)."""
import unreal, os, traceback
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/") + "/Tools/ui/ui_step2.py", encoding="utf-8").read().split("try:\n    # ----")[0])   # helpers only
out.clear()
try:
    for mm in (f"{UI}/WBP_MainMenu", f"{UI}/WBP_GameMenu", f"{UI}/WBP_Settings"):
        if not EAL.does_asset_exist(mm):
            continue
        for k in ("Position X", "Position Y", "Size X", "Size Y"):
            sp(mm, "Bg", k, "0")
        if not any(s.widget_name == "Bg" and s.slot_info.offsets.right == 0 for s in WS.get_widget_snapshot(mm)):
            sp(mm, "Bg", "Offsets", "(Left=0,Top=0,Right=0,Bottom=0)")
            sp(mm, "Bg", "LayoutData.Offsets", "(Left=0,Top=0,Right=0,Bottom=0)")
        log("Bg slot", mm, [s.slot_info.offsets for s in WS.get_widget_snapshot(mm) if s.widget_name == "Bg"])
        finish(mm)
except Exception:
    log("ERR", traceback.format_exc())
open(os.path.join(unreal.Paths.project_saved_dir(), "claude_out.txt"), "w", encoding="utf-8").write("\n".join(out))
print("WCLOG step3b done")
