exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/bpkit.py", encoding="utf-8").read())
BPD = "/Game/WindowCleaning/Blueprints"

# ------------------------------------------------------------------ GameMode
gm = f"{BPD}/BP_CleanerGameMode"
ensure_bp(gm, unreal.GameModeBase)
compile_bp(gm)
gm_cdo = unreal.get_default_object(unreal.load_class(None, f"{gm}.BP_CleanerGameMode_C"))
gm_cdo.set_editor_property("default_pawn_class", unreal.load_class(None, f"{BPD}/BP_CleanerCharacter.BP_CleanerCharacter_C"))
gm_cdo.set_editor_property("game_state_class", unreal.load_class(None, f"{BPD}/BP_CleaningGameState.BP_CleaningGameState_C"))
EAL.save_asset(gm)

# ------------------------------------------------------------------ Level
MAP = "/Game/WindowCleaning/Maps/L_P0_Facade"
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if EAL.does_asset_exist(MAP):
    les.load_level(MAP)
    for a in eas.get_all_level_actors():
        if a.get_folder_path() and str(a.get_folder_path()).startswith("P0"):
            eas.destroy_actor(a)
else:
    les.new_level(MAP, False)

def spawn(cls, loc, rot=(0, 0, 0), folder="P0", label=None):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
    a.set_folder_path(folder)
    if label:
        a.set_actor_label(label)
    return a

def box(label, loc, size, folder="P0/Building", mat=None):
    a = spawn(unreal.StaticMeshActor, loc, folder=folder, label=label)
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    a.set_actor_scale3d(unreal.Vector(size[0] / 100, size[1] / 100, size[2] / 100))
    if mat:
        c.set_material(0, unreal.load_asset(mat))
    return a

# lighting / sky (above the clouds)
sun = spawn(unreal.DirectionalLight, (0, 0, 30000), (0, -35, -30), "P0/Sky", "Sun")  # light travels toward +X, onto the facade
sun.light_component.set_editor_property("atmosphere_sun_light", True)
sun.light_component.set_editor_property("intensity", 10.0)
spawn(unreal.SkyAtmosphere, (0, 0, 0), folder="P0/Sky", label="SkyAtmosphere")
sky = spawn(unreal.SkyLight, (0, 0, 30000), folder="P0/Sky", label="SkyLight")
sky.light_component.set_editor_property("real_time_capture", True)
spawn(unreal.VolumetricCloud, (0, 0, 0), folder="P0/Sky", label="Clouds")
fog = spawn(unreal.ExponentialHeightFog, (0, 0, 0), folder="P0/Sky", label="Fog")
fog.component.set_editor_property("fog_density", 0.002)

# skyscraper core: facade plane at X = 0, building extends into +X
COLS, ROWS, PW, PH, GAP = 6, 8, 300.0, 250.0, 20.0
BASE_Z = 21000.0
width = COLS * (PW + GAP) + 400
top = BASE_Z + ROWS * (PH + GAP) + 600
box("Tower", (2000, 0, top / 2), (4000, width + 2000, top))

# glass panels (sections: left half = 0, right half = 1)
panel_cls = unreal.load_class(None, f"{BPD}/BP_GlassPanel.BP_GlassPanel_C")
y0 = -(COLS * (PW + GAP)) / 2 + (PW + GAP) / 2
for c in range(COLS):
    for r in range(ROWS):
        p = spawn(panel_cls, (-4, y0 + c * (PW + GAP), BASE_Z + PH / 2 + r * (PH + GAP)), folder="P0/Glass",
                  label=f"Glass_c{c}_r{r}")
        p.set_editor_property("Width", PW)
        p.set_editor_property("Height", PH)
        p.set_editor_property("SectionId", 0 if c < COLS // 2 else 1)

# roof-top gondola placeholder + rope anchor (anchor sits on the facade line so the rope pulls you onto the glass)
anchor_z = BASE_Z + ROWS * (PH + GAP) + 250
box("Gondola_Placeholder", (-120, 0, anchor_z + 120), (180, 500, 80), folder="P0/Gondola")
# 8 hooks along the gondola's facade edge, 60 cm apart; the server gives each joining player a free one
HOOKS, HOOK_GAP = 8, 60.0
anchor_cls = unreal.load_class(None, f"{BPD}/BP_RopeAnchor.BP_RopeAnchor_C")
for i in range(HOOKS):
    h = spawn(anchor_cls, (-40, (i - (HOOKS - 1) / 2) * HOOK_GAP, anchor_z), folder="P0/Gondola", label=f"RopeHook_{i}")
    h.set_editor_property("HookIndex", i)
# spawn point only matters for the first frame: the server teleports each player under their hook
spawn(unreal.PlayerStart, (-70, 0, anchor_z - 500), (0, 0, 0), "P0", "PlayerStart")

# world settings: game mode override
ws = unreal.EditorLevelLibrary.get_editor_world().get_world_settings()
ws.set_editor_property("default_game_mode", unreal.load_class(None, f"{gm}.BP_CleanerGameMode_C"))
les.save_current_level()
print("level saved", MAP, "panels:", COLS * ROWS, "anchor z", anchor_z)
