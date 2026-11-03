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
    ("TrolleySpeed", "float", "300.0", True), ("TrolleyAccel", "float", "900.0", True), ("TurnSpeed", "float", "5.0", True),
    ("Rail", "BP_RoofRail", "", False),
    ("RailS", "float", "0.0", False),        # owner's trolley distance along the rail (cm)
    ("RepRailS", "float", "0.0", False),     # server copy, replicated to everyone else
    ("RailVel", "float", "0.0", False),
    ("Gravity", "float", "980.0", True),
    ("Damping", "float", "0.25", True),            # fraction of velocity lost per second
    ("WallAccel", "float", "900.0", True),         # A/D while feet on glass
    ("AirAccel", "float", "200.0", True),          # A/D while swinging
    ("PushOut", "float", "650.0", True),           # Space impulse away from glass
    ("PushSide", "float", "500.0", True),          # extra sideways impulse from A/D during push
    ("WallCheckDist", "float", "60.0", True),
    ("MoveInput", "FVector2D", "", False),
    ("bOnWall", "bool", "false", False),
    ("LookSensitivity", "float", "0.4", True),
    ("LookPitchLimit", "float", "80.0", True),
    ("ArmReach", "float", "220.0", True),        # cm from camera; how far the crosshair can place the sponge
    ("ToolIdleDist", "float", "55.0", True),     # sponge held in front of the camera when not on glass
    ("ToolHover", "float", "10.0", True),        # sponge gap to glass while LMB is up
    ("bCleaning", "bool", "false", False),
    ("S_HookRef", "BP_RopeAnchor", "", False), ("S_HookIdx", "int", "0", False),
    ("ToolRadius", "float", "12.0", True),         # sponge
    ("CleanPower", "float", "0.6", True),          # cleanliness added per tool-diameter travelled
    ("LastToolLoc", "FVector", "", False),
    ("bToolOnGlass", "bool", "false", False),
    ("LookYaw", "float", "0.0", False), ("LookPitch", "float", "0.0", False),
    ("HUD", "WBP_HUD", "", False),
    ("S_Vel", "FVector", "", False), ("S_ToolLoc", "FVector", "", False),
]:
    var(bp, n, t, d, editable=e)
print("vars", compile_bp(bp)[0])
exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/tuning.py", encoding="utf-8").read())
build_load_tuning(bp, "character")   # numbers above are fallbacks; DA_Tuning wins at BeginPlay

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

# ------------------------------------------------------------------ Anchor: per-player trolley hook on the roof rail
# The hook (BP_RopeAnchor) rides the closed BP_RoofRail spline at distance RailS. The owner drives RailS with A/D and
# sends it to the server (ServerRail, unreliable) -> RepRailS (replicated) -> everyone else places that hook from it.
_BEL = unreal.BlueprintEditorLibrary
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "Anchor", unreal.BlueprintVariableReplication.REP_NOTIFY)
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "RepRailS", unreal.BlueprintVariableReplication.REPLICATED)
print("anchor rep", _BEL.get_blueprint_variable_replication(unreal.load_asset(bp), "Anchor"), compile_bp(bp)[0])
ANC, RAIL = "BP_RopeAnchor_C", "BP_RoofRail_C"


def rail_spline(g):
    return (g.node("member_get", {"member": "Spline", "class": RAIL}, {"self": R(g.get("Rail"), "Rail")}, "mg"), "Spline")


# EnsureRail: cache the level's rail (OnRep can fire before BeginPlay on clients)
func(bp, "EnsureRail")
entry, _ = entry_result(bp, "EnsureRail")
g = G(bp, "EnsureRail")
has = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Rail"), "Rail"))))
gac = g.call("GameplayStatics", "GetActorOfClass", ActorClass=f"{BPD}/BP_RoofRail.BP_RoofRail_C")
cast = g.node("cast", {"target_class": "BP_RoofRail"}, {"Object": R(gac)}, "cast")
sR = g.set("Rail", (cast, "AsBP Roof Rail"))
g.exec_((entry, "then"), (has, "execute"))
g.exec_((has, "else"), gac, (cast, "execute"))
g.exec_((cast, "then"), sR)
g.flush()

