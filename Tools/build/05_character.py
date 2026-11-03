exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL = "KismetMathLibrary", "KismetSystemLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
IN = "/Game/WindowCleaning/Input"
PANEL, GSC = "BP_GlassPanel_C", "BP_CleaningGameState_C"
bp = f"{BPD}/BP_CleanerCharacter"
ensure_bp(bp, unreal.Character)

# ------------------------------------------------------------------ components
def comp(name, typ):
    if not BS.component_exists(bp, name):
        assert BS.add_component(bp, typ, name, "CapsuleComponent"), name
comp("Camera", "CameraComponent")
comp("Tool", "StaticMeshComponent")
comp("Rope", "CableComponent")
BS.set_component_property(bp, "Camera", "RelativeLocation", "(X=-50,Y=0,Z=64)")  # body leans back, feet on glass
BS.set_component_property(bp, "Camera", "FieldOfView", "95")
BS.set_component_property(bp, "Tool", "StaticMesh", "/Engine/BasicShapes/Cube.Cube")
BS.set_component_property(bp, "Tool", "RelativeScale3D", "(X=0.05,Y=0.22,Z=0.12)")
BS.set_component_property(bp, "Tool", "RelativeLocation", "(X=60,Y=0,Z=40)")
BS.set_collision_settings(bp, "Tool", "NoCollision", "", "NoCollision", {})
BS.set_component_property(bp, "Rope", "RelativeLocation", "(X=0,Y=0,Z=30)")
for k, v in {"CableWidth": "2.5", "NumSegments": "20", "SolverIterations": "4", "bAttachEnd": "true",
             "EndLocation": "(X=0,Y=0,Z=0)", "CableLength": "800"}.items():
    BS.set_component_property(bp, "Rope", k, v)

# ------------------------------------------------------------------ variables
for n, t, d, e in [
    ("Anchor", "AActor", "", False),
    ("RopeLength", "float", "800.0", False),
    ("MinRope", "float", "150.0", True), ("MaxRope", "float", "6000.0", True),
    ("WinchSpeed", "float", "250.0", True),        # cm/s
    ("Gravity", "float", "980.0", True),
    ("Damping", "float", "0.25", True),            # fraction of velocity lost per second
    ("WallAccel", "float", "900.0", True),         # A/D while feet on glass
    ("AirAccel", "float", "200.0", True),          # A/D while swinging
    ("PushOut", "float", "650.0", True),           # Space impulse away from glass
    ("PushSide", "float", "500.0", True),          # extra sideways impulse from A/D during push
    ("WallCheckDist", "float", "60.0", True),
    ("MoveInput", "FVector2D", "", False),
    ("bOnWall", "bool", "false", False),
    ("ToolOffset", "FVector2D", "(X=0,Y=20)", False),
    ("ToolSensitivity", "float", "0.35", True),
    ("ToolRangeX", "float", "60.0", True), ("ToolMinY", "float", "-35.0", True), ("ToolMaxY", "float", "45.0", True),
    ("ArmReach", "float", "140.0", True),
    ("ToolRadius", "float", "12.0", True),         # sponge
    ("CleanPower", "float", "0.6", True),          # cleanliness added per tool-diameter travelled
    ("LastToolLoc", "FVector", "", False),
    ("bToolOnGlass", "bool", "false", False),
    ("bFreeLook", "bool", "false", False),
    ("LookYaw", "float", "0.0", False), ("LookPitch", "float", "0.0", False),
    ("HUD", "WBP_HUD", "", False),
    ("S_Vel", "FVector", "", False), ("S_ToolLoc", "FVector", "", False),
]:
    var(bp, n, t, d, editable=e)
print("vars", compile_bp(bp)[0])

# ------------------------------------------------------------------ CDO: movement setup (client-authoritative rope movement)
cdo = unreal.get_default_object(unreal.load_class(None, f"{bp}.BP_CleanerCharacter_C"))
cdo.set_editor_property("use_controller_rotation_yaw", False)
cdo.set_editor_property("use_controller_rotation_pitch", False)
cmc = cdo.get_editor_property("character_movement")
for k, v in {"default_land_movement_mode": unreal.MovementMode.MOVE_FLYING, "braking_friction_factor": 0.0,
             "braking_deceleration_flying": 0.0, "max_fly_speed": 5000.0, "orient_rotation_to_movement": False,
             "server_accept_client_authoritative_position": True,
             "ignore_client_movement_error_checks_and_correction": True}.items():
    cmc.set_editor_property(k, v)

