import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
BPD = "/Game/WindowCleaning/Blueprints"

# ------------------------------------------------------------------ GameMode
gm = f"{BPD}/BP_CleanerGameMode"
ensure_bp(gm, unreal.GameModeBase)
compile_bp(gm)
# write class defaults through the Blueprint (a raw CDO edit is lost on recompile and is not saved)
for prop, cls in [("DefaultPawnClass", "BP_CleanerCharacter"), ("GameStateClass", "BP_CleaningGameState"),
                  ("PlayerStateClass", "BP_CleanerPlayerState")]:
    assert BS.set_property(gm, prop, f"{BPD}/{cls}.{cls}_C"), prop
compile_bp(gm)
EAL.save_asset(gm, False)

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

import math
# lighting / sky (above the clouds)
sun = spawn(unreal.DirectionalLight, (0, 0, 30000), (0, -35, -30), "P0/Sky", "Sun")  # light travels toward +X, onto the facade
sun.light_component.set_editor_property("atmosphere_sun_light", True)
sun.light_component.set_editor_property("intensity", 10.0)
# stylized look: warm sun, slightly soft shadow edges; cool sky fill (see docs/decisions.md "Fortnite-like look")
sun.light_component.set_editor_property("light_color", unreal.Color(r=255, g=244, b=226, a=255))
sun.light_component.set_editor_property("cloud_scattered_luminance_scale", unreal.LinearColor(3.0, 3.0, 3.2, 1.0))   # white clouds, not brown
sun.light_component.set_editor_property("light_source_angle", 1.2)
sun.light_component.set_editor_property("cast_cloud_shadows", False)   # the deck sits over the city: no overcast gloom on the streets
atmo = spawn(unreal.SkyAtmosphere, (0, 0, 0), folder="P0/Sky", label="SkyAtmosphere")
atmo.get_component_by_class(unreal.SkyAtmosphereComponent).set_editor_property("sky_luminance_factor", unreal.LinearColor(1.7, 1.8, 2.0, 1.0))   # brighter blue sky
atmo.get_component_by_class(unreal.SkyAtmosphereComponent).set_editor_property("aerial_pespective_view_distance_scale", 0.5)   # less milky distance
sky = spawn(unreal.SkyLight, (0, 0, 30000), folder="P0/Sky", label="SkyLight")
sky.light_component.set_editor_property("real_time_capture", True)
# movable: a stationary sky light needs baked lighting (none here, GI method None) and left every shadow pitch black
sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky.light_component.set_editor_property("intensity", 1.0)   # stronger fill washed out every shadow (stylized needs sun/shade contrast)
sky.light_component.set_editor_property("lower_hemisphere_is_black", False)
sky.light_component.set_editor_property("lower_hemisphere_color", unreal.LinearColor(0.28, 0.34, 0.45, 1.0))
# stylized toon cloud deck (L2): ~1500 puffy clusters (BP_CloudField, M_ToonCloud) between 0.7 and 1.5 km, the roof
# (1.9 km) pierces it; clusters further out are bigger so the deck closes up towards the horizon. Seeded = identical
# on every machine. Puffs dither away within 30-120 m of the camera (MPC_Stylize CloudNear / CloudFar).
import random as _rnd
_cr = _rnd.Random(7)
cloud_field = spawn(unreal.load_class(None, "/Game/WindowCleaning/Blueprints/BP_CloudField.BP_CloudField_C"), (0, 0, 0),
                    folder="P0/Sky", label="CloudField")
_isms = sorted(cloud_field.get_components_by_class(unreal.InstancedStaticMeshComponent), key=lambda c: c.get_name())
assert len(_isms) == 6, "BP_CloudField ISMs (run 05d_clouds)"
for _c in _isms:
    _c.clear_instances()
for _k in range(1500):
    _r = 2500000.0 * math.sqrt(_cr.random())
    _a = _cr.uniform(0, 2 * math.pi)
    _s = _cr.uniform(0.7, 1.5) * (1.0 + _r / 800000.0)
    _t = unreal.Transform(unreal.Vector(math.cos(_a) * _r, math.sin(_a) * _r, _cr.uniform(70000, 130000)),
                          unreal.Rotator(0, 0, _cr.uniform(0, 360)), unreal.Vector(_s, _s, _s * _cr.uniform(0.8, 1.1)))
    _isms[_k % 6].add_instance(_t, True)