# RailFrame(S) (pure): point on the rail, horizontal inward normal (towards the tower), tangent
func(bp, "RailFrame", inputs=[("S", "float")], outputs=[("Location", "FVector"), ("Inward", "FVector"), ("Tangent", "FVector")], pure=True)
entry, result = entry_result(bp, "RailFrame")
g = G(bp, "RailFrame")
sp = rail_spline(g)
loc = g.call("SplineComponent", "GetLocationAtDistanceAlongSpline", target=sp, Distance=(entry, "S"), CoordinateSpace="World")
rv = g.call("SplineComponent", "GetRightVectorAtDistanceAlongSpline", target=sp, Distance=(entry, "S"), CoordinateSpace="World")
tg = g.call("SplineComponent", "GetDirectionAtDistanceAlongSpline", target=sp, Distance=(entry, "S"), CoordinateSpace="World")
toc = g.call(KML, "Subtract_VectorVector", A=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Rail"), "Rail"))), B=R(loc))
inw = g.call(KML, "SelectVector", A=R(rv), B=R(g.call(KML, "Multiply_VectorFloat", A=R(rv), B=-1.0)),
             bPickA=R(g.call(KML, "GreaterEqual_DoubleDouble", A=R(g.call(KML, "Dot_VectorVector", A=R(rv), B=R(toc))), B=0.0)))
g.exec_((entry, "then"), (result, "execute"))
g.link(R(loc), (result, "Location"))
g.link(R(inw), (result, "Inward"))
g.link(R(tg), (result, "Tangent"))
g.flush()
compile_bp(bp)
RF = "FUNC BP_CleanerCharacter_C::RailFrame"
ER = "FUNC BP_CleanerCharacter_C::EnsureRail"

# OnRep_Anchor (every machine; server via Set w/ Notify): start the trolley at RepRailS, hook the cable, init rope length
F = "OnRep_Anchor"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
ens = g.key(ER)
valid = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))),
                          B=R(g.call(KSL, "IsValid", Object=R(g.get("Rail"), "Rail"))))))
sS = g.set("RailS", R(g.get("RepRailS"), "RepRailS"))
fr = g.key(RF, S=R(g.get("RailS"), "RailS"))
place = g.call("Actor", "K2_SetActorLocation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(fr, "Location"), bSweep="false", bTeleport="true")
attach = g.call("CableComponent", "SetAttachEndToComponent", target=R(g.get("Rope"), "Rope"),
                Component=R(g.call("Actor", "K2_GetRootComponent", target=R(g.get("Anchor"), "Anchor"))))
d0 = g.call(KML, "Vector_Distance", V1=vec_get(g), V2=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor"))))
sL0 = g.set("RopeLength", R(g.call(KML, "FClamp", Value=R(d0), Min=R(g.get("MinRope"), "MinRope"), Max=R(g.get("MaxRope"), "MaxRope"))))
g.exec_((entry, "then"), ens, (valid, "execute"))
g.exec_((valid, "then"), sS, place, attach, sL0)
g.flush()

# AssignHook (server): lowest-index free hook, mark it taken, start its trolley where it sits, teleport under it
func(bp, "AssignHook")
entry, _ = entry_result(bp, "AssignHook")
g = G(bp, "AssignHook")
ens = g.key(ER)
z1, z2 = g.set("S_HookRef", None), g.set("S_HookIdx", 9999)
all_ = g.call("GameplayStatics", "GetAllActorsOfClass", ActorClass=f"{BPD}/BP_RopeAnchor.BP_RopeAnchor_C")
loop = g.macro("ForEachLoop")
g.link((all_, "OutActors"), (loop, "Array"))
cast = g.node("cast", {"target_class": "BP_RopeAnchor"}, {"Object": (loop, "Array Element")}, "cast")
hk = (cast, "AsBP Rope Anchor")
taken = g.node("member_get", {"member": "bTaken", "class": ANC}, {"self": hk}, "mg")
hidx = g.node("member_get", {"member": "HookIndex", "class": ANC}, {"self": hk}, "mg")
better = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Not_PreBool", A=(taken, "bTaken"))),
                           B=R(g.call(KML, "Less_IntInt", A=(hidx, "HookIndex"), B=R(g.get("S_HookIdx"), "S_HookIdx"))))))
