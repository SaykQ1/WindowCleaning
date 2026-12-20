# PIE only: press / release the gondola's UP hold on the server (Gondola.ChangeHold) ; LIFT=1 start, LIFT=0 stop
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
LIFT = globals().get("LIFT", 1)
w = unreal.UnrealEditorSubsystem().get_game_world()
out = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    if a.get_class().get_name() == "BP_Gondola_C":
        try:
            a.call_method("ChangeHold", (1 - LIFT, LIFT) if LIFT else (1, 0))
            out.append(f"ChangeHold ok LIFT={LIFT}")
        except Exception as e:
            out.append(f"ERR {e}")
        out.append(f"LiftZ={a.get_editor_property('LiftZ')} loc={a.get_actor_location()}")
p = unreal.GameplayStatics.get_player_controller(w, 0).get_controlled_pawn()
out.append(f"pawn {p.get_actor_location()}")
open(ROOT + "/Saved/claude_lift.txt", "w").write("\n".join(out))
