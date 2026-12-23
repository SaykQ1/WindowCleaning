import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML = "KismetMathLibrary"
PANEL = "BP_GlassPanel_C"
BPD = "/Game/WindowCleaning/Blueprints"

# ---------------------------------------------------------------- BP_RopeAnchor
anc = f"{BPD}/BP_RopeAnchor"
ensure_bp(anc, unreal.Actor)
if not BS.component_exists(anc, "Mesh"):
    BS.add_component(anc, "StaticMeshComponent", "Mesh")
# trolley hook (Tools/city/build_rig.py): origin on the rail centreline, +X towards the facade (the character turns it)
assert BS.set_component_property(anc, "Mesh", "StaticMesh", "/Game/WindowCleaning/Environment/City/SM_TrolleyHook.SM_TrolleyHook"), "hook mesh"
BS.set_component_property(anc, "Mesh", "RelativeScale3D", "(X=1.0,Y=1.0,Z=1.0)")
BS.set_collision_settings(anc, "Mesh", "NoCollision", "", "NoCollision", {})
var(anc, "HookIndex", "int", "0", editable=True)   # server hands out free hooks lowest index first
var(anc, "bTaken", "bool", "false")               # server-only bookkeeping: hook already handed out
BS.set_property(anc, "bReplicates", "True")        # characters replicate a reference to their hook
# per-hook colour (HookColor slot) + number on the plate, from HookIndex (placed hooks: known on every machine)
if not BS.component_exists(anc, "Plate"):
    BS.add_component(anc, "TextRenderComponent", "Plate", "Mesh")
for k, v in {"RelativeLocation": "(X=-17.6,Y=0,Z=-8)", "RelativeRotation": "(Pitch=0,Yaw=180,Roll=0)", "WorldSize": "7",
             "HorizontalAlignment": "EHTA_Center", "VerticalAlignment": "EVRTA_TextCenter", "TextRenderColor": "(R=30,G=30,B=36,A=255)"}.items():
    BS.set_component_property(anc, "Plate", k, v)
var(anc, "HookColors", "FLinearColor", "", array=True)
compile_bp(anc)
assert BS.set_variable_default_value(anc, "HookColors", "((R=0.95,G=0.25,B=0.2,A=1),(R=0.15,G=0.45,B=0.95,A=1),(R=0.15,G=0.75,B=0.35,A=1),(R=0.98,G=0.8,B=0.1,A=1),(R=0.75,G=0.3,B=0.85,A=1),(R=0.1,G=0.75,B=0.8,A=1),(R=0.98,G=0.5,B=0.1,A=1),(R=0.95,G=0.45,B=0.7,A=1))"), "hook colours"
clear_graph(anc, "EventGraph")
g = G(anc, "EventGraph")
bpl = g.event("ReceiveBeginPlay")
mesh = lambda: R(g.get("Mesh"), "Mesh")
mi = g.call("PrimitiveComponent", "CreateDynamicMaterialInstance", target=mesh(),
            ElementIndex=R(g.call("PrimitiveComponent", "GetMaterialIndex", target=mesh(), MaterialSlotName="HookColor")))
gi = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link(R(g.get("HookColors"), "HookColors"), (gi, "Array"))
g.link(R(g.call("KismetMathLibrary", "Percent_IntInt", A=R(g.get("HookIndex"), "HookIndex"), B=8)), (gi, "Dimension 1"))
setc = g.call("MaterialInstanceDynamic", "SetVectorParameterValue", target=R(mi), ParameterName="Color", Value=(gi, "Output"))
txt = g.call("TextRenderComponent", "K2_SetText", target=R(g.get("Plate"), "Plate"),
             Value=R(g.call("KismetTextLibrary", "Conv_IntToText", Value=R(g.call("KismetMathLibrary", "Add_IntInt", A=R(g.get("HookIndex"), "HookIndex"), B=1)))))
g.exec_(bpl, mi, setc, txt)
g.flush()
print("anchor", compile_bp(anc)[0]); EAL.save_asset(anc)

# ---------------------------------------------------------------- BP_RoofRail: closed spline around the roof edge
rail = f"{BPD}/BP_RoofRail"
ensure_bp(rail, unreal.Actor)
if not BS.component_exists(rail, "Spline"):
    BS.add_component(rail, "SplineComponent", "Spline")
var(rail, "RailPoints", "FVector", "", array=True, editable=True)   # world-space loop, written by 06_level.py
compile_bp(rail)
clear_graph(rail, "UserConstructionScript")
entry, _ = entry_result(rail, "UserConstructionScript")
g = G(rail, "UserConstructionScript")
spl = R(g.get("Spline"), "Spline")
clr = g.call("SplineComponent", "ClearSplinePoints", target=spl, bUpdateSpline="false")
loop = g.macro("ForEachLoop")
g.link(R(g.get("RailPoints"), "RailPoints"), (loop, "Array"))
addp = g.call("SplineComponent", "AddSplinePoint", target=R(g.get("Spline"), "Spline"), Position=(loop, "Array Element"),
              CoordinateSpace="World", bUpdateSpline="false")
typ = g.call("SplineComponent", "SetSplinePointType", target=R(g.get("Spline"), "Spline"), PointIndex=(loop, "Array Index"),
             Type="Linear", bUpdateSpline="false")
closed = g.call("SplineComponent", "SetClosedLoop", target=R(g.get("Spline"), "Spline"), bInClosedLoop="true", bUpdateSpline="true")
g.exec_((entry, "then"), clr, (loop, "execute"))
g.exec_((loop, "LoopBody"), addp, typ)
g.exec_((loop, "Completed"), closed)
g.flush()
print("rail", compile_bp(rail)); EAL.save_asset(rail)

# ---------------------------------------------------------------- BP_Gondola: shared lift; the roof rail is attached to it
# Server simulates the lift (hold counts from players' panel presses) and replicates LiftZ; clients ease towards it.
gd = f"{BPD}/BP_Gondola"
ensure_bp(gd, unreal.Actor)
CUBE = "/Engine/BasicShapes/Cube.Cube"
if not BS.component_exists(gd, "Root"):
    BS.add_component(gd, "SceneComponent", "Root")
