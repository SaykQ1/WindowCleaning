# PIE only: stop the lift, put the player on the gondola deck and board it (ServerBoard)
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
w = unreal.UnrealEditorSubsystem().get_game_world()
out = []
g = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == "BP_Gondola_C")
g.call_method("ChangeHold", (1, 0))
gl = g.get_actor_location()
p = unreal.GameplayStatics.get_player_controller(w, 0).get_controlled_pawn()
p.set_actor_location(unreal.Vector(gl.x - 40, gl.y, gl.z + 120), False, True)
try:
    p.call_method("ServerBoard"); out.append("board ok")
except Exception as e:
    out.append(f"board ERR {e}")
for n in ("bOnGondola", "bOnFoot"):
    try: out.append(f"{n}={p.get_editor_property(n)}")
    except Exception as e: out.append(f"{n} ? {e}")
out.append(f"gondola {gl} LiftZ={g.get_editor_property('LiftZ')} pawn {p.get_actor_location()}")
open(ROOT + "/Saved/claude_lift.txt", "w").write("\n".join(out))