sb, si = g.set("S_HookRef", hk), g.set("S_HookIdx", (hidx, "HookIndex"))
found = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("S_HookRef"), "S_HookRef"))),
                          B=R(g.call(KSL, "IsValid", Object=R(g.get("Rail"), "Rail"))))))
mark = g.node("member_set", {"member": "bTaken", "class": ANC}, {"self": R(g.get("S_HookRef"), "S_HookRef"), "bTaken": "true"}, "ms")
sp = rail_spline(g)
key = g.call("SplineComponent", "FindInputKeyClosestToWorldLocation", target=sp,
             WorldLocation=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("S_HookRef"), "S_HookRef"))))
sRep = g.set("RepRailS", R(g.call("SplineComponent", "GetDistanceAlongSplineAtSplineInputKey", target=rail_spline(g), InKey=R(key))))
fr = g.key(RF, S=R(g.get("RepRailS"), "RepRailS"))
spot = g.call(KML, "Add_VectorVector", A=(fr, "Location"),
              B=R(g.call(KML, "Add_VectorVector", A=R(g.call(KML, "Multiply_VectorFloat", A=(fr, "Inward"), B=-30.0)), B="(X=0,Y=0,Z=-500)")))
tp = g.call("Actor", "K2_SetActorLocation", NewLocation=R(spot), bSweep="false", bTeleport="true")
face = g.call("Actor", "K2_SetActorRotation", NewRotation=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))), bTeleportPhysics="true")
sA = g.set("Anchor", R(g.get("S_HookRef"), "S_HookRef"))
warn = g.call(KSL, "PrintString", InString="No free rope hook (max 8 players) or no BP_RoofRail in level", Duration=6.0)
g.exec_((entry, "then"), ens, z1, z2, all_, (loop, "execute"))
g.exec_((loop, "LoopBody"), (cast, "execute"))
g.exec_((cast, "then"), (better, "execute"))
g.exec_((better, "then"), sb, si)
g.exec_((loop, "Completed"), (found, "execute"))
g.exec_((found, "then"), mark, sRep, tp, face, sA)
g.exec_((found, "else"), warn)
g.flush()

# UpdateRail(DeltaTime): declared here, body built after the EventGraph (calls the ServerRail RPC)
func(bp, "UpdateRail", inputs=[("DeltaTime", "float")])
compile_bp(bp)   # make the stub callable for the EventGraph build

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
mode = g.call("CharacterMovementComponent", "SetMovementMode", target=R(g.get("CharacterMovement"), "CharacterMovement"), NewMovementMode="MOVE_Flying")
srv = g.branch(R(g.call("Actor", "HasAuthority")))
assign = g.key("FUNC BP_CleanerCharacter_C::AssignHook")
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
lt = g.key("FUNC BP_CleanerCharacter_C::LoadTuning")
g.exec_(bpl, lt, mode, (srv, "execute"))
g.exec_((srv, "then"), assign, (local, "execute"))
g.exec_((srv, "else"), (local, "execute"))
g.exec_((local, "then"), (pcast, "execute"))
g.exec_((pcast, "then"), addctx, (cw, "execute"))
g.exec_((cw, "then"), sHud, view, tmr)

# EndPlay (server): free the hook for the next player
ep = g.event("ReceiveEndPlay")
ok = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call("Actor", "HasAuthority")),
                       B=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))))))
