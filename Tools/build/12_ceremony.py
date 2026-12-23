"""The Grand Opening on the roof (roadmap 1.5: "opening moment"; the finale was a team notice only).

BP_Ceremony is local (never replicated): WBP_HUD.EnsureCeremony spawns one per screen and it parks itself at the top
of the gondola's run (gondola X/Y, roof height CableTopZ), where the crew arrives. It only READS the replicated
GameState.OpenedAt (04b_glass.py: 0 = not yet, server time of the opening, -1 = opened in an earlier session), so
every player sees the same thing, late joiners included:

  before   a "GRAND OPENING" banner on the facade above the cradle and a blue ribbon with a bow across the glass,
           the party "laid out exactly as it was ten years ago" (docs/story.md)
  opening  the ribbon is cut (both halves swing down), the string of party lights along the roof edge comes on and
           confetti falls around the gondola for ConfettiSeconds (45 s), with M_Opening and the note card (WBP_HUD)
           and every player's view cuts to the ShowCam (outside, looking at the cradle, banner and lights) for
           ShowSeconds (8 s), then blends back to their own eyes
  after    ribbon down, lights on (also after a reload: OpenedAt = -1)

Materials: M_CeremonyFlat (lit, Color parameter) with MI_CeremonyBlue / Red / White, and M_Confetti (unlit, colour
per instance from a party palette; Fall > 0 makes the instances flutter down on the GPU, the light bulbs use Fall 0).
Run after 04b_glass (OpenedAt) and before 08_goal_hud (EnsureCeremony).
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
MEL = unreal.MaterialEditingLibrary
KML, KSL = "KismetMathLibrary", "KismetSystemLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
MD = "/Game/WindowCleaning/Materials"
GSC = "BP_CleaningGameState_C"
AT = unreal.AssetToolsHelpers.get_asset_tools()


def new_material(path):
    if EAL.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)
        return m
    folder, name = path.rsplit("/", 1)
    return AT.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())


# ------------------------------------------------------------------ M_CeremonyFlat + instances (ribbon, banner, bow)
fp = f"{MD}/M_CeremonyFlat"
fm = new_material(fp)
c = MEL.create_material_expression(fm, unreal.MaterialExpressionVectorParameter, -400, 0)
c.set_editor_property("parameter_name", "Color")
c.set_editor_property("default_value", unreal.LinearColor(0.8, 0.8, 0.8, 1.0))
MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
r = MEL.create_material_expression(fm, unreal.MaterialExpressionConstant, -400, 200)
r.set_editor_property("r", 0.55)                  # satin ribbon / cloth banner
MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(fm)
EAL.save_asset(fp)
COLORS = {"Blue": (0.02, 0.18, 0.85), "Red": (0.75, 0.04, 0.03), "White": (0.9, 0.9, 0.88)}
for n, (cr, cg, cb) in COLORS.items():
    mi_path = f"{MD}/MI_Ceremony{n}"
    mi = unreal.load_asset(mi_path) if EAL.does_asset_exist(mi_path) else \
        AT.create_asset(f"MI_Ceremony{n}", MD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, fm)
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(cr, cg, cb, 1.0))
    EAL.save_asset(mi_path)
print("ceremony materials", [f"MI_Ceremony{n}" for n in COLORS])

# ------------------------------------------------------------------ M_Confetti
cp = f"{MD}/M_Confetti"
mat = new_material(cp)
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("two_sided", True)
mat.set_editor_property("used_with_instanced_static_meshes", True)
E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)


def custom(code, names, x, y, out=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
    e = E(unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("output_type", out)
    e.set_editor_property("code", code)
    ins = []
    for n in names:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    e.set_editor_property("inputs", ins)
    return e


tm = E(unreal.MaterialExpressionTime, -900, 0)
pir = E(unreal.MaterialExpressionPerInstanceRandom, -900, 100)
fall = E(unreal.MaterialExpressionScalarParameter, -900, 200)
fall.set_editor_property("parameter_name", "Fall"); fall.set_editor_property("default_value", 1400.0)
glow = E(unreal.MaterialExpressionScalarParameter, -900, 300)
glow.set_editor_property("parameter_name", "Glow"); glow.set_editor_property("default_value", 1.0)
# party palette (gold, pink, sky blue, mint, orange, white) picked by the instance's random number
col = custom("float i = floor(R * 6.0);"
             "float3 c = i < 1 ? float3(1.0, 0.75, 0.1) : i < 2 ? float3(1.0, 0.25, 0.55) : i < 3 ? float3(0.2, 0.6, 1.0) :"
             " i < 4 ? float3(0.3, 0.95, 0.55) : i < 5 ? float3(1.0, 0.45, 0.1) : float3(1.0, 1.0, 1.0);"
             "return c * G;", ("R", "G"), -600, 100)
MEL.connect_material_expressions(pir, "", col, "R")
MEL.connect_material_expressions(glow, "", col, "G")
MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
# fall: own speed and phase per piece, wraps every F cm, flutters sideways; Fall = 0 keeps it still (light bulbs)
wpo = custom("float p = frac(T * (0.05 + 0.05 * R) + R * 5.31);"
             "float s = F > 0 ? 1.0 : 0.0;"
             "return s * float3(sin(T * 2.1 + R * 40.0) * 45.0, cos(T * 1.7 + R * 23.0) * 45.0, (0.5 - p) * F);",
             ("T", "R", "F"), -600, 300)
MEL.connect_material_expressions(tm, "", wpo, "T")
MEL.connect_material_expressions(pir, "", wpo, "R")
MEL.connect_material_expressions(fall, "", wpo, "F")
MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
MEL.recompile_material(mat)
EAL.save_asset(cp)
for path in (fp, cp):
    d = unreal.MaterialNodeService.get_material_diagnostics(path)
    print(path.rsplit("/", 1)[1], d.is_compiled_ok, list(d.compile_errors))

# ------------------------------------------------------------------ BP_Ceremony components
bp = f"{BPD}/BP_Ceremony"
ensure_bp(bp, unreal.Actor)
BS.set_property(bp, "bReplicates", "False")
CUBE, SPHERE = "/Engine/BasicShapes/Cube.Cube", "/Engine/BasicShapes/Sphere.Sphere"
MI = lambda n: f'("{MD}/MI_Ceremony{n}.MI_Ceremony{n}")'
if not BS.component_exists(bp, "Root"):
    BS.add_component(bp, "SceneComponent", "Root")


def comp(name, cls, parent="Root", **props):
    if not BS.component_exists(bp, name):
        assert BS.add_component(bp, cls, name, parent), name
    for k, v in props.items():
        assert BS.set_component_property(bp, name, k, v), f"{name}.{k}"
    if cls in ("StaticMeshComponent", "InstancedStaticMeshComponent"):
        BS.set_collision_settings(bp, name, "NoCollision", "", "NoCollision", {})


# actor origin: gondola X/Y at roof height. The facade glass is ~180 cm in front (+X), the gondola floor 6 m below.
FX = 172.0                       # just in front of the glass
# banner hung on the facade between the roof edge and the top of the cradle, in front of the columns (30 cm proud of the
# glass: they cut through the "O" of OPENING, seen in the intro film 2026-12-23)
BX = 143.0
comp("BannerBack", "StaticMeshComponent", StaticMesh=CUBE, OverrideMaterials=MI("Red"),
     RelativeLocation=f"(X={BX},Y=0,Z=-95)", RelativeScale3D="(X=0.04,Y=7.2,Z=1.15)", CastShadow="False")
comp("BannerText", "TextRenderComponent", Text="GRAND  OPENING", WorldSize="72", HorizontalAlignment="EHTA_Center",
     VerticalAlignment="EVRTA_TextCenter", TextRenderColor="(R=255,G=214,B=70,A=255)",
     RelativeLocation=f"(X={BX - 4.5},Y=0,Z=-88)", RelativeRotation="(Pitch=0,Yaw=180,Roll=0)")
comp("BannerSub", "TextRenderComponent", Text="SKYLINE TOWER", WorldSize="26", HorizontalAlignment="EHTA_Center",
     VerticalAlignment="EVRTA_TextCenter", TextRenderColor="(R=255,G=255,B=255,A=255)",
     RelativeLocation=f"(X={BX - 4.5},Y=0,Z=-138)", RelativeRotation="(Pitch=0,Yaw=180,Roll=0)")
# ribbon across the glass at chest height for people standing in the cradle (floor at -600): two halves on pivots
# at their outer ends, so cutting it swings each half down; the bow sits in the middle
RZ = -470.0
comp("RibbonLPivot", "SceneComponent", RelativeLocation=f"(X={FX},Y=-270,Z={RZ})")
comp("RibbonRPivot", "SceneComponent", RelativeLocation=f"(X={FX},Y=270,Z={RZ})")
comp("RibbonL", "StaticMeshComponent", "RibbonLPivot", StaticMesh=CUBE, OverrideMaterials=MI("Blue"),
     RelativeLocation="(X=0,Y=135,Z=0)", RelativeScale3D="(X=0.02,Y=2.7,Z=0.14)", CastShadow="False")
comp("RibbonR", "StaticMeshComponent", "RibbonRPivot", StaticMesh=CUBE, OverrideMaterials=MI("Blue"),
     RelativeLocation="(X=0,Y=-135,Z=0)", RelativeScale3D="(X=0.02,Y=2.7,Z=0.14)", CastShadow="False")
comp("Bow", "StaticMeshComponent", "RibbonLPivot", StaticMesh=SPHERE, OverrideMaterials=MI("Blue"),
     RelativeLocation="(X=-3,Y=270,Z=0)", RelativeScale3D="(X=0.12,Y=0.42,Z=0.3)", CastShadow="False")
comp("PostL", "StaticMeshComponent", StaticMesh=CUBE, OverrideMaterials=MI("White"),
     RelativeLocation=f"(X={FX - 2},Y=-276,Z={RZ - 40})", RelativeScale3D="(X=0.08,Y=0.08,Z=1.1)", CastShadow="False")
comp("PostR", "StaticMeshComponent", StaticMesh=CUBE, OverrideMaterials=MI("White"),
     RelativeLocation=f"(X={FX - 2},Y=276,Z={RZ - 40})", RelativeScale3D="(X=0.08,Y=0.08,Z=1.1)", CastShadow="False")
# party lights along the roof edge and confetti around the cradle (instances added in BeginPlay)
comp("Bulbs", "InstancedStaticMeshComponent", StaticMesh=SPHERE, OverrideMaterials=f'("{cp}.M_Confetti")',
     CastShadow="False", bVisible="False")
comp("Confetti", "InstancedStaticMeshComponent", StaticMesh=CUBE, OverrideMaterials=f'("{cp}.M_Confetti")',
     CastShadow="False", bVisible="False", BoundsScale="6.0")
# the opening shot: outside the cradle, a little to the side, at banner height; the banner sits just below the
# middle of the frame so the note card (top centre) does not cover it, the cradle and the cut ribbon below it
comp("ShowCam", "CameraComponent", RelativeLocation="(X=-1050,Y=-520,Z=-150)", RelativeRotation="(Pitch=6,Yaw=24,Roll=0)",
     FieldOfView="80")
for n, t, d, e in (("ShowSeconds", "float", "8.0", True), ("bShown", "bool", "false", False), ("bBack", "bool", "false", False),
                   ("ConfettiSeconds", "float", "45.0", True), ("ConfettiCount", "int", "320", True),
                   ("BulbCount", "int", "48", True), ("RibbonDrop", "float", "78.0", True),
                   ("S_Cut", "float", "0.0", False), ("S_I", "int", "0", False)):
    var(bp, n, t, d, editable=e)
compile_bp(bp)

# ------------------------------------------------------------------ BeginPlay: park at the top of the run, fill instances
clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
gv = lambda n: R(g.get(n), n)
rf = lambda lo, hi: R(g.call(KML, "RandomFloatInRange", Min=lo, Max=hi))
bpl = g.event("ReceiveBeginPlay")
gac = g.call("GameplayStatics", "GetActorOfClass", ActorClass=f"{BPD}/BP_Gondola.BP_Gondola_C")   # not pure in 5.8
gcast = g.node("cast", {"target_class": "BP_Gondola"}, {"Object": R(gac)}, "cast")
gd = (gcast, "AsBP Gondola")
gl = g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation", target=gd)))
top = (g.node("member_get", {"member": "CableTopZ", "class": "BP_Gondola_C"}, {"self": gd}, "mg"), "CableTopZ")
park = g.call("Actor", "K2_SetActorLocation", NewLocation=R(g.call(KML, "MakeVector", X=(gl, "X"), Y=(gl, "Y"), Z=top)),
              bSweep="false", bTeleport="true")
# bulbs: a sagging string along the roof edge, 2.3 km of light would be silly: the front face only (2.3 m spans)
bloop = g.macro("ForLoop", FirstIndex=0, LastIndex=R(g.call(KML, "Subtract_IntInt", A=gv("BulbCount"), B=1)))
bi = (bloop, "Index")
by = R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Conv_IntToDouble", InInt=bi)), B=48.0))
bz = R(g.call(KML, "Multiply_DoubleDouble", A=-38.0,      # |sin|: every 2.88 m span sags down
              B=R(g.call(KML, "Abs", A=R(g.call(KML, "Sin", A=R(g.call(KML, "Multiply_DoubleDouble", A=by, B=3.14159265 / 288.0))))))))
bulb = g.call(KML, "MakeTransform",
              Location=R(g.call(KML, "MakeVector", X=FX - 6.0, Y=R(g.call(KML, "Subtract_DoubleDouble", A=by, B=1150.0)),
                                Z=R(g.call(KML, "Add_DoubleDouble", A=bz, B=-12.0)))),
              Scale=R(g.call(KML, "MakeVector", X=0.13, Y=0.13, Z=0.17)))
badd = g.call("InstancedStaticMeshComponent", "AddInstance", target=gv("Bulbs"), InstanceTransform=R(bulb), bWorldSpace="false")
# confetti: cards in a box around and above the cradle, random tilt; the material makes them fall
cloop = g.macro("ForLoop", FirstIndex=1, LastIndex=gv("ConfettiCount"))
card = g.call(KML, "MakeTransform",
              Location=R(g.call(KML, "MakeVector", X=rf(-650.0, 150.0), Y=rf(-650.0, 650.0), Z=rf(-1000.0, 300.0))),
              Rotation=R(g.call(KML, "MakeRotator", Roll=rf(0.0, 360.0), Pitch=rf(0.0, 360.0), Yaw=rf(0.0, 360.0))),
              Scale=R(g.call(KML, "MakeVector", X=0.07, Y=0.045, Z=0.004)))
cadd = g.call("InstancedStaticMeshComponent", "AddInstance", target=gv("Confetti"), InstanceTransform=R(card), bWorldSpace="false")
bmid = g.call("PrimitiveComponent", "CreateDynamicMaterialInstance", target=gv("Bulbs"), ElementIndex=0, SourceMaterial=f"{cp}.M_Confetti")
bfall = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=R(bmid), ParameterName="Fall", Value=0.0)
bglow = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=R(bmid), ParameterName="Glow", Value=6.0)
g.exec_(bpl, gac, (gcast, "execute"))
g.exec_((gcast, "then"), park, (bloop, "execute"))
g.exec_((gcast, "CastFailed"), (bloop, "execute"))
g.exec_((bloop, "LoopBody"), badd)
g.exec_((bloop, "Completed"), (cloop, "execute"))
g.exec_((cloop, "LoopBody"), cadd)
g.exec_((cloop, "Completed"), bmid, bfall, bglow)

# ------------------------------------------------------------------ Tick: follow GameState.OpenedAt
tick = g.event("ReceiveTick")
dt = (tick, "DeltaSeconds")
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
opened_at = (g.node("member_get", {"member": "OpenedAt", "class": GSC}, {"self": gsr}, "mg"), "OpenedAt")
opened = R(g.call(KML, "NotEqual_DoubleDouble", A=opened_at, B=0.0))
age = R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsr)), B=opened_at))
party = R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_DoubleDouble", A=opened_at, B=0.0)),
                 B=R(g.call(KML, "Less_DoubleDouble", A=age, B=gv("ConfettiSeconds")))))
cut = g.set("S_Cut", R(g.call(KML, "FInterpTo", Current=gv("S_Cut"), Target=R(g.call(KML, "SelectFloat", A=1.0, B=0.0, bPickA=opened)),
                                DeltaTime=dt, InterpSpeed=2.5)))
ang = R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_Cut"), B=gv("RibbonDrop")))
rl = g.call("SceneComponent", "K2_SetRelativeRotation", target=gv("RibbonLPivot"), bSweep="false", bTeleport="true",
            NewRotation=R(g.call(KML, "MakeRotator", Roll=R(g.call(KML, "Multiply_DoubleDouble", A=ang, B=-1.0)), Pitch=0.0, Yaw=0.0)))
rr = g.call("SceneComponent", "K2_SetRelativeRotation", target=gv("RibbonRPivot"), bSweep="false", bTeleport="true",
            NewRotation=R(g.call(KML, "MakeRotator", Roll=ang, Pitch=0.0, Yaw=0.0)))
vb = g.call("SceneComponent", "SetVisibility", target=gv("Bulbs"), bNewVisibility=opened, bPropagateToChildren="false")
vc = g.call("SceneComponent", "SetVisibility", target=gv("Confetti"), bNewVisibility=party, bPropagateToChildren="false")
# the opening shot (local player only): cut to ShowCam while the party is young, then back to the pawn
pc0 = R(g.call("GameplayStatics", "GetPlayerController", PlayerIndex=0))
young = R(g.call(KML, "BooleanAND", A=party, B=R(g.call(KML, "Less_DoubleDouble", A=age, B=gv("ShowSeconds")))))
show = g.branch(R(g.call(KML, "BooleanAND", A=young, B=R(g.call(KML, "Not_PreBool", A=gv("bShown"))))))
me = R(g.call("ActorComponent", "GetOwner", target=gv("ShowCam")))          # this actor (its CameraComponent is used)
toCam = g.call("PlayerController", "SetViewTargetWithBlend", target=pc0, NewViewTarget=me, BlendTime=1.5)
sShown = g.set("bShown", "true")
back = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "BooleanAND", A=gv("bShown"), B=R(g.call(KML, "Not_PreBool", A=gv("bBack"))))),
                        B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=age, B=gv("ShowSeconds"))))))
toPawn = g.call("PlayerController", "SetViewTargetWithBlend", target=pc0,
                NewViewTarget=R(g.call("Controller", "K2_GetPawn", target=pc0)), BlendTime=1.5)
sBack = g.set("bBack", "true")
g.exec_((tick, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), cut, rl, rr, vb, vc, (show, "execute"))
g.exec_((show, "then"), toCam, sShown, (back, "execute"))
g.exec_((show, "else"), (back, "execute"))
g.exec_((back, "then"), toPawn, sBack)
g.flush()
ok = compile_bp(bp)
print("ceremony", ok)
if ok[0]:
    EAL.save_asset(bp)