fog = spawn(unreal.ExponentialHeightFog, (0, 0, 0), folder="P0/Sky", label="Fog")
fog.component.set_editor_property("fog_density", 0.003)         # light haze only: crisp, saturated city
fog.component.set_editor_property("fog_height_falloff", 0.35)
fog.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.45, 0.62, 0.9, 1.0))   # blue aerial haze
# toon look everywhere: unbound post-process volume with M_ToonPost (cel bands + ink outlines, see 02d_toon.py)
ppv = spawn(unreal.PostProcessVolume, (0, 0, 0), folder="P0/Sky", label="ToonPost")
ppv.set_editor_property("unbound", True)
pps = ppv.get_editor_property("settings")
wb = unreal.WeightedBlendables()
blend = unreal.WeightedBlendable()
blend.set_editor_property("weight", 1.0)
blend.set_editor_property("object", unreal.load_asset("/Game/WindowCleaning/Materials/M_ToonPost"))
wb.set_editor_property("array", [blend])
pps.set_editor_property("weighted_blendables", unreal.WeightedBlendables())   # outlines dropped (developer); M_ToonPost kept but unused
for k, v in {"override_auto_exposure_method": True, "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
             "override_auto_exposure_apply_physical_camera_exposure": True, "auto_exposure_apply_physical_camera_exposure": False,
             "override_auto_exposure_bias": True, "auto_exposure_bias": -0.7, "override_color_saturation": True,
             "color_saturation": unreal.Vector4(1.2, 1.2, 1.2, 1.0)}.items():   # fixed: street canyons made auto exposure blow out the sunlit facades
    pps.set_editor_property(k, v)
# stylized grade: cool shadows, warm highlights, a little bloom + vignette, soft AO
for k, v in {"override_color_contrast": True, "color_contrast": unreal.Vector4(1.05, 1.05, 1.05, 1.0),
             "override_color_gain_shadows": True, "color_gain_shadows": unreal.Vector4(0.9, 0.96, 1.12, 1.0),
             "override_color_gain_highlights": True, "color_gain_highlights": unreal.Vector4(1.04, 1.0, 0.95, 1.0),
             "override_bloom_intensity": True, "bloom_intensity": 0.6,
             "override_vignette_intensity": True, "vignette_intensity": 0.25,
             "override_ambient_occlusion_intensity": True, "ambient_occlusion_intensity": 0.6,
             "override_dynamic_global_illumination_method": True,   # Lumen would need mesh distance fields for a 6 M tri city
             "dynamic_global_illumination_method": unreal.DynamicGlobalIlluminationMethod.NONE}.items():
    try:
        pps.set_editor_property(k, v)
    except Exception as ex:
        print("post setting skipped", k, ex)
ppv.set_editor_property("settings", pps)

# skyscraper core: square tower, front facade plane at X = 0, building extends into +X, glass on all 4 faces
import math
COLS, ROWS, PW, PH, GAP = 6, 8, 300.0, 250.0, 20.0
BASE_Z = 550.0                       # bottom glass row just above the street entrance
W = COLS * (PW + GAP) + 400          # square footprint (cm)
top = 191380.0                       # roof at ~1.9 km (developer: halve the 3.8 km tower)
GONDOLA_Z = 5.0                      # gondola floor parked at street level in front of the entrance
ENTRANCE_Y = -700.0                  # entrance door centre on the front face (gondola sits at Y = 0)
ENV = "/Game/WindowCleaning/Environment"
def mesh_actor(label, mesh, loc, yaw=0.0, folder="P0/Building", mat=None):
    a = spawn(unreal.StaticMeshActor, loc, (0, 0, yaw), folder=folder, label=label)
    a.static_mesh_component.set_static_mesh(unreal.load_asset(mesh))
    if mat:
        a.static_mesh_component.set_material(0, unreal.load_asset(mat))
    return a