acast = g.node("cast", {"target_class": "BP_RopeAnchor"}, {"Object": R(g.get("Anchor"), "Anchor")}, "cast")
free = g.node("member_set", {"member": "bTaken", "class": "BP_RopeAnchor_C"}, {"self": (acast, "AsBP Rope Anchor"), "bTaken": "false"}, "ms")
g.exec_((ep, "then"), (ok, "execute"))
g.exec_((ok, "then"), (acast, "execute"))
g.exec_((acast, "then"), free)

# Tick: owner simulates trolley + rope + tool + camera; everyone else places that player's hook from RepRailS
tick = g.event("ReceiveTick")
ltick = g.branch(R(g.call("Pawn", "IsLocallyControlled")))
ur = g.key("FUNC BP_CleanerCharacter_C::UpdateRope", DeltaTime=(tick, "DeltaSeconds"))
ut = g.key("FUNC BP_CleanerCharacter_C::UpdateTool", DeltaTime=(tick, "DeltaSeconds"))
rot = g.call(KML, "MakeRotator", Roll=0.0, Pitch=R(g.get("LookPitch"), "LookPitch"), Yaw=R(g.get("LookYaw"), "LookYaw"))
setrot = g.call("SceneComponent", "K2_SetRelativeRotation", target=R(g.get("Camera"), "Camera"), NewRotation=R(rot), bSweep="false", bTeleport="false")
urail = g.key("FUNC BP_CleanerCharacter_C::UpdateRail", DeltaTime=(tick, "DeltaSeconds"))
pens = g.key(ER)
pvalid = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))),
                           B=R(g.call(KSL, "IsValid", Object=R(g.get("Rail"), "Rail"))))))
pfr = g.key(RF, S=R(g.get("RepRailS"), "RepRailS"))
pplace = g.call("Actor", "K2_SetActorLocation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(pfr, "Location"), bSweep="false", bTeleport="true")
pdist = g.call(KML, "Vector_Distance", V1=vec_get(g), V2=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor"))))
pcable = g.node("member_set", {"member": "CableLength", "class": "CableComponent"}, {"self": R(g.get("Rope"), "Rope"), "CableLength": R(pdist)}, "ms")
g.exec_((tick, "then"), (ltick, "execute"))
g.exec_((ltick, "then"), urail, ur, ut, setrot)
g.exec_((ltick, "else"), pens, (pvalid, "execute"))
g.exec_((pvalid, "then"), pplace, pcable)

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

# Input: look (mouse) — camera turns relative to the body, which keeps facing the facade
ial = g.input_action(f"{IN}/IA_Look.IA_Look")
mv = g.call(KML, "BreakVector2D", InVec=(ial, "ActionValue"))
sens = R(g.get("LookSensitivity"), "LookSensitivity")
pl = R(g.get("LookPitchLimit"), "LookPitchLimit")
# yaw is free all the way round (wrapped to -180..180), pitch is clamped
ly = g.set("LookYaw", R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("LookYaw"), "LookYaw"), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mv, "X"), B=sens)))))))
lp = g.set("LookPitch", R(g.call(KML, "FClamp", Value=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("LookPitch"), "LookPitch"), B=R(g.call(KML, "Multiply_DoubleDouble", A=(mv, "Y"), B=sens)))),
                                 Min=R(g.call(KML, "Multiply_DoubleDouble", A=pl, B=-1.0)), Max=pl)))
g.exec_((ial, "Triggered"), ly, lp)

# Input: scrub (hold LMB)
iac = g.input_action(f"{IN}/IA_Clean.IA_Clean")
c1, c0 = g.set("bCleaning", "true"), g.set("bCleaning", "false")
g.exec_((iac, "Started"), c1)
g.exec_((iac, "Completed"), c0)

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

