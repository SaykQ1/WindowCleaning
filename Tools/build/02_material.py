"""Glass + mullion materials and the textures they use (made by `python Tools/textures/make_textures.py`).

M_Glass: coated curtain-wall glass under a textured dirt layer. Each panel's CleanMask render target (R: 0 dirty .. 1 clean,
row 0 = top, 4 px per gameplay cell, painted with soft brush stamps) wipes the dirt; a noise threshold keeps the border ragged
and half-cleaned areas show wipe smears instead of an even fade. Rebuilt in place so panel references stay valid.
"""
import os
import unreal
MEL = unreal.MaterialEditingLibrary
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/interior.py", encoding="utf-8").read())
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
D = "/Game/WindowCleaning/Materials"
TD = "/Game/WindowCleaning/Textures"
TEX_SRC = WC_ROOT + "/Tools/textures/out"

# ---------------------------------------------------------------- textures
tasks = []
for fn in sorted(os.listdir(TEX_SRC)):
    if fn.endswith(".png"):
        t = unreal.AssetImportTask()
        for k, v in {"filename": os.path.join(TEX_SRC, fn), "destination_path": TD, "automated": True,
                     "replace_existing": True, "save": False}.items():
            t.set_editor_property(k, v)
        tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for name in ("T_GlassDirt", "T_BrushRound", "T_BrushBlade"):
    tex = unreal.load_asset(f"{TD}/{name}")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS if name == "T_GlassDirt"
                            else unreal.TextureCompressionSettings.TC_DEFAULT)
    if name != "T_GlassDirt":
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP if name == "T_GlassDirt" else unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    EAL.save_asset(f"{TD}/{name}")
    print("texture", name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y())

if EAL.does_asset_exist(f"{TD}/T_MysteryAtlas"):     # Victor's dust drawings (make_mystery.py): colour, sRGB, with alpha
    tex = unreal.load_asset(f"{TD}/T_MysteryAtlas")
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    EAL.save_asset(f"{TD}/T_MysteryAtlas")
    print("texture T_MysteryAtlas", tex.blueprint_get_size_x(), tex.blueprint_get_size_y())


def material(name):
    path = f"{D}/{name}"
    if EAL.does_asset_exist(path):
        mat = unreal.load_asset(path)
        MEL.delete_all_material_expressions(mat)
        return mat, path
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew()), path


mat, P = material("M_Glass")
E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)


def vparam(name, rgb, x, y):
    e = E(unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.0))
    return e


def sparam(name, v, x, y):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def link(src, dst, pin, out=""):
    MEL.connect_material_expressions(src, out, dst, pin)


def op(cls, a, b, x, y):
    """binary op; a/b are expressions, (expr, output) tuples, or floats (constants)."""
    e = E(cls, x, y)
    for pin, v in (("A", a), ("B", b)):
        if isinstance(v, (int, float)):
            e.set_editor_property("const_" + pin.lower(), float(v))
        elif isinstance(v, tuple):
            link(v[0], e, pin, v[1])
        else:
            link(v, e, pin)
    return e


def unary(cls, a, x, y, out=""):
    e = E(cls, x, y)
    link(a, e, "", out)
    return e


def lerp(a, b, alpha, x, y):
    e = E(unreal.MaterialExpressionLinearInterpolate, x, y)
    for pin, v in (("A", a), ("B", b)):
        if isinstance(v, (int, float)):
            e.set_editor_property("const_" + pin.lower(), float(v))
        elif isinstance(v, tuple):
            link(v[0], e, pin, v[1])
        else:
            link(v, e, pin)
    if isinstance(alpha, tuple):
        link(alpha[0], e, "Alpha", alpha[1])
    else:
        link(alpha, e, "Alpha")
    return e


ADD, SUB, MUL = unreal.MaterialExpressionAdd, unreal.MaterialExpressionSubtract, unreal.MaterialExpressionMultiply
SAT = unreal.MaterialExpressionSaturate

# UVs: panel cube face UV 0..1, V = 0 at the top (matches the mask rows)
tc = E(unreal.MaterialExpressionTextureCoordinate, -2200, 0)
tv = E(unreal.MaterialExpressionComponentMask, -2000, 120)
for c, on in (("r", False), ("g", True), ("b", False), ("a", False)):
    tv.set_editor_property(c, on)