# shaft in 100 m segments: one 3.8 km box has bounds centred 190 km up and the renderer's occlusion culling
# wrongly hid it up close (the tower vanished behind its own glass panes); the world-aligned material hides the seams
SEG = 10000.0
z0 = 0.0
while z0 < top:
    h = min(SEG, top - z0)
    box(f"Tower_{int(z0 // SEG):02d}", (W / 2, 0, z0 + h / 2), (W, W, h), mat=f"{ENV}/Materials/MI_TowerShaft")
    z0 += h
# exposed structure (Tools/city/build_tower_frame.py): corner piers, a column on every pane joint, a beam on every floor,
# in 97.2 m segments up the whole shaft (the last one squeezed to end at the roof)
FSEG = 9720.0
z0, k = 0.0, 0
while z0 < top - 1:
    h = min(FSEG, top - z0)
    fr = mesh_actor(f"TowerFrame_{k:02d}", f"{ENV}/City/{'SM_TowerFrame_Base' if k == 0 else 'SM_TowerFrame_Seg'}", (0, 0, z0))
    fr.set_actor_scale3d(unreal.Vector(1, 1, h / FSEG))
    z0 += h
    k += 1


mesh_actor("TowerCrown", f"{ENV}/Meshes/SM_TowerCrown", (W / 2, 0, top), mat=f"{ENV}/Materials/MI_TowerShaft")
mesh_actor("TowerEntrance", f"{ENV}/City/SM_TowerEntranceGrand", (0, 0, 0))     # Tools/city/build_entrance.py (world coords)
sign = spawn(unreal.TextRenderActor, (-527, -730, 490), (0, 0, 180), "P0/Building", "EntranceSign")   # on the canopy fascia
for k, v in {"text": unreal.Text("SKYLINE  TOWER"), "world_size": 55.0, "horizontal_alignment": unreal.HorizTextAligment.EHTA_CENTER,
             "vertical_alignment": unreal.VerticalTextAligment.EVRTA_TEXT_CENTER,
             "text_render_color": unreal.Color(255, 205, 90, 255)}.items():
    sign.text_render.set_editor_property(k, v)

# New York around the tower: Nanite tiles from Tools/city (geometry in world coordinates, actors at the origin),
# harbour / rivers / ocean = one water slab under the land masses
import json
box("Water", (0, 0, -350), (40000000, 40000000, 100), folder="P0/City", mat=f"{ENV}/Materials/M_Water")   # 400 km
CITY = f"{ENV}/City"
manifest = json.load(open(WC_ROOT + "/Tools/city/out/manifest.json"))["tiles"]
missing = [t for t in manifest if not EAL.does_asset_exist(f"{CITY}/{t}")]
assert not missing, f"run 02c_city until 'remaining 0' first ({len(missing)} tiles missing)"
for t in manifest:
    a = mesh_actor(t, f"{CITY}/{t}", (0, 0, 0), folder="P0/City")
    a.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
print("city blocks", len(manifest), "tiles")

