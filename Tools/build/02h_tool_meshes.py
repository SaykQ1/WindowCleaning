"""Import the held tool meshes (Tools/city/build_tools.py -> Tools/city/out/SM_Tool_*.glb) without the city.

02c_city imports the tools together with the city tiles, which needs every tile .glb on disk (Tools/city/out is not in
git). This script imports only the tools, with 02c_city's material-slot table and the same content stamp, so a tool is
re-imported only when its .glb changed. Run `python Tools/city/build_tools.py` first.
"""
import os
import zlib
import unreal
WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
_src = open(WC_ROOT + "/Tools/build/02c_city.py", encoding="utf-8").read()
exec(_src.split("_mf = json.load(")[0])          # SRC, DST, MATD, SLOTS (material slot -> project material)

names = sorted(f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Tool_") and f.endswith(".glb") and "_Glove" not in f)
print("tool meshes on disk", names)
for name in names:
    data = open(os.path.join(SRC, name + ".glb"), "rb").read()
    stamp = f"{len(data)}-{zlib.crc32(data):08x}"
    final = f"{DST}/{name}"
    if EAL.does_asset_exist(final) and EAL.get_metadata_tag(unreal.load_asset(final), "SourceStamp") == stamp:
        print("up to date", name)
        continue
    tmp = f"{DST}/_import/{name}"
    t = unreal.AssetImportTask()
    for k, v in {"filename": os.path.join(SRC, name + ".glb"), "destination_path": tmp, "automated": True,
                 "replace_existing": True, "save": False}.items():
        t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    sm_path = next((p for p in t.get_editor_property("imported_object_paths") if "/StaticMeshes/" in p), None)
    assert sm_path, f"no static mesh imported from {name}"
    if EAL.does_asset_exist(final):
        if not EAL.delete_asset(final):
            assert EAL.rename_asset(final, f"{DST}/_old/{name}_{stamp}"), f"park old {name}"
    assert EAL.rename_asset(sm_path.split(".")[0], final), f"rename {name}"
    sm = unreal.load_asset(final)
    for i, sl in enumerate(sm.get_editor_property("static_materials")):
        slot = str(sl.material_slot_name)
        assert slot in SLOTS, f"{name}: unknown material slot {slot}"
        sm.set_material(i, unreal.load_asset(f"{MATD}/{SLOTS[slot]}"))
    ns = sm.get_editor_property("nanite_settings")
    ns.enabled = False                            # small held props: classic meshes, like 02c_city's PROPS
    sm.set_editor_property("nanite_settings", ns)
    EAL.set_metadata_tag(sm, "SourceStamp", stamp)
    EAL.save_asset(final)
    EAL.delete_directory(tmp)
    print("imported", name)
EAL.delete_directory(f"{DST}/_import")