# ------------------------------------------------------------------ ServerRail RPC + UpdateRail body
g = G(bp, eg)
ev_rail = g.node("custom_event", {"name": "ServerRail", "replication": "server", "reliable": "false"}, {}, "ce")
g.flush()
ev_rail = g.ids[ev_rail]
assert BS.add_custom_event_input(bp, eg, ev_rail, "S", "float"), "ServerRail input"
compile_bp(bp)
g = G(bp, eg)
g.exec_((ev_rail, "then"), g.set("RepRailS", (ev_rail, "S")))
g.flush()

# owner: A/D accelerates the trolley along the rail, body turns to face the wall under it, server gets RailS
F = "UpdateRail"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
dt = (entry, "DeltaTime")
ens = g.key(ER)
ok = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))),
                       B=R(g.call(KSL, "IsValid", Object=R(g.get("Rail"), "Rail"))))))
fr0 = g.key(RF, S=R(g.get("RailS"), "RailS"))
# + along the spline when that is the body's right, so D always moves you to your right
sign = g.call(KML, "SelectFloat", A=1.0, B=-1.0, bPickA=R(g.call(KML, "GreaterEqual_DoubleDouble",
              A=R(g.call(KML, "Dot_VectorVector", A=(fr0, "Tangent"), B=R(g.call("Actor", "GetActorRightVector")))), B=0.0)))
mi = g.call(KML, "BreakVector2D", InVec=R(g.get("MoveInput"), "MoveInput"))
target = g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=(mi, "X"), B=R(g.get("TrolleySpeed"), "TrolleySpeed"))), B=R(sign))
sV = g.set("RailVel", R(g.call(KML, "FInterpTo_Constant", Current=R(g.get("RailVel"), "RailVel"), Target=R(target), DeltaTime=dt,
                                InterpSpeed=R(g.get("TrolleyAccel"), "TrolleyAccel"))))
L = g.call("SplineComponent", "GetSplineLength", target=rail_spline(g))
ns = g.call(KML, "Add_DoubleDouble", A=R(g.get("RailS"), "RailS"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("RailVel"), "RailVel"), B=dt)))
wrap = g.call(KML, "Subtract_DoubleDouble", A=R(ns), B=R(g.call(KML, "Multiply_DoubleDouble",
              A=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "FFloor", A=R(g.call(KML, "Divide_DoubleDouble", A=R(ns), B=R(L))))))), B=R(L))))
sS = g.set("RailS", R(wrap))
fr = g.key(RF, S=R(g.get("RailS"), "RailS"))
place = g.call("Actor", "K2_SetActorLocation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(fr, "Location"), bSweep="false", bTeleport="true")
rot = g.call(KML, "RInterpTo", Current=R(g.call("Actor", "K2_GetActorRotation")), Target=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))),
             DeltaTime=dt, InterpSpeed=R(g.get("TurnSpeed"), "TurnSpeed"))
face = g.call("Actor", "K2_SetActorRotation", NewRotation=R(rot), bTeleportPhysics="false")
send = g.call("BP_CleanerCharacter_C", "ServerRail", S=R(g.get("RailS"), "RailS"))
g.exec_((entry, "then"), ens, (ok, "execute"))
g.exec_((ok, "then"), sV, sS, place, face, send)
g.flush()

# ------------------------------------------------------------------ UpdateTool(DeltaTime) body (owning client only)
# The sponge sits where the crosshair meets the glass (within ArmReach); holding LMB presses it on and scrubs.
F = "UpdateTool"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
camc = R(g.get("Camera"), "Camera")
cam = R(g.call("SceneComponent", "K2_GetComponentLocation", target=camc))
cfwd = R(g.call("SceneComponent", "GetForwardVector", target=camc))
tend = g.call(KML, "Add_VectorVector", A=cam, B=R(g.call(KML, "Multiply_VectorFloat", A=cfwd, B=R(g.get("ArmReach"), "ArmReach"))))
trace = g.call(KSL, "LineTraceSingle", Start=cam, End=R(tend), TraceChannel="TraceTypeQuery1", bTraceComplex="false",
               DrawDebugType="None", bIgnoreSelf="true")