# street traffic (cosmetic, local on every machine): lanes from Tools/city traffic.json, cars placed here
traffic = json.load(open(WC_ROOT + "/Tools/city/out/traffic.json"))
import random as _random
trng = _random.Random(5)
tr = spawn(unreal.load_class(None, f"{BPD}/BP_Traffic.BP_Traffic_C"), (0, 0, 0), folder="P0/City", label="Traffic")
L = {"LaneStart": [], "LaneDir": [], "LaneLen": [], "LaneGroup": [], "LaneStopFirst": [], "LaneStopCount": [], "StopS": []}
C = {"CarLane": [], "CarS": [], "CarV": [], "CarLeader": [], "CarNext": [], "CarType": [], "CarHalf": [], "CarColor": [], "CarInst": []}
HALF = json.load(open(WC_ROOT + "/Tools/city/out/manifest.json"))["vehicles"]
TYPE_MESH = ["SM_Car", "SM_Taxi", "SM_Suv", "SM_Van", "SM_Bus"]
PAINT = [(0.75, 0.10, 0.08), (0.10, 0.22, 0.55), (0.92, 0.92, 0.90), (0.08, 0.08, 0.09), (0.55, 0.57, 0.60), (0.12, 0.40, 0.25), (0.85, 0.45, 0.10)]
for li, ln in enumerate(traffic["lanes"]):
    L["LaneStart"].append(unreal.Vector(ln["start"][0] * 100, ln["start"][1] * 100, 0))
    L["LaneDir"].append(unreal.Vector(ln["dir"][0], ln["dir"][1], 0))
    length = ln["len"] * 100
    L["LaneLen"].append(length)
    L["LaneGroup"].append(0 if ln["group"] == "A" else 1)
    stops = [s * 100 for s in ln["stops"]]
    L["LaneStopFirst"].append(len(L["StopS"]))
    L["LaneStopCount"].append(len(stops))
    L["StopS"].extend(stops)
    n = 5 if ln["group"] == "A" else 2
    first = len(C["CarLane"])
    for j in range(n):
        s = (j + trng.uniform(0.0, 0.6)) * length / n
        C["CarLane"].append(li)
        C["CarS"].append(s)
        C["CarV"].append(500.0)
        C["CarLeader"].append(first + (j + 1) % n)                  # next car ahead (cyclic order never changes)
        nxt = next((L["LaneStopFirst"][li] + k for k, st in enumerate(stops) if st - 150 > s), -1)
        C["CarNext"].append(nxt)
        r = trng.random()
        right_lane = ln["group"] == "A" and li % 4 == 3          # buses keep to one avenue lane
        vt = 4 if (right_lane and r < 0.25) else (1 if r < 0.30 else 2 if r < 0.50 else 3 if r < 0.60 else 0)
        C["CarType"].append(vt)
        C["CarHalf"].append(HALF[TYPE_MESH[vt]] * 100.0)
        C["CarColor"].append(unreal.Vector(*trng.choice(PAINT)))
        C["CarInst"].append(0)
for k, v in {**L, **C}.items():
    tr.set_editor_property(k, v)
print("traffic", len(L["LaneLen"]), "lanes", len(C["CarLane"]), "cars")

# faces in rail order: (name, point on face plane, outward normal, panel yaw so local -X faces outward)
FACES = [("Front", (0, 0), (-1, 0), 0), ("Right", (W / 2, W / 2), (0, 1), -90),
         ("Back", (W, 0), (1, 0), 180), ("Left", (W / 2, -W / 2), (0, -1), 90)]