def vec_get(g):
    return R(g.call("Actor", "K2_GetActorLocation"))

# ------------------------------------------------------------------ UpdateRope(DeltaTime)
func(bp, "UpdateRope", inputs=[("DeltaTime", "float")])
entry, _ = entry_result(bp, "UpdateRope")
g = G(bp, "UpdateRope")
dt = (entry, "DeltaTime")
valid = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))))
me = vec_get(g)
fwd = R(g.call("Actor", "GetActorForwardVector"))
end = g.call(KML, "Add_VectorVector", A=me, B=R(g.call(KML, "Multiply_VectorFloat", A=fwd, B=R(g.get("WallCheckDist"), "WallCheckDist"))))
trace = g.call(KSL, "LineTraceSingle", Start=me, End=R(end), TraceChannel="TraceTypeQuery1", bTraceComplex="false",
               DrawDebugType="None", bIgnoreSelf="true")
sWall = g.set("bOnWall", (trace, "ReturnValue"))
mi = g.call(KML, "BreakVector2D", InVec=R(g.get("MoveInput"), "MoveInput"))
winch = g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=(mi, "Y"), B=R(g.get("WinchSpeed"), "WinchSpeed"))), B=dt)
newlen = g.call(KML, "FClamp", Value=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("RopeLength"), "RopeLength"), B=R(winch))),
                Min=R(g.get("MinRope"), "MinRope"), Max=R(g.get("MaxRope"), "MaxRope"))
sLen = g.set("RopeLength", R(newlen))
cm = R(g.get("CharacterMovement"), "CharacterMovement")
vel = g.node("member_get", {"member": "Velocity", "class": "MovementComponent"}, {"self": cm}, "mg")
grav = g.call(KML, "MakeVector", X=0.0, Y=0.0, Z=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Gravity"), "Gravity"), B=-1.0)))
acc_mag = g.call(KML, "SelectFloat", A=R(g.get("WallAccel"), "WallAccel"), B=R(g.get("AirAccel"), "AirAccel"), bPickA=R(g.get("bOnWall"), "bOnWall"))
side = g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorRightVector")),
              B=R(g.call(KML, "Multiply_DoubleDouble", A=(mi, "X"), B=R(acc_mag))))
accel = g.call(KML, "Multiply_VectorFloat", A=R(g.call(KML, "Add_VectorVector", A=R(grav), B=R(side))), B=dt)
v1 = g.call(KML, "Add_VectorVector", A=(vel, "Velocity"), B=R(accel))
keep = g.call(KML, "FMax", A=R(g.call(KML, "Subtract_DoubleDouble", A=1.0, B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Damping"), "Damping"), B=dt)))), B=0.0)
sVel = g.set("S_Vel", R(g.call(KML, "Multiply_VectorFloat", A=R(v1), B=R(keep))))
# rope constraint: if the next position would be farther than RopeLength, steer velocity onto the sphere
anc = R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor")))
me2 = vec_get(g)
pn = g.call(KML, "Add_VectorVector", A=me2, B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.get("S_Vel"), "S_Vel"), B=dt)))
d = g.call(KML, "Subtract_VectorVector", A=R(pn), B=anc)
taut = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=R(g.call(KML, "VSize", A=R(d))), B=R(g.get("RopeLength"), "RopeLength"))))
onsphere = g.call(KML, "Add_VectorVector", A=anc, B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call(KML, "Normal", A=R(d), Tolerance=0.0001)), B=R(g.get("RopeLength"), "RopeLength"))))
corr = g.call(KML, "Divide_VectorFloat", A=R(g.call(KML, "Subtract_VectorVector", A=R(onsphere), B=me2)), B=R(g.call(KML, "FMax", A=dt, B=0.001)))
sCorr = g.set("S_Vel", R(corr))
setV = g.node("member_set", {"member": "Velocity", "class": "MovementComponent"}, {"self": cm, "Velocity": R(g.get("S_Vel"), "S_Vel")}, "ms")
dist = g.call(KML, "Vector_Distance", V1=me2, V2=anc)
setCable = g.node("member_set", {"member": "CableLength", "class": "CableComponent"},
                  {"self": R(g.get("Rope"), "Rope"), "CableLength": R(dist)}, "ms")
g.exec_((entry, "then"), (valid, "execute"))
g.exec_((valid, "then"), trace, sWall, sLen, sVel, (taut, "execute"))
g.exec_((taut, "then"), sCorr, setV)
g.exec_((taut, "else"), setV)
g.exec_(setV, setCable)
g.flush()

