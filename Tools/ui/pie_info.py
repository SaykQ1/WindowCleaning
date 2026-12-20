import unreal, glob, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
w = unreal.UnrealEditorSubsystem().get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
pawn = pc.get_controlled_pawn() if pc else None
files = sorted(glob.glob(ROOT + "/Saved/Screenshots/**/*.png", recursive=True), key=os.path.getmtime)
out = [f"pawn={pawn} loc={pawn.get_actor_location() if pawn else None}", "shots=" + " | ".join(files[-5:])]
for p in ("bFallen", "RopeLength", "bOnGondola", "Anchor"):
    try: out.append(f"{p}={pawn.get_editor_property(p)}")
    except Exception as e: out.append(f"{p}=? {e}")
open(ROOT + "/Saved/claude_out.txt", "w").write("\n".join(out))