# glass on the whole tower, streamed around the gondola by BP_GlassManager (04b_glass.py)
ROWS = int((top - 600 - BASE_Z) // (PH + GAP))
gm_actor = spawn(unreal.load_class(None, f"{BPD}/BP_GlassManager.BP_GlassManager_C"), (0, 0, 0), folder="P0/Glass", label="GlassManager")
for k, v in {"FaceCenter": [unreal.Vector(cx, cy, 0) for _n, (cx, cy), _nn, _y in FACES],
             "FaceNormal": [unreal.Vector(nx, ny, 0) for _n, _c, (nx, ny), _y in FACES],
             "FaceYaw": [float(yw) for _n, _c, _nn, yw in FACES],
             "Cols": COLS, "Rows": ROWS, "BaseZ": BASE_Z, "PW": PW, "PH": PH, "Gap": GAP}.items():
    gm_actor.set_editor_property(k, v)

# roof rail: closed loop RAIL_OFF outside every face, quarter arcs around the corners; trolley hooks ride on it
anchor_z = GONDOLA_Z + 200                    # rail rides 2 m above the gondola floor
RAIL_OFF = 40.0
corners = [((0, W / 2), 180), ((W, W / 2), 90), ((W, -W / 2), 0), ((0, -W / 2), -90)]   # (corner, start angle), arcs go -90 deg
pts = []
for (kx, ky), a0 in corners:
    for k in range(5):
        a = math.radians(a0 - 22.5 * k)
        pts.append(unreal.Vector(kx + RAIL_OFF * math.cos(a), ky + RAIL_OFF * math.sin(a), anchor_z))
rail = spawn(unreal.load_class(None, f"{BPD}/BP_RoofRail.BP_RoofRail_C"), (W / 2, 0, anchor_z), folder="P0/Rail", label="RoofRail")
rail.set_editor_property("RailPoints", pts)
# rail visuals (Tools/city/build_rig.py): straight runs of SM_RailStraight (100 cm along local +Y, local +X = facade)
# stretched to each face, SM_RailCorner quarter arcs (r 40) at the corners; all ride with the rail / gondola
KWr = unreal.AttachmentRule.KEEP_WORLD
for nm, start, yaw in (("Front", (-RAIL_OFF, -W / 2), 0.0), ("Right", (0.0, W / 2 + RAIL_OFF), -90.0),
                       ("Back", (W + RAIL_OFF, W / 2), 180.0), ("Left", (W, -W / 2 - RAIL_OFF), 90.0)):
    seg = mesh_actor(f"RailBeam_{nm}", f"{ENV}/City/SM_RailStraight", (start[0], start[1], anchor_z), yaw=yaw, folder="P0/Rail")
    seg.set_actor_scale3d(unreal.Vector(1, W / 100.0, 1))
for nm, c, yaw in (("FL", (0.0, W / 2), 90.0), ("BR", (W, W / 2), 0.0), ("BL", (W, -W / 2), -90.0), ("FR", (0.0, -W / 2), 180.0)):
    mesh_actor(f"RailCorner_{nm}", f"{ENV}/City/SM_RailCorner", (c[0], c[1], anchor_z), yaw=yaw, folder="P0/Rail")
for a_ in eas.get_all_level_actors():
    if a_.get_actor_label().startswith(("RailBeam_", "RailCorner_")):
        a_.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a_.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a_.attach_to_actor(rail, "", KWr, KWr, KWr, False)

# shared gondola in front of the front face (open side towards the glass); the rail ring + hooks ride with it
gondola = spawn(unreal.load_class(None, f"{BPD}/BP_Gondola.BP_Gondola_C"), (-RAIL_OFF - 140, 0, GONDOLA_Z), folder="P0/Gondola", label="Gondola")
gondola.set_editor_property("MaxOffset", top - 600 - GONDOLA_Z)   # highest: floor 6 m below the roof, the rail still under it
KW = unreal.AttachmentRule.KEEP_WORLD
rail.attach_to_actor(gondola, "", KW, KW, KW, False)
# 8 trolley hooks on the front rail, 60 cm apart; the server gives each joining player a free one, A/D drives it
HOOKS, HOOK_GAP = 8, 60.0
anchor_cls = unreal.load_class(None, f"{BPD}/BP_RopeAnchor.BP_RopeAnchor_C")
for i in range(HOOKS):
    h = spawn(anchor_cls, (-RAIL_OFF, (i - (HOOKS - 1) / 2) * HOOK_GAP, anchor_z), folder="P0/Rail", label=f"RopeHook_{i}")
    h.set_editor_property("HookIndex", i)
    h.attach_to_actor(rail, "", KW, KW, KW, False)
# shift starts on the street in front of the entrance (late joiners are put inside the gondola by the server)
for i in range(8):
    spawn(unreal.PlayerStart, (-1000 - 150 * (i // 4), ENTRANCE_Y - 225 + 150 * (i % 4), 100), (0, 0, 15), "P0/Start", f"PlayerStart_{i}")

# world settings: game mode override
ws = unreal.EditorLevelLibrary.get_editor_world().get_world_settings()
ws.set_editor_property("default_game_mode", unreal.load_class(None, f"{gm}.BP_CleanerGameMode_C"))
les.save_current_level()
if EAL.does_asset_exist(f"{ENV}/Meshes/SM_TowerPodium"):     # replaced by the street entrance
    print("delete podium", EAL.delete_asset(f"{ENV}/Meshes/SM_TowerPodium"))
if EAL.does_directory_exist(f"{ENV}/City/_old"):              # tiles replaced by 02c_city while the map still used them
    print("old tiles removed", EAL.delete_directory(f"{ENV}/City/_old"))
for i in range(1, 7):                                          # retired OpenSCAD city blocks (Tools/city replaced them)
    if EAL.does_asset_exist(f"{ENV}/Meshes/SM_CityBlock_{i}"):
        EAL.delete_asset(f"{ENV}/Meshes/SM_CityBlock_{i}")
print("level saved", MAP, "panes on the tower:", COLS * ROWS * 4, "anchor z", anchor_z, "rail pts", len(pts))