# origin = floor top centre; +X points at the building (open boarding side)
PARTS = [  # name, location, scale (cube = 100 cm)
    ("Floor", "(X=0,Y=0,Z=-10)", "(X=2.0,Y=5.0,Z=0.2)"),
    ("WallOut", "(X=-95,Y=0,Z=55)", "(X=0.1,Y=5.0,Z=1.1)"),
    ("WallL", "(X=0,Y=-245,Z=55)", "(X=2.0,Y=0.1,Z=1.1)"),
    ("WallR", "(X=0,Y=245,Z=55)", "(X=2.0,Y=0.1,Z=1.1)"),
    ("Console", "(X=-60,Y=150,Z=50)", "(X=0.3,Y=0.6,Z=1.0)"),
    ("BtnUp", "(X=-44,Y=130,Z=95)", "(X=0.05,Y=0.14,Z=0.14)"),
    ("BtnDown", "(X=-44,Y=170,Z=95)", "(X=0.05,Y=0.14,Z=0.14)"),
    ("Screen", "(X=-88,Y=-140,Z=130)", "(X=0.04,Y=1.4,Z=0.8)"),
]
for name, loc, scale in PARTS:
    if not BS.component_exists(gd, name):
        BS.add_component(gd, "StaticMeshComponent", name, "Root")
    BS.set_component_property(gd, name, "StaticMesh", CUBE)
    BS.set_component_property(gd, name, "RelativeLocation", loc)
    BS.set_component_property(gd, name, "RelativeScale3D", scale)
for name, loc, text in [("LabelUp", "(X=-41,Y=130,Z=115)", "R: UP"), ("LabelDown", "(X=-41,Y=170,Z=115)", "F: DOWN"),
                        ("LabelScreen", "(X=-85,Y=-140,Z=130)", "SHOP  (E)")]:
    if not BS.component_exists(gd, name):
        BS.add_component(gd, "TextRenderComponent", name, "Root")
    BS.set_component_property(gd, name, "RelativeLocation", loc)
    BS.set_component_property(gd, name, "RelativeRotation", "(Pitch=0,Yaw=0,Roll=0)")   # text faces +X = readable from inside
    BS.set_component_property(gd, name, "Text", text)
    BS.set_component_property(gd, name, "HorizontalAlignment", "EHTA_Center")
    BS.set_component_property(gd, name, "WorldSize", "10")
    BS.set_component_property(gd, name, "TextRenderColor", "(R=255,G=220,B=40,A=255)")
# art: SM_GondolaBody (Tools/city/build_gondola.py, Fable worker) is the visible cradle; the placeholder cubes stay
# as invisible collision (floor + walls) and the interactive parts are re-seated in the body's bezels
if not BS.component_exists(gd, "Body"):
    BS.add_component(gd, "StaticMeshComponent", "Body", "Root")
assert BS.set_component_property(gd, "Body", "StaticMesh", "/Game/WindowCleaning/Environment/City/SM_GondolaBody.SM_GondolaBody"), "gondola body (run 02c_city)"
BS.set_collision_settings(gd, "Body", "NoCollision", "", "NoCollision", {})
for name in ("Floor", "WallOut", "WallL", "WallR", "Console"):
    BS.set_component_property(gd, name, "bHiddenInGame", "True")
    BS.set_component_property(gd, name, "bVisible", "False")
MATS = "/Game/WindowCleaning/Environment/Materials"
for name, loc, scale, mat in (("BtnUp", "(X=-47,Y=130,Z=78)", "(X=0.05,Y=0.18,Z=0.18)", "M_Gold"),
                              ("BtnDown", "(X=-47,Y=170,Z=78)", "(X=0.05,Y=0.18,Z=0.18)", "M_FlagRed"),
                              ("Screen", "(X=-88,Y=-140,Z=130)", "(X=0.04,Y=1.1,Z=0.8)", "M_CarGlass")):
    BS.set_component_property(gd, name, "RelativeLocation", loc)
    BS.set_component_property(gd, name, "RelativeScale3D", scale)
    BS.set_component_property(gd, name, "OverrideMaterials", f'("{MATS}/{mat}.{mat}")')
for name, loc in (("LabelUp", "(X=-49,Y=130,Z=93)"), ("LabelDown", "(X=-49,Y=170,Z=93)"), ("LabelScreen", "(X=-85.5,Y=-140,Z=130)")):
    BS.set_component_property(gd, name, "RelativeLocation", loc)
# the shop sign sat above the screen, half hidden behind the yellow hood, on an empty screen -> big, on the screen itself
for k, v in {"Text": "SHOP<br>Press E", "WorldSize": "24", "VerticalAlignment": "EVRTA_TextCenter"}.items():
    BS.set_component_property(gd, "LabelScreen", k, v)
if not BS.component_exists(gd, "NamePlate"):
    BS.add_component(gd, "TextRenderComponent", "NamePlate", "Root")
for k, v in {"RelativeLocation": "(X=-103.5,Y=0,Z=66)", "RelativeRotation": "(Pitch=0,Yaw=180,Roll=0)", "Text": "SKYLINE  CLEAN  CO.",
             "HorizontalAlignment": "EHTA_Center", "VerticalAlignment": "EVRTA_TextCenter", "WorldSize": "26",
             "TextRenderColor": "(R=230,G=110,B=20,A=255)"}.items():
    BS.set_component_property(gd, "NamePlate", k, v)
# hoist cable: from the yoke's lifting eye up to the roof davit; UpdateCable stretches it every frame (art, not tuning)
if not BS.component_exists(gd, "HoistCable"):
    BS.add_component(gd, "StaticMeshComponent", "HoistCable", "Root")
BS.set_component_property(gd, "HoistCable", "StaticMesh", "/Engine/BasicShapes/Cylinder.Cylinder")
BS.set_component_property(gd, "HoistCable", "OverrideMaterials", f'("{MATS}/M_Metal.M_Metal")')
BS.set_component_property(gd, "HoistCable", "CastShadow", "False")        # a 2 km shadow caster for an 8 cm wire: no (8 cm: chunky toy style, readable from the rope)
BS.set_component_property(gd, "HoistCable", "RelativeLocation", "(X=-33,Y=0,Z=1000)")
BS.set_component_property(gd, "HoistCable", "RelativeScale3D", "(X=0.08,Y=0.08,Z=10)")
BS.set_collision_settings(gd, "HoistCable", "NoCollision", "", "NoCollision", {})
# motor sound (09_audio.py): a 3D loop that runs while the lift moves; skipped until the sound assets exist
AUD = "/Game/WindowCleaning/Audio"
HAS_AUDIO = EAL.does_asset_exist(f"{AUD}/S_GondolaMotor")
if HAS_AUDIO:
    if not BS.component_exists(gd, "MotorAudio"):
        BS.add_component(gd, "AudioComponent", "MotorAudio", "Root")
    BS.set_component_property(gd, "MotorAudio", "Sound", f"{AUD}/S_GondolaMotor.S_GondolaMotor")
    BS.set_component_property(gd, "MotorAudio", "bAutoActivate", "False")
    BS.set_component_property(gd, "MotorAudio", "AttenuationSettings", f"{AUD}/SA_World.SA_World")
    BS.set_component_property(gd, "MotorAudio", "RelativeLocation", "(X=-30,Y=0,Z=210)")