link(tc, tv, "")
# per-panel horizontal offset of the dirt texture from the panel's world position
opos = E(unreal.MaterialExpressionObjectPositionWS, -2200, -300)
hashv = E(unreal.MaterialExpressionConstant3Vector, -2200, -180)
hashv.set_editor_property("constant", unreal.LinearColor(0.00123, 0.00071, 0.00037, 0))
dot = E(unreal.MaterialExpressionDotProduct, -2000, -260)
link(opos, dot, "A"); link(hashv, dot, "B")
offu = unary(unreal.MaterialExpressionFrac, dot, -1850, -260)
zero = E(unreal.MaterialExpressionConstant, -1850, -160)
off2 = E(unreal.MaterialExpressionAppendVector, -1700, -220)
link(offu, off2, "A"); link(zero, off2, "B")
aspect = E(unreal.MaterialExpressionConstant2Vector, -2200, -60)
aspect.set_editor_property("r", 1.2); aspect.set_editor_property("g", 1.0)
duv = op(ADD, op(MUL, tc, aspect, -1850, -40), off2, -1550, -120)

dirt = E(unreal.MaterialExpressionTextureSample, -1350, -120)
dirt.set_editor_property("texture", unreal.load_asset(f"{TD}/T_GlassDirt"))
dirt.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
link(duv, dirt, "UVs")

mask = E(unreal.MaterialExpressionTextureSampleParameter2D, -1350, 250)
mask.set_editor_property("parameter_name", "CleanMask")
mask.set_editor_property("texture", unreal.load_asset("/Engine/EngineResources/Black"))
mask.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
                         if unreal.load_asset("/Engine/EngineResources/Black").get_editor_property("srgb") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
link(tc, mask, "UVs")
clean = (mask, "R")

amount = sparam("DirtAmount", 1.0, -1350, -380)
bottom = sparam("BottomGrime", 0.35, -1350, -470)
# grime: texture density + extra build-up along the bottom edge of every pane
acc = op(MUL, unary(SAT, op(MUL, op(SUB, tv, 0.82, -1800, 160), 3.0, -1650, 160), -1500, 160), bottom, -1350, 120)
d0 = unary(SAT, op(ADD, op(MUL, (dirt, "R"), amount, -1100, -300), acc, -950, -200), -800, -200)
# ragged clean border: dirt survives where the noise threshold is above the cleanliness
thr = op(ADD, op(MUL, (dirt, "A"), 0.75, -1100, 0), 0.12, -950, 0)
remain = unary(SAT, op(MUL, op(SUB, thr, clean, -800, 0), 8.0, -650, 0), -500, 0)
# half-cleaned areas: wipe smears (peak at 50 % clean)
half = op(MUL, op(MUL, clean, op(SUB, 1.0, clean, -800, 300), -650, 300), 4.0, -500, 300)
smear = op(MUL, op(MUL, (dirt, "G"), half, -350, 300), 0.6, -200, 300)
dust = op(MUL, op(MUL, (dirt, "B"), op(SUB, 1.0, clean, -650, 450), -500, 450), 0.4, -350, 450)
dfinal = unary(SAT, op(ADD, op(ADD, op(MUL, d0, remain, -350, -100), op(MUL, d0, smear, -50, 250), -200, -50), dust, -50, 0), 100, 0)

