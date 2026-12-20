"""Wind gust look (roadmap Phase 4): streaks of wind sweeping past the camera while a gust blows.

Why not Niagara: this project has no engine NiagaraToolsets and VibeUE's Niagara services only tune existing systems,
so a Niagara system cannot be built from these scripts. The streaks are cheap without it: one instanced static mesh of
thin planes around the camera, and the sliding is done on the GPU (M_WindStreak, World Position Offset), so the
Blueprint only moves the actor to the camera and sets two material values per frame.

M_WindStreak     unlit translucent white streak; GustAmount (0..1) fades it, GustDir (+1 / -1) picks the side the
                 streaks fly to (camera right axis), each instance slides at its own phase (PerInstanceRandom)
BP_WindStreaks   local only (never replicated): BeginPlay scatters Count planes in a box in front of the camera;
                 Tick follows the player camera and reads the replicated gust times from BP_CleaningGameState
                 (GustStartAt / GustEndAt / GustDir, server clock), so every player sees the gust at the same time
WBP_HUD (08_goal_hud.py) spawns one per local player when the HUD is built.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
MEL = unreal.MaterialEditingLibrary
KML, KSL = "KismetMathLibrary", "KismetSystemLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
MD = "/Game/WindowCleaning/Materials"
GSC = "BP_CleaningGameState_C"

# ------------------------------------------------------------------ M_WindStreak
mp = f"{MD}/M_WindStreak"
if EAL.does_asset_exist(mp):
    mat = unreal.load_asset(mp)
    MEL.delete_all_material_expressions(mat)
else:
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_WindStreak", MD, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("two_sided", True)
mat.set_editor_property("used_with_instanced_static_meshes", True)
E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)


def sparam(name, v, x, y):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", v)
    return e


cus = E(unreal.MaterialExpressionCustom, -500, 0)
cus.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
cus.set_editor_property("description", "WindPhase")
# phase 0..1 per instance: own speed and start from PerInstanceRandom
cus.set_editor_property("code", "return frac(T * (1.0 + 0.8 * R) + R * 7.13);")
ins = []
for n in ("T", "R"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cus.set_editor_property("inputs", ins)
tm = E(unreal.MaterialExpressionTime, -800, -60)
pir = E(unreal.MaterialExpressionPerInstanceRandom, -800, 40)
MEL.connect_material_expressions(tm, "", cus, "T")
MEL.connect_material_expressions(pir, "", cus, "R")
amount = sparam("GustAmount", 0.0, -500, 200)
gdir = sparam("GustDir", 1.0, -500, 300)
travel = sparam("Travel", 700.0, -500, 400)       # cm a streak slides before it wraps (about the view width at 4 m)
# WPO = actor right (world) * GustDir * (phase - 0.5) * Travel
right = E(unreal.MaterialExpressionTransform, -300, 500)
right.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
right.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
rv = E(unreal.MaterialExpressionConstant3Vector, -500, 500)
rv.set_editor_property("constant", unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
MEL.connect_material_expressions(rv, "", right, "")


def op(cls, a, b, x, y):
    e = E(cls, x, y)
    for pin, v in (("A", a), ("B", b)):
        if isinstance(v, (int, float)):
            e.set_editor_property("const_" + pin.lower(), float(v))
        else:
            MEL.connect_material_expressions(v, "", e, pin)
    return e


MUL, ADD, SUB = unreal.MaterialExpressionMultiply, unreal.MaterialExpressionAdd, unreal.MaterialExpressionSubtract
slide = op(MUL, op(MUL, op(SUB, cus, 0.5, -300, 0), travel, -150, 0), gdir, 0, 0)
wpo = op(MUL, right, slide, 150, 300)
MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
# opacity: soft ends along the streak (plane V) * fade in / out over the slide * GustAmount
tc = E(unreal.MaterialExpressionTextureCoordinate, -800, 700)
mask = E(unreal.MaterialExpressionComponentMask, -650, 700)
for c, on in (("r", True), ("g", True), ("b", False), ("a", False)):
    mask.set_editor_property(c, on)
MEL.connect_material_expressions(tc, "", mask, "")
ends = E(unreal.MaterialExpressionCustom, -450, 700)
ends.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
# soft on all sides (whichever UV axis runs along the streak) and faded at both ends of the slide
ends.set_editor_property("code", "float2 uv = saturate(V); return sin(3.14159 * uv.x) * sin(3.14159 * uv.y) * sin(3.14159 * saturate(P));")
ins2 = []
for n in ("V", "P"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins2.append(ci)
ends.set_editor_property("inputs", ins2)
MEL.connect_material_expressions(mask, "", ends, "V")
MEL.connect_material_expressions(cus, "", ends, "P")
opac = op(MUL, op(MUL, ends, amount, -250, 700), sparam("StreakOpacity", 0.6, -450, 850), -100, 700)
MEL.connect_material_property(opac, "", unreal.MaterialProperty.MP_OPACITY)
col = E(unreal.MaterialExpressionConstant3Vector, -250, 900)
col.set_editor_property("constant", unreal.LinearColor(0.95, 0.97, 1.0, 1.0))
MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(mat)
EAL.save_asset(mp)
diag = unreal.MaterialNodeService.get_material_diagnostics(mp)
print("M_WindStreak", diag.is_compiled_ok, list(diag.compile_errors))

# ------------------------------------------------------------------ BP_WindStreaks
bp = f"{BPD}/BP_WindStreaks"
ensure_bp(bp, unreal.Actor)
BS.set_property(bp, "bReplicates", "False")
if not BS.component_exists(bp, "Streaks"):
    BS.add_component(bp, "InstancedStaticMeshComponent", "Streaks", "")
BS.set_component_property(bp, "Streaks", "StaticMesh", "/Engine/BasicShapes/Plane.Plane")
BS.set_component_property(bp, "Streaks", "OverrideMaterials", f'("{mp}.M_WindStreak")')
BS.set_component_property(bp, "Streaks", "CastShadow", "False")
BS.set_component_property(bp, "Streaks", "BoundsScale", "8.0")   # the GPU slides streaks a few metres: keep them from culling
BS.set_collision_settings(bp, "Streaks", "NoCollision", "", "NoCollision", {})
for n, t, d, e in (("Count", "int", "120", True), ("MID", "UMaterialInstanceDynamic", "", False),
                   ("Amount", "float", "0.0", False), ("S_I", "int", "0", False)):
    var(bp, n, t, d, editable=e)
compile_bp(bp)

# BeginPlay: dynamic material + Count planes scattered in a box in front of the camera
clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
gv = lambda n: R(g.get(n), n)
bpl = g.event("ReceiveBeginPlay")
streaks = lambda: R(g.get("Streaks"), "Streaks")
mid = g.call("PrimitiveComponent", "CreateDynamicMaterialInstance", target=streaks(), ElementIndex=0, SourceMaterial=f"{mp}.M_WindStreak")
smid = g.set("MID", R(mid))
loop = g.macro("ForLoop", FirstIndex=1, LastIndex=gv("Count"))
# plain random (a pure MakeRandomStream node is rebuilt on every read, so the "FromStream" calls all gave the same
# numbers and every streak sat on the same spot)
rf = lambda lo, hi: R(g.call(KML, "RandomFloatInRange", Min=lo, Max=hi))
# plane: 100 x 100 in local XY facing +Z; pitch 90 turns it to face the camera (local X): its Y stays horizontal (the
# streak's length, 2-4 m, the axis the wind slides it along) and its X becomes vertical (thickness, a few cm)
xf = g.call(KML, "MakeTransform",
            Location=R(g.call(KML, "MakeVector", X=rf(140.0, 650.0), Y=rf(-550.0, 550.0), Z=rf(-260.0, 300.0))),
            Rotation=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=90.0, Yaw=0.0)),
            Scale=R(g.call(KML, "MakeVector", X=rf(0.06, 0.12), Y=rf(1.5, 3.5), Z=1.0)))   # 7-15 cm: thinner vanished at range
add = g.call("InstancedStaticMeshComponent", "AddInstance", target=streaks(), InstanceTransform=R(xf), bWorldSpace="false")
hide = g.call("Actor", "SetActorHiddenInGame", bNewHidden="true")
g.exec_(bpl, mid, smid, (loop, "execute"))
g.exec_((loop, "LoopBody"), add)
g.exec_((loop, "Completed"), hide)

# Tick: follow the camera; Amount eases to 1 during [GustStartAt, GustEndAt) (server clock) and back to 0
tick = g.event("ReceiveTick")
dt = (tick, "DeltaSeconds")
cm = g.call("GameplayStatics", "GetPlayerCameraManager", PlayerIndex=0)
okc = g.branch(R(g.call(KSL, "IsValid", Object=R(cm))))
mv = g.call("Actor", "K2_SetActorLocationAndRotation",
            NewLocation=R(g.call("PlayerCameraManager", "GetCameraLocation", target=R(cm))),
            NewRotation=R(g.call("PlayerCameraManager", "GetCameraRotation", target=R(cm))), bSweep="false", bTeleport="true")
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
mg = lambda m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
now = R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsr))
on = g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_DoubleDouble", A=now, B=mg("GustStartAt"))),
            B=R(g.call(KML, "Less_DoubleDouble", A=now, B=mg("GustEndAt"))))
sA = g.set("Amount", R(g.call(KML, "FInterpTo_Constant", Current=gv("Amount"), DeltaTime=dt, InterpSpeed=2.5,
                              Target=R(g.call(KML, "SelectFloat", A=1.0, B=0.0, bPickA=R(on))))))
p1 = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=gv("MID"), ParameterName="GustAmount", Value=gv("Amount"))
p2 = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=gv("MID"), ParameterName="GustDir", Value=mg("GustDir"))
vis = g.call("Actor", "SetActorHiddenInGame", bNewHidden=R(g.call(KML, "LessEqual_DoubleDouble", A=gv("Amount"), B=0.001)))
g.exec_((tick, "then"), (okc, "execute"))
g.exec_((okc, "then"), mv, (gsc, "execute"))
g.exec_((gsc, "then"), sA, p1, p2, vis)
g.flush()
ok = compile_bp(bp)
print("wind streaks", ok)
if ok[0]:
    EAL.save_asset(bp)
