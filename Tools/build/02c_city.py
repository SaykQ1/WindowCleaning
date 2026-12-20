"""Import the New York city tiles (Tools/city/out/*.glb, made by `python Tools/city/build_city.py`) as Nanite static
meshes under /Game/WindowCleaning/Environment/City and give every material slot the project material of the same name
(see NYC in 02b_environment.py). Incremental: a tile is re-imported only when its .glb changed (size + crc32 stamp in the
asset's metadata). Imports at most BATCH tiles per run so one MCP call stays short; run again until 'remaining 0'."""
import json
import os
import unreal
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
SRC = WC_ROOT + "/Tools/city/out"
DST = "/Game/WindowCleaning/Environment/City"
MATD = "/Game/WindowCleaning/Environment/Materials"
BATCH = 30
SLOTS = {"Brick": "MI_Brick", "BrickDark": "MI_BrickDark", "Brownstone": "MI_Brownstone", "Limestone": "MI_Limestone",
         "Deco": "MI_Deco", "GlassDark": "MI_GlassDark", "GlassBlue": "MI_GlassBlue", "GlassSteel": "MI_GlassSteel",
         "Concrete": "MI_City_Concrete", "Roof": "M_Roof", "Sidewalk": "M_Sidewalk", "Street": "M_Street", "Grass": "M_Grass",
         "Trees": "M_Trees", "TreesLight": "M_TreesLight", "Bark": "M_Bark", "WoodTank": "M_WoodTank", "Metal": "M_Metal", "Water": "M_Water", "Land": "M_DistantCity"}
import glob as _glob
for _pf in sorted(_glob.glob(os.path.join(os.path.dirname(SRC), "palette_*.json"))):
    SLOTS.update({n: ("MI_" if isinstance(v, dict) else "M_") + n for n, v in json.load(open(_pf)).items()})
SLOTS.update({"Pier": "M_TowerPier", "Beam": "M_TowerBeam", "Granite": "M_Granite", "Gold": "M_Gold",
              "FlagRed": "M_FlagRed", "FlagBlue": "M_FlagBlue", "FlagWhite": "M_FlagWhite", "ToonCloud": "M_ToonCloud"})
SLOTS.update({n: "M_" + n for n in ("CarBody", "CarGlass", "CarTire", "CarHeadlight", "CarTaillight", "TaxiBody", "TaxiSign",
                                   "CarHub", "CarTrim", "CarPlate", "TaxiSignText", "VanStripe", "BusBody", "BusStripe", "BusSign")})
SLOTS.update({n: "M_" + n for n in ("Paint", "Awning1", "Awning2", "Awning3", "Awning4", "Sign", "SignalBody", "Hydrant",
                                   "BinGreen", "SubwayGreen", "SubwayStairs", "GlobeLight", "LampHead")})
SLOTS.update({f"Sig{l}{g}": f"M_Sig{l}{g}" for l in ("Red", "Yel", "Grn") for g in ("A", "S")})

_mf = json.load(open(os.path.join(SRC, "manifest.json")))
PROPS = _mf.get("props", [])                 # car meshes for BP_Traffic (not placed as tiles)
manifest = _mf["tiles"] + PROPS
todo = []
for name in manifest:
    import zlib
    data = open(os.path.join(SRC, name + ".glb"), "rb").read()
    stamp = f"{len(data)}-{zlib.crc32(data):08x}"                 # content hash: unchanged tiles are not re-imported
    path = f"{DST}/{name}"
    if EAL.does_asset_exist(path) and EAL.get_metadata_tag(unreal.load_asset(path), "SourceStamp") == stamp:
        continue
    todo.append((name, stamp))
print("tiles to import", len(todo), "of", len(manifest))

for name, stamp in todo[:BATCH]:
    tmp = f"{DST}/_import/{name}"
    t = unreal.AssetImportTask()
    for k, v in {"filename": os.path.join(SRC, name + ".glb"), "destination_path": tmp, "automated": True,
                 "replace_existing": True, "save": False}.items():
        t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    sm_path = next((p for p in t.get_editor_property("imported_object_paths") if "/StaticMeshes/" in p), None)
    assert sm_path, f"no static mesh imported from {name}"
    final = f"{DST}/{name}"
    if EAL.does_asset_exist(final):
        # re-import: drop the level actors that show the old mesh (06_level re-places them), then replace the asset.
        # (consolidate_assets crashed the editor's Python after ~100 tiles, so it is not used.)
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        for a in eas.get_all_level_actors():
            if a.get_actor_label() == name:
                eas.destroy_actor(a)
        if not EAL.delete_asset(final):           # still referenced (undo buffer / map): park it, 06_level cleans _old up
            assert EAL.rename_asset(final, f"{DST}/_old/{name}_{stamp}"), f"park old {name}"
    assert EAL.rename_asset(sm_path.split(".")[0], final), f"rename {name}"
    sm = unreal.load_asset(final)
    mats = sm.get_editor_property("static_materials")
    for i, sl in enumerate(mats):
        slot = str(sl.material_slot_name)
        assert slot in SLOTS, f"{name}: unknown material slot {slot}"
        mobj = unreal.load_asset(f"{MATD}/{SLOTS[slot]}")
        assert mobj, f"{name}: material {SLOTS[slot]} missing - run 02b_environment first"
        sm.set_material(i, mobj)
    ns = sm.get_editor_property("nanite_settings")
    ns.enabled = name not in PROPS              # small instanced cars: classic meshes (per-instance colour data)
    sm.set_editor_property("nanite_settings", ns)
    EAL.set_metadata_tag(sm, "SourceStamp", stamp)
    EAL.save_asset(final)
    EAL.delete_directory(tmp)            # the importer's auto-made glTF materials and empty folders
    print("imported", name, len(mats), "slots")
EAL.delete_directory(f"{DST}/_import")

# collision: the importer gives each tile ONE convex hull around everything (the land tile's hull spans 300 km), so every
# PlayerStart is "encroached" and pawns fail to spawn. City tiles use their real triangles instead (complex as simple).
SMES = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
fixed = 0
for name in manifest:
    path = f"{DST}/{name}"
    if not EAL.does_asset_exist(path):
        continue
    sm = unreal.load_asset(path)
    bs = sm.get_editor_property("body_setup")
    if SMES.get_convex_collision_count(sm) == 0 and SMES.get_simple_collision_count(sm) == 0 and \
            bs.get_editor_property("collision_trace_flag") == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
        continue
    SMES.remove_collisions(sm)
    bs = sm.get_editor_property("body_setup")
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_asset(path)
    fixed += 1
print("collision fixed", fixed)
print("remaining", max(0, len(todo) - BATCH))
