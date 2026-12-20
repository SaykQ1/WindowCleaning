"""Cleaner characters into the project: imports Tools/character/out (built by Blender from
Tools/character/build_cleaners.py) into /Game/WindowCleaning/Characters/Cleaner/:
  SKEL_Cleaner                 the shared 44-bone skeleton (Root, Hips, ..., RightHandProp)
  SK_Cleaner_0..7              one merged skinned mesh per player slot (company colours baked into UVs)
  A_Cleaner_<clip>             every clip of looks.json, in place (root locked, no root motion)
  T_CleanerAtlas, T_Cleaner_Fabric_13, M_Cleaner (atlas through the shared stylize layer), MI_Cleaner_Fabric_13
Re-runnable: assets are replaced in place, references kept.
"""
import json
import os

import unreal

import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/stylize.py", encoding="utf-8").read())

SRC = WC_ROOT + "/Tools/character/out"
DST = "/Game/WindowCleaning/Characters/Cleaner"
TMP = DST + "/_import"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
META = json.load(open(os.path.join(SRC, "looks.json")))


def task(filename, dest, name, options=None):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(SRC, filename))
    t.set_editor_property("destination_path", dest)
    if name:
        t.set_editor_property("destination_name", name)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", False)
    if options:
        t.set_editor_property("options", options)
    TOOLS.import_asset_tasks([t])
    return list(t.get_editor_property("imported_object_paths"))


def fbx_ui(mesh, anims, skeleton=None):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("automated_import_should_detect_type", False)
    ui.set_editor_property("import_mesh", mesh)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH if mesh
                           else unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_animations", anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    if skeleton:
        ui.set_editor_property("skeleton", skeleton)
    sk = ui.get_editor_property("skeletal_mesh_import_data")
    sk.set_editor_property("import_morph_targets", False)
    sk.set_editor_property("convert_scene", True)
    sk.set_editor_property("use_t0_as_ref_pose", False)
    an = ui.get_editor_property("anim_sequence_import_data")
    an.set_editor_property("convert_scene", True)
    an.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    an.set_editor_property("remove_redundant_keys", False)
    an.set_editor_property("import_custom_attribute", False)
    return ui


# ------------------------------------------------------------------ textures + material
def texture(png, name):
    task(png, DST, name)
    tex = unreal.load_asset(f"{DST}/{name}")
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)  # palette lookups
    tex.set_editor_property("filter", unreal.TextureFilter.TF_BILINEAR)
    EAL.save_asset(f"{DST}/{name}")
    return tex


atlas = texture("T_CleanerAtlas.png", "T_CleanerAtlas")
fabrics = {}
for f in sorted(os.listdir(SRC)):
    if f.startswith("T_Cleaner_Fabric_") and f.endswith(".png"):
        base = f[len("T_Cleaner_"):-4]
        fabrics[base] = texture(f, f[:-4])

mpath = f"{DST}/M_Cleaner"
if EAL.does_asset_exist(mpath):
    mat = unreal.load_asset(mpath)
    MEL.delete_all_material_expressions(mat)
else:
    mat = TOOLS.create_asset("M_Cleaner", DST, unreal.Material, unreal.MaterialFactoryNew())
tex_e = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
tex_e.set_editor_property("parameter_name", "Atlas")
tex_e.set_editor_property("texture", atlas)
rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 250)
rough.set_editor_property("r", 0.85)
stylize(mat, tex_e)
MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
mat.set_editor_property("used_with_skeletal_mesh", True)
MEL.recompile_material(mat)
EAL.save_asset(mpath)

mats = {"M_Cleaner": mat}
for base, tex in fabrics.items():
    name = f"MI_Cleaner_{base}"
    path = f"{DST}/{name}"
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset(
        name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, mat)
    MEL.set_material_instance_texture_parameter_value(mi, "Atlas", tex)
    EAL.save_asset(path)
    mats[f"M_Cleaner_{base}"] = mi
print("material ok", list(mats))

# ------------------------------------------------------------------ meshes (slot 0 makes the skeleton)
SKEL = f"{DST}/SKEL_Cleaner"
skel = unreal.load_asset(SKEL) if EAL.does_asset_exist(SKEL) else None
for look in META["looks"]:
    i = look["slot"]
    name = f"SK_Cleaner_{i}"
    paths = task(f"{name}.fbx", DST, name, fbx_ui(True, False, skel))
    assert any(name in p for p in paths), f"{name} not imported: {paths}"
    if skel is None:
        made = f"{DST}/{name}_Skeleton"
        assert EAL.does_asset_exist(made), "no skeleton made"
        EAL.rename_asset(made, SKEL)
        skel = unreal.load_asset(SKEL)
    sk = unreal.load_asset(f"{DST}/{name}")
    slots = []
    for m in sk.get_editor_property("materials"):
        slot = str(m.get_editor_property("material_slot_name"))
        m.set_editor_property("material_interface", mats.get(slot, mat))
        slots.append(m)
    sk.set_editor_property("materials", slots)
    b = sk.get_editor_property("imported_bounds") if hasattr(sk, "imported_bounds") else sk.get_bounds()
    ext = b.box_extent
    print("mesh", name, "slots", [str(m.get_editor_property("material_slot_name")) for m in slots],
          "size cm", round(ext.x * 2), round(ext.y * 2), round(ext.z * 2))
    EAL.save_asset(f"{DST}/{name}")

# ------------------------------------------------------------------ clips
if EAL.does_directory_exist(TMP):
    EAL.delete_directory(TMP)
paths = task("A_Cleaner.fbx", TMP, "A_Cleaner", fbx_ui(False, True, skel))
clips = sorted(META["clips"], key=len, reverse=True)  # longest first: Walk_F_H before Walk_F
made = []
for p in paths:
    seq = unreal.load_asset(p)
    if not isinstance(seq, unreal.AnimSequence):
        continue
    raw = p.rsplit(".", 1)[-1]
    clip = next((c for c in clips if raw.endswith("_" + c) or raw.endswith("|" + c) or raw == c), None)
    if clip is None:
        print("ERR unknown take", raw)
        continue
    seq.set_editor_property("enable_root_motion", False)
    seq.set_editor_property("force_root_lock", True)
    dst = f"{DST}/A_Cleaner_{clip}"
    if EAL.does_asset_exist(dst):  # re-run: BP references are re-made by 05_character (it names clips by path)
        EAL.delete_asset(dst)
    EAL.rename_asset(p.split(".")[0], dst)
    EAL.save_asset(dst)
    made.append(clip)
EAL.delete_directory(TMP)
missing = sorted(set(META["clips"]) - set(made))
print("clips imported", len(made), "missing", missing)