# ------------------------------------------------------------------ UpdateTool(DeltaTime): declared here, body built after
# the EventGraph because it calls the ServerStroke RPC defined there
func(bp, "UpdateTool", inputs=[("DeltaTime", "float")])

# ------------------------------------------------------------------ EventGraph
clear_graph(bp, "EventGraph")
eg = "EventGraph"
hits = BS.discover_nodes(bp, "EnhancedInputLocalPlayerSubsystem", "", 200)
sub_key = next(h.spawner_key for h in hits if h.node_class == "K2Node_GetSubsystemFromPC")
cw_key = next(h.spawner_key for h in BS.discover_nodes(bp, "Create Widget", "", 20) if "CreateWidget" in h.spawner_key or h.node_class == "K2Node_CreateWidget")
print("keys", sub_key, cw_key)
g = G(bp, eg)
# BeginPlay
bpl = g.event("ReceiveBeginPlay")
fa = g.call("GameplayStatics", "GetActorOfClass", ActorClass=f"{BPD}/BP_RopeAnchor.BP_RopeAnchor_C")
sAnc = g.set("Anchor", (fa, "ReturnValue"))
has = g.branch(R(g.call(KSL, "IsValid", Object=(sAnc, "Output_Get"))))
attach = g.call("CableComponent", "SetAttachEndToComponent", target=R(g.get("Rope"), "Rope"),
                Component=R(g.call("Actor", "K2_GetRootComponent", target=R(g.get("Anchor"), "Anchor"))))