for name in ("BoardPoint",):
    if not BS.component_exists(gd, name):
        BS.add_component(gd, "SceneComponent", name, "Root")
BS.set_component_property(gd, "BoardPoint", "RelativeLocation", "(X=20,Y=0,Z=100)")   # capsule centre when standing
BS.set_property(gd, "bReplicates", "True")
BS.set_property(gd, "NetUpdateFrequency", "30.0")
# the city's replicated traffic starved the lift (priority 1): LiftZ reached clients ~once a second
BS.set_property(gd, "MinNetUpdateFrequency", "15.0")
BS.set_property(gd, "NetPriority", "4.0")
if BS.variable_exists(gd, "MinOffset"):                    # old layout: lift hung from the roof (0 = top)
    BS.remove_member_variable(gd, "MinOffset", False)
for n, t, d, e in [("LiftZ", "float", "0.0", False),        # height above StartZ (0 = street level), server-written, replicated
                   ("LiftVel", "float", "0.0", False),
                   ("MaxOffset", "float", "380000.0", True), # highest offset (cm above the start), set by the level
                   ("StartZ", "float", "0.0", False),
                   ("UpHolds", "int", "0", False), ("DownHolds", "int", "0", False),
                   ("LiftSpeed", "float", "200.0", False), ("LiftAccel", "float", "150.0", False),
                   ("Base_LiftSpeed", "float", "200.0", False),
                   ("LiftStamp", "float", "0.0", False),
                   ("CableTopZ", "float", "191380.0", True),  # world Z the hoist cable hangs from (roof, 06_level `top`)
                   ("CableBaseZ", "float", "427.0", False)]:  # lifting eye on SM_GondolaBody's yoke, above the floor     # server world time of the replicated LiftZ / LiftVel
    var(gd, n, t, d, editable=e)
compile_bp(gd)
for _n in ("LiftZ", "LiftVel", "LiftStamp"):
    unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gd), _n, unreal.BlueprintVariableReplication.REPLICATED)
exec(open(WC_ROOT + "/Tools/build/tuning.py", encoding="utf-8").read())
for _n, _d, _c in TUNING["gondola"]:          # incl. the sway numbers 11_gondola_sway.py uses
    var(gd, _n, "float", str(_d), editable=True)
compile_bp(gd)
build_load_tuning(gd, "gondola")

# ChangeHold(Old, New): a player's panel press changed from Old to New (-1 down, 0 none, 1 up); server only
func(gd, "ChangeHold", inputs=[("Old", "int"), ("New", "int")])
entry, _ = entry_result(gd, "ChangeHold")
g = G(gd, "ChangeHold")
steps = []
for pin, val, cnt, delta in [("Old", 1, "UpHolds", -1), ("Old", -1, "DownHolds", -1), ("New", 1, "UpHolds", 1), ("New", -1, "DownHolds", 1)]:
    b = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=(entry, pin), B=val)))
    s_ = g.set(cnt, R(g.call(KML, "Max", A=R(g.call(KML, "Add_IntInt", A=R(g.get(cnt), cnt), B=delta)), B=0)))
    steps.append((b, s_))
g.exec_((entry, "then"), (steps[0][0], "execute"))
for i, (b, s_) in enumerate(steps):
    nxt = (steps[i + 1][0], "execute") if i + 1 < len(steps) else None
    g.exec_((b, "then"), s_)
    if nxt:
        g.exec_((b, "else"), nxt)
        g.exec_(s_, nxt)
g.flush()

# UpdateCable: the cylinder (100 cm tall, pivot in the middle) spans the eye .. CableTopZ (every machine, visual only)
func(gd, "UpdateCable")
entry, _ = entry_result(gd, "UpdateCable")
g = G(gd, "UpdateCable")
base = R(g.get("CableBaseZ"), "CableBaseZ")
eyeZ = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation"))), "Z"), B=base)
ln = g.call(KML, "FMax", A=0.0, B=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("CableTopZ"), "CableTopZ"), B=R(eyeZ))))
cab = lambda: R(g.get("HoistCable"), "HoistCable")
sc = g.call("SceneComponent", "SetRelativeScale3D", target=cab(),
            NewScale3D=R(g.call(KML, "MakeVector", X=0.08, Y=0.08, Z=R(g.call(KML, "Multiply_DoubleDouble", A=R(ln), B=0.01)))))
lc = g.call("SceneComponent", "K2_SetRelativeLocation", target=cab(), bSweep="false", bTeleport="true",
            NewLocation=R(g.call(KML, "MakeVector", X=-33.0, Y=0.0,
                                 Z=R(g.call(KML, "Add_DoubleDouble", A=base, B=R(g.call(KML, "Multiply_DoubleDouble", A=R(ln), B=0.5)))))))
# mesh + material set by code too: the gondola placed in the level kept an empty mesh override from before the
# component existed, and an instance override beats the template
sm = g.call("StaticMeshComponent", "SetStaticMesh", target=cab(), NewMesh="/Engine/BasicShapes/Cylinder.Cylinder")
smat = g.call("PrimitiveComponent", "SetMaterial", target=cab(), ElementIndex=0, Material=f"{MATS}/M_Metal.M_Metal")
g.exec_((entry, "then"), sm, smat, sc, lc)
g.flush()
compile_bp(gd)
# also in the editor viewport, so the level shows the cable where it will hang
clear_graph(gd, "UserConstructionScript")
entry, _ = entry_result(gd, "UserConstructionScript")
g = G(gd, "UserConstructionScript")
g.exec_((entry, "then"), g.key("FUNC BP_Gondola_C::UpdateCable"))
g.flush()
compile_bp(gd)

