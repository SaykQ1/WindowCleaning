"""Zone hazard (roadmap 4.4, AI pending review): low visibility inside the cloud deck.

The toon cloud puffs dither away around the camera (MPC_Stylize CloudNear / CloudFar, developer decision: the facade stays
visible inside the deck), so inside the deck you could see as far as on a clear day. Now a mist closes in there: the
glass in front of you stays clear (nothing closer than MistStart, 18 m), everything further fades into white, thickest
at MistEnd (120 m) -> teammates, the gondola and the street disappear. Gusts are the other hazard (they push harder
higher up: GustHighMult in BP_CleanerCharacter.CheckWind, 05_character.py).

M_CloudMist   translucent unlit, two-sided; opacity = Amount * MistMaxOpacity * ramp(SceneDepth, MistStart..MistEnd)
BP_CloudMist  local only: a 2 m sphere that follows the player camera; Amount from the camera height (0 below the deck,
              builds up over MistFadeZ, 0 again above it). Numbers in DA_Tuning, group "Clouds".
WBP_HUD (08_goal_hud.py) spawns one per screen, like the wind streaks.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
MEL = unreal.MaterialEditingLibrary
KML = "KismetMathLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
MD = "/Game/WindowCleaning/Materials"

# ------------------------------------------------------------------ M_CloudMist
mp = f"{MD}/M_CloudMist"
if EAL.does_asset_exist(mp):
    mat = unreal.load_asset(mp)
    MEL.delete_all_material_expressions(mat)
else:
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_CloudMist", MD, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("two_sided", True)
E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)


def sparam(name, v, x, y):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", v)
    return e


sd = E(unreal.MaterialExpressionSceneDepth, -700, 0)
cus = E(unreal.MaterialExpressionCustom, -400, 0)
cus.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
cus.set_editor_property("code", "float f = saturate((D - S) / max(E - S, 1.0)); return A * M * pow(f, 0.7);")
ins = []
for n in ("D", "S", "E", "A", "M"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cus.set_editor_property("inputs", ins)
MEL.connect_material_expressions(sd, "", cus, "D")
for pin, (name, v, y) in {"S": ("MistStart", 1800.0, 100), "E": ("MistEnd", 12000.0, 200), "A": ("Amount", 0.0, 300),
                          "M": ("MistMaxOpacity", 0.88, 400)}.items():
    MEL.connect_material_expressions(sparam(name, v, -700, y), "", cus, pin)
MEL.connect_material_property(cus, "", unreal.MaterialProperty.MP_OPACITY)
col = E(unreal.MaterialExpressionConstant3Vector, -400, 300)
col.set_editor_property("constant", unreal.LinearColor(0.88, 0.92, 0.98, 1.0))
MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(mat)
EAL.save_asset(mp)
d = unreal.MaterialNodeService.get_material_diagnostics(mp)
print("M_CloudMist", d.is_compiled_ok, list(d.compile_errors))

# ------------------------------------------------------------------ BP_CloudMist
bp = f"{BPD}/BP_CloudMist"
ensure_bp(bp, unreal.Actor)
BS.set_property(bp, "bReplicates", "False")
if not BS.component_exists(bp, "Mist"):
    BS.add_component(bp, "StaticMeshComponent", "Mist", "")
BS.set_component_property(bp, "Mist", "StaticMesh", "/Engine/BasicShapes/Sphere.Sphere")
BS.set_component_property(bp, "Mist", "OverrideMaterials", f'("{mp}.M_CloudMist")')
BS.set_component_property(bp, "Mist", "RelativeScale3D", "(X=4,Y=4,Z=4)")   # 2 m radius around the camera
BS.set_component_property(bp, "Mist", "CastShadow", "False")
BS.set_component_property(bp, "Mist", "TranslucencySortPriority", "100")   # over the glass panes
BS.set_collision_settings(bp, "Mist", "NoCollision", "", "NoCollision", {})
exec(open(WC_ROOT + "/Tools/build/tuning.py", encoding="utf-8").read())
for n, dflt, _c in TUNING["mist"]:
    var(bp, n, "float", str(dflt), editable=True)
var(bp, "MID", "UMaterialInstanceDynamic", "")
compile_bp(bp)
build_load_tuning(bp, "mist")

clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
gv = lambda n: R(g.get(n), n)
bpl = g.event("ReceiveBeginPlay")
lt = g.key("FUNC BP_CloudMist_C::LoadTuning")
mid = g.call("PrimitiveComponent", "CreateDynamicMaterialInstance", target=gv("Mist"), ElementIndex=0, SourceMaterial=f"{mp}.M_CloudMist")
smid = g.set("MID", R(mid))
setp = [g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=gv("MID"), ParameterName=p_, Value=gv(v_))
        for p_, v_ in (("MistStart", "MistStart"), ("MistEnd", "MistEnd"), ("MistMaxOpacity", "MistMaxOpacity"))]
g.exec_(bpl, lt, mid, smid, *setp)
tick = g.event("ReceiveTick")
cm = R(g.call("GameplayStatics", "GetPlayerCameraManager", PlayerIndex=0))
okc = g.branch(R(g.call("KismetSystemLibrary", "IsValid", Object=cm)))
loc = g.call("PlayerCameraManager", "GetCameraLocation", target=cm)
z = (g.node("function_call", {"class": KML, "function": "BreakVector"}, {"InVec": R(loc)}, "c"), "Z")
SUB = lambda a, b: R(g.call(KML, "Subtract_DoubleDouble", A=a, B=b))
DIV = lambda a, b: R(g.call(KML, "Divide_DoubleDouble", A=a, B=b))
fade = lambda: R(g.call(KML, "FMax", A=gv("MistFadeZ"), B=1.0))
up = R(g.call(KML, "FClamp", Value=DIV(SUB(z, gv("MistBottomZ")), fade()), Min=0.0, Max=1.0))     # 0 -> 1 into the deck
down = R(g.call(KML, "FClamp", Value=DIV(SUB(gv("MistTopZ"), z), fade()), Min=0.0, Max=1.0))     # 1 -> 0 out of its top
amount = R(g.call(KML, "Multiply_DoubleDouble", A=up, B=down))
mv = g.call("Actor", "K2_SetActorLocation", NewLocation=R(loc), bSweep="false", bTeleport="true")
sa = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=gv("MID"), ParameterName="Amount", Value=amount)
vis = g.call("SceneComponent", "SetVisibility", target=gv("Mist"), bPropagateToChildren="false",
             bNewVisibility=R(g.call(KML, "Greater_DoubleDouble", A=amount, B=0.001)))
g.exec_((tick, "then"), (okc, "execute"))
g.exec_((okc, "then"), mv, sa, vis)
g.flush()
ok = compile_bp(bp)
print("cloud mist", ok)
if ok[0]:
    EAL.save_asset(bp)