d0 = g.call(KML, "Vector_Distance", V1=vec_get(g), V2=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor"))))
sL0 = g.set("RopeLength", R(g.call(KML, "FClamp", Value=R(d0), Min=R(g.get("MinRope"), "MinRope"), Max=R(g.get("MaxRope"), "MaxRope"))))
mode = g.call("CharacterMovementComponent", "SetMovementMode", target=R(g.get("CharacterMovement"), "CharacterMovement"), NewMovementMode="MOVE_Flying")
local = g.branch(R(g.call("Pawn", "IsLocallyControlled")))
pcast = g.node("cast", {"target_class": "PlayerController"}, {"Object": R(g.call("Pawn", "GetController"))}, "cast")
sub = g.spawn(sub_key)
g.link((pcast, "AsPlayer Controller"), (sub, "PlayerController"))
addctx = g.call("EnhancedInputLocalPlayerSubsystem", "AddMappingContext", target=(sub, "ReturnValue"),
                MappingContext=f"{IN}/IMC_Cleaner.IMC_Cleaner", Priority=0)
cw = g.spawn(cw_key)
BS.set_node_pin_value(bp, eg, cw, "Class", "/Game/WindowCleaning/UI/WBP_HUD.WBP_HUD_C")
g.link((pcast, "AsPlayer Controller"), (cw, "OwningPlayer"))
sHud = g.set("HUD", (cw, "ReturnValue"))
view = g.call("UserWidget", "AddToViewport", target=(sHud, "Output_Get"), ZOrder=0)
tmr = g.call(KSL, "K2_SetTimerDelegate", Time=0.2, bLooping="true")
g.exec_(bpl, fa, sAnc, (has, "execute"))
g.exec_((has, "then"), attach, sL0, mode)
g.exec_((has, "else"), mode)
g.exec_(mode, (local, "execute"))
g.exec_((local, "then"), (pcast, "execute"))
g.exec_((pcast, "then"), addctx, (cw, "execute"))
g.exec_((cw, "then"), sHud, view, tmr)

# Tick
tick = g.event("ReceiveTick")
ltick = g.branch(R(g.call("Pawn", "IsLocallyControlled")))
ur = g.key("FUNC BP_CleanerCharacter_C::UpdateRope", DeltaTime=(tick, "DeltaSeconds"))
ut = g.key("FUNC BP_CleanerCharacter_C::UpdateTool", DeltaTime=(tick, "DeltaSeconds"))
fl = g.branch(R(g.get("bFreeLook"), "bFreeLook"))
iy = g.set("LookYaw", R(g.call(KML, "FInterpTo", Current=R(g.get("LookYaw"), "LookYaw"), Target=0.0, DeltaTime=(tick, "DeltaSeconds"), InterpSpeed=6.0)))
ip = g.set("LookPitch", R(g.call(KML, "FInterpTo", Current=R(g.get("LookPitch"), "LookPitch"), Target=0.0, DeltaTime=(tick, "DeltaSeconds"), InterpSpeed=6.0)))
rot = g.call(KML, "MakeRotator", Roll=0.0, Pitch=R(g.get("LookPitch"), "LookPitch"), Yaw=R(g.get("LookYaw"), "LookYaw"))
setrot = g.call("SceneComponent", "K2_SetRelativeRotation", target=R(g.get("Camera"), "Camera"), NewRotation=R(rot), bSweep="false", bTeleport="false")
g.exec_((tick, "then"), (ltick, "execute"))
g.exec_((ltick, "then"), ur, ut, (fl, "execute"))
g.exec_((fl, "else"), iy, ip, setrot)
g.exec_((fl, "then"), setrot)

# Input: move (WASD)
iam = g.input_action(f"{IN}/IA_Move.IA_Move")
smv = g.set("MoveInput", (iam, "ActionValue"))
smz = g.set("MoveInput", "(X=0,Y=0)")
g.exec_((iam, "Triggered"), smv)
g.exec_((iam, "Completed"), smz)

# Input: push off the glass (Space)
iap = g.input_action(f"{IN}/IA_Push.IA_Push")
onw = g.branch(R(g.get("bOnWall"), "bOnWall"))
cm = R(g.get("CharacterMovement"), "CharacterMovement")
vel = g.node("member_get", {"member": "Velocity", "class": "MovementComponent"}, {"self": cm}, "mg")
mi = g.call(KML, "BreakVector2D", InVec=R(g.get("MoveInput"), "MoveInput"))
outv = g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorForwardVector")), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("PushOut"), "PushOut"), B=-1.0)))
sidev = g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorRightVector")), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mi, "X"), B=R(g.get("PushSide"), "PushSide"))))
newv = g.call(KML, "Add_VectorVector", A=(vel, "Velocity"), B=R(g.call(KML, "Add_VectorVector", A=R(outv), B=R(sidev))))
push = g.node("member_set", {"member": "Velocity", "class": "MovementComponent"}, {"self": cm, "Velocity": R(newv)}, "ms")
g.exec_((iap, "Started"), (onw, "execute"))
g.exec_((onw, "then"), push)

# Input: tool / free look (mouse)
iat = g.input_action(f"{IN}/IA_Tool.IA_Tool")
mv = g.call(KML, "BreakVector2D", InVec=(iat, "ActionValue"))
look = g.branch(R(g.get("bFreeLook"), "bFreeLook"))
ly = g.set("LookYaw", R(g.call(KML, "FClamp", Value=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("LookYaw"), "LookYaw"), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mv, "X"), B=0.4)))), Min=-110.0, Max=110.0)))
lp = g.set("LookPitch", R(g.call(KML, "FClamp", Value=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("LookPitch"), "LookPitch"), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mv, "Y"), B=0.4)))), Min=-75.0, Max=75.0)))
to = g.call(KML, "BreakVector2D", InVec=R(g.get("ToolOffset"), "ToolOffset"))
sens = R(g.get("ToolSensitivity"), "ToolSensitivity")
rx = R(g.get("ToolRangeX"), "ToolRangeX")
nx = g.call(KML, "FClamp", Value=R(g.call(KML, "Add_DoubleDouble", A=(to, "X"), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mv, "X"), B=sens)))),
            Min=R(g.call(KML, "Multiply_DoubleDouble", A=rx, B=-1.0)), Max=rx)
ny = g.call(KML, "FClamp", Value=R(g.call(KML, "Add_DoubleDouble", A=(to, "Y"), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mv, "Y"), B=sens)))),
            Min=R(g.get("ToolMinY"), "ToolMinY"), Max=R(g.get("ToolMaxY"), "ToolMaxY"))
sto = g.set("ToolOffset", R(g.call(KML, "MakeVector2D", X=R(nx), Y=R(ny))))
g.exec_((iat, "Triggered"), (look, "execute"))
g.exec_((look, "then"), ly, lp)
g.exec_((look, "else"), sto)

# Input: free look (RMB)
iaf = g.input_action(f"{IN}/IA_FreeLook.IA_FreeLook")
f1, f0 = g.set("bFreeLook", "true"), g.set("bFreeLook", "false")
g.exec_((iaf, "Started"), f1)
g.exec_((iaf, "Completed"), f0)