# UpdateMotor (every machine, from LiftVel which replicates): loop on while moving, pitch with speed, clunk on stop
if HAS_AUDIO:
    var(gd, "bMotorOn", "bool", "false")
    compile_bp(gd)
    func(gd, "UpdateMotor")
    entry, _ = entry_result(gd, "UpdateMotor")
    g = G(gd, "UpdateMotor")
    ma = lambda: R(g.get("MotorAudio"), "MotorAudio")
    spd = g.call(KML, "Abs", A=R(g.get("LiftVel"), "LiftVel"))
    moving = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=R(spd), B=5.0)))
    wasOn = g.branch(R(g.get("bMotorOn"), "bMotorOn"))
    wasOn2 = g.branch(R(g.get("bMotorOn"), "bMotorOn"))
    # sound + falloff set here too: the gondola placed in the level keeps empty overrides for components added later
    # (same as HoistCable), and an instance override beats the template
    snd = g.call("AudioComponent", "SetSound", target=ma(), NewSound=f"{AUD}/S_GondolaMotor.S_GondolaMotor")
    att = g.node("member_set", {"member": "AttenuationSettings", "class": "AudioComponent"},
                 {"self": ma(), "AttenuationSettings": f"{AUD}/SA_World.SA_World"}, "ms")
    play = g.call("AudioComponent", "Play", target=ma(), StartTime=0.0)
    on = g.set("bMotorOn", "true")
    pitch = g.call("AudioComponent", "SetPitchMultiplier", target=ma(),
                   NewPitchMultiplier=R(g.call(KML, "FClamp", Min=0.7, Max=1.4, Value=R(g.call(KML, "Add_DoubleDouble", A=0.75,
                       B=R(g.call(KML, "Multiply_DoubleDouble", A=0.5, B=R(g.call(KML, "Divide_DoubleDouble", A=R(spd),
                           B=R(g.call(KML, "FMax", A=R(g.get("LiftSpeed"), "LiftSpeed"), B=1.0)))))))))))
    stop = g.call("AudioComponent", "Stop", target=ma())
    off = g.set("bMotorOn", "false")
    clunk = g.call("GameplayStatics", "PlaySoundAtLocation", Sound=f"{AUD}/S_GondolaStop.S_GondolaStop",
                   Location=R(g.call("Actor", "K2_GetActorLocation")), AttenuationSettings=f"{AUD}/SA_World.SA_World")
    g.exec_((entry, "then"), (moving, "execute"))
    g.exec_((moving, "then"), (wasOn, "execute"))
    g.exec_((wasOn, "else"), snd, att, play, on, pitch)
    g.exec_((wasOn, "then"), pitch)
    g.exec_((moving, "else"), (wasOn2, "execute"))
    g.exec_((wasOn2, "then"), stop, off, clunk)
    g.flush()
    compile_bp(gd)

clear_graph(gd, "EventGraph")
g = G(gd, "EventGraph")
bpl = g.event("ReceiveBeginPlay")
lt = g.key("FUNC BP_Gondola_C::LoadTuning")
sz = g.set("StartZ", R(g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation"))), "Z"))
sb = g.set("Base_LiftSpeed", R(g.get("LiftSpeed"), "LiftSpeed"))   # tuned speed before upgrades
g.exec_(bpl, lt, sb, sz)
tick = g.event("ReceiveTick")
dt = (tick, "DeltaSeconds")
auth = g.branch(R(g.call("Actor", "HasAuthority")))
# server: input = (anyone holding up) - (anyone holding down); opposite presses cancel
inp = g.call(KML, "Subtract_DoubleDouble",
             A=R(g.call(KML, "SelectFloat", A=1.0, B=0.0, bPickA=R(g.call(KML, "Greater_IntInt", A=R(g.get("UpHolds"), "UpHolds"), B=0)))),
             B=R(g.call(KML, "SelectFloat", A=1.0, B=0.0, bPickA=R(g.call(KML, "Greater_IntInt", A=R(g.get("DownHolds"), "DownHolds"), B=0)))))
sV = g.set("LiftVel", R(g.call(KML, "FInterpTo_Constant", Current=R(g.get("LiftVel"), "LiftVel"),
                               Target=R(g.call(KML, "Multiply_DoubleDouble", A=R(inp), B=R(g.get("LiftSpeed"), "LiftSpeed"))),
                               DeltaTime=dt, InterpSpeed=R(g.get("LiftAccel"), "LiftAccel"))))
raw = g.call(KML, "Add_DoubleDouble", A=R(g.get("LiftZ"), "LiftZ"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("LiftVel"), "LiftVel"), B=dt)))
clamped = g.call(KML, "FClamp", Value=R(raw), Min=0.0, Max=R(g.get("MaxOffset"), "MaxOffset"))
hit = g.branch(R(g.call(KML, "NotEqual_DoubleDouble", A=R(raw), B=R(clamped))))
stop = g.set("LiftVel", 0.0)
sZ = g.set("LiftZ", R(clamped))
gsb = lambda: R(g.call("GameplayStatics", "GetGameState"))
now = lambda: R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsb()))
sStamp = g.set("LiftStamp", now())
# client: predict. Moves at the replicated LiftVel every frame and eases towards where the server is NOW (last LiftZ
# + LiftVel x its age on the synced server clock), so sparse / uneven updates no longer make the cradle stop and jump
cur = g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation"))), "Z"),
             B=R(g.get("StartZ"), "StartZ"))
age = g.call(KML, "FClamp", Min=0.0, Max=1.0, Value=R(g.call(KML, "Subtract_DoubleDouble", A=now(), B=R(g.get("LiftStamp"), "LiftStamp"))))
target = g.call(KML, "FClamp", Min=0.0, Max=R(g.get("MaxOffset"), "MaxOffset"),
                Value=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("LiftZ"), "LiftZ"),
                               B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("LiftVel"), "LiftVel"), B=R(age))))))
