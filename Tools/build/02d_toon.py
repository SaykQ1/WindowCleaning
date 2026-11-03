"""Outline look (cel bands removed 2026-11-03, developer): post-process material M_ToonPost (before DOF / TSR) placed by 06_level in an unbound PostProcessVolume.

- Cel shading: lighting = scene colour / base colour (linearised), remapped into 3 soft bands (shadow / mid / lit) and
  re-applied to the flat base colour. Fades back to the normal image with distance so the haze over the far city stays.
- Ink outlines: depth discontinuities (second derivative, so sloped ground does not draw lines) + normal creases,
  fading out with distance (no black mush on the far city).
Parameters (scalar): ToonAmount, InkWidth, InkDepth, InkCrease, InkFadeStart/End (cm), ToonFadeStart/End (cm).
"""
import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
D = "/Game/WindowCleaning/Materials"
P = f"{D}/M_ToonPost"
if EAL.does_asset_exist(P):
    mat = unreal.load_asset(P)
    MEL.delete_all_material_expressions(mat)
else:
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_ToonPost", D, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
# before DOF = before TSR/TAA: depth/normal buffers are jittered every frame, so ink + bands computed after the
# upscaler crawled ("everything jitters"); here TSR resolves and stabilises them like any other geometry edge
# before DOF = before TSR: computed on the jittered depth/normal buffers AFTER TSR the ink crawled every frame
mat.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)

E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)


def sparam(name, v, y):
    e = E(unreal.MaterialExpressionScalarParameter, -900, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def vparam(name, rgb, y):
    e = E(unreal.MaterialExpressionVectorParameter, -900, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.0))
    return e


# scene textures used by the code (connected so the material compiles with scene-texture access)
st = {}
for i, (nm, sid) in enumerate([("Col", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), ("Base", unreal.SceneTextureId.PPI_BASE_COLOR),
                               ("Depth", unreal.SceneTextureId.PPI_SCENE_DEPTH), ("Nrm", unreal.SceneTextureId.PPI_WORLD_NORMAL)]):
    e = E(unreal.MaterialExpressionSceneTexture, -900, -600 + i * 120)
    e.set_editor_property("scene_texture_id", sid)
    st[nm] = e

CODE = r"""
float2 uv = GetDefaultSceneTextureUV(Parameters, 14);
float2 px = View.BufferSizeAndInvSize.zw * InkWidth;
float3 col = Col.rgb;
float3 base = Base.rgb;
float d = Depth.r;
float3 n = normalize(Nrm.rgb);
if (d > 1.0e8) return col;                      // sky

// ---- ink: depth discontinuity (2nd derivative) + normal creases
float dl = SceneTextureLookup(uv - float2(px.x, 0), 1, false).r;
float dr = SceneTextureLookup(uv + float2(px.x, 0), 1, false).r;
float du = SceneTextureLookup(uv - float2(0, px.y), 1, false).r;
float dd = SceneTextureLookup(uv + float2(0, px.y), 1, false).r;
// 2nd derivative of INVERSE depth: 1/depth is linear across any plane in screen space, so flat ground / walls give
// ~0 and only real silhouettes ink (plain depth gave stripes on the ground at grazing angles)
float id = 1.0 / max(d, 1.0);
float lap = max(abs(1.0 / max(dl, 1.0) + 1.0 / max(dr, 1.0) - 2.0 * id), abs(1.0 / max(du, 1.0) + 1.0 / max(dd, 1.0) - 2.0 * id)) / id;
float3 nl = SceneTextureLookup(uv - float2(px.x, 0), 8, false).rgb;
float3 nr = SceneTextureLookup(uv + float2(px.x, 0), 8, false).rgb;
float3 nu = SceneTextureLookup(uv - float2(0, px.y), 8, false).rgb;
float3 nd = SceneTextureLookup(uv + float2(0, px.y), 8, false).rgb;
float crease = min(min(dot(n, normalize(nl)), dot(n, normalize(nr))), min(dot(n, normalize(nu)), dot(n, normalize(nd))));
// creases only up close: on far / thin geometry they alias into dotted lines
// no depth ink between two up-facing surfaces (lane paint, crosswalks, curbs: a few cm tall, they striped the street)
float upmin = min(min(normalize(nl).z, normalize(nr).z), min(normalize(nu).z, normalize(nd).z));
float flat = step(0.85, n.z) * step(0.85, upmin);
float ink = max(smoothstep(InkDepth, InkDepth * 2.0, lap) * (1.0 - flat), smoothstep(InkCrease, InkCrease - 0.25, crease) * (1.0 - smoothstep(2500.0, 12000.0, d)));
ink *= 1.0 - smoothstep(InkFadeStart, InkFadeEnd, d);

return lerp(col, InkColor.rgb, ink * InkOpacity);
"""
cust = E(unreal.MaterialExpressionCustom, -400, 0)
cust.set_editor_property("code", CODE)
cust.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
cust.set_editor_property("description", "ToonPost")
params = [("ToonAmount", 0.0), ("Bright", 1.0), ("ShadowLo", 0.25), ("ShadowHi", 0.45), ("InkWidth", 1.0), ("InkDepth", 0.06), ("InkCrease", 0.3), ("InkOpacity", 0.85),
          ("InkFadeStart", 40000.0), ("InkFadeEnd", 250000.0), ("ToonFadeStart", 150000.0), ("ToonFadeEnd", 900000.0)]
names = ["Col", "Base", "Depth", "Nrm"] + [p[0] for p in params] + ["InkColor"]
_ins = []
for n in names:
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", n)
    _ins.append(ci)
cust.set_editor_property("inputs", _ins)
for nm, e in st.items():
    MEL.connect_material_expressions(e, "Color", cust, nm)
for i, (nm, v) in enumerate(params):
    MEL.connect_material_expressions(sparam(nm, v, -100 + i * 90), "", cust, nm)
ink_col = vparam("InkColor", (0.02, 0.025, 0.06), 900)
MEL.connect_material_expressions(ink_col, "", cust, "InkColor")
# outlines only (developer dropped the cel bands). Runs after tonemapping: in UE 5.8 the passes before TSR (before /
# after DOF) did not hand this material a valid scene colour (grey image, or black with output alpha).
mat.set_editor_property("blendable_output_alpha", False)
MEL.connect_material_property(cust, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(mat)
EAL.save_asset(P)
diag = unreal.MaterialNodeService.get_material_diagnostics(P)
print("toon compiled", diag.is_compiled_ok, list(diag.compile_errors)[:5])
