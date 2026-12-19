import unreal
w = unreal.UnrealEditorSubsystem().get_game_world()
for c in ("DisableAllScreenMessages", "shot showui"):
    unreal.SystemLibrary.execute_console_command(w, c)