pred = g.call(KML, "Add_DoubleDouble", A=R(cur), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("LiftVel"), "LiftVel"), B=dt)))
cZ = g.call(KML, "FInterpTo", Current=R(pred), Target=R(target), DeltaTime=dt, InterpSpeed=4.0)
srvOff = R(g.get("LiftZ"), "LiftZ")
off = g.call(KML, "SelectFloat", A=srvOff, B=R(cZ), bPickA=R(g.call("Actor", "HasAuthority")))
lv = g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation")))
newloc = g.call(KML, "MakeVector", X=(lv, "X"), Y=(lv, "Y"), Z=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("StartZ"), "StartZ"), B=R(off))))
mv = g.call("Actor", "K2_SetActorLocation", NewLocation=R(newloc), bSweep="false", bTeleport="false")
g.exec_((tick, "then"), (auth, "execute"))
g.exec_((auth, "then"), sV, (hit, "execute"))
g.exec_((hit, "then"), stop, sZ)
g.exec_((hit, "else"), sZ)
uc = g.key("FUNC BP_Gondola_C::UpdateCable")
g.exec_(sZ, sStamp, mv)
g.exec_((auth, "else"), mv)
_tail = [uc] + ([g.key("FUNC BP_Gondola_C::UpdateMotor")] if HAS_AUDIO else [])
if "UpdateSway" in [x.graph_name for x in BS.list_graphs(gd)]:       # built by 11_gondola_sway.py
    _tail.append(g.key("FUNC BP_Gondola_C::UpdateSway", DeltaTime=dt))
g.exec_(mv, *_tail)
g.flush()
print("gondola", compile_bp(gd)); EAL.save_asset(gd)

# ---------------------------------------------------------------- BP_CleaningGameState
gs = f"{BPD}/BP_CleaningGameState"
ensure_bp(gs, unreal.GameStateBase)
var(gs, "Money", "float", "0.0")
unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gs), "Money", unreal.BlueprintVariableReplication.REPLICATED)  # server-owned, HUD reads it on clients
var(gs, "PricePerM2", "float", "4.0", editable=True)       # $ per m2 of glass cleaned
var(gs, "SectionBonus", "float", "120.0", editable=True)   # one-time bonus per finished section
var(gs, "PaidSections", "int", "", array=True)
var(gs, "S_AllDone", "bool", "true")
var(gs, "S_Sum", "float", "0.0")
var(gs, "S_Count", "int", "0")
var(gs, "LastNotice", "FString", "")       # team-wide message (section bonus); HUDs show it when NoticeSerial changes
var(gs, "NoticeSerial", "int", "0")
var(gs, "bWorkStarted", "bool", "false")
var(gs, "TotalCleanedM2", "float", "0.0")      # replicated: HUD facade % over the whole tower
var(gs, "TotalGlassM2", "float", "1.0")        # replicated: set by BP_GlassManager
var(gs, "SectionDone", "int", "", array=True)   # server: finished panes per section
var(gs, "PanelsPerSection", "int", "24")       # 8 floors x half a face (3 panes)
# W1 wind gusts: the server schedules them, everyone reads the replicated server times (warn -> start -> end)
for _n in ("GustWarnAt", "GustStartAt", "GustEndAt", "GustDir", "S_NextGust"):
    var(gs, _n, "float", "0.0")
for _n, _d in (("GustIntervalMin", "40.0"), ("GustIntervalMax", "80.0"), ("GustWarnTime", "3.0"), ("GustDuration", "2.0")):
    var(gs, _n, "float", _d, editable=True)
compile_bp(gs)
for _n in ("GustWarnAt", "GustStartAt", "GustEndAt", "GustDir"):
    unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gs), _n, unreal.BlueprintVariableReplication.REPLICATED)
compile_bp(gs)
for _n in ("TotalCleanedM2", "TotalGlassM2"):
    unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gs), _n, unreal.BlueprintVariableReplication.REPLICATED)   # server: someone boarded the gondola -> later joiners spawn inside it
compile_bp(gs)
for _n in ("LastNotice", "NoticeSerial"):
    unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gs), _n, unreal.BlueprintVariableReplication.REPLICATED)
compile_bp(gs)
exec(open(WC_ROOT + "/Tools/build/tuning.py", encoding="utf-8").read())
build_load_tuning(gs, "gamestate")
clear_graph(gs, "EventGraph")
g = G(gs, "EventGraph")
_now = lambda: R(g.call("GameStateBase", "GetServerWorldTimeSeconds"))
_gap = lambda: R(g.call(KML, "RandomFloatInRange", Min=R(g.get("GustIntervalMin"), "GustIntervalMin"), Max=R(g.get("GustIntervalMax"), "GustIntervalMax")))
_bp = g.event("ReceiveBeginPlay")
_auth = g.branch(R(g.call("Actor", "HasAuthority")))
g.exec_(_bp, g.key("FUNC BP_CleaningGameState_C::LoadTuning"), (_auth, "execute"))
g.exec_((_auth, "then"), g.set("S_NextGust", R(g.call(KML, "Add_DoubleDouble", A=_now(), B=_gap()))))
# Tick (server): when the next gust is due, publish warn / start / end times and a random side, schedule the next
_tick = g.event("ReceiveTick")
_due = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call("Actor", "HasAuthority")),
                         B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=_now(), B=R(g.get("S_NextGust"), "S_NextGust"))))))
_s1 = g.set("GustWarnAt", _now())
_s2 = g.set("GustStartAt", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("GustWarnAt"), "GustWarnAt"), B=R(g.get("GustWarnTime"), "GustWarnTime"))))
_s3 = g.set("GustEndAt", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("GustStartAt"), "GustStartAt"), B=R(g.get("GustDuration"), "GustDuration"))))
_s4 = g.set("GustDir", R(g.call(KML, "SelectFloat", A=1.0, B=-1.0, bPickA=R(g.call(KML, "RandomBool")))))
_s5 = g.set("S_NextGust", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("GustEndAt"), "GustEndAt"), B=_gap())))
g.exec_((_tick, "then"), (_due, "execute"))
g.exec_((_due, "then"), _s1, _s2, _s3, _s4, _s5)
g.flush()

# AddCleanedArea(AreaM2)
func(gs, "AddCleanedArea", inputs=[("AreaM2", "float")])
entry, _ = entry_result(gs, "AddCleanedArea")
g = G(gs, "AddCleanedArea")
earn = g.call(KML, "Multiply_DoubleDouble", A=(entry, "AreaM2"), B=R(g.get("PricePerM2"), "PricePerM2"))
s = g.set("Money", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Money"), "Money"), B=R(earn))))
st = g.set("TotalCleanedM2", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("TotalCleanedM2"), "TotalCleanedM2"), B=(entry, "AreaM2"))))
g.exec_((entry, "then"), s, st)
g.flush()

