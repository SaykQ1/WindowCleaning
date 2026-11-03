import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
print("pie world", w.get_name() if w else None)
if w:
    ch = unreal.GameplayStatics.get_player_character(w, 0)
    print("pawn", ch.get_class().get_name() if ch else None)
    if ch:
        L = ch.get_actor_location(); v = ch.get_editor_property("character_movement").get_editor_property("velocity")
        print("loc", round(L.x,1), round(L.y,1), round(L.z,1), "vel", round(v.x,1), round(v.y,1), round(v.z,1))
        for n in ["RopeLength", "bOnWall", "bToolOnGlass", "MoveInput", "ToolOffset"]:
            print(" ", n, ch.get_editor_property(n))
        print("  anchor", ch.get_editor_property("Anchor"))
        print("  mode", ch.get_editor_property("character_movement").get_editor_property("movement_mode"))
    gs = unreal.GameplayStatics.get_game_state(w)
    print("gamestate", gs.get_class().get_name(), "money", gs.get_editor_property("Money"))