# HUD refresh (timer, 5 Hz)
rh = g.node("custom_event", {"name": "RefreshHUD"}, {}, "ce")
g.link((rh, "OutputDelegate"), (tmr, "Delegate"))
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
frac = g.call(GSC, "GetFacadeCleanFraction", target=gsr)
money = g.node("member_get", {"member": "Money", "class": GSC}, {"self": gsr}, "mg")
upd = g.call("WBP_HUD_C", "UpdateHUD", target=R(g.get("HUD"), "HUD"), Money=(money, "Money"), CleanFraction=(frac, "Fraction"),
             RopeLength=R(g.get("RopeLength"), "RopeLength"))
g.exec_(rh, (gsc, "execute"))
g.exec_((gsc, "then"), frac, upd)
g.flush()

# ------------------------------------------------------------------ Networked cleaning
# Owning client predicts the stroke locally, ServerStroke applies it authoritatively (grid, money,
# completion), MC_Stroke replays it on every other machine. Strokes replicate, textures never do.
eg = "EventGraph"
NET_IN = [("Panel", "BP_GlassPanel"), ("WorldLocation", "FVector"), ("Radius", "float"), ("Amount", "float")]
g = G(bp, eg)
ev_srv = g.node("custom_event", {"name": "ServerStroke", "replication": "server", "reliable": "true"}, {}, "ce")
ev_mc = g.node("custom_event", {"name": "MC_Stroke", "replication": "multicast", "reliable": "false"}, {}, "ce")
g.flush()
ev_srv, ev_mc = g.ids[ev_srv], g.ids[ev_mc]
for gid in (ev_srv, ev_mc):
    for n, t in NET_IN:
        assert BS.add_custom_event_input(bp, eg, gid, n, t), f"event input {n}"
print("net events", compile_bp(bp))

def stroke_args(ev):
    return dict(WorldLocation=(ev, "WorldLocation"), Radius=(ev, "Radius"), Amount=(ev, "Amount"))

g = G(bp, eg)
# ServerStroke: authoritative apply + money + panel/section completion, then fan out
panel = (ev_srv, "Panel")
apply = g.call(PANEL, "ApplyStroke", target=panel, **stroke_args(ev_srv))
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
cellm = g.call(KML, "Divide_DoubleDouble", A=R(g.node("member_get", {"member": "CellSize", "class": PANEL}, {"self": panel}, "mg"), "CellSize"), B=100.0)
area = g.call(KML, "Multiply_DoubleDouble", A=(apply, "Cleaned"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(cellm), B=R(cellm))))
addm = g.call(GSC, "AddCleanedArea", target=(gsc, "AsBP Cleaning Game State"), AreaM2=R(area))
frac = g.call(PANEL, "GetCleanFraction", target=panel)
notdone = g.call(KML, "Not_PreBool", A=R(g.node("member_get", {"member": "bCompleted", "class": PANEL}, {"self": panel}, "mg"), "bCompleted"))
fin = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_DoubleDouble", A=(frac, "Fraction"), B=0.98)), B=R(notdone))))
mark = g.node("member_set", {"member": "bCompleted", "class": PANEL}, {"self": panel, "bCompleted": "true"}, "ms")
sid = g.node("member_get", {"member": "SectionId", "class": PANEL}, {"self": panel}, "mg")
pc = g.call(GSC, "PanelCompleted", target=(gsc, "AsBP Cleaning Game State"), SectionId=(sid, "SectionId"))
mc = g.call("BP_CleanerCharacter_C", "MC_Stroke", Panel=panel, **stroke_args(ev_srv))
g.exec_((ev_srv, "then"), apply, (gsc, "execute"))
g.exec_((gsc, "then"), addm, (fin, "execute"))
g.exec_((fin, "then"), mark, pc, mc)
g.exec_((fin, "else"), mc)
g.exec_((gsc, "CastFailed"), mc)
# MC_Stroke: skip on the server (already applied) and on the owner (already predicted)
skip = g.branch(R(g.call(KML, "BooleanOR", A=R(g.call("Actor", "HasAuthority")), B=R(g.call("Pawn", "IsLocallyControlled")))))
replay = g.call(PANEL, "ApplyStroke", target=(ev_mc, "Panel"), **stroke_args(ev_mc))
g.exec_((ev_mc, "then"), (skip, "execute"))
g.exec_((skip, "else"), replay)
g.flush()
print("net graph", compile_bp(bp))