hit = g.call("GameplayStatics", "BreakHitResult", Hit=(trace, "OutHit"))
cast = g.node("cast", {"target_class": "BP_GlassPanel"}, {"Object": (hit, "HitActor")}, "cast")
panel = (cast, "AsBP Glass Panel")
lift = g.call(KML, "SelectFloat", A=3.0, B=R(g.get("ToolHover"), "ToolHover"), bPickA=R(g.get("bCleaning"), "bCleaning"))
onloc = g.call(KML, "Add_VectorVector", A=(hit, "Location"), B=R(g.call(KML, "Multiply_VectorFloat", A=(hit, "Normal"), B=R(lift))))
sOn = g.set("S_ToolLoc", R(onloc))
moved = g.call(KML, "Vector_Distance", V1=(hit, "Location"), V2=R(g.get("LastToolLoc"), "LastToolLoc"))
c1 = g.call(KML, "Greater_DoubleDouble", A=R(moved), B=0.3)
c2 = g.call(KML, "Less_DoubleDouble", A=R(moved), B=60.0)
cond = g.call(KML, "BooleanAND", A=R(g.call(KML, "BooleanAND", A=R(c1), B=R(c2))),
              B=R(g.call(KML, "BooleanAND", A=R(g.get("bToolOnGlass"), "bToolOnGlass"), B=R(g.get("bCleaning"), "bCleaning"))))
stroke = g.branch(R(cond))
amount = g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("CleanPower"), "CleanPower"), B=R(moved))),
                B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("ToolRadius"), "ToolRadius"), B=2.0)))
rad = R(g.get("ToolRadius"), "ToolRadius")
auth = g.branch(R(g.call("Actor", "HasAuthority")))
predict = g.call(PANEL, "ApplyStroke", target=panel, WorldLocation=(hit, "Location"), Radius=rad, Amount=R(amount))
rpc = g.call("BP_CleanerCharacter_C", "ServerStroke", Panel=panel, WorldLocation=(hit, "Location"), Radius=rad, Amount=R(amount))
glassT = g.set("bToolOnGlass", "true")
sLast = g.set("LastToolLoc", (hit, "Location"))
# not on glass: hold the sponge in front of the camera
offloc = g.call(KML, "Add_VectorVector", A=cam, B=R(g.call(KML, "Multiply_VectorFloat", A=cfwd, B=R(g.get("ToolIdleDist"), "ToolIdleDist"))))
sOff = g.set("S_ToolLoc", R(offloc))
glassF = g.set("bToolOnGlass", "false")
place = g.call("SceneComponent", "K2_SetWorldLocation", target=R(g.get("Tool"), "Tool"), NewLocation=R(g.get("S_ToolLoc"), "S_ToolLoc"),
               bSweep="false", bTeleport="true")
g.exec_((entry, "then"), trace, (cast, "execute"))
g.exec_((cast, "then"), sOn, (stroke, "execute"))
g.exec_((stroke, "then"), (auth, "execute"))
g.exec_((auth, "else"), predict, rpc)
g.exec_((auth, "then"), rpc)
g.exec_(rpc, glassT)
g.exec_((stroke, "else"), glassT)
g.exec_(glassT, sLast, place)
g.exec_((cast, "CastFailed"), sOff, glassF, place)
g.flush()

# P0 mouse-sponge leftovers
for old in ("ToolOffset", "ToolSensitivity", "ToolRangeX", "ToolMinY", "ToolMaxY", "bFreeLook", "S_Hook", "LookYawLimit"):
    if BS.variable_exists(bp, old):
        print("remove var", old, BS.remove_member_variable(bp, old, False))

ok = compile_bp(bp)
print("final", ok)
cmc = unreal.get_default_object(unreal.load_class(None, f"{bp}.BP_CleanerCharacter_C")).get_editor_property("character_movement")
print("cdo check", cmc.get_editor_property("default_land_movement_mode"), cmc.get_editor_property("server_accept_client_authoritative_position"))
if ok[0]:
    EAL.save_asset(bp)