# PanelCompleted(SectionId): count finished panes per section (panels are streamed, so no scan); bonus once at 24
func(gs, "PanelCompleted", inputs=[("SectionId", "int")])
entry, _ = entry_result(gs, "PanelCompleted")
g = G(gs, "PanelCompleted")
sid = (entry, "SectionId")
short = g.branch(R(g.call(KML, "LessEqual_IntInt", A=R(g.call("KismetArrayLibrary", "Array_Length", TargetArray=R(g.get("SectionDone"), "SectionDone"))), B=sid)))
grow = g.call("KismetArrayLibrary", "Array_Resize", TargetArray=R(g.get("SectionDone"), "SectionDone"), Size=R(g.call(KML, "Add_IntInt", A=sid, B=1)))
gi = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link(R(g.get("SectionDone"), "SectionDone"), (gi, "Array"))
g.link(sid, (gi, "Dimension 1"))
cnt = g.call(KML, "Add_IntInt", A=(gi, "Output"), B=1)
put = g.call("KismetArrayLibrary", "Array_Set", TargetArray=R(g.get("SectionDone"), "SectionDone"), Index=sid, Item=R(cnt), bSizeToFit="false")
paid = g.call("KismetArrayLibrary", "Array_Contains", TargetArray=R(g.get("PaidSections"), "PaidSections"), ItemToFind=sid)
ok = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_IntInt", A=R(cnt), B=R(g.get("PanelsPerSection"), "PanelsPerSection"))),
                       B=R(g.call(KML, "Not_PreBool", A=R(paid))))))
