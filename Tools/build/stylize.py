"""Stylized (bright, painterly, Fortnite-like) surface look shared by every environment material.

stylize(mat, src, x, y): wraps a float3 base colour expression:
  base colour = saturation boost + soft top-light / bottom-shade by world normal + a very large, slow tint variation
                (so long flat facades are not one dead colour)
  emissive    = soft sky-coloured rim (fresnel) that fades out with distance (no glowing city at the horizon)
All knobs live in MPC_Stylize (Material Parameter Collection), editable in the editor / at runtime; values are only
written when a parameter is first created, so editor tweaks survive re-runs.
"""
import unreal

_MEL = unreal.MaterialEditingLibrary
_EAL = unreal.EditorAssetLibrary
MPC_PATH = "/Game/WindowCleaning/Environment/Materials/MPC_Stylize"
STYLE_SCALARS = [("Saturation", 1.18), ("ShadeBottom", 0.78), ("ShadeTop", 1.08), ("TintVar", 0.06),
                 ("RimStrength", 0.35), ("RimPower", 3.0), ("RimFade", 25000.0)]
STYLE_VECTORS = [("RimColor", (0.62, 0.80, 1.0))]

_BASE_HLSL = """
float l = dot(C, float3(0.299, 0.587, 0.114));
float3 c = max(lerp(l.xxx, C, Sat), 0.0);
c *= lerp(Bot, Top, saturate(N.z * 0.5 + 0.5));
float v = sin(WP.x * 0.00021 + 1.7) * sin(WP.y * 0.00017 + 0.4) * sin(WP.z * 0.00013 + 2.1);
return c * (1.0 + Var * v);
"""
_RIM_HLSL = """
float f = pow(1.0 - saturate(dot(normalize(N), normalize(V))), Pw);
float fade = saturate(1.0 - D / max(Fade, 1.0));
return f * fade * S * RimC * (0.35 + 0.65 * C);
"""


def ensure_mpc():
    if not _EAL.does_asset_exist(MPC_PATH):
        d, n = MPC_PATH.rsplit("/", 1)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(n, d, unreal.MaterialParameterCollection,
                                                                unreal.MaterialParameterCollectionFactoryNew())
    mpc = unreal.load_asset(MPC_PATH)
    sc = list(mpc.get_editor_property("scalar_parameters"))
    have = {str(p.get_editor_property("parameter_name")) for p in sc}
    for k, v in STYLE_SCALARS:
        if k not in have:
            p = unreal.CollectionScalarParameter()
            p.set_editor_property("parameter_name", k)
            p.set_editor_property("default_value", v)
            sc.append(p)
    vc = list(mpc.get_editor_property("vector_parameters"))
    have = {str(p.get_editor_property("parameter_name")) for p in vc}
    for k, v in STYLE_VECTORS:
        if k not in have:
            p = unreal.CollectionVectorParameter()
            p.set_editor_property("parameter_name", k)
            p.set_editor_property("default_value", unreal.LinearColor(*v, 1.0))
            vc.append(p)
    mpc.set_editor_property("scalar_parameters", sc)
    mpc.set_editor_property("vector_parameters", vc)
    _EAL.save_asset(MPC_PATH)
    return mpc


def _custom(mat, code, names, x, y, desc):
    n = _MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    n.set_editor_property("code", code)
    n.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    n.set_editor_property("description", desc)
    ins = []
    for nm in names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    n.set_editor_property("inputs", ins)
    return n


def stylize(mat, src, x=200, y=-400):
    """Connects stylized base colour + rim emissive for the float3 expression `src`. Returns the base colour node."""
    mpc = ensure_mpc()

    def cp(name, dy):
        e = _MEL.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, x - 300, y + dy)
        e.set_editor_property("collection", mpc)
        e.set_editor_property("parameter_name", name)
        return e

    nrm = _MEL.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, x - 300, y - 120)
    wp = _MEL.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, x - 300, y - 60)
    base = _custom(mat, _BASE_HLSL, ["C", "N", "WP", "Sat", "Bot", "Top", "Var"], x, y, "StylizeBase")
    _MEL.connect_material_expressions(src, "", base, "C")
    _MEL.connect_material_expressions(nrm, "", base, "N")
    _MEL.connect_material_expressions(wp, "", base, "WP")
    for i, (pin, par) in enumerate((("Sat", "Saturation"), ("Bot", "ShadeBottom"), ("Top", "ShadeTop"), ("Var", "TintVar"))):
        _MEL.connect_material_expressions(cp(par, i * 50), "", base, pin)
    cam = _MEL.create_material_expression(mat, unreal.MaterialExpressionCameraVectorWS, x - 300, y + 220)
    depth = _MEL.create_material_expression(mat, unreal.MaterialExpressionPixelDepth, x - 300, y + 260)
    rim = _custom(mat, _RIM_HLSL, ["C", "N", "V", "D", "Pw", "Fade", "S", "RimC"], x + 250, y + 150, "StylizeRim")
    _MEL.connect_material_expressions(base, "", rim, "C")
    _MEL.connect_material_expressions(nrm, "", rim, "N")
    _MEL.connect_material_expressions(cam, "", rim, "V")
    _MEL.connect_material_expressions(depth, "", rim, "D")
    for i, (pin, par) in enumerate((("Pw", "RimPower"), ("Fade", "RimFade"), ("S", "RimStrength"), ("RimC", "RimColor"))):
        _MEL.connect_material_expressions(cp(par, 300 + i * 50), "", rim, pin)
    _MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    _MEL.connect_material_property(rim, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    return base
