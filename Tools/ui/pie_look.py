# PIE only: turn the player's view (control rotation) relative to the current one, then take a HUD shot
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
DP = globals().get("DP", 0.0); DY = globals().get("DY", 0.0)
w = unreal.UnrealEditorSubsystem().get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
r = pc.get_control_rotation()
pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=r.pitch + DP, yaw=r.yaw + DY))
open(ROOT + "/Saved/claude_lift.txt", "w").write(f"from {r} to {pc.get_control_rotation()}")