add = g.call("KismetArrayLibrary", "Array_Add", TargetArray=R(g.get("PaidSections"), "PaidSections"), NewItem=sid)
s3 = g.set("Money", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Money"), "Money"), B=R(g.get("SectionBonus"), "SectionBonus"))))
msg = g.set("LastNotice", R(g.call("KismetStringLibrary", "Concat_StrStr", A="Section complete!  Team bonus +$",
             B=R(g.call("KismetStringLibrary", "Conv_IntToString", InInt=R(g.call(KML, "Round", A=R(g.get("SectionBonus"), "SectionBonus"))))))))
bump = g.set("NoticeSerial", R(g.call(KML, "Add_IntInt", A=R(g.get("NoticeSerial"), "NoticeSerial"), B=1)))
g.exec_((entry, "then"), (short, "execute"))
g.exec_((short, "then"), grow, put)
g.exec_((short, "else"), put)
g.exec_(put, (ok, "execute"))
g.exec_((ok, "then"), add, s3, msg, bump)
g.flush()

# GetFacadeCleanFraction -> Fraction: cleaned area over the whole tower's glass (replicated totals)
func(gs, "GetFacadeCleanFraction", outputs=[("Fraction", "float")])
entry, result = entry_result(gs, "GetFacadeCleanFraction")
g = G(gs, "GetFacadeCleanFraction")
avg = g.call(KML, "Divide_DoubleDouble", A=R(g.get("TotalCleanedM2"), "TotalCleanedM2"),
             B=R(g.call(KML, "FMax", A=R(g.get("TotalGlassM2"), "TotalGlassM2"), B=1.0)))
g.exec_((entry, "then"), (result, "execute"))
g.link(R(avg), (result, "Fraction"))
g.flush()
print("gamestate", compile_bp(gs)); EAL.save_asset(gs)

WS = unreal.WidgetService

# ---------------------------------------------------------------- Shop state + helpers
# Per player (bought by and for the buyer): tool + Trolley/Winch/Push levels on BP_CleanerPlayerState.
# Team-wide: gondola Lift level on the GameState. Prices/stats: DT_Tools, DT_Upgrades (00_shop_data.py).
DT_TOOLS, DT_UPS = "/Game/WindowCleaning/Data/DT_Tools.DT_Tools", "/Game/WindowCleaning/Data/DT_Upgrades.DT_Upgrades"
BEL = unreal.BlueprintEditorLibrary
ps = f"{BPD}/BP_CleanerPlayerState"
ensure_bp(ps, unreal.PlayerState)
for n in ("ToolIndex", "TrolleyLvl", "WinchLvl", "PushLvl"):
    var(ps, n, "int", "0")
    compile_bp(ps)
    BEL.set_blueprint_variable_replication(unreal.load_asset(ps), n, unreal.BlueprintVariableReplication.REPLICATED)
print("playerstate", compile_bp(ps)); EAL.save_asset(ps)

var(gs, "LiftLvl", "int", "0")
compile_bp(gs)
BEL.set_blueprint_variable_replication(unreal.load_asset(gs), "LiftLvl", unreal.BlueprintVariableReplication.REPLICATED)
print("gamestate lift", compile_bp(gs)); EAL.save_asset(gs)

lib = f"{BPD}/BP_ShopLib"
ensure_bp(lib, unreal.BlueprintFunctionLibrary)

# ToolInfo(Index) -> row of DT_Tools by order (index clamped), plus the tool count
func(lib, "ToolInfo", inputs=[("Index", "int")],
     outputs=[("DisplayName", "FString"), ("Price", "float"), ("Radius", "float"), ("Power", "float"), ("Thickness", "float"),
              ("Grip", "FVector"), ("GripRot", "FRotator"), ("HandOpen", "float"), ("Count", "int"), ("UnlockZone", "int")])
entry, result = entry_result(lib, "ToolInfo")
g = G(lib, "ToolInfo")
names = g.call("DataTableFunctionLibrary", "GetDataTableRowNames", Table=DT_TOOLS)
cnt = g.call("KismetArrayLibrary", "Array_Length", TargetArray=(names, "OutRowNames"))
item = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link((names, "OutRowNames"), (item, "Array"))
g.link(R(g.call(KML, "Clamp", Value=(entry, "Index"), Min=0, Max=R(g.call(KML, "Subtract_IntInt", A=R(cnt), B=1)))), (item, "Dimension 1"))
row, f = dt_row(g, DT_TOOLS, (item, "Output"))
g.exec_((entry, "then"), names, (row, "execute"))
g.exec_((row, "then"), (result, "execute"))
g.exec_((row, "RowNotFound"), (result, "execute"))
for out, fld in [("DisplayName", "DisplayName"), ("Price", "Price"), ("Radius", "Radius"), ("Power", "Power"), ("Thickness", "Thickness"),
                 ("Grip", "Grip"), ("GripRot", "GripRot"), ("HandOpen", "HandOpen"), ("UnlockZone", "UnlockZone")]:
    g.link((row, f[fld]), (result, out))
g.link(R(cnt), (result, "Count"))
g.flush()

# UpgradeInfo(RowName, Level) -> current multiplier (1 at level 0), next price, maxed (level 3), team-wide flag
func(lib, "UpgradeInfo", inputs=[("RowName", "FName"), ("Level", "int")],
     outputs=[("DisplayName", "FString"), ("Mult", "float"), ("NextPrice", "float"), ("bMaxed", "bool"), ("bTeamWide", "bool")])
entry, result = entry_result(lib, "UpgradeInfo")
g = G(lib, "UpgradeInfo")
row, f = dt_row(g, DT_UPS, (entry, "RowName"))
lv = (entry, "Level")
eq = lambda k: R(g.call(KML, "EqualEqual_IntInt", A=lv, B=k))
mult = g.call(KML, "SelectFloat", A=1.0, B=R(g.call(KML, "SelectFloat", A=(row, f["Mult1"]),
              B=R(g.call(KML, "SelectFloat", A=(row, f["Mult2"]), B=(row, f["Mult3"]), bPickA=eq(2))), bPickA=eq(1))),
              bPickA=R(g.call(KML, "LessEqual_IntInt", A=lv, B=0)))
price = g.call(KML, "SelectFloat", A=(row, f["Price1"]), B=R(g.call(KML, "SelectFloat", A=(row, f["Price2"]), B=(row, f["Price3"]), bPickA=eq(1))),
               bPickA=R(g.call(KML, "LessEqual_IntInt", A=lv, B=0)))
g.exec_((entry, "then"), (row, "execute"))
g.exec_((row, "then"), (result, "execute"))
g.exec_((row, "RowNotFound"), (result, "execute"))
g.link((row, f["DisplayName"]), (result, "DisplayName"))
g.link(R(mult), (result, "Mult"))
g.link(R(price), (result, "NextPrice"))
g.link(R(g.call(KML, "GreaterEqual_IntInt", A=lv, B=3)), (result, "bMaxed"))
g.link((row, f["bTeamWide"]), (result, "bTeamWide"))
g.flush()
print("shoplib", compile_bp(lib)); EAL.save_asset(lib)

# WBP_Shop layout (graph is built by 05b_shop_ui.py, after the character exists)
shop = "/Game/WindowCleaning/UI/WBP_Shop"
if not EAL.does_asset_exist(shop):
    f_ = unreal.WidgetBlueprintFactory(); f_.set_editor_property("parent_class", unreal.UserWidget)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("WBP_Shop", "/Game/WindowCleaning/UI", unreal.WidgetBlueprint, f_)
N_TOOLS = len(unreal.DataTableFunctionLibrary.get_data_table_row_names(unreal.load_asset(DT_TOOLS)))   # 7 since 2026-12-20
SHOP_ROWS = [f"Tool{i}" for i in range(N_TOOLS)] + ["UpTrolley", "UpWinch", "UpPush", "UpLift"]


def wadd(kind, name, parent, is_var=False):
    if not WS.widget_exists(shop, name):
        WS.add_component(shop, kind, name, parent, is_var)


wadd("CanvasPanel", "Root", "")
wadd("Border", "Panel", "Root")
for k, v in {"Anchor Min X": "0.5", "Anchor Max X": "0.5", "Anchor Min Y": "0.5", "Anchor Max Y": "0.5", "Alignment X": "0.5",
             "Alignment Y": "0.5", "Position X": "0", "Position Y": "0", "Size X": "820", "Size Y": "720"}.items():
    WS.set_property(shop, "Panel", k, v)
WS.set_property(shop, "Panel", "BrushColor", "(R=0.02,G=0.03,B=0.05,A=0.92)")
WS.set_property(shop, "Panel", "Padding", "(Left=30,Top=24,Right=30,Bottom=24)")
wadd("VerticalBox", "List", "Panel")
for name, text, size in [("Title", "GONDOLA SHOP", 30), ("MoneyText", "Team money: $0", 22), ("ToolsHeader", "Tools (for you; better ones unlock zone by zone)", 18)]:
    wadd("TextBlock", name, "List", name == "MoneyText")
    WS.set_property(shop, name, "Text", text)
    WS.set_property(shop, name, "Font.Size", str(size))
for i, r in enumerate(SHOP_ROWS):
    if r == "UpTrolley":
        wadd("TextBlock", "UpHeader", "List")
        WS.set_property(shop, "UpHeader", "Text", "Upgrades (yours; gondola speed is for the team)")
        WS.set_property(shop, "UpHeader", "Font.Size", "18")
    wadd("HorizontalBox", f"Row_{r}", "List")
    wadd("TextBlock", f"Txt_{r}", f"Row_{r}", True)
    WS.set_property(shop, f"Txt_{r}", "Font.Size", "18")
    WS.set_property(shop, f"Txt_{r}", "Size Rule", "Fill")
    WS.set_property(shop, f"Txt_{r}", "Padding", "(Left=0,Top=6,Right=12,Bottom=6)")
    wadd("Button", f"Btn_{r}", f"Row_{r}", True)
    wadd("TextBlock", f"BtnTxt_{r}", f"Btn_{r}")
    WS.set_property(shop, f"BtnTxt_{r}", "Text", "Buy")
wadd("Button", "Btn_Close", "List", True)
wadd("TextBlock", "BtnTxt_Close", "Btn_Close")
WS.set_property(shop, "BtnTxt_Close", "Text", "Close")
WS.set_property(shop, "Btn_Close", "Padding", "(Left=0,Top=18,Right=0,Bottom=0)")
# rows added later (new tools) were appended at the end of the list: put everything back in reading order
_order = ["Title", "MoneyText", "ToolsHeader"] + [f"Row_Tool{i}" for i in range(N_TOOLS)] + ["UpHeader"] + \
         [f"Row_{r}" for r in SHOP_ROWS if r.startswith("Up")] + ["Btn_Close"]
for _i, _n in enumerate(_order):
    WS.reorder_component(shop, _n, _i)
BS.set_property(shop, "bIsFocusable", "True")   # UIOnly input mode focuses it
print("shop widget", compile_bp(shop)); EAL.save_asset(shop)

# gondola speed upgrade (team-wide): LiftSpeed = tuned base x level multiplier; server calls it on purchase
func(gd, "ApplyLiftLevel", inputs=[("Level", "int")])
entry, _ = entry_result(gd, "ApplyLiftLevel")
g = G(gd, "ApplyLiftLevel")
ui = g.call("BP_ShopLib_C", "UpgradeInfo", RowName="Lift", Level=(entry, "Level"))
sL = g.set("LiftSpeed", R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Base_LiftSpeed"), "Base_LiftSpeed"), B=(ui, "Mult"))))
g.exec_((entry, "then"), ui, sL)
g.flush()
print("gondola lift level", compile_bp(gd)); EAL.save_asset(gd)

# ---------------------------------------------------------------- WBP_HUD
WS = unreal.WidgetService
hud = "/Game/WindowCleaning/UI/WBP_HUD"
if not EAL.does_asset_exist(hud):
    f = unreal.WidgetBlueprintFactory(); f.set_editor_property("parent_class", unreal.UserWidget)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("WBP_HUD", "/Game/WindowCleaning/UI", unreal.WidgetBlueprint, f)
    WS.add_component(hud, "CanvasPanel", "Root", "", False)
    WS.add_component(hud, "VerticalBox", "InfoBox", "Root", False)
    for n in ["MoneyText", "CleanText", "RopeText"]:
        WS.add_component(hud, "TextBlock", n, "InfoBox", True)
    WS.add_component(hud, "TextBlock", "HelpText", "Root", False)
for k, v in {"Position X": "40", "Position Y": "30", "Size X": "600", "Size Y": "160"}.items():
    WS.set_property(hud, "InfoBox", k, v)
for n in ["MoneyText", "CleanText", "RopeText"]:
    WS.set_property(hud, n, "Font.Size", "26")
    WS.set_property(hud, n, "ShadowOffset", "(X=2.0,Y=2.0)")
    WS.set_property(hud, n, "ShadowColorAndOpacity", "(R=0.0,G=0.0,B=0.0,A=0.8)")
if not WS.widget_exists(hud, "NoticeText"):
    WS.add_component(hud, "TextBlock", "NoticeText", "Root", True)
for k, v in {"Anchor Min X": "0.5", "Anchor Max X": "0.5", "Anchor Min Y": "0", "Anchor Max Y": "0", "Alignment X": "0.5",
             "Alignment Y": "0", "Position X": "0", "Position Y": "90", "Size X": "1000", "Size Y": "50"}.items():
    WS.set_property(hud, "NoticeText", k, v)
WS.set_property(hud, "NoticeText", "Font.Size", "28")
WS.set_property(hud, "NoticeText", "Justification", "Center")
WS.set_property(hud, "NoticeText", "ColorAndOpacity", "(SpecifiedColor=(R=1.0,G=0.85,B=0.2,A=1.0),ColorUseRule=UseColor_Specified)")
WS.set_property(hud, "NoticeText", "ShadowOffset", "(X=2.0,Y=2.0)")
WS.set_property(hud, "NoticeText", "Text", "")
if not WS.widget_exists(hud, "Crosshair"):
    WS.add_component(hud, "TextBlock", "Crosshair", "Root", False)
WS.set_property(hud, "Crosshair", "Text", "+")
WS.set_property(hud, "Crosshair", "Font.Size", "22")
WS.set_property(hud, "Crosshair", "ShadowOffset", "(X=1.0,Y=1.0)")
WS.set_property(hud, "Crosshair", "Justification", "Center")
for k, v in {"Anchor Min X": "0.5", "Anchor Max X": "0.5", "Anchor Min Y": "0.5", "Anchor Max Y": "0.5",
             "Alignment X": "0.5", "Alignment Y": "0.5", "Position X": "0", "Position Y": "0", "Size X": "40", "Size Y": "40"}.items():
    WS.set_property(hud, "Crosshair", k, v)
WS.set_property(hud, "HelpText", "Text", "W/S: rope up/down   A/D: slide along the rail   Space: push off   Mouse: look   Hold left mouse: scrub   R/F: gondola up/down   E: board   Hold E: leave   M: menu")
WS.set_property(hud, "HelpText", "Font.Size", "16")
for k, v in {"Anchor Min X": "0.5", "Anchor Max X": "0.5", "Anchor Min Y": "1", "Anchor Max Y": "1",
             "Alignment X": "0.5", "Alignment Y": "1", "Position X": "0", "Position Y": "-20", "Size X": "1100", "Size Y": "30"}.items():
    WS.set_property(hud, "HelpText", k, v)
WS.set_property(hud, "HelpText", "Justification", "Center")
compile_bp(hud)

# UpdateHUD(Money, CleanFraction, RopeLength) — formats and pushes the three texts
func(hud, "UpdateHUD", inputs=[("Money", "float"), ("CleanFraction", "float"), ("RopeLength", "float")])
entry, _ = entry_result(hud, "UpdateHUD")
g = G(hud, "UpdateHUD")
TL, SL = "KismetTextLibrary", "KismetStringLibrary"

def num(src, frac=0):
    return g.call(TL, "Conv_DoubleToText", Value=src, RoundingMode="HalfToEven", bAlwaysSign="false", bUseGrouping="true",
                  MinimumIntegralDigits=1, MaximumIntegralDigits=324, MinimumFractionalDigits=frac, MaximumFractionalDigits=frac)

def line(prefix, txt, suffix):
    st = g.call(SL, "Concat_StrStr", A=prefix, B=R(g.call(TL, "Conv_TextToString", InText=R(txt))))
    st = g.call(SL, "Concat_StrStr", A=R(st), B=suffix)
    return g.call(TL, "Conv_StringToText", InString=R(st))

t1 = line("Money: $", num((entry, "Money")), "")
pct = g.call(KML, "Multiply_DoubleDouble", A=(entry, "CleanFraction"), B=100.0)
t2 = line("Tower clean: ", num(R(pct), 2), " %")
m = g.call(KML, "Divide_DoubleDouble", A=(entry, "RopeLength"), B=100.0)
t3 = line("Rope: ", num(R(m), 1), " m")
c1 = g.call("TextBlock", "SetText", target=R(g.get("MoneyText"), "MoneyText"), InText=R(t1))
c2 = g.call("TextBlock", "SetText", target=R(g.get("CleanText"), "CleanText"), InText=R(t2))
c3 = g.call("TextBlock", "SetText", target=R(g.get("RopeText"), "RopeText"), InText=R(t3))
g.exec_((entry, "then"), c1, c2, c3)
g.flush()
print("hud", compile_bp(hud)); EAL.save_asset(hud)