# ------------------------------------------------------------------ UpdateTool(DeltaTime) body (owning client only)
F = "UpdateTool"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
off = g.call(KML, "BreakVector2D", InVec=R(g.get("ToolOffset"), "ToolOffset"))
cam = R(g.call("SceneComponent", "K2_GetComponentLocation", target=R(g.get("Camera"), "Camera")))
right = R(g.call("Actor", "GetActorRightVector")); up = R(g.call("Actor", "GetActorUpVector")); fwd = R(g.call("Actor", "GetActorForwardVector"))
start = g.call(KML, "Add_VectorVector", A=cam, B=R(g.call(KML, "Add_VectorVector",
               A=R(g.call(KML, "Multiply_VectorFloat", A=right, B=(off, "X"))),
               B=R(g.call(KML, "Multiply_VectorFloat", A=up, B=(off, "Y"))))))
tend = g.call(KML, "Add_VectorVector", A=R(start), B=R(g.call(KML, "Multiply_VectorFloat", A=fwd, B=R(g.get("ArmReach"), "ArmReach"))))
trace = g.call(KSL, "LineTraceSingle", Start=R(start), End=R(tend), TraceChannel="TraceTypeQuery1", bTraceComplex="false",
               DrawDebugType="None", bIgnoreSelf="true")
hit = g.call("GameplayStatics", "BreakHitResult", Hit=(trace, "OutHit"))
cast = g.node("cast", {"target_class": "BP_GlassPanel"}, {"Object": (hit, "HitActor")}, "cast")
panel = (cast, "AsBP Glass Panel")
onloc = g.call(KML, "Subtract_VectorVector", A=(hit, "Location"), B=R(g.call(KML, "Multiply_VectorFloat", A=fwd, B=3.0)))
sOn = g.set("S_ToolLoc", R(onloc))
moved = g.call(KML, "Vector_Distance", V1=R(g.get("S_ToolLoc"), "S_ToolLoc"), V2=R(g.get("LastToolLoc"), "LastToolLoc"))
c1 = g.call(KML, "Greater_DoubleDouble", A=R(moved), B=0.3)
c2 = g.call(KML, "Less_DoubleDouble", A=R(moved), B=60.0)
cond = g.call(KML, "BooleanAND", A=R(g.call(KML, "BooleanAND", A=R(c1), B=R(c2))), B=R(g.get("bToolOnGlass"), "bToolOnGlass"))
stroke = g.branch(R(cond))
amount = g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("CleanPower"), "CleanPower"), B=R(moved))),
                B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("ToolRadius"), "ToolRadius"), B=2.0)))
rad = R(g.get("ToolRadius"), "ToolRadius")
auth = g.branch(R(g.call("Actor", "HasAuthority")))
predict = g.call(PANEL, "ApplyStroke", target=panel, WorldLocation=(hit, "Location"), Radius=rad, Amount=R(amount))
rpc = g.call("BP_CleanerCharacter_C", "ServerStroke", Panel=panel, WorldLocation=(hit, "Location"), Radius=rad, Amount=R(amount))
glassT = g.set("bToolOnGlass", "true")
offloc = g.call(KML, "Subtract_VectorVector", A=R(tend), B=R(g.call(KML, "Multiply_VectorFloat", A=fwd, B=40.0)))
sOff = g.set("S_ToolLoc", R(offloc))
glassF = g.set("bToolOnGlass", "false")
place = g.call("SceneComponent", "K2_SetWorldLocation", target=R(g.get("Tool"), "Tool"), NewLocation=R(g.get("S_ToolLoc"), "S_ToolLoc"),
               bSweep="false", bTeleport="true")
sLast = g.set("LastToolLoc", R(g.get("S_ToolLoc"), "S_ToolLoc"))
g.exec_((entry, "then"), trace, (cast, "execute"))
g.exec_((cast, "then"), sOn, (stroke, "execute"))
g.exec_((stroke, "then"), (auth, "execute"))
g.exec_((auth, "else"), predict, rpc)
g.exec_((auth, "then"), rpc)
g.exec_(rpc, glassT)
g.exec_((stroke, "else"), glassT)
g.exec_((cast, "CastFailed"), sOff, glassF, place)
g.exec_(glassT, place, sLast)
g.flush()

ok = compile_bp(bp)
print("final", ok)
cmc = unreal.get_default_object(unreal.load_class(None, f"{bp}.BP_CleanerCharacter_C")).get_editor_property("character_movement")
print("cdo check", cmc.get_editor_property("default_land_movement_mode"), cmc.get_editor_property("server_accept_client_authoritative_position"))
if ok[0]:
    EAL.save_asset(bp)