glass = vparam("GlassColor", (0.32, 0.58, 0.74), -350, -500)
dirtA = vparam("DirtColorA", (0.52, 0.42, 0.28), -650, -650)
dirtB = vparam("DirtColorB", (0.34, 0.27, 0.18), -650, -500)
# toon dirt: two flat tones and blobs with crisp (slightly soft) edges instead of photographic grime
tone = E(unreal.MaterialExpressionSmoothStep, -500, -700)
tone.set_editor_property("const_min", 0.62); tone.set_editor_property("const_max", 0.68)
link(dirt, tone, "Value", "R")
dcol = lerp(dirtA, dirtB, tone, -350, -650)
blob = E(unreal.MaterialExpressionSmoothStep, 150, 0)
blob.set_editor_property("const_min", 0.30); blob.set_editor_property("const_max", 0.40)
link(dfinal, blob, "Value")
opac = sparam("DirtOpacity", 0.72, -50, -300)
cover = op(MUL, blob, opac, 250, -100)
# behind the pane: a fake room (same grid as the tower: 320 cm bays, 270 cm floors, pane edges on the cell edges)
iwp = E(unreal.MaterialExpressionWorldPosition, -1100, -900)
icp = E(unreal.MaterialExpressionCameraPositionWS, -1100, -800)
icell = E(unreal.MaterialExpressionConstant3Vector, -1100, -700)
icell.set_editor_property("constant", unreal.LinearColor(320.0, 320.0, 270.0, 0))
ioff = vparam("InteriorOffset", (-200.0, 0.0, 0.0), -1100, -600)   # side-face pane joints at x = 200 + 320k
room = interior_node(mat, iwp, icp, icell, ioff, -800, -850, fallback=glass)
room, room_glow = zone_light(mat, room, iwp, -650, -1250)   # dark behind the glass until the zone is finished
behind = lerp(room, glass, sparam("GlassTint", 0.3, -650, -950), -500, -850)
# mystery drawing on the inside of the glass (roadmap 3.3): atlas cell MysteryIdx (-1 = none, set per pane by
# BP_GlassPanel from DT_Mystery). It sits behind the dirt, so cleaning the outside reveals it; a little glow keeps it
# readable in the dark, unfinished zones. MysteryFlipU mirrors it if the pane's U runs the other way.
midx = sparam("MysteryIdx", -1.0, -1100, -1500)
mflip = sparam("MysteryFlipU", 0.0, -1100, -1420)
muv = E(unreal.MaterialExpressionCustom, -900, -1460)
muv.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
muv.set_editor_property("code", "float i = max(Idx, 0.0); float u = lerp(UV.x, 1.0 - UV.x, Flip);"
                                " return float2((u + fmod(i, 4.0)) * 0.25, (saturate(UV.y) + floor(i / 4.0)) * 0.5);")
_ins = []
for _n in ("UV", "Idx", "Flip"):
    _ci = unreal.CustomInput(); _ci.set_editor_property("input_name", _n); _ins.append(_ci)
muv.set_editor_property("inputs", _ins)
link(tc, muv, "UV"); link(midx, muv, "Idx"); link(mflip, muv, "Flip")
mtex = E(unreal.MaterialExpressionTextureSample, -700, -1460)
mtex.set_editor_property("texture", unreal.load_asset(f"{TD}/T_MysteryAtlas"))
mtex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
link(muv, mtex, "UVs")
mon = unary(SAT, op(MUL, op(ADD, midx, 0.5, -900, -1600), 1000.0, -750, -1600), -600, -1600)
mink = op(MUL, (mtex, "A"), mon, -450, -1500)
mrgb = (mtex, "RGB")
behind = lerp(behind, mrgb, mink, -300, -1000)
mglow = op(MUL, op(MUL, mrgb, mink, -300, -1600), sparam("MysteryGlow", 0.35, -450, -1700), -150, -1600)
base = lerp(behind, dcol, cover, 450, -400)
MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
# lit floors glow through the clean part of the pane (dirt hides the light)
MEL.connect_material_property(op(MUL, op(ADD, room_glow, mglow, 250, -1300), op(SUB, 1.0, cover, 250, -1150), 450, -1200), "",
                              unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(lerp(sparam("GlassMetallic", 0.3, 250, 100), 0.0, cover, 450, 100), "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(lerp(sparam("GlassRoughness", 0.12, 250, 250), 0.78, cover, 450, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(lerp(0.5, 0.25, cover, 450, 400), "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(mat)
EAL.save_asset(P)
diag = unreal.MaterialNodeService.get_material_diagnostics(P)
print("compiled glass", diag.is_compiled_ok, list(diag.compile_errors), diag.expression_count)

# ---------------------------------------------------------------- M_Mullion: anodised aluminium frame
mat, P2 = material("M_Mullion")
E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)
col = vparam("Color", (0.55, 0.58, 0.64), -400, 0)
MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(sparam("Metallic", 1.0, -400, 150), "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(sparam("Roughness", 0.38, -400, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(mat)
EAL.save_asset(P2)
print("compiled mullion", unreal.MaterialNodeService.get_material_diagnostics(P2).is_compiled_ok)
