import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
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
BS.set_component_property(bp, "Tool", "StaticMesh", "None")       # holder: origin = glass contact point, +X to the glass
BS.set_component_property(bp, "Tool", "RelativeScale3D", "(X=1,Y=1,Z=1)")
# held tool meshes (Tools/city/build_tools.py), one per DT_Tools row; ApplyLoadout shows the equipped one at Radius / nominal
TOOL_MESHES = [("Tool_0", "SM_Tool_Sponge", 12.0), ("Tool_1", "SM_Tool_SqueegeeSmall", 15.0), ("Tool_2", "SM_Tool_SqueegeeLarge", 25.0),
               ("Tool_3", "SM_Tool_SqueegeeDouble", 25.0), ("Tool_4", "SM_Tool_BrushBody", 30.0),
               ("Tool_5", "SM_Tool_ElectricCleaner", 50.0), ("Tool_6", "SM_Tool_FoamJet", 50.0)]   # 2026-12-20 tiers 6-7
for _i, (_c, _m, _nom) in enumerate(TOOL_MESHES + [("ToolDisc", "SM_Tool_BrushDisc", 0)]):
    if not BS.component_exists(bp, _c):
        assert BS.add_component(bp, "StaticMeshComponent", _c, "Tool_4" if _c == "ToolDisc" else "Tool"), _c
    assert BS.set_component_property(bp, _c, "StaticMesh", f"/Game/WindowCleaning/Environment/City/{_m}.{_m}"), f"{_m} (run 02c_city)"
    BS.set_component_property(bp, _c, "bVisible", "True" if _i == 0 else "False")   # disc: shown with Tool_4 (propagated)
    BS.set_collision_settings(bp, _c, "NoCollision", "", "NoCollision", {})
    BS.set_component_property(bp, _c, "CastShadow", "False")
# no glove on the held tools (developer, 2026-11-07): the avatar's hand holds the tool; the SM_Tool_*_Glove meshes
# build_tools.py exports stay unused
for _c, _m, _nom in TOOL_MESHES:
    if BS.component_exists(bp, _c + "_Glove"):
        assert BS.remove_component(bp, _c + "_Glove", False), _c + "_Glove"
BS.set_component_property(bp, "Tool", "RelativeLocation", "(X=60,Y=0,Z=40)")
BS.set_collision_settings(bp, "Tool", "NoCollision", "", "NoCollision", {})
# the body other players see is the Character's own Mesh (SK_Cleaner_*, Tools/character + 02f_characters, set up on
# the CDO below and driven by UpdateAvatar). The old placeholder cylinder is gone; Head stays as an empty look pivot.
if BS.component_exists(bp, "Body"):
    assert BS.remove_component(bp, "Body", False), "remove placeholder Body"
comp("Head", "StaticMeshComponent")
BS.set_component_property(bp, "Head", "StaticMesh", "None")
BS.set_component_property(bp, "Head", "RelativeLocation", "(X=-50,Y=0,Z=64)")
BS.set_collision_settings(bp, "Head", "NoCollision", "", "NoCollision", {})
CHAR = "/Game/WindowCleaning/Characters/Cleaner"
LOOKS = 8                                   # SK_Cleaner_0..7, picked by the player's hook number
# clip ids used by UpdateAvatar (gondola / street: stand + 4 walk directions, all with the tool held; rope: sit, scrub)
CLIPS = ["Idle_H", "Walk_F_H", "Walk_B_H", "Walk_L_H", "Walk_R_H", "Sit_Rope", "Sit_Scrub",
         "Run_F_H", "Run_B_H", "Run_L_H", "Run_R_H"]
RUN0 = CLIPS.index("Run_F_H")               # run ids = walk ids (1..4) + RUN0 - 1, same F/B/L/R order
import json as _json
# ground speeds the walk / run clips were authored for. Blender writes them to Tools/character/out/looks.json, which is
# git-ignored; the three the graph needs are mirrored in the tracked clip_speeds.json so a fresh clone can run this script.
import os as _os
_LOOKS, _SPEEDS = WC_ROOT + "/Tools/character/out/looks.json", WC_ROOT + "/Tools/character/clip_speeds.json"
if _os.path.exists(_LOOKS):
    SPEED = {k: v.get("speed") for k, v in _json.load(open(_LOOKS))["clips"].items()}
    _keep = {k: SPEED[k] for k in ("Run_F_H", "Walk_F_H", "Walk_L_H")}
    if not _os.path.exists(_SPEEDS) or _json.load(open(_SPEEDS)) != _keep:
        _json.dump(_keep, open(_SPEEDS, "w"), indent=1)
else:
    SPEED = _json.load(open(_SPEEDS))
MESH_WALK = "(X=0,Y=0,Z=-88)"               # feet on the capsule bottom (half height 88)
# on the rope the capsule (radius 34) rests against the glass, and Sit_Rope's toes are 69 cm ahead of the hips:
# hips at X -40 put the soles on the glass. Chair + rope hang 5 cm behind the hips (seat top 58 below them, Z 30).
MESH_SIT = "(X=-40,Y=0,Z=-105)"
CHAIR_LOC = "(X=-45,Y=0,Z=30)"
# first-person eyes (A_Cleaner_* Head bone + 10 forward / 10 up, through the mesh offsets above)
CAM_WALK = "(X=8,Y=0,Z=70)"
CAM_SIT = "(X=-39,Y=0,Z=56)"
# the eye turns about the Neck bone (A_Cleaner_Sit_Rope / Idle_H, AnimPose): looking down carries it ~20 cm forward over
# the chest like a real head, instead of staring into the shirt collar from inside
NECK_SIT, NECK_WALK = "(X=-49.6,Y=0,Z=36.5)", "(X=-6.5,Y=0,Z=51.5)"
EYE_SIT, EYE_WALK = "(X=10.6,Y=0,Z=19.5)", "(X=14.5,Y=0,Z=18.5)"   # CAM_* - NECK_*
# RightArm (shoulder) in the clips' rest pose, actor space (same AnimPose measure): the tool's rest reach cone hangs
# from this fixed point, not from the animated socket, so running / breathing never shakes the held tool. Seated, it
# turns with the spine twist about Spine1 (SPINE_SIT).
SH_SIT, SH_WALK, SPINE_SIT = "(X=-48.0,Y=15.8,Z=29.8)", "(X=-3.7,Y=13.1,Z=45.7)", "(X=-43.8,Y=0,Z=7.2)"
# Tool holder in the avatar's RightHand for other players: palm centre, +X along the fingers (RightHand ->
# RightHandMiddle1), +Z along the knuckles from pinky to index (thumb-up fist = up while carrying). Bone-relative,
# measured with AnimPose on A_Cleaner_Idle_H. Each tool's DT_Tools Grip point is moved onto it.
HAND_LOC, HAND_ROT = "(X=0.76,Y=-5.94,Z=0.30)", "(Pitch=2.86,Yaw=-82.71,Roll=-1.34)"
BS.set_component_property(bp, "Rope", "RelativeLocation", CHAIR_LOC)   # = bosun chair hang point
# bosun chair (Tools/city/build_rig.py): hangs from the rope point, seat under the hips; shown only while on the rope
comp("Chair", "StaticMeshComponent")
comp("FallPoint", "SceneComponent")   # F1: end of the backup line while fallen (absolute location, set every tick)
assert BS.set_component_property(bp, "Chair", "StaticMesh", "/Game/WindowCleaning/Environment/City/SM_BosunChair.SM_BosunChair"), "chair mesh"
BS.set_component_property(bp, "Chair", "RelativeLocation", CHAIR_LOC)
BS.set_collision_settings(bp, "Chair", "NoCollision", "", "NoCollision", {})
# cable sim: substepped at 120 Hz with more iterations and bending stiffness (R1: it wobbled / kinked at 4 iterations)
for k, v in {"CableWidth": "2.5", "NumSegments": "24", "SolverIterations": "12", "bAttachEnd": "true", "bUseSubstepping": "true",
             "SubstepTime": "0.0083", "bEnableStiffness": "true",
             "EndLocation": "(X=0,Y=0,Z=-40)", "CableLength": "800"}.items():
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
    ("Gondola", "BP_Gondola", "", False),
    ("bOnGondola", "bool", "false", False),  # RepNotify: walking on the gondola instead of hanging
    ("bOnFoot", "bool", "false", False),     # RepNotify: walking on the street (shift start), rope hidden
    ("RopeMinHeight", "float", "600.0", True),   # gondola height above the street needed to step onto the rope
    ("LiftDir", "int", "0", False),          # server: this player's held lift button (-1/0/1)
    ("LocalHold", "int", "0", False),        # owner: button currently held with E
    ("WalkSpeed", "float", "300.0", True), ("InteractReach", "float", "300.0", True), ("BoardDistance", "float", "400.0", True),
    ("Base_TrolleySpeed", "float", "300.0", False), ("Base_WinchSpeed", "float", "250.0", False), ("Base_PushOut", "float", "650.0", False),
    ("ShopWidget", "WBP_Shop", "", False),
    ("ToolThickness", "float", "0.0", False),   # >0 = squeegee blade (half thickness, cm)
    ("StampRadius", "float", "12.0", False), ("StampHalfWidth", "float", "0.0", False),   # stroke shape sent to panels
    ("S_PS", "BP_CleanerPlayerState", "", False), ("S_GS", "BP_CleaningGameState", "", False), ("S_Lvl", "int", "0", False),
    ("Gravity", "float", "980.0", True),
    ("Damping", "float", "0.25", True),            # fraction of velocity lost per second
    ("RopeStiffness", "float", "400.0", True), ("RopeStretchDamping", "float", "30.0", True),   # soft rope (R1)
    ("bFallen", "bool", "false", False), ("FallZ", "float", "0.0", False),   # F1: hanging on the backup line (RepNotify) / its fixed height
    ("FallDrop", "float", "2400.0", True), ("RescueReach", "float", "600.0", True), ("FallSideMult", "float", "0.5", True),
    ("GustAccel", "float", "350.0", True), ("GustGrace", "float", "0.35", True), ("GustMinHeight", "float", "1500.0", True),   # W1
    ("S_GustPush", "float", "0.0", False), ("S_GustOff", "float", "0.0", False), ("SeenGustAt", "float", "0.0", False),
    ("S_Tmp_OnRope", "bool", "false", False), ("S_Tmp_Gust", "bool", "false", False),
    ("RopeMaxStretch", "float", "40.0", True), ("RopeSubstepHz", "float", "120.0", True),
    ("S_RopeN", "int", "1", False), ("S_RopeH", "float", "0.0", False), ("S_RopeP", "FVector", "", False), ("S_RopeV", "FVector", "", False),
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
    ("ToolRestRight", "float", "26.0", True), ("ToolRestDown", "float", "22.0", True),   # rest pose: lower right of the view
    ("ToolHover", "float", "10.0", True),        # sponge gap to glass while LMB is up
    ("bCleaning", "bool", "false", False),
    ("S_HookRef", "BP_RopeAnchor", "", False), ("S_HookIdx", "int", "0", False),
    ("ToolRadius", "float", "12.0", True),         # sponge
    ("CleanPower", "float", "0.6", True),          # cleanliness added per tool-diameter travelled
    ("LastToolLoc", "FVector", "", False),
    ("bToolOnGlass", "bool", "false", False),
    ("LookYaw", "float", "0.0", False), ("LookPitch", "float", "0.0", False),
    ("HUD", "WBP_HUD", "", False),
    ("RepToolLoc", "FVector", "", False), ("RepLook", "FRotator", "", False),   # owner pose for other players (5 Hz)
    ("S_HeadRot", "FRotator", "", False),
    ("NoticeUntil", "float", "0.0", False), ("SeenNoticeSerial", "int", "0", False),   # HUD notice line
    ("DispRailS", "float", "0.0", False),   # smoothed RepRailS for other players' hooks
    ("S_Vel", "FVector", "", False), ("S_ToolLoc", "FVector", "", False), ("S_ToolRot", "FRotator", "", False),
    ("S_StrokeDir", "FVector", "(X=0.0,Y=0.0,Z=1.0)", False),   # smoothed scrub direction on the glass (tool up axis follows it)
    ("StrokeTurnMin", "float", "1.0", True), ("StrokeTurnSpeed", "float", "8.0", True),
    ("BrushSpin", "float", "720.0", True),       # rotary brush disc, deg/s while scrubbing (a slow idle turn otherwise)
    # avatar (UpdateAvatar, every machine): clip index into CLIPS / look index playing now (-1 = none yet)
    ("S_ClipId", "int", "-1", False), ("S_LookIdx", "int", "-1", False),
    ("S_PrevRepTool", "FVector", "", False), ("S_ToolSpeed", "float", "0.0", False),
    ("AvatarWalkMin", "float", "30.0", True), ("AvatarScrubMin", "float", "20.0", True),
    ("AvatarRunMin", "float", "215.0", True),
    ("S_Grip", "FVector", "", False), ("S_ToolK", "float", "1.0", False),   # equipped tool's grip point + mesh scale
    ("S_GripRot", "FRotator", "", False),                                     # and its rotation in the palm frame
    ("S_LookSm", "FRotator", "", False),                                      # smoothed RepLook (other players)
    ("RepToolRot", "FRotator", "", False),                                    # owner's tool rotation for other players
    ("AvatarHandMin", "float", "20.0", True), ("AvatarHandFwd", "float", "15.0", True),
    ("AvatarHeadPitchMax", "float", "50.0", True), ("AvatarHeadYawMax", "float", "70.0", True),
    ("S_PrevLoc", "FVector", "", False), ("S_AvVel", "FVector", "", False),
    ("AvatarTwistK", "float", "0.5", True), ("AvatarTwistMax", "float", "35.0", True),
    ("S_TorsoYaw", "float", "0.0", False), ("S_HandOpen", "float", "0.0", False),                                    # world yaw of the chest (body + seated twist)
    ("ToolRestYawMin", "float", "-30.0", True), ("ToolRestYawMax", "float", "70.0", True),
    ("ToolRestPitchMin", "float", "-60.0", True), ("ToolRestPitchMax", "float", "0.0", True),
    ("ToolRestReachMin", "float", "42.0", True), ("ToolRestReachMax", "float", "52.0", True),
    # stroke batching (2.1): the owner predicts every frame but sends one swept stroke per StrokeSendInterval
    ("bPend", "bool", "false", False), ("PendPanel", "BP_GlassPanel", "", False),
    ("PendFrom", "FVector", "", False), ("PendTo", "FVector", "", False), ("PendAt", "float", "0.0", False),
    ("StrokeSendInterval", "float", "0.05", True),
]:
    var(bp, n, t, d, editable=e)
print("vars", compile_bp(bp)[0])
exec(open(WC_ROOT + "/Tools/build/tuning.py", encoding="utf-8").read())
for _n, _d, _c in TUNING["character"]:          # fields added to tuning.py later (e.g. GustHighMult) get their variable
    if not BS.variable_exists(bp, _n):
        var(bp, _n, "float", str(_d), editable=True)
compile_bp(bp)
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
# avatar mesh: seen by everyone, the owner included (first-person body; UpdateAvatar hides the owner's own head),
# driven by ABP_Cleaner (02g_anim): clip blend + right-hand IK onto the tool
_mesh = cdo.get_editor_property("mesh")
_mesh.set_editor_property("skeletal_mesh_asset", unreal.load_asset(f"{CHAR}/SK_Cleaner_0"))
_mesh.set_editor_property("owner_no_see", False)
_mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
_mesh.set_editor_property("anim_class", unreal.load_class(None, f"{CHAR}/ABP_Cleaner.ABP_Cleaner_C"))
_mesh.set_editor_property("relative_location", unreal.Vector(0, 0, -88))
_mesh.set_editor_property("relative_rotation", unreal.Rotator(0, 0, -90))   # (roll, pitch, yaw): asset faces +Y -> actor +X
_mesh.set_editor_property("visibility_based_anim_tick_option",
                          unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
_mesh.set_collision_profile_name("NoCollision")

def vec_get(g):
    return R(g.call("Actor", "K2_GetActorLocation"))

# ------------------------------------------------------------------ RopeAnchor (pure): where the rope hangs from
# the trolley hook; while fallen (F1) the backup line hangs at the fixed height FallZ under the hook's x/y
compile_bp(bp)
func(bp, "RopeAnchor", outputs=[("Location", "FVector")], pure=True)
entry, result = entry_result(bp, "RopeAnchor")
g = G(bp, "RopeAnchor")
_a = g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor"))
_b = g.call(KML, "BreakVector", InVec=R(_a))
_f = g.call(KML, "MakeVector", X=(_b, "X"), Y=(_b, "Y"), Z=R(g.get("FallZ"), "FallZ"))
g.exec_((entry, "then"), (result, "execute"))
g.link(R(g.call(KML, "SelectVector", A=R(_f), B=R(_a), bPickA=R(g.get("bFallen"), "bFallen"))), (result, "Location"))
g.flush()
compile_bp(bp)
RA = "FUNC BP_CleanerCharacter_C::RopeAnchor"
unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(bp), "bFallen", unreal.BlueprintVariableReplication.REP_NOTIFY)
unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(bp), "FallZ", unreal.BlueprintVariableReplication.REPLICATED)
compile_bp(bp)
# UpdateFallPoint (every machine, every tick): the backup line's end follows the hook's x/y at FallZ
func(bp, "UpdateFallPoint")
entry, _ = entry_result(bp, "UpdateFallPoint")
g = G(bp, "UpdateFallPoint")
br = g.branch(R(g.call(KML, "BooleanAND", A=R(g.get("bFallen"), "bFallen"), B=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))))))
setw = g.call("SceneComponent", "K2_SetWorldLocation", target=R(g.get("FallPoint"), "FallPoint"), NewLocation=(g.key(RA), "Location"),
              bSweep="false", bTeleport="true")
g.exec_((entry, "then"), (br, "execute"))
g.exec_((br, "then"), setw)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ CheckWind(DeltaTime) (owner, on the rope; W1)
# Warn once per gust (HUD notice), push sideways while it blows (S_GustPush, used by UpdateRope), and slip onto the
# safety line (StartFall) after GustGrace seconds off the glass during the gust. Feet on the glass = safe.
# StartFall is defined further down: declare it here so this graph can call it.
func(bp, "StartFall")
func(bp, "CheckWind", inputs=[("DeltaTime", "float")])
entry, _ = entry_result(bp, "CheckWind")
g = G(bp, "CheckWind")
GSC_ = "BP_CleaningGameState_C"
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
mg = lambda m: (g.node("member_get", {"member": m, "class": GSC_}, {"self": gsr}, "mg"), m)
now = lambda: R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsr))
onrope = R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))),
              B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Not_PreBool", A=R(g.get("bFallen"), "bFallen"))),
                         B=R(g.call(KML, "Greater_DoubleDouble", A=R(g.call(KML, "BreakVector", InVec=vec_get(g)), "Z"), B=R(g.get("GustMinHeight"), "GustMinHeight")))))))
sOn = g.set("S_Tmp_OnRope", onrope)
on = lambda: R(g.get("S_Tmp_OnRope"), "S_Tmp_OnRope")
warn = g.branch(R(g.call(KML, "BooleanAND", A=on(), B=R(g.call(KML, "BooleanAND",
           A=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_DoubleDouble", A=now(), B=mg("GustWarnAt"))),
                                         B=R(g.call(KML, "Less_DoubleDouble", A=now(), B=mg("GustStartAt"))))),
           B=R(g.call(KML, "NotEqual_DoubleDouble", A=mg("GustStartAt"), B=R(g.get("SeenGustAt"), "SeenGustAt"))))))))
note = g.key("FUNC BP_CleanerCharacter_C::Notify", Msg="WIND GUST! Keep your feet on the glass!")
seen = g.set("SeenGustAt", mg("GustStartAt"))
active = g.call(KML, "BooleanAND", A=on(), B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_DoubleDouble", A=now(), B=mg("GustStartAt"))),
                                                         B=R(g.call(KML, "Less_DoubleDouble", A=now(), B=mg("GustEndAt"))))))
sAct = g.set("S_Tmp_Gust", R(active))
act = lambda: R(g.get("S_Tmp_Gust"), "S_Tmp_Gust")
# zone hazard (roadmap 4.4, AI pending review): the push grows with height, x1 at GustMinHeight .. GustHighMult
# GustHeightRamp higher (the roof at the default 1.5 km ramp)
hk = R(g.call(KML, "FClamp", Min=0.0, Max=1.0, Value=R(g.call(KML, "Divide_DoubleDouble",
         A=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "BreakVector", InVec=vec_get(g)), "Z"), B=R(g.get("GustMinHeight"), "GustMinHeight"))),
         B=R(g.call(KML, "FMax", A=R(g.get("GustHeightRamp"), "GustHeightRamp"), B=1.0))))))
hmult = R(g.call(KML, "Add_DoubleDouble", A=1.0, B=R(g.call(KML, "Multiply_DoubleDouble", A=hk,
             B=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("GustHighMult"), "GustHighMult"), B=1.0))))))
sPush = g.set("S_GustPush", R(g.call(KML, "SelectFloat", B=0.0, bPickA=act(),
                                     A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=mg("GustDir"), B=R(g.get("GustAccel"), "GustAccel"))), B=hmult)))))
offg = g.call(KML, "BooleanAND", A=act(), B=R(g.call(KML, "Not_PreBool", A=R(g.get("bOnWall"), "bOnWall"))))
sOff = g.set("S_GustOff", R(g.call(KML, "SelectFloat", B=0.0, bPickA=R(offg),
                                    A=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("S_GustOff"), "S_GustOff"), B=(entry, "DeltaTime"))))))
slip = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=R(g.get("S_GustOff"), "S_GustOff"), B=R(g.get("GustGrace"), "GustGrace"))))
z0 = g.set("S_GustOff", 0.0)
fall = g.key("FUNC BP_CleanerCharacter_C::StartFall")
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), sOn, (warn, "execute"))
g.exec_((warn, "then"), note, seen, sAct)
g.exec_((warn, "else"), sAct)
g.exec_(sAct, sPush, sOff, (slip, "execute"))
g.exec_((slip, "then"), z0, fall)
g.exec_((gsc, "CastFailed"), g.set("S_GustPush", 0.0))
g.flush()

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
winch = g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=(mi, "Y"), B=R(g.get("WinchSpeed"), "WinchSpeed"))),
              B=R(g.call(KML, "SelectFloat", A=0.0, B=dt, bPickA=R(g.get("bFallen"), "bFallen"))))   # no winch on the backup line
newlen = g.call(KML, "FClamp", Value=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("RopeLength"), "RopeLength"), B=R(winch))),
                Min=R(g.get("MinRope"), "MinRope"), Max=R(g.get("MaxRope"), "MaxRope"))
sLen = g.set("RopeLength", R(newlen))
# Soft rope (R1): fixed substeps (RopeSubstepHz) of gravity + A/D + a one-sided spring-damper along the rope that
# only pulls when the rope is longer than RopeLength (RopeStiffness / RopeStretchDamping), so swings, push-offs, winch
# and trolley moves ease in instead of snapping onto a rigid sphere. RopeMaxStretch is a hard safety limit.
# The movement component then moves the capsule (sweeping into the glass) with the frame's average velocity.
cm = R(g.get("CharacterMovement"), "CharacterMovement")
vel = g.node("member_get", {"member": "Velocity", "class": "MovementComponent"}, {"self": cm}, "mg")
anc = lambda: (g.key(RA), "Location")
steps = g.call(KML, "Clamp", Value=R(g.call(KML, "FCeil", A=R(g.call(KML, "Multiply_DoubleDouble", A=dt, B=R(g.get("RopeSubstepHz"), "RopeSubstepHz"))))), Min=1, Max=8)
sN = g.set("S_RopeN", R(steps))
sH = g.set("S_RopeH", R(g.call(KML, "Divide_DoubleDouble", A=dt, B=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.get("S_RopeN"), "S_RopeN"))))))
sP0 = g.set("S_RopeP", vec_get(g))
sV0 = g.set("S_RopeV", (vel, "Velocity"))
h = lambda: R(g.get("S_RopeH"), "S_RopeH")
P = lambda: R(g.get("S_RopeP"), "S_RopeP")
V = lambda: R(g.get("S_RopeV"), "S_RopeV")
acc_mag = g.call(KML, "SelectFloat", A=R(g.get("WallAccel"), "WallAccel"), B=R(g.get("AirAccel"), "AirAccel"), bPickA=R(g.get("bOnWall"), "bOnWall"))
side_x = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=(mi, "X"), B=R(acc_mag))), B=R(g.get("S_GustPush"), "S_GustPush"))
loop = g.macro("ForLoop", FirstIndex=1, LastIndex=R(g.get("S_RopeN"), "S_RopeN"))
# v += (gravity + sideways) * h
acc = g.call(KML, "Add_VectorVector", A=R(g.call(KML, "MakeVector", X=0.0, Y=0.0, Z=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Gravity"), "Gravity"), B=-1.0)))),
             B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorRightVector")), B=R(side_x))))
sVa = g.set("S_RopeV", R(g.call(KML, "Add_VectorVector", A=V(), B=R(g.call(KML, "Multiply_VectorFloat", A=R(acc), B=h())))))
# rope tension, implicit along the rope (stable at any frame time; the explicit form gained energy and flung the body
# when a hitch made the substeps long): vr' = (vr - h K stretch) / (1 + h C + h^2 K), only ever pulling (vr' <= vr)
d = g.call(KML, "Subtract_VectorVector", A=P(), B=anc())
n = g.call(KML, "Normal", A=R(d), Tolerance=0.0001)
stretch = g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "VSize", A=R(d))), B=R(g.get("RopeLength"), "RopeLength"))
K, C = R(g.get("RopeStiffness"), "RopeStiffness"), R(g.get("RopeStretchDamping"), "RopeStretchDamping")
vr0 = g.call(KML, "Dot_VectorVector", A=V(), B=R(n))
num = g.call(KML, "Subtract_DoubleDouble", A=R(vr0), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=h(), B=K)), B=R(stretch))))
den = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Add_DoubleDouble", A=1.0, B=R(g.call(KML, "Multiply_DoubleDouble", A=h(), B=C)))),
             B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=h(), B=h())), B=K)))
vr1 = g.call(KML, "FMin", A=R(g.call(KML, "Divide_DoubleDouble", A=R(num), B=R(den))), B=R(vr0))
dv = g.call(KML, "SelectFloat", A=R(g.call(KML, "Subtract_DoubleDouble", A=R(vr1), B=R(vr0))), B=0.0,
            bPickA=R(g.call(KML, "Greater_DoubleDouble", A=R(stretch), B=0.0)))
sVt = g.set("S_RopeV", R(g.call(KML, "Add_VectorVector", A=V(), B=R(g.call(KML, "Multiply_VectorFloat", A=R(n), B=R(dv))))))
keep = g.call(KML, "FMax", A=R(g.call(KML, "Subtract_DoubleDouble", A=1.0, B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Damping"), "Damping"), B=h())))), B=0.0)
sVd = g.set("S_RopeV", R(g.call(KML, "Multiply_VectorFloat", A=V(), B=R(keep))))
sPi = g.set("S_RopeP", R(g.call(KML, "Add_VectorVector", A=P(), B=R(g.call(KML, "Multiply_VectorFloat", A=V(), B=h())))))
# after the substeps: hard limit at RopeLength + RopeMaxStretch (drop the outward speed there)
d2 = g.call(KML, "Subtract_VectorVector", A=P(), B=anc())
n2 = g.call(KML, "Normal", A=R(d2), Tolerance=0.0001)
lim = g.call(KML, "Add_DoubleDouble", A=R(g.get("RopeLength"), "RopeLength"), B=R(g.get("RopeMaxStretch"), "RopeMaxStretch"))
over = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=R(g.call(KML, "VSize", A=R(d2))), B=R(lim))))
sPc = g.set("S_RopeP", R(g.call(KML, "Add_VectorVector", A=anc(), B=R(g.call(KML, "Multiply_VectorFloat", A=R(n2), B=R(lim))))))
vr = g.call(KML, "FMax", A=R(g.call(KML, "Dot_VectorVector", A=V(), B=R(n2))), B=0.0)
sVc = g.set("S_RopeV", R(g.call(KML, "Subtract_VectorVector", A=V(), B=R(g.call(KML, "Multiply_VectorFloat", A=R(n2), B=R(vr))))))
# movement component velocity = the frame's displacement / dt (it sweeps the capsule; glass contact stops it)
avg = g.call(KML, "Divide_VectorFloat", A=R(g.call(KML, "Subtract_VectorVector", A=P(), B=vec_get(g))), B=R(g.call(KML, "FMax", A=dt, B=0.001)))
sVel = g.set("S_Vel", R(avg))
setV = g.node("member_set", {"member": "Velocity", "class": "MovementComponent"}, {"self": cm, "Velocity": R(g.get("S_Vel"), "S_Vel")}, "ms")
# visual cable: the real distance when taut, the full rope length (sagging) when slack
dist = g.call(KML, "FMax", A=R(g.call(KML, "Vector_Distance", V1=vec_get(g), V2=anc())), B=R(g.get("RopeLength"), "RopeLength"))
setCable = g.node("member_set", {"member": "CableLength", "class": "CableComponent"},
                  {"self": R(g.get("Rope"), "Rope"), "CableLength": R(dist)}, "ms")
g.exec_((entry, "then"), (valid, "execute"))
g.exec_((valid, "then"), trace, sWall, sLen, sN, sH, sP0, sV0, (loop, "execute"))
g.exec_((loop, "LoopBody"), sVa, sVt, sVd, sPi)
g.exec_((loop, "Completed"), (over, "execute"))
g.exec_((over, "then"), sPc, sVc, sVel)
g.exec_((over, "else"), sVel)
g.exec_(sVel, setV, setCable)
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
place = g.call("Actor", "K2_SetActorLocationAndRotation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(fr, "Location"),
               NewRotation=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))), bSweep="false", bTeleport="true")   # trolley faces the facade
attach = g.call("CableComponent", "SetAttachEndToComponent", target=R(g.get("Rope"), "Rope"),
                Component=R(g.call("Actor", "K2_GetRootComponent", target=R(g.get("Anchor"), "Anchor"))))
d0 = g.call(KML, "Vector_Distance", V1=vec_get(g), V2=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor"))))
sL0 = g.set("RopeLength", R(g.call(KML, "FClamp", Value=R(d0), Min=R(g.get("MinRope"), "MinRope"), Max=R(g.get("MaxRope"), "MaxRope"))))
g.exec_((entry, "then"), ens, (valid, "execute"))
g.exec_((valid, "then"), sS, place, attach, sL0)
g.flush()

# AssignHook (server): lowest-index free hook, mark it taken, start its trolley where it sits (the hook rides the
# gondola's rail; the player starts on the street or inside the gondola and reaches the rope from the gondola)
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
sA = g.set("Anchor", R(g.get("S_HookRef"), "S_HookRef"))
warn = g.call(KSL, "PrintString", InString="No free rope hook (max 8 players) or no BP_RoofRail in level", Duration=6.0)
g.exec_((entry, "then"), ens, z1, z2, all_, (loop, "execute"))
g.exec_((loop, "LoopBody"), (cast, "execute"))
g.exec_((cast, "then"), (better, "execute"))
g.exec_((better, "then"), sb, si)
g.exec_((loop, "Completed"), (found, "execute"))
g.exec_((found, "then"), mark, sRep, sA)
g.exec_((found, "else"), warn)
g.flush()

# UpdateRail(DeltaTime): declared here, body built after the EventGraph (calls the ServerRail RPC)
func(bp, "UpdateRail", inputs=[("DeltaTime", "float")])
compile_bp(bp)   # make the stub callable for the EventGraph build

# ------------------------------------------------------------------ Gondola: board / ride / leave
# bOnGondola (RepNotify): rope hidden + Walking on the platform. Owner decides (client-authoritative movement),
# tells the server (ServerBoard / ServerUnboard); panel presses go through ServerLift -> BP_Gondola.ChangeHold.
GDC = "BP_Gondola_C"
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "bOnGondola", unreal.BlueprintVariableReplication.REP_NOTIFY)
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "bOnFoot", unreal.BlueprintVariableReplication.REP_NOTIFY)
compile_bp(bp)
EG = "FUNC BP_CleanerCharacter_C::EnsureGondola"

func(bp, "EnsureGondola")
entry, _ = entry_result(bp, "EnsureGondola")
g = G(bp, "EnsureGondola")
has = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
gac = g.call("GameplayStatics", "GetActorOfClass", ActorClass=f"{BPD}/BP_Gondola.BP_Gondola_C")
cast = g.node("cast", {"target_class": "BP_Gondola"}, {"Object": R(gac)}, "cast")
sG = g.set("Gondola", (cast, "AsBP Gondola"))
g.exec_((entry, "then"), (has, "execute"))
g.exec_((has, "else"), gac, (cast, "execute"))
g.exec_((cast, "then"), sG)
g.flush()

F = "OnRep_bOnGondola"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
walking = lambda: R(g.call(KML, "BooleanOR", A=R(g.get("bOnGondola"), "bOnGondola"), B=R(g.get("bOnFoot"), "bOnFoot")))
vis = g.call("SceneComponent", "SetVisibility", target=R(g.get("Rope"), "Rope"),
             bNewVisibility=R(g.call(KML, "Not_PreBool", A=walking())), bPropagateToChildren="false")
visC = g.call("SceneComponent", "SetVisibility", target=R(g.get("Chair"), "Chair"),
              bNewVisibility=R(g.call(KML, "Not_PreBool", A=walking())), bPropagateToChildren="false")
on = g.branch(walking())
cmc = lambda: R(g.get("CharacterMovement"), "CharacterMovement")
walk = g.call("CharacterMovementComponent", "SetMovementMode", target=cmc(), NewMovementMode="MOVE_Walking")
fly = g.call("CharacterMovementComponent", "SetMovementMode", target=cmc(), NewMovementMode="MOVE_Flying")
g.exec_((entry, "then"), vis, visC, (on, "execute"))
g.exec_((on, "then"), walk)
g.exec_((on, "else"), fly)
g.flush()

F = "OnRep_bOnFoot"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
g.exec_((entry, "then"), g.key("FUNC BP_CleanerCharacter_C::OnRep_bOnGondola"))
g.flush()

# stubs, bodies after the RPCs exist
func(bp, "DoBoard")
func(bp, "DoUnboard")
func(bp, "DoStepOff", inputs=[("bPlaceOutside", "bool")])   # gondola -> street (owner)
compile_bp(bp)

# InGondola (pure): capsule centre inside the gondola's floor box (gondola-local, cm; matches BP_Gondola's parts)
func(bp, "InGondola", outputs=[("Inside", "bool")], pure=True)
entry, result = entry_result(bp, "InGondola")
g = G(bp, "InGondola")
gref = lambda: R(g.get("Gondola"), "Gondola")
lb = g.call(KML, "BreakVector", InVec=R(g.call(KML, "InverseTransformLocation", T=R(g.call("Actor", "GetTransform", target=gref())),
                                                Location=vec_get(g))))
inx = g.call(KML, "LessEqual_DoubleDouble", A=R(g.call(KML, "Abs", A=(lb, "X"))), B=110.0)
iny = g.call(KML, "LessEqual_DoubleDouble", A=R(g.call(KML, "Abs", A=(lb, "Y"))), B=260.0)
inz = g.call(KML, "InRange_FloatFloat", Value=(lb, "Z"), Min=-30.0, Max=260.0, InclusiveMin="true", InclusiveMax="true")
inside = g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=gref())),
                B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "BooleanAND", A=R(inx), B=R(iny))), B=R(inz))))
g.exec_((entry, "then"), (result, "execute"))
g.link(R(inside), (result, "Inside"))
g.flush()

# SpawnInGondola (server, late joiners): stand inside the gondola, spread along it by hook index
func(bp, "SpawnInGondola")
entry, _ = entry_result(bp, "SpawnInGondola")
g = G(bp, "SpawnInGondola")
ens = g.key(EG)
ok = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
s1 = g.set("bOnGondola", "true")
bpnt = g.node("member_get", {"member": "BoardPoint", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg")
slot = g.call(KML, "Subtract_DoubleDouble", B=3.5,
              A=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Clamp", Value=R(g.get("S_HookIdx"), "S_HookIdx"), Min=0, Max=7)))))
side = g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorRightVector", target=R(g.get("Gondola"), "Gondola"))),
              B=R(g.call(KML, "Multiply_DoubleDouble", A=R(slot), B=55.0)))
tp = g.call("Actor", "K2_SetActorLocation", bSweep="false", bTeleport="true",
            NewLocation=R(g.call(KML, "Add_VectorVector", A=R(g.call("SceneComponent", "K2_GetComponentLocation", target=(bpnt, "BoardPoint"))), B=R(side))))
g.exec_((entry, "then"), ens, (ok, "execute"))
g.exec_((ok, "then"), s1, tp)
g.flush()
compile_bp(bp)

# WalkMove (owner, on the gondola): WASD relative to where the camera looks; falling off the open side -> back on the rope
func(bp, "WalkMove", inputs=[("DeltaTime", "float")])
entry, _ = entry_result(bp, "WalkMove")
g = G(bp, "WalkMove")
yaw = g.call(KML, "BreakRotator", InRot=R(g.call("SceneComponent", "K2_GetComponentRotation", target=R(g.get("Camera"), "Camera"))))
flat = g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=(yaw, "Yaw"))
mi = g.call(KML, "BreakVector2D", InVec=R(g.get("MoveInput"), "MoveInput"))
a1 = g.call("Pawn", "AddMovementInput", WorldDirection=R(g.call(KML, "GetForwardVector", InRot=R(flat))), ScaleValue=(mi, "Y"), bForce="false")
a2 = g.call("Pawn", "AddMovementInput", WorldDirection=R(g.call(KML, "GetRightVector", InRot=R(flat))), ScaleValue=(mi, "X"), bForce="false")
ens = g.key(EG)
gz = g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation", target=R(g.get("Gondola"), "Gondola"))))
mz = g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation")))
onG = g.branch(R(g.call(KML, "BooleanAND", A=R(g.get("bOnGondola"), "bOnGondola"),
                        B=R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))))
lz = g.node("member_get", {"member": "LiftZ", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg")
fell = g.branch(R(g.call(KML, "BooleanAND",
                         A=R(g.call(KML, "Less_DoubleDouble", A=(mz, "Z"), B=R(g.call(KML, "Subtract_DoubleDouble", A=(gz, "Z"), B=400.0)))),
                         B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=(lz, "LiftZ"), B=R(g.get("RopeMinHeight"), "RopeMinHeight"))))))
ub = g.key("FUNC BP_CleanerCharacter_C::DoUnboard")
grounded = g.call("NavMovementComponent", "IsMovingOnGround", target=R(g.get("CharacterMovement"), "CharacterMovement"))
ing = g.key("FUNC BP_CleanerCharacter_C::InGondola")
landed = g.branch(R(g.call(KML, "BooleanAND", A=R(grounded), B=R(g.call(KML, "Not_PreBool", A=(ing, "Inside"))))))
step = g.key("FUNC BP_CleanerCharacter_C::DoStepOff", bPlaceOutside="false")
# walking state but Flying mode = no gravity, no braking (the character's default land mode is Flying for the rope):
# a client whose restart re-applied that default slid on like ice. Put it back on its feet every frame it happens.
cmcw = lambda: R(g.get("CharacterMovement"), "CharacterMovement")
flying = g.branch(R(g.call("NavMovementComponent", "IsFlying", target=cmcw())))
towalk = g.call("CharacterMovementComponent", "SetMovementMode", target=cmcw(), NewMovementMode="MOVE_Walking")
g.exec_((entry, "then"), (flying, "execute"))
g.exec_((flying, "then"), towalk, a1)
g.exec_((flying, "else"), a1)
g.exec_(a1, a2, ens, (onG, "execute"))
g.exec_((onG, "then"), (fell, "execute"))
g.exec_((fell, "then"), ub)
g.exec_((fell, "else"), (landed, "execute"))
g.exec_((landed, "then"), step)
g.flush()

# ------------------------------------------------------------------ Shop: loadout, labels, open/close
LIB, PSC = "BP_ShopLib_C", "BP_CleanerPlayerState_C"
CR = "FUNC BP_CleanerCharacter_C::CacheShopRefs"
UL = "FUNC BP_CleanerCharacter_C::UpgradeLevel"


def psg(g, member):
    return (g.node("member_get", {"member": member, "class": PSC}, {"self": R(g.get("S_PS"), "S_PS")}, "mg"), member)


def gsg(g, member):
    return (g.node("member_get", {"member": member, "class": GSC}, {"self": R(g.get("S_GS"), "S_GS")}, "mg"), member)


def istr(g, value):
    return R(g.call("KismetStringLibrary", "Conv_IntToString", InInt=R(g.call(KML, "Round", A=value))))


def gstr(g, value):
    """whole number with the locale's digit grouping ("25.000" in Turkish, "25,000" in English), like the HUD money line"""
    return R(g.call("KismetTextLibrary", "Conv_TextToString", InText=R(g.call("KismetTextLibrary", "Conv_IntToText",
             Value=R(g.call(KML, "Round", A=value)), bAlwaysSign="false", bUseGrouping="true", MinimumIntegralDigits=1,
             MaximumIntegralDigits=324))))


def cat(g, *parts):
    out = parts[0]
    for p in parts[1:]:
        out = R(g.call("KismetStringLibrary", "Concat_StrStr", A=out, B=p))
    return out


# CacheShopRefs -> bOk: S_PS (my PlayerState) + S_GS (GameState)
func(bp, "CacheShopRefs", outputs=[("bOk", "bool")])
entry, result = entry_result(bp, "CacheShopRefs")
g = G(bp, "CacheShopRefs")
pst = g.spawn("SPAWN K2Node_VariableGet|Get Player State")   # self's APawn::PlayerState (replicated to everyone)
c1 = g.node("cast", {"target_class": "BP_CleanerPlayerState"}, {"Object": (pst, "PlayerState")}, "cast")
c2 = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
s1, s2 = g.set("S_PS", (c1, "AsBP Cleaner Player State")), g.set("S_GS", (c2, "AsBP Cleaning Game State"))
g.exec_((entry, "then"), (c1, "execute"))
g.exec_((c1, "then"), s1, (c2, "execute"))
g.exec_((c1, "CastFailed"), (c2, "execute"))
g.exec_((c2, "then"), s2, (result, "execute"))
g.exec_((c2, "CastFailed"), (result, "execute"))
g.link(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("S_PS"), "S_PS"))),
                B=R(g.call(KSL, "IsValid", Object=R(g.get("S_GS"), "S_GS"))))), (result, "bOk"))
g.flush()
compile_bp(bp)

# UpgradeLevel(Row) -> Level: Lift lives on the GameState (team), the rest on my PlayerState
func(bp, "UpgradeLevel", inputs=[("Row", "FName")], outputs=[("Level", "int")])
entry, result = entry_result(bp, "UpgradeLevel")
g = G(bp, "UpgradeLevel")
cr = g.key(CR)
isn = lambda n: R(g.call(KML, "EqualEqual_NameName", A=(entry, "Row"), B=n))
lvl = g.call(KML, "SelectInt", A=gsg(g, "LiftLvl"), bPickA=isn("Lift"),
             B=R(g.call(KML, "SelectInt", A=psg(g, "TrolleyLvl"), bPickA=isn("Trolley"),
                        B=R(g.call(KML, "SelectInt", A=psg(g, "WinchLvl"), B=psg(g, "PushLvl"), bPickA=isn("Winch"))))))
ok = g.branch((cr, "bOk"))
g.exec_((entry, "then"), cr, (ok, "execute"))
g.exec_((ok, "then"), (result, "execute"))
g.exec_((ok, "else"), (result, "execute"))
g.link(R(lvl), (result, "Level"))
g.flush()
compile_bp(bp)

# ApplyLoadout (owner, 5 Hz): equipped tool stats + personal upgrade multipliers on top of the tuned bases
func(bp, "ApplyLoadout")
entry, _ = entry_result(bp, "ApplyLoadout")
g = G(bp, "ApplyLoadout")
cr = g.key(CR)
ok = g.branch((cr, "bOk"))
ti = g.call(LIB, "ToolInfo", Index=psg(g, "ToolIndex"))
sR, sP = g.set("ToolRadius", (ti, "Radius")), g.set("CleanPower", (ti, "Power"))
sT = g.set("ToolThickness", (ti, "Thickness"))
blade = R(g.call(KML, "Greater_DoubleDouble", A=R(g.get("ToolThickness"), "ToolThickness"), B=0.0))
sSR = g.set("StampRadius", R(g.call(KML, "SelectFloat", A=R(g.get("ToolThickness"), "ToolThickness"), B=R(g.get("ToolRadius"), "ToolRadius"), bPickA=blade)))
sSH = g.set("StampHalfWidth", R(g.call(KML, "SelectFloat", B=0.0, bPickA=blade,
            A=R(g.call(KML, "FMax", B=0.0, A=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("ToolRadius"), "ToolRadius"), B=R(g.get("ToolThickness"), "ToolThickness"))))))))
# held mesh: only the equipped tool visible, uniform scale = Radius / the mesh's nominal radius (disc follows Tool_4)
tidx = psg(g, "ToolIndex")
clamped = R(g.call(KML, "Clamp", Value=tidx, Min=0, Max=len(TOOL_MESHES) - 1))
meshset = []
for _i, (_c, _m, _nom) in enumerate(TOOL_MESHES):
    _k = R(g.call(KML, "Divide_DoubleDouble", A=(ti, "Radius"), B=_nom))
    meshset.append(g.call("SceneComponent", "SetVisibility", target=R(g.get(_c), _c), bPropagateToChildren="true",
                          bNewVisibility=R(g.call(KML, "EqualEqual_IntInt", A=clamped, B=_i))))
    meshset.append(g.call("SceneComponent", "SetRelativeScale3D", target=R(g.get(_c), _c),
                          NewScale3D=R(g.call(KML, "MakeVector", X=_k, Y=_k, Z=_k))))
    # the mesh sits on the holder's origin (= glass contact point) on every machine; hands reach for it by IK
    meshset.append(g.call("SceneComponent", "K2_SetRelativeLocation", target=R(g.get(_c), _c), bSweep="false", bTeleport="true",
                          NewLocation=R(g.call(KML, "MakeVector", X=0.0, Y=0.0, Z=0.0))))
# equipped tool's grip point, palm rotation and mesh scale, for the hand IK (UpdateAvatar)
_nomsel = TOOL_MESHES[-1][2]
for _i in range(len(TOOL_MESHES) - 2, -1, -1):
    _nomsel = R(g.call(KML, "SelectFloat", A=TOOL_MESHES[_i][2], B=_nomsel, bPickA=R(g.call(KML, "EqualEqual_IntInt", A=clamped, B=_i))))
sGrip = g.set("S_Grip", (ti, "Grip"))
sGripR = g.set("S_GripRot", (ti, "GripRot"))
sHOpen = g.set("S_HandOpen", (ti, "HandOpen"))
sK = g.set("S_ToolK", R(g.call(KML, "Divide_DoubleDouble", A=(ti, "Radius"), B=_nomsel)))
chain = [cr, (ok, "execute")]
after_ok = [ti, sR, sP, sT, sSR, sSH, sGrip, sGripR, sHOpen, sK] + meshset
for row, lvlv, stat in [("Trolley", "TrolleyLvl", "TrolleySpeed"), ("Winch", "WinchLvl", "WinchSpeed"), ("Push", "PushLvl", "PushOut")]:
    ui = g.call(LIB, "UpgradeInfo", RowName=row, Level=psg(g, lvlv))
    st = g.set(stat, R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Base_" + stat), "Base_" + stat), B=(ui, "Mult"))))
    after_ok += [ui, st]
g.exec_((entry, "then"), *chain)
g.exec_((ok, "then"), *after_ok)
g.flush()

# ShopToolLabel(Index) -> "Large squeegee   $1500" / "EQUIPPED" / "-" (already past it)
func(bp, "ShopToolLabel", inputs=[("Index", "int")], outputs=[("Label", "FString")])
entry, result = entry_result(bp, "ShopToolLabel")
g = G(bp, "ShopToolLabel")
cr = g.key(CR)
ok = g.branch((cr, "bOk"))
ti = g.call(LIB, "ToolInfo", Index=(entry, "Index"))
cur = psg(g, "ToolIndex")
locked = R(g.call(KML, "Greater_IntInt", A=(ti, "UnlockZone"), B=gsg(g, "GoalZone")))   # zones are 0-based, shown 1-based
price = g.call(KML, "SelectString", B=cat(g, "$", gstr(g, (ti, "Price"))), bPickA=locked,
               A=cat(g, "unlocks in zone ", istr(g, R(g.call(KML, "Add_IntInt", A=(ti, "UnlockZone"), B=1)))))
status = g.call(KML, "SelectString", A="EQUIPPED", bPickA=R(g.call(KML, "EqualEqual_IntInt", A=(entry, "Index"), B=cur)),
                B=R(g.call(KML, "SelectString", A="-", B=R(price),
                           bPickA=R(g.call(KML, "Less_IntInt", A=(entry, "Index"), B=psg(g, "ToolIndex"))))))
g.exec_((entry, "then"), cr, (ok, "execute"))
g.exec_((ok, "then"), ti, (result, "execute"))
g.exec_((ok, "else"), (result, "execute"))
g.link(cat(g, (ti, "DisplayName"), "      ", R(status)), (result, "Label"))
g.flush()

# ShopUpgradeLabel(Row) -> "Trolley speed   Lv 1/3   $900" / "... MAX", "(team)" for team-wide
func(bp, "ShopUpgradeLabel", inputs=[("Row", "FName")], outputs=[("Label", "FString")])
entry, result = entry_result(bp, "ShopUpgradeLabel")
g = G(bp, "ShopUpgradeLabel")
ul = g.key(UL, Row=(entry, "Row"))
ui = g.call(LIB, "UpgradeInfo", RowName=(entry, "Row"), Level=(ul, "Level"))
team = g.call(KML, "SelectString", A=" (team)", B="", bPickA=(ui, "bTeamWide"))
nxt = g.call(KML, "SelectString", A="MAX", B=cat(g, "$", gstr(g, (ui, "NextPrice"))), bPickA=(ui, "bMaxed"))
lvls = R(g.call("KismetStringLibrary", "Conv_IntToString", InInt=(ul, "Level")))
g.exec_((entry, "then"), ul, ui, (result, "execute"))
g.link(cat(g, (ui, "DisplayName"), R(team), "      Lv ", lvls, "/3      ", R(nxt)), (result, "Label"))
g.flush()

# OpenShop / CloseShop (owner): menu with mouse cursor, game input paused while it is open
func(bp, "OpenShop")
entry, _ = entry_result(bp, "OpenShop")
g = G(bp, "OpenShop")
isopen = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("ShopWidget"), "ShopWidget"))))
pc = g.node("cast", {"target_class": "PlayerController"}, {"Object": R(g.call("Pawn", "GetController"))}, "cast")
pcr = (pc, "AsPlayer Controller")
cw = g.spawn("SPAWN K2Node_CreateWidget|Create Widget")
BS.set_node_pin_value(bp, "OpenShop", cw, "Class", "/Game/WindowCleaning/UI/WBP_Shop.WBP_Shop_C")
g.link(pcr, (cw, "OwningPlayer"))
sW = g.set("ShopWidget", (cw, "ReturnValue"))
view = g.call("UserWidget", "AddToViewport", target=(sW, "Output_Get"), ZOrder=10)
mode = g.call("WidgetBlueprintLibrary", "SetInputMode_UIOnlyEx", PlayerController=pcr, InWidgetToFocus=R(g.get("ShopWidget"), "ShopWidget"),
              InMouseLockMode="DoNotLock")
cur = g.node("member_set", {"member": "bShowMouseCursor", "class": "PlayerController"}, {"self": pcr, "bShowMouseCursor": "true"}, "ms")
z1, z2 = g.set("MoveInput", "(X=0,Y=0)"), g.set("bCleaning", "false")
g.exec_((entry, "then"), (isopen, "execute"))
g.exec_((isopen, "else"), (pc, "execute"))
g.exec_((pc, "then"), (cw, "execute"))
g.exec_((cw, "then"), sW, view, mode, cur, z1, z2)
g.flush()

func(bp, "CloseShop")
entry, _ = entry_result(bp, "CloseShop")
g = G(bp, "CloseShop")
isopen = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("ShopWidget"), "ShopWidget"))))
rm = g.call("Widget", "RemoveFromParent", target=R(g.get("ShopWidget"), "ShopWidget"))
clr = g.set("ShopWidget", None)
pc = g.node("cast", {"target_class": "PlayerController"}, {"Object": R(g.call("Pawn", "GetController"))}, "cast")
pcr = (pc, "AsPlayer Controller")
mode = g.call("WidgetBlueprintLibrary", "SetInputMode_GameOnly", PlayerController=pcr, bFlushInput="true")
cur = g.node("member_set", {"member": "bShowMouseCursor", "class": "PlayerController"}, {"self": pcr, "bShowMouseCursor": "false"}, "ms")
g.exec_((entry, "then"), (isopen, "execute"))
g.exec_((isopen, "then"), rm, clr, (pc, "execute"))
g.exec_((pc, "then"), mode, cur)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ Notify(Msg): HUD notice line for ~4 s (owner)
func(bp, "Notify", inputs=[("Msg", "FString")])
entry, _ = entry_result(bp, "Notify")
g = G(bp, "Notify")
hv = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("HUD"), "HUD"))))
nt = g.node("member_get", {"member": "NoticeText", "class": "WBP_HUD_C"}, {"self": R(g.get("HUD"), "HUD")}, "mg")
st = g.call("TextBlock", "SetText", target=(nt, "NoticeText"), InText=R(g.call("KismetTextLibrary", "Conv_StringToText", InString=(entry, "Msg"))))
su = g.set("NoticeUntil", R(g.call(KML, "Add_DoubleDouble", A=R(g.call(KSL, "GetGameTimeInSeconds")), B=4.0)))
g.exec_((entry, "then"), (hv, "execute"))
g.exec_((hv, "then"), st, su)
g.flush()
compile_bp(bp)

# UpdateNotice (owner, 5 Hz): clear an expired notice, show a new team notice from the GameState
func(bp, "UpdateNotice")
entry, _ = entry_result(bp, "UpdateNotice")
g = G(bp, "UpdateNotice")
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
hv = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("HUD"), "HUD"))))
nser = g.node("member_get", {"member": "NoticeSerial", "class": GSC}, {"self": gsr}, "mg")
newn = g.branch(R(g.call(KML, "NotEqual_IntInt", A=(nser, "NoticeSerial"), B=R(g.get("SeenNoticeSerial"), "SeenNoticeSerial"))))
seen = g.set("SeenNoticeSerial", (nser, "NoticeSerial"))
ntext = g.node("member_get", {"member": "LastNotice", "class": GSC}, {"self": gsr}, "mg")
shown = g.key("FUNC BP_CleanerCharacter_C::Notify", Msg=(ntext, "LastNotice"))
expired = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=R(g.call(KSL, "GetGameTimeInSeconds")), B=R(g.get("NoticeUntil"), "NoticeUntil"))))
clear = g.call("TextBlock", "SetText", target=(g.node("member_get", {"member": "NoticeText", "class": "WBP_HUD_C"}, {"self": R(g.get("HUD"), "HUD")}, "mg"), "NoticeText"),
               InText="")
g.exec_((entry, "then"), (hv, "execute"))
g.exec_((hv, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (expired, "execute"))
g.exec_((expired, "then"), clear, (newn, "execute"))
g.exec_((expired, "else"), (newn, "execute"))
g.exec_((newn, "then"), seen, shown)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ UpdateAvatar(DeltaTime): every machine, every frame
# Look = SK_Cleaner_<hook number % 8> (the hook colour and number match the body). Clip: on the gondola / street
# Idle_H, or a Walk_*_H by the velocity's direction relative to the body; on the rope Sit_Rope, or Sit_Scrub while the
# replicated tool position (RepToolLoc) moves faster than AvatarScrubMin. Only a changed clip restarts the player.
func(bp, "UpdateAvatar", inputs=[("DeltaTime", "float")])
entry, _ = entry_result(bp, "UpdateAvatar")
g = G(bp, "UpdateAvatar")
meshc = lambda: R(g.get("Mesh"), "Mesh")
dtp = (entry, "DeltaTime")


def chain_switch(g, index, n, action):
    """Branches 'index == 0..n-1' in a row, each running action(i) (a node ref). Returns (first branch, actions)."""
    firsts, acts = [], []
    for i in range(n):
        b = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=index(), B=i)))
        a = action(i)
        g.exec_((b, "then"), a)
        if firsts:
            g.exec_((firsts[-1], "else"), (b, "execute"))
        firsts.append(b)
        acts.append(a)
    return firsts[0], acts


acast = g.node("cast", {"target_class": "BP_RopeAnchor"}, {"Object": R(g.get("Anchor"), "Anchor")}, "cast")
hidx = g.node("member_get", {"member": "HookIndex", "class": "BP_RopeAnchor_C"}, {"self": (acast, "AsBP Rope Anchor")}, "mg")
look = lambda: R(g.call(KML, "Percent_IntInt", A=(hidx, "HookIndex"), B=LOOKS))
newlook = g.branch(R(g.call(KML, "NotEqual_IntInt", A=look(), B=R(g.get("S_LookIdx"), "S_LookIdx"))))
sLook, sReset = g.set("S_LookIdx", look()), g.set("S_ClipId", -1)
lsw, lacts = chain_switch(g, look, LOOKS, lambda i: g.call("SkeletalMeshComponent", "SetSkeletalMeshAsset", target=meshc(),
                                                            NewMesh=f"{CHAR}/SK_Cleaner_{i}.SK_Cleaner_{i}"))
# tool speed from the replicated tool position (5 Hz updates, smoothed)
inst = g.call(KML, "Divide_DoubleDouble", B=R(g.call(KML, "FMax", A=dtp, B=0.001)),
              A=R(g.call(KML, "VSize", A=R(g.call(KML, "Subtract_VectorVector", A=R(g.get("RepToolLoc"), "RepToolLoc"),
                                                                 B=R(g.get("S_PrevRepTool"), "S_PrevRepTool"))))))
sSpd = g.set("S_ToolSpeed", R(g.call(KML, "FInterpTo", Current=R(g.get("S_ToolSpeed"), "S_ToolSpeed"), Target=R(inst),
                                      DeltaTime=dtp, InterpSpeed=4.0)))
sPrev = g.set("S_PrevRepTool", R(g.get("RepToolLoc"), "RepToolLoc"))
g.exec_((entry, "then"), (acast, "execute"))
g.exec_((acast, "then"), (newlook, "execute"))
g.exec_((newlook, "then"), sLook, sReset, (lsw, "execute"))
for a in lacts:
    g.exec_(a, sSpd)
g.exec_((newlook, "else"), sSpd)
g.exec_((acast, "CastFailed"), sSpd)
# clip id
walking = lambda: R(g.call(KML, "BooleanOR", A=R(g.get("bOnGondola"), "bOnGondola"), B=R(g.get("bOnFoot"), "bOnFoot")))
local_c = lambda: R(g.call("Pawn", "IsLocallyControlled"))
# look (pitch, yaw relative to the body): the owner's own, everyone else's from the replicated RepLook (5 Hz, smoothed)
sLookSm = g.set("S_LookSm", R(g.call(KML, "RInterpTo", Current=R(g.get("S_LookSm"), "S_LookSm"),
                                      Target=R(g.get("RepLook"), "RepLook"), DeltaTime=dtp, InterpSpeed=12.0)))
look = lambda: R(g.call(KML, "SelectRotator", bPickA=local_c(), B=R(g.get("S_LookSm"), "S_LookSm"),
                        A=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=R(g.get("LookPitch"), "LookPitch"), Yaw=R(g.get("LookYaw"), "LookYaw")))))
# replicated rotators arrive as 0..360 (a -14 deg look down reads 346 once the smoothing settles): normalise before
# any clamp, or the head snaps to its upper / right limit
look_p = lambda: R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "BreakRotator", InRot=look()), "Pitch")))
look_y = lambda: R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "BreakRotator", InRot=look()), "Yaw")))
# body yaw: on the gondola / street the body turns with the look (the camera turns with it); on the rope it faces the glass
body_rel_yaw = lambda: R(g.call(KML, "SelectFloat", A=look_y(), B=0.0, bPickA=walking()))
body_yaw = lambda: R(g.call(KML, "Add_DoubleDouble", B=body_rel_yaw(),
                            A=R(g.call(KML, "BreakRotator", InRot=R(g.call("Actor", "K2_GetActorRotation"))), "Yaw")))
body_rot = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=body_yaw()))
body_fwd = lambda: R(g.call(KML, "GetForwardVector", InRot=body_rot()))
# seated on the rope the hips face the glass, but the upper body twists part of the way towards the look (spine)
twist = lambda: R(g.call(KML, "SelectFloat", A=0.0, bPickA=walking(),
                         B=R(g.call(KML, "FClamp", Value=R(g.call(KML, "Multiply_DoubleDouble", A=look_y(), B=R(g.get("AvatarTwistK"), "AvatarTwistK"))),
                                    Min=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("AvatarTwistMax"), "AvatarTwistMax"), B=-1.0)),
                                    Max=R(g.get("AvatarTwistMax"), "AvatarTwistMax")))))
sTorso = g.set("S_TorsoYaw", R(g.call(KML, "Add_DoubleDouble", A=body_yaw(), B=twist())))
torso_rot = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=R(g.get("S_TorsoYaw"), "S_TorsoYaw")))
torso_fwd = lambda: R(g.call(KML, "GetForwardVector", InRot=torso_rot()))
# horizontal velocity from the position change (GetVelocity is 0 on the server for a client-authoritative pawn, and
# the gondola's lift must not read as walking); clamped against teleports, smoothed against 5 Hz / jittery updates
loc = lambda: R(g.call("Actor", "K2_GetActorLocation"))
step_v = g.call(KML, "Multiply_VectorVector", B=R(g.call(KML, "MakeVector", X=1.0, Y=1.0, Z=0.0)),
                A=R(g.call(KML, "Divide_VectorFloat", B=R(g.call(KML, "FMax", A=dtp, B=0.001)),
                           A=R(g.call(KML, "Subtract_VectorVector", A=loc(), B=R(g.get("S_PrevLoc"), "S_PrevLoc"))))))
sVel = g.set("S_AvVel", R(g.call(KML, "VInterpTo", Current=R(g.get("S_AvVel"), "S_AvVel"), DeltaTime=dtp, InterpSpeed=12.0,
                                  Target=R(g.call(KML, "ClampVectorSize", A=R(step_v), Min=0.0, Max=1500.0)))))
sPL = g.set("S_PrevLoc", loc())
vel = lambda: R(g.get("S_AvVel"), "S_AvVel")
hspd = lambda: R(g.call(KML, "VSize", A=vel()))
is_run = lambda: R(g.call(KML, "Greater_DoubleDouble", A=hspd(), B=R(g.get("AvatarRunMin"), "AvatarRunMin")))
fx = lambda: R(g.call(KML, "Dot_VectorVector", A=vel(), B=body_fwd()))
ry = lambda: R(g.call(KML, "Dot_VectorVector", A=vel(), B=R(g.call(KML, "GetRightVector", InRot=body_rot()))))
along = R(g.call(KML, "GreaterEqual_DoubleDouble", A=R(g.call(KML, "Abs", A=fx())), B=R(g.call(KML, "Abs", A=ry()))))
dir_id = g.call(KML, "SelectInt", bPickA=along,
                A=R(g.call(KML, "SelectInt", A=1, B=2, bPickA=R(g.call(KML, "Greater_DoubleDouble", A=fx(), B=0.0)))),
                B=R(g.call(KML, "SelectInt", A=4, B=3, bPickA=R(g.call(KML, "Greater_DoubleDouble", A=ry(), B=0.0)))))
moving = lambda: R(g.call(KML, "Greater_DoubleDouble", A=hspd(), B=R(g.get("AvatarWalkMin"), "AvatarWalkMin")))
move_id = g.call(KML, "SelectInt", A=R(g.call(KML, "Add_IntInt", A=R(dir_id), B=RUN0 - 1)), B=R(dir_id), bPickA=is_run())
walk_id = g.call(KML, "SelectInt", A=R(move_id), B=0, bPickA=moving())
rope_id = g.call(KML, "SelectInt", A=6, B=5, bPickA=R(g.call(KML, "Greater_DoubleDouble", A=R(g.get("S_ToolSpeed"), "S_ToolSpeed"),
                                                                   B=R(g.get("AvatarScrubMin"), "AvatarScrubMin"))))
sClip = g.set("S_ClipId", R(g.call(KML, "SelectInt", A=R(walk_id), B=R(rope_id), bPickA=walking())))
_v = lambda s: R(g.call(KML, "MakeVector", **dict(zip("XYZ", (float(p.split("=")[1]) for p in s.strip("()").split(","))))))
mesh_loc = lambda: R(g.call(KML, "SelectVector", A=_v(MESH_WALK), B=_v(MESH_SIT), bPickA=walking()))
mesh_rot = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=R(g.call(KML, "Add_DoubleDouble", A=-90.0, B=body_rel_yaw()))))
# the body's mesh offset: cached as the Character's base offset, which the movement's network smoothing builds on for
# other players (writing the mesh directly every frame threw their smoothing away -> body and hand popped on every
# update); only the owner, who has no smoothing, writes it straight
sCache = g.call("Character", "CacheInitialMeshOffset", MeshRelativeLocation=mesh_loc(), MeshRelativeRotation=mesh_rot())
ownmesh = g.branch(local_c())
# rope start + chair ride the mesh's network-smoothing offset (R1: on other players they sat on the raw capsule and
# jumped on every network update while the body glided). Offset = mesh's actual actor-space location - its base offset.
def _rig():
    wofs = g.call(KML, "Subtract_VectorVector", A=R(g.call("SceneComponent", "K2_GetComponentLocation", target=meshc())),
                  B=R(g.call("Actor", "K2_GetActorLocation")))
    lofs = g.call(KML, "Subtract_VectorVector", A=R(g.call(KML, "LessLess_VectorRotator", A=R(wofs), B=R(g.call("Actor", "K2_GetActorRotation")))),
                  B=mesh_loc())
    at = g.call(KML, "Add_VectorVector", A=_v(CHAIR_LOC), B=R(lofs))
    return [g.call("SceneComponent", "K2_SetRelativeLocation", target=R(g.get(c), c), NewLocation=R(at), bSweep="false", bTeleport="true")
            for c in ("Rope", "Chair")]


sRig, sRig2 = _rig(), _rig()
sLoc = g.call("SceneComponent", "K2_SetRelativeLocationAndRotation", target=meshc(), bSweep="false", bTeleport="true",
              NewLocation=mesh_loc(), NewRotation=mesh_rot())
# ABP_Cleaner (02g_anim) blends to the clip; the play rate is the mesh's GlobalAnimRateScale:
# real speed / the speed the clip was authored for (looks.json), so the feet stay planted
abp = g.node("cast", {"target_class": "ABP_Cleaner"}, {"Object": R(g.call("SkeletalMeshComponent", "GetAnimInstance", target=meshc()))}, "cast")
aio = lambda: (abp, "AsABP Cleaner")
aClip = g.node("member_set", {"member": "ClipId", "class": "ABP_Cleaner_C"}, {"self": aio(), "ClipId": R(g.get("S_ClipId"), "S_ClipId")}, "ms")
base = g.call(KML, "SelectFloat", bPickA=is_run(), A=SPEED["Run_F_H"],
              B=R(g.call(KML, "SelectFloat", A=SPEED["Walk_F_H"], B=SPEED["Walk_L_H"], bPickA=along)))
rate = g.call(KML, "SelectFloat", B=1.0, bPickA=R(g.call(KML, "BooleanAND", A=walking(), B=moving())),
              A=R(g.call(KML, "FClamp", Value=R(g.call(KML, "Divide_DoubleDouble", A=hspd(), B=R(base))), Min=0.5, Max=2.0)))
sRate = g.node("member_set", {"member": "GlobalAnimRateScale", "class": "SkeletalMeshComponent"}, {"self": meshc(), "GlobalAnimRateScale": R(rate)}, "ms")
# where the head looks (everyone): pitch about the body's right axis (world space), plus on the rope the yaw the
# seated body cannot turn; clamped so the neck stays believable
pitch_c = R(g.call(KML, "FClamp", Value=look_p(), Min=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("AvatarHeadPitchMax"), "AvatarHeadPitchMax"), B=-1.0)),
                   Max=R(g.get("AvatarHeadPitchMax"), "AvatarHeadPitchMax")))
yaw_c = R(g.call(KML, "SelectFloat", A=0.0, bPickA=walking(),
                 B=R(g.call(KML, "FClamp", Value=R(g.call(KML, "Subtract_DoubleDouble", A=look_y(), B=twist())),
                            Min=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("AvatarHeadYawMax"), "AvatarHeadYawMax"), B=-1.0)),
                            Max=R(g.get("AvatarHeadYawMax"), "AvatarHeadYawMax")))))
unyaw = R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("S_TorsoYaw"), "S_TorsoYaw"), B=-1.0))))
nod = R(g.call(KML, "ComposeRotators", A=R(g.call(KML, "ComposeRotators", A=unyaw, B=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=pitch_c, Yaw=0.0)))),
               B=torso_rot()))
aSpine = g.node("member_set", {"member": "SpineDelta", "class": "ABP_Cleaner_C"},
                {"self": aio(), "SpineDelta": R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=twist()))}, "ms")
aHead = g.node("member_set", {"member": "HeadDelta", "class": "ABP_Cleaner_C"},
               {"self": aio(), "HeadDelta": R(g.call(KML, "ComposeRotators", A=nod, B=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=yaw_c))))}, "ms")
# owner: own head hidden, camera at the eyes (turning with the body on the gondola)
local = g.branch(local_c())
needhide = g.branch(R(g.call(KML, "Not_PreBool", A=R(g.call("SkinnedMeshComponent", "IsBoneHiddenByName", target=meshc(), BoneName="Head")))))
hide = g.call("SkinnedMeshComponent", "HideBoneByName", target=meshc(), BoneName="Head", PhysBodyOption="PBO_None")
_yawr = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=look_y()))
_eye = lambda e: R(g.call(KML, "GreaterGreater_VectorRotator", A=_v(e), B=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=look_p(), Yaw=look_y()))))
camloc = g.call("SceneComponent", "K2_SetRelativeLocation", target=R(g.get("Camera"), "Camera"), bSweep="false", bTeleport="true",
                NewLocation=R(g.call(KML, "SelectVector", bPickA=walking(),
                                     B=R(g.call(KML, "Add_VectorVector", A=_v(NECK_SIT), B=_eye(EYE_SIT))),
                                     A=R(g.call(KML, "Add_VectorVector", B=_eye(EYE_WALK),
                                                A=R(g.call(KML, "GreaterGreater_VectorRotator", A=_v(NECK_WALK), B=_yawr())))))))
# everyone else: their tool follows the replicated tool transform (5 Hz, smoothed); the hand IK below holds it
toolc = lambda: R(g.get("Tool"), "Tool")
# (RepToolLoc / RepToolRot are in the actor's space: the body's own motion never makes the tool trail behind)
actT = lambda: R(g.call("Actor", "GetTransform"))
tplace = g.call("SceneComponent", "K2_SetWorldLocationAndRotation", target=toolc(), bSweep="false", bTeleport="true",
                NewLocation=R(g.call(KML, "TransformLocation", T=actT(), Location=R(g.call(KML, "VInterpTo",
                    Current=R(g.call(KML, "InverseTransformLocation", T=actT(), Location=R(g.call("SceneComponent", "K2_GetComponentLocation", target=toolc())))),
                    Target=R(g.get("RepToolLoc"), "RepToolLoc"), DeltaTime=dtp, InterpSpeed=12.0)))),
                NewRotation=R(g.call(KML, "TransformRotation", T=actT(), Rotation=R(g.call(KML, "RInterpTo",
                    Current=R(g.call(KML, "InverseTransformRotation", T=actT(), Rotation=R(g.call("SceneComponent", "K2_GetComponentRotation", target=toolc())))),
                    Target=R(g.get("RepToolRot"), "RepToolRot"), DeltaTime=dtp, InterpSpeed=12.0)))))
# right hand onto the tool (everyone): palm = the tool's Grip point, turned by the tool rotation less its GripRot;
# hand bone = palm frame undone (HAND_LOC / HAND_ROT); target kept AvatarHandMin from the shoulder and
# AvatarHandFwd in front of the body, so a tool pulled against the chest cannot fold the arm through it
toolT = lambda: R(g.call("SceneComponent", "K2_GetComponentToWorld", target=toolc()))
one = lambda: R(g.call(KML, "MakeVector", X=1.0, Y=1.0, Z=1.0))
grip_w = g.call(KML, "TransformLocation", T=toolT(), Location=R(g.call(KML, "Multiply_VectorFloat",
                A=R(g.get("S_Grip"), "S_Grip"), B=R(g.get("S_ToolK"), "S_ToolK"))))
palm = g.call(KML, "ComposeTransforms",
              A=R(g.call(KML, "InvertTransform", T=R(g.call(KML, "MakeTransform", Location=_v("(X=0,Y=0,Z=0)"),
                                                             Rotation=R(g.get("S_GripRot"), "S_GripRot"), Scale=one())))),
              B=R(g.call(KML, "MakeTransform", Location=R(grip_w), Rotation=R(g.call(KML, "BreakTransform", InTransform=toolT()), "Rotation"), Scale=one())))
_hv = dict(zip("XYZ", (float(p.split("=")[1]) for p in HAND_LOC.strip("()").split(","))))
_hr = dict(zip(("Pitch", "Yaw", "Roll"), (float(p.split("=")[1]) for p in HAND_ROT.strip("()").split(","))))
hand_in_palm = g.call(KML, "InvertTransform", T=R(g.call(KML, "MakeTransform", Location=R(g.call(KML, "MakeVector", **_hv)),
                      Rotation=R(g.call(KML, "MakeRotator", **_hr)), Scale=one())))
hand_w = g.call(KML, "BreakTransform", InTransform=R(g.call(KML, "ComposeTransforms", A=R(hand_in_palm), B=R(palm))))
# shoulder = the fixed rest-pose point (SH_*, turning with the chest), not the animated socket: a running / bobbing
# shoulder must not push the target around (the arm's bend absorbs the bob, the hand stays on the tool)
_vv = lambda s: R(g.call(KML, "MakeVector", **dict(zip("XYZ", (float(p.split("=")[1]) for p in s.strip("()").split(","))))))
_rel = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "Subtract_DoubleDouble",
                A=R(g.get("S_TorsoYaw"), "S_TorsoYaw"), B=R(g.call(KML, "BreakRotator", InRot=R(g.call("Actor", "K2_GetActorRotation"))), "Yaw")))))))
_sh_local = lambda: R(g.call(KML, "SelectVector", bPickA=walking(),
                             A=R(g.call(KML, "GreaterGreater_VectorRotator", A=_vv(SH_WALK), B=_rel())),
                             B=R(g.call(KML, "Add_VectorVector", A=_vv(SPINE_SIT),
                                        B=R(g.call(KML, "GreaterGreater_VectorRotator", B=_rel(),
                                                   A=R(g.call(KML, "Subtract_VectorVector", A=_vv(SH_SIT), B=_vv(SPINE_SIT)))))))))
shoulder = lambda: R(g.call(KML, "TransformLocation", T=R(g.call("Actor", "GetTransform")), Location=_sh_local()))
d = lambda: R(g.call(KML, "Subtract_VectorVector", A=(hand_w, "Location"), B=shoulder()))
t1 = g.call(KML, "Add_VectorVector", A=shoulder(), B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call(KML, "Normal", A=d(), Tolerance=0.0001)),
            B=R(g.call(KML, "FMax", A=R(g.call(KML, "VSize", A=d())), B=R(g.get("AvatarHandMin"), "AvatarHandMin"))))))
ahead = g.call(KML, "Dot_VectorVector", A=R(g.call(KML, "Subtract_VectorVector", A=R(t1), B=shoulder())), B=torso_fwd())
t2 = g.call(KML, "Add_VectorVector", A=R(t1), B=R(g.call(KML, "Multiply_VectorFloat", A=torso_fwd(),
            B=R(g.call(KML, "FMax", A=0.0, B=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("AvatarHandFwd"), "AvatarHandFwd"), B=R(ahead))))))))
meshT = lambda: R(g.call("SceneComponent", "K2_GetComponentToWorld", target=meshc()))
# handed over in the tool's own space: ABP_Cleaner turns it into component space during the mesh tick, after this
# frame's movement / gondola ride / network smoothing, so the hand sits on the tool wherever both end up
aLoc = g.node("member_set", {"member": "HandToolLoc", "class": "ABP_Cleaner_C"},
              {"self": aio(), "HandToolLoc": R(g.call(KML, "InverseTransformLocation", T=toolT(), Location=R(t2)))}, "ms")
aRot = g.node("member_set", {"member": "HandToolRot", "class": "ABP_Cleaner_C"},
              {"self": aio(), "HandToolRot": R(g.call(KML, "InverseTransformRotation", T=toolT(), Rotation=(hand_w, "Rotation")))}, "ms")
aTool = g.node("member_set", {"member": "ToolComp", "class": "ABP_Cleaner_C"}, {"self": aio(), "ToolComp": toolc()}, "ms")
aOpen = g.node("member_set", {"member": "HandOpen", "class": "ABP_Cleaner_C"}, {"self": aio(), "HandOpen": R(g.get("S_HandOpen"), "S_HandOpen")}, "ms")
aOn = g.node("member_set", {"member": "IKAlpha", "class": "ABP_Cleaner_C"}, {"self": aio(), "IKAlpha": 1.0}, "ms")
g.exec_(sSpd, sPrev, sLookSm, sVel, sPL, sClip, sTorso, sCache, (ownmesh, "execute"))
g.exec_((ownmesh, "then"), sLoc, *sRig, sRate)
g.exec_((ownmesh, "else"), *sRig2, sRate)
g.exec_(sRate, (abp, "execute"))
g.exec_((abp, "then"), aClip, aSpine, aHead, (local, "execute"))
g.exec_((local, "then"), (needhide, "execute"))
g.exec_((needhide, "then"), hide, camloc)
g.exec_((needhide, "else"), camloc)
g.exec_(camloc, aLoc)
g.exec_((local, "else"), tplace, aLoc)
g.exec_(aLoc, aRot, aTool, aOpen, aOn)
g.flush()
compile_bp(bp)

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
mode = g.key("FUNC BP_CleanerCharacter_C::OnRep_bOnGondola")   # movement mode + rope from the (maybe already replicated) state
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
wsp = g.node("member_set", {"member": "MaxWalkSpeed", "class": "CharacterMovementComponent"},
             {"self": R(g.get("CharacterMovement"), "CharacterMovement"), "MaxWalkSpeed": R(g.get("WalkSpeed"), "WalkSpeed")}, "ms")
bases = [g.set("Base_" + n, R(g.get(n), n)) for n in ("TrolleySpeed", "WinchSpeed", "PushOut")]   # pre-upgrade values
g.exec_(bpl, lt, *bases, wsp, mode, (srv, "execute"))
bgs = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
started = g.node("member_get", {"member": "bWorkStarted", "class": GSC}, {"self": (bgs, "AsBP Cleaning Game State")}, "mg")
late = g.branch((started, "bWorkStarted"))
ingo = g.key("FUNC BP_CleanerCharacter_C::SpawnInGondola")
foot = g.set("bOnFoot", "true")
g.exec_((srv, "then"), assign, (bgs, "execute"))
g.exec_((bgs, "then"), (late, "execute"))
g.exec_((bgs, "CastFailed"), foot)
g.exec_((late, "then"), ingo, (local, "execute"))
g.exec_((late, "else"), foot)
g.exec_(foot, (local, "execute"))
g.exec_((srv, "else"), (local, "execute"))
g.exec_((local, "then"), (pcast, "execute"))
rtmr = g.call(KSL, "K2_SetTimerDelegate", Time=0.5, bLooping="true")
rrem = g.node("custom_event", {"name": "RefreshRemote"}, {}, "ce")
g.link((rrem, "OutputDelegate"), (rtmr, "Delegate"))
# (other players' tools follow RepToolLoc / RepToolRot in UpdateAvatar and their hand IK holds them)
g.exec_((local, "else"), rtmr)
g.exec_(rrem, g.key("FUNC BP_CleanerCharacter_C::ApplyLoadout"))   # tool size from this player's PlayerState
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
_L = lambda: R(g.call("SplineComponent", "GetSplineLength", target=rail_spline(g)))
_d0 = g.call(KML, "Subtract_DoubleDouble", A=R(g.get("RepRailS"), "RepRailS"), B=R(g.get("DispRailS"), "DispRailS"))
_d = g.call(KML, "Subtract_DoubleDouble", A=R(_d0), B=R(g.call(KML, "Multiply_DoubleDouble", A=_L(),
            B=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Round", A=R(g.call(KML, "Divide_DoubleDouble", A=R(_d0), B=_L())))))))))
_ns = g.call(KML, "Add_DoubleDouble", A=R(g.get("DispRailS"), "DispRailS"),
             B=R(g.call(KML, "Multiply_DoubleDouble", A=R(_d), B=R(g.call(KML, "FMin", A=1.0, B=R(g.call(KML, "Multiply_DoubleDouble", A=(tick, "DeltaSeconds"), B=10.0)))))))
sDisp = g.set("DispRailS", R(g.call(KML, "Subtract_DoubleDouble", A=R(_ns), B=R(g.call(KML, "Multiply_DoubleDouble", A=_L(),
              B=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "FFloor", A=R(g.call(KML, "Divide_DoubleDouble", A=R(_ns), B=_L())))))))))))
pfr = g.key(RF, S=R(g.get("DispRailS"), "DispRailS"))
pplace = g.call("Actor", "K2_SetActorLocationAndRotation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(pfr, "Location"),
               NewRotation=R(g.call(KML, "MakeRotFromX", X=(pfr, "Inward"))), bSweep="false", bTeleport="true")   # trolley faces the facade
pdist = g.call(KML, "Vector_Distance", V1=vec_get(g), V2=(g.key(RA), "Location"))
pcable = g.node("member_set", {"member": "CableLength", "class": "CableComponent"}, {"self": R(g.get("Rope"), "Rope"), "CableLength": R(pdist)}, "ms")
uav = g.key("FUNC BP_CleanerCharacter_C::UpdateAvatar", DeltaTime=(tick, "DeltaSeconds"))
ufp = g.key("FUNC BP_CleanerCharacter_C::UpdateFallPoint")
g.exec_((tick, "then"), uav, ufp, (ltick, "execute"))
gb = g.branch(R(g.call(KML, "BooleanOR", A=R(g.get("bOnGondola"), "bOnGondola"), B=R(g.get("bOnFoot"), "bOnFoot"))))
wm = g.key("FUNC BP_CleanerCharacter_C::WalkMove", DeltaTime=(tick, "DeltaSeconds"))
g.exec_((ltick, "then"), (gb, "execute"))
g.exec_((gb, "then"), wm, ut, setrot)
g.exec_((gb, "else"), g.key("FUNC BP_CleanerCharacter_C::CheckWind", DeltaTime=(tick, "DeltaSeconds")), urail, ur, ut)
# (other players' tools sit in their avatar's hand now, attached at BeginPlay; RepToolLoc still drives UpdateAvatar)
headc = lambda: R(g.get("Head"), "Head")
sHR = g.set("S_HeadRot", R(g.call(KML, "RInterpTo", Current=R(g.get("S_HeadRot"), "S_HeadRot"),
                                  Target=R(g.get("RepLook"), "RepLook"), DeltaTime=(tick, "DeltaSeconds"), InterpSpeed=12.0)))
vh0 = g.call("SceneComponent", "K2_SetRelativeRotation", target=headc(), bSweep="false", bTeleport="false",
             NewRotation=(sHR, "Output_Get"))
g.exec_((ltick, "else"), pens, (pvalid, "execute"))
g.exec_((pvalid, "then"), sDisp, pplace, pcable, sHR, vh0)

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
c1, c0 = g.set("bCleaning", R(g.call(KML, "Not_PreBool", A=R(g.get("bFallen"), "bFallen")))), g.set("bCleaning", "false")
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
alo = g.key("FUNC BP_CleanerCharacter_C::ApplyLoadout")
unot = g.key("FUNC BP_CleanerCharacter_C::UpdateNotice")
g.exec_((gsc, "then"), frac, upd, alo, unot)
g.flush()
EP_REFS = tuple(g.ids[r] for r in (ok, free, acast))   # EndPlay nodes, extended by the gondola section
HUD_TAIL = g.ids[unot]                                  # owner 5 Hz refresh, extended by the pose RPC

# ------------------------------------------------------------------ Networked cleaning
# Owning client predicts the stroke locally, ServerStroke applies it authoritatively (grid, money,
# completion), MC_Stroke replays it on every other machine. Strokes replicate, textures never do.
eg = "EventGraph"
NET_IN = [("Panel", "BP_GlassPanel"), ("From", "FVector"), ("To", "FVector"), ("Radius", "float"), ("HalfWidth", "float"), ("Amount", "float")]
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
    return dict(From=(ev, "From"), To=(ev, "To"), Radius=(ev, "Radius"), HalfWidth=(ev, "HalfWidth"), Amount=(ev, "Amount"))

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
target = g.call(KML, "Multiply_DoubleDouble", A=R(target), B=R(g.call(KML, "SelectFloat", A=R(g.get("FallSideMult"), "FallSideMult"), B=1.0,
                                                                         bPickA=R(g.get("bFallen"), "bFallen"))))
sV = g.set("RailVel", R(g.call(KML, "FInterpTo_Constant", Current=R(g.get("RailVel"), "RailVel"), Target=R(target), DeltaTime=dt,
                                InterpSpeed=R(g.get("TrolleyAccel"), "TrolleyAccel"))))
L = g.call("SplineComponent", "GetSplineLength", target=rail_spline(g))
ns = g.call(KML, "Add_DoubleDouble", A=R(g.get("RailS"), "RailS"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("RailVel"), "RailVel"), B=dt)))
wrap = g.call(KML, "Subtract_DoubleDouble", A=R(ns), B=R(g.call(KML, "Multiply_DoubleDouble",
              A=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "FFloor", A=R(g.call(KML, "Divide_DoubleDouble", A=R(ns), B=R(L))))))), B=R(L))))
sS = g.set("RailS", R(wrap))
fr = g.key(RF, S=R(g.get("RailS"), "RailS"))
place = g.call("Actor", "K2_SetActorLocationAndRotation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(fr, "Location"),
               NewRotation=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))), bSweep="false", bTeleport="true")   # trolley faces the facade
rot = g.call(KML, "RInterpTo", Current=R(g.call("Actor", "K2_GetActorRotation")), Target=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))),
             DeltaTime=dt, InterpSpeed=R(g.get("TurnSpeed"), "TurnSpeed"))
face = g.call("Actor", "K2_SetActorRotation", NewRotation=R(rot), bTeleportPhysics="false")
send = g.call("BP_CleanerCharacter_C", "ServerRail", S=R(g.get("RailS"), "RailS"))
g.exec_((entry, "then"), ens, (ok, "execute"))
g.exec_((ok, "then"), sV, sS, place, face, send)
g.flush()

# ------------------------------------------------------------------ Gondola RPCs + DoBoard / DoUnboard bodies
g = G(bp, eg)
ev_b = g.node("custom_event", {"name": "ServerBoard", "replication": "server", "reliable": "true"}, {}, "ce")
ev_u = g.node("custom_event", {"name": "ServerUnboard", "replication": "server", "reliable": "true"}, {}, "ce")
ev_l = g.node("custom_event", {"name": "ServerLift", "replication": "server", "reliable": "true"}, {}, "ce")
ev_f = g.node("custom_event", {"name": "ServerOnFoot", "replication": "server", "reliable": "true"}, {}, "ce")
g.flush()
ev_b, ev_u, ev_l, ev_f = g.ids[ev_b], g.ids[ev_u], g.ids[ev_l], g.ids[ev_f]
assert BS.add_custom_event_input(bp, eg, ev_u, "S", "float")
assert BS.add_custom_event_input(bp, eg, ev_l, "Dir", "int")
compile_bp(bp)


def change_hold(g, new):
    """Gondola.ChangeHold(LiftDir, new); LiftDir = new — returns (first, last) exec refs (EnsureGondola .. set)."""
    ens = g.key(EG)
    ok = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
    ch = g.call(GDC, "ChangeHold", target=R(g.get("Gondola"), "Gondola"), Old=R(g.get("LiftDir"), "LiftDir"), New=new)
    sd = g.set("LiftDir", new)
    g.exec_(ens, (ok, "execute"))
    g.exec_((ok, "then"), ch, sd)
    return ens, sd


g = G(bp, eg)
# ServerBoard
bgc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
mstart = g.node("member_set", {"member": "bWorkStarted", "class": GSC}, {"self": (bgc, "AsBP Cleaning Game State"), "bWorkStarted": "true"}, "ms")
g.exec_((ev_b, "then"), g.set("bOnGondola", "true"), g.set("bOnFoot", "false"), g.set("bFallen", "false"), (bgc, "execute"))
g.exec_((bgc, "then"), mstart)
# ServerOnFoot: gondola -> street, release any held lift button
first, _ = change_hold(g, 0)
g.exec_((ev_f, "then"), g.set("bOnGondola", "false"), g.set("bOnFoot", "true"), first)
# ServerUnboard(S): off the gondola, trolley restarts at S, release any held lift button
sOff = g.set("bOnGondola", "false")
sRep = g.set("RepRailS", (ev_u, "S"))
first, _ = change_hold(g, 0)
g.exec_((ev_u, "then"), sOff, g.set("bOnFoot", "false"), sRep, first)
# ServerLift(Dir)
first, _ = change_hold(g, (ev_l, "Dir"))
g.exec_((ev_l, "then"), first)
g.flush()
print("gondola rpcs", compile_bp(bp))

# DoBoard (owner): step onto the gondola's boarding spot
F = "DoBoard"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
ens = g.key(EG)
ok = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
s1, s2, s3 = g.set("bOnGondola", "true"), g.set("bOnWall", "false"), g.set("RailVel", 0.0)
bpnt = g.node("member_get", {"member": "BoardPoint", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg")
tp = g.call("Actor", "K2_SetActorLocation", NewLocation=R(g.call("SceneComponent", "K2_GetComponentLocation", target=(bpnt, "BoardPoint"))),
            bSweep="false", bTeleport="true")
rpc = g.call("BP_CleanerCharacter_C", "ServerBoard")
g.exec_((entry, "then"), ens, (ok, "execute"))
g.exec_((ok, "then"), s1, g.set("bOnFoot", "false"), g.set("bFallen", "false"), g.key("FUNC BP_CleanerCharacter_C::OnRep_bFallen"), s2, s3, tp, rpc)
g.flush()

# DoUnboard (owner): back on the rope, trolley moved next to the gondola, hanging below the platform
F = "DoUnboard"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
e1, e2 = g.key(EG), g.key(ER)
ok = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))),
                       B=R(g.call(KSL, "IsValid", Object=R(g.get("Rail"), "Rail"))))))
s1 = g.set("bOnGondola", "false")
# the rope point closest to where this player stands on the gondola (not its centre), so players climbing
# off side by side no longer land on top of each other
# (+ RopeLandOffset to the gondola's right: the boarding spot is in front of a mullion, so you would land facing it)
key = g.call("SplineComponent", "FindInputKeyClosestToWorldLocation", target=rail_spline(g),
             WorldLocation=R(g.call(KML, "Add_VectorVector", A=vec_get(g),
                                    B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorRightVector", target=R(g.get("Gondola"), "Gondola"))),
                                                B=R(g.get("RopeLandOffset"), "RopeLandOffset"))))))
sS = g.set("RailS", R(g.call("SplineComponent", "GetDistanceAlongSplineAtSplineInputKey", target=rail_spline(g), InKey=R(key))))
sV = g.set("RailVel", 0.0)
fr = g.key(RF, S=R(g.get("RailS"), "RailS"))
place = g.call("Actor", "K2_SetActorLocationAndRotation", target=R(g.get("Anchor"), "Anchor"), NewLocation=(fr, "Location"),
               NewRotation=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))), bSweep="false", bTeleport="true")   # trolley faces the facade
spot = g.call(KML, "Add_VectorVector", A=(fr, "Location"),
              B=R(g.call(KML, "Add_VectorVector", A=R(g.call(KML, "Multiply_VectorFloat", A=(fr, "Inward"), B=-30.0)), B="(X=0,Y=0,Z=-400)")))
tp = g.call("Actor", "K2_SetActorLocation", NewLocation=R(spot), bSweep="false", bTeleport="true")
face = g.call("Actor", "K2_SetActorRotation", NewRotation=R(g.call(KML, "MakeRotFromX", X=(fr, "Inward"))), bTeleportPhysics="true")
sL = g.set("RopeLength", 400.0)
sH = g.set("LocalHold", 0)
rpc = g.call("BP_CleanerCharacter_C", "ServerUnboard", S=R(g.get("RailS"), "RailS"))
g.exec_((entry, "then"), e1, e2, (ok, "execute"))
g.exec_((ok, "then"), s1, sS, sV, place, tp, face, sL, sH, rpc)
g.flush()

# DoStepOff(bPlaceOutside) (owner): gondola -> street; E at street level puts you just outside the outer wall
F = "DoStepOff"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
ens = g.key(EG)
s1, s2, s3 = g.set("bOnGondola", "false"), g.set("bOnFoot", "true"), g.set("LocalHold", 0)
outside = g.branch((entry, "bPlaceOutside"))
gref = lambda: R(g.get("Gondola"), "Gondola")
spot = g.call(KML, "Add_VectorVector", A=R(g.call("Actor", "K2_GetActorLocation", target=gref())),
              B=R(g.call(KML, "Add_VectorVector", A=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("Actor", "GetActorForwardVector", target=gref())), B=-220.0)),
                         B="(X=0,Y=0,Z=100)")))
tp = g.call("Actor", "K2_SetActorLocation", NewLocation=R(spot), bSweep="false", bTeleport="true")
rpc = g.call("BP_CleanerCharacter_C", "ServerOnFoot")
g.exec_((entry, "then"), ens, s1, s2, s3, (outside, "execute"))
g.exec_((outside, "then"), tp, rpc)
g.exec_((outside, "else"), rpc)
g.flush()

# Interact (E): lift buttons (hold) > screen > leave gondola > board when close
g = G(bp, eg)
iai = g.input_action(f"{IN}/IA_Interact.IA_Interact")
ens = g.key(EG)
okg = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
camc = R(g.get("Camera"), "Camera")
cam = R(g.call("SceneComponent", "K2_GetComponentLocation", target=camc))
tend = g.call(KML, "Add_VectorVector", A=cam, B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("SceneComponent", "GetForwardVector", target=R(g.get("Camera"), "Camera"))),
                                                         B=R(g.get("InteractReach"), "InteractReach"))))
tr = g.call(KSL, "LineTraceSingle", Start=cam, End=R(tend), TraceChannel="TraceTypeQuery1", bTraceComplex="false", DrawDebugType="None", bIgnoreSelf="true")
hit = g.call("GameplayStatics", "BreakHitResult", Hit=(tr, "OutHit"))


def is_part(part):
    m = g.node("member_get", {"member": part, "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg")
    return g.branch(R(g.call(KML, "EqualEqual_ObjectObject", A=(hit, "HitComponent"), B=(m, part))))


bScr = is_part("Screen")
shop = g.key("FUNC BP_CleanerCharacter_C::OpenShop")
bOn = g.branch(R(g.get("bOnGondola"), "bOnGondola"))
leave = g.key("FUNC BP_CleanerCharacter_C::DoUnboard")
bpnt = g.node("member_get", {"member": "BoardPoint", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg")
near = g.branch(R(g.call(KML, "Less_DoubleDouble", A=R(g.call(KML, "Vector_Distance", V1=vec_get(g),
                     V2=R(g.call("SceneComponent", "K2_GetComponentLocation", target=(bpnt, "BoardPoint"))))), B=R(g.call(KML, "SelectFloat", A=R(g.get("RescueReach"), "RescueReach"), B=R(g.get("BoardDistance"), "BoardDistance"),
                                              bPickA=R(g.get("bFallen"), "bFallen"))))))
board = g.key("FUNC BP_CleanerCharacter_C::DoBoard")
g.exec_((iai, "Started"), ens, (okg, "execute"))
g.exec_((okg, "then"), tr, (bScr, "execute"))
g.exec_((bScr, "then"), shop)
g.exec_((bScr, "else"), (bOn, "execute"))
g.exec_((bOn, "then"), g.key("FUNC BP_CleanerCharacter_C::Notify", Msg="R / F: gondola up / down     Hold E: leave the gondola"))
# leaving = IA_Leave (E held 1 s, Hold trigger): rope when raised, street when parked, hint in between
ial = g.input_action(f"{IN}/IA_Leave.IA_Leave")
onG = g.branch(R(g.call(KML, "BooleanAND", A=R(g.get("bOnGondola"), "bOnGondola"), B=R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))))
g.exec_((ial, "Triggered"), g.key(EG), (onG, "execute"))
lz = g.node("member_get", {"member": "LiftZ", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg")
high = g.branch(R(g.call(KML, "GreaterEqual_DoubleDouble", A=(lz, "LiftZ"), B=R(g.get("RopeMinHeight"), "RopeMinHeight"))))
street = g.branch(R(g.call(KML, "Less_DoubleDouble", A=(lz, "LiftZ"), B=100.0)))   # parked at the entrance
toStreet = g.key("FUNC BP_CleanerCharacter_C::DoStepOff", bPlaceOutside="true")
hint = g.key("FUNC BP_CleanerCharacter_C::Notify", Msg="Raise the gondola higher to step onto the rope")
g.exec_((onG, "then"), (high, "execute"))
g.exec_((high, "then"), leave)
g.exec_((high, "else"), (street, "execute"))
g.exec_((street, "then"), toStreet)
g.exec_((street, "else"), hint)
g.exec_((bOn, "else"), (near, "execute"))
g.exec_((near, "then"), board)
# on the street but too far from the boarding spot: say so instead of doing nothing (play-through finding)
far = g.branch(R(g.get("bOnFoot"), "bOnFoot"))
g.exec_((near, "else"), (far, "execute"))
g.exec_((far, "then"), g.key("FUNC BP_CleanerCharacter_C::Notify", Msg="Walk up to the front of the gondola, then press E"))
# lift: IA_Lift (R +1 / F -1) held anywhere on the gondola; the server counts holds per player (ServerLift)
ilf = g.input_action(f"{IN}/IA_Lift.IA_Lift")
want = g.call(KML, "SelectInt", B=0, bPickA=R(g.get("bOnGondola"), "bOnGondola"),
              A=R(g.call(KML, "Round", A=(ilf, "ActionValue"))))
chg = g.branch(R(g.call(KML, "NotEqual_IntInt", A=R(want), B=R(g.get("LocalHold"), "LocalHold"))))
sendL = g.call("BP_CleanerCharacter_C", "ServerLift", Dir=R(want))
setL = g.set("LocalHold", R(want))
g.exec_((ilf, "Triggered"), (chg, "execute"))
g.exec_((chg, "then"), sendL, setL)
held = g.branch(R(g.call(KML, "NotEqual_IntInt", A=R(g.get("LocalHold"), "LocalHold"), B=0)))
rel1, rel2 = g.call("BP_CleanerCharacter_C", "ServerLift", Dir=0), g.set("LocalHold", 0)
g.exec_((ilf, "Completed"), (held, "execute"))
g.exec_((held, "then"), rel1, rel2)
# EndPlay (server): let go of the lift button
ep_ok = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call("Actor", "HasAuthority")),
                          B=R(g.call(KML, "NotEqual_IntInt", A=R(g.get("LiftDir"), "LiftDir"), B=0)))))
first, _ = change_hold(g, 0)
g.exec_((ep_ok, "then"), first)
ep_branch, ep_free, ep_cast = EP_REFS          # existing EndPlay nodes (hook release) in this graph
g.exec_((ep_free, "then"), (ep_ok, "execute"))
g.exec_((ep_branch, "else"), (ep_ok, "execute"))
g.exec_((ep_cast, "CastFailed"), (ep_ok, "execute"))
g.flush()

# ------------------------------------------------------------------ Pose RPC: owner's look + tool position for other players
g = G(bp, eg)
ev_pose = g.node("custom_event", {"name": "ServerPose", "replication": "server", "reliable": "false"}, {}, "ce")
g.flush()
ev_pose = g.ids[ev_pose]
assert BS.add_custom_event_input(bp, eg, ev_pose, "ToolLoc", "FVector")
assert BS.add_custom_event_input(bp, eg, ev_pose, "Look", "FRotator")
assert BS.add_custom_event_input(bp, eg, ev_pose, "ToolRot", "FRotator")
g = G(bp, eg)
ev_cn = g.node("custom_event", {"name": "ClientNotice", "replication": "client", "reliable": "true"}, {}, "ce")
g.flush()
ev_cn = g.ids[ev_cn]
assert BS.add_custom_event_input(bp, eg, ev_cn, "Msg", "FString")
compile_bp(bp)
g = G(bp, eg)
g.exec_((ev_cn, "then"), g.key("FUNC BP_CleanerCharacter_C::Notify", Msg=(ev_cn, "Msg")))
g.flush()
compile_bp(bp)
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "RepToolLoc", unreal.BlueprintVariableReplication.REPLICATED)
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "RepLook", unreal.BlueprintVariableReplication.REPLICATED)
_BEL.set_blueprint_variable_replication(unreal.load_asset(bp), "RepToolRot", unreal.BlueprintVariableReplication.REPLICATED)
compile_bp(bp)
g = G(bp, eg)
g.exec_((ev_pose, "then"), g.set("RepToolLoc", (ev_pose, "ToolLoc")), g.set("RepLook", (ev_pose, "Look")),
        g.set("RepToolRot", (ev_pose, "ToolRot")))
send = g.call("BP_CleanerCharacter_C", "ServerPose",
              ToolLoc=R(g.call(KML, "InverseTransformLocation", T=R(g.call("Actor", "GetTransform")),
                               Location=R(g.call("SceneComponent", "K2_GetComponentLocation", target=R(g.get("Tool"), "Tool"))))),
              ToolRot=R(g.call(KML, "InverseTransformRotation", T=R(g.call("Actor", "GetTransform")),
                               Rotation=R(g.call("SceneComponent", "K2_GetComponentRotation", target=R(g.get("Tool"), "Tool"))))),
              Look=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=R(g.get("LookPitch"), "LookPitch"), Yaw=R(g.get("LookYaw"), "LookYaw"))))
g.exec_((HUD_TAIL, "then"), send)
g.flush()

# ------------------------------------------------------------------ Shop RPCs (server checks money, writes PlayerState / GameState)
g = G(bp, eg)
ev_t = g.node("custom_event", {"name": "ServerBuyTool", "replication": "server", "reliable": "true"}, {}, "ce")
ev_p = g.node("custom_event", {"name": "ServerBuyUpgrade", "replication": "server", "reliable": "true"}, {}, "ce")
g.flush()
ev_t, ev_p = g.ids[ev_t], g.ids[ev_p]
assert BS.add_custom_event_input(bp, eg, ev_t, "Index", "int")
assert BS.add_custom_event_input(bp, eg, ev_p, "Row", "FName")
compile_bp(bp)

g = G(bp, eg)
money = lambda: gsg(g, "Money")
# ServerBuyTool(Index): only a later tool than the equipped one, if the team can afford it
cr = g.key(CR)
ok = g.branch((cr, "bOk"))
ti = g.call(LIB, "ToolInfo", Index=(ev_t, "Index"))
can = g.branch(R(g.call(KML, "BooleanAND",
        A=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_IntInt", A=(ev_t, "Index"), B=psg(g, "ToolIndex"))),
                   B=R(g.call(KML, "Less_IntInt", A=(ev_t, "Index"), B=(ti, "Count"))))),
        B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_DoubleDouble", A=money(), B=(ti, "Price"))),
                   B=R(g.call(KML, "LessEqual_IntInt", A=(ti, "UnlockZone"), B=gsg(g, "GoalZone"))))))))
pay = g.node("member_set", {"member": "Money", "class": GSC},
             {"self": R(g.get("S_GS"), "S_GS"), "Money": R(g.call(KML, "Subtract_DoubleDouble", A=money(), B=(ti, "Price")))}, "ms")
give = g.node("member_set", {"member": "ToolIndex", "class": PSC}, {"self": R(g.get("S_PS"), "S_PS"), "ToolIndex": (ev_t, "Index")}, "ms")
g.exec_((ev_t, "then"), cr, (ok, "execute"))
g.exec_((ok, "then"), ti, (can, "execute"))
okmsg = g.call("BP_CleanerCharacter_C", "ClientNotice", Msg=R(g.call("KismetStringLibrary", "Concat_StrStr", A="Purchased: ", B=(ti, "DisplayName"))))
nomsg = g.call("BP_CleanerCharacter_C", "ClientNotice", Msg="Can't buy that tool (need a later tool, its zone and enough team money)")
g.exec_((can, "then"), pay, give, okmsg)
g.exec_((can, "else"), nomsg)

# ServerBuyUpgrade(Row): next level if not maxed and affordable; Lift also re-tunes the gondola
cr = g.key(CR)
ok = g.branch((cr, "bOk"))
ul = g.key(UL, Row=(ev_p, "Row"))
sL = g.set("S_Lvl", (ul, "Level"))
ui = g.call(LIB, "UpgradeInfo", RowName=(ev_p, "Row"), Level=R(g.get("S_Lvl"), "S_Lvl"))
# a known row only (2.3: an unknown row name used to loop: the last branch's "else" led back into the pay chain)
known = R(g.call(KML, "BooleanOR", A=R(g.call(KML, "BooleanOR", A=R(g.call(KML, "EqualEqual_NameName", A=(ev_p, "Row"), B="Trolley")),
                                                B=R(g.call(KML, "EqualEqual_NameName", A=(ev_p, "Row"), B="Winch")))),
                 B=R(g.call(KML, "BooleanOR", A=R(g.call(KML, "EqualEqual_NameName", A=(ev_p, "Row"), B="Push")),
                            B=R(g.call(KML, "EqualEqual_NameName", A=(ev_p, "Row"), B="Lift"))))))
can = g.branch(R(g.call(KML, "BooleanAND", A=known, B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Not_PreBool", A=(ui, "bMaxed"))),
                        B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=money(), B=(ui, "NextPrice"))))))))
pay = g.node("member_set", {"member": "Money", "class": GSC},
             {"self": R(g.get("S_GS"), "S_GS"), "Money": R(g.call(KML, "Subtract_DoubleDouble", A=money(), B=(ui, "NextPrice")))}, "ms")
new = lambda: R(g.call(KML, "Add_IntInt", A=R(g.get("S_Lvl"), "S_Lvl"), B=1))
g.exec_((ev_p, "then"), cr, (ok, "execute"))
g.exec_((ok, "then"), ul, sL, ui, (can, "execute"))
upmsg = g.call("BP_CleanerCharacter_C", "ClientNotice", Msg=R(g.call("KismetStringLibrary", "Concat_StrStr", A="Upgraded: ", B=(ui, "DisplayName"))))
nomsg2 = g.call("BP_CleanerCharacter_C", "ClientNotice", Msg="Can't upgrade (maxed or not enough team money)")
g.exec_((can, "then"), upmsg, pay)      # message first; pay.then continues into the level branches below
g.exec_((can, "else"), nomsg2)
prev = pay
for row, member, owner in [("Trolley", "TrolleyLvl", "ps"), ("Winch", "WinchLvl", "ps"), ("Push", "PushLvl", "ps"), ("Lift", "LiftLvl", "gs")]:
    b = g.branch(R(g.call(KML, "EqualEqual_NameName", A=(ev_p, "Row"), B=row)))
    if owner == "ps":
        st = g.node("member_set", {"member": member, "class": PSC}, {"self": R(g.get("S_PS"), "S_PS"), member: new()}, "ms")
    else:
        st = g.node("member_set", {"member": member, "class": GSC}, {"self": R(g.get("S_GS"), "S_GS"), member: new()}, "ms")
    g.exec_(prev, (b, "execute"))
    g.exec_((b, "then"), st)
    if row == "Lift":
        eg_ = g.key(EG)
        gv = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
        al = g.call(GDC, "ApplyLiftLevel", target=R(g.get("Gondola"), "Gondola"), Level=gsg(g, "LiftLvl"))
        g.exec_(st, eg_, (gv, "execute"))
        g.exec_((gv, "then"), al)
    prev = (b, "else")
g.flush()
print("shop rpcs", compile_bp(bp))

# ------------------------------------------------------------------ FlushStroke (owner): send the pending batched stroke
# 2.1: scrubbing used to send a reliable ServerStroke every frame (8 players at 60 fps = ~480 reliable RPCs / s, each
# multicast again by the server). The owner still predicts every frame; the server gets one swept stroke (the chord
# From -> To of the frames in the batch) at most every StrokeSendInterval, or when the panel changes or scrubbing stops.
# Amount over the chord = CleanPower x min(1, chord / tool diameter), the same rule as per frame, so a straight pass
# cleans the same; a curved one is approximated by its chord on the server (late-join sync keeps max(local, server)).
func(bp, "FlushStroke")
entry, _ = entry_result(bp, "FlushStroke")
g = G(bp, "FlushStroke")
gv = lambda n: R(g.get(n), n)
ok = g.branch(R(g.call(KML, "BooleanAND", A=gv("bPend"), B=R(g.call(KSL, "IsValid", Object=gv("PendPanel"))))))
chord = g.call(KML, "Vector_Distance", V1=gv("PendFrom"), V2=gv("PendTo"))
amt = g.call(KML, "Multiply_DoubleDouble", A=gv("CleanPower"),
             B=R(g.call(KML, "FMin", B=1.0, A=R(g.call(KML, "Divide_DoubleDouble", A=R(chord),
                 B=R(g.call(KML, "FMax", B=0.1, A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("StampRadius"), B=2.0)))))))))
send = g.call("BP_CleanerCharacter_C", "ServerStroke", Panel=gv("PendPanel"), From=gv("PendFrom"), To=gv("PendTo"),
              Radius=gv("StampRadius"), HalfWidth=gv("StampHalfWidth"), Amount=R(amt))
off = g.set("bPend", "false")
g.exec_((entry, "then"), (ok, "execute"))
g.exec_((ok, "then"), send, off)
g.exec_((ok, "else"), off)
g.flush()
compile_bp(bp)
FS = "FUNC BP_CleanerCharacter_C::FlushStroke"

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
# only pressed onto the glass while scrubbing (LMB); otherwise it rests at the lower right of the view
rest = g.call(KML, "Add_VectorVector",
              A=R(g.call(KML, "Add_VectorVector", A=cam, B=R(g.call(KML, "Multiply_VectorFloat", A=cfwd, B=R(g.get("ToolIdleDist"), "ToolIdleDist"))))),
              B=R(g.call(KML, "Add_VectorVector",
                         A=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("SceneComponent", "GetRightVector", target=R(g.get("Camera"), "Camera"))),
                                    B=R(g.get("ToolRestRight"), "ToolRestRight"))),
                         B=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("SceneComponent", "GetUpVector", target=R(g.get("Camera"), "Camera"))),
                                    B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("ToolRestDown"), "ToolRestDown"), B=-1.0)))))))
# ... kept inside the right arm's comfortable reach (chest frame S_TorsoYaw, set by UpdateAvatar earlier this tick):
# direction from the shoulder clamped to ToolRestYaw/Pitch Min..Max, distance to ToolRestReachMin..Max. Looking far
# left / up / down the tool stays where the hand can hold it instead of folding or over-stretching the arm.
tget = lambda n: R(g.get(n), n)
torso = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=tget("S_TorsoYaw")))
_vv = lambda s: R(g.call(KML, "MakeVector", **dict(zip("XYZ", (float(p.split("=")[1]) for p in s.strip("()").split(","))))))
_rel = lambda: R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "Subtract_DoubleDouble",
                A=tget("S_TorsoYaw"), B=R(g.call(KML, "BreakRotator", InRot=R(g.call("Actor", "K2_GetActorRotation"))), "Yaw")))))))
_walk = lambda: R(g.call(KML, "BooleanOR", A=tget("bOnGondola"), B=tget("bOnFoot")))
_sh_local = lambda: R(g.call(KML, "SelectVector", bPickA=_walk(),
                             A=R(g.call(KML, "GreaterGreater_VectorRotator", A=_vv(SH_WALK), B=_rel())),
                             B=R(g.call(KML, "Add_VectorVector", A=_vv(SPINE_SIT),
                                        B=R(g.call(KML, "GreaterGreater_VectorRotator", B=_rel(),
                                                   A=R(g.call(KML, "Subtract_VectorVector", A=_vv(SH_SIT), B=_vv(SPINE_SIT)))))))))
shoulder = lambda: R(g.call(KML, "TransformLocation", T=R(g.call("Actor", "GetTransform")), Location=_sh_local()))
lv = g.call(KML, "LessLess_VectorRotator", A=R(g.call(KML, "Subtract_VectorVector", A=R(rest), B=shoulder())), B=torso())
lr = g.call(KML, "BreakRotator", InRot=R(g.call(KML, "MakeRotFromX", X=R(lv))))
cdir = g.call(KML, "GetForwardVector", InRot=R(g.call(KML, "MakeRotator", Roll=0.0,
              Pitch=R(g.call(KML, "FClamp", Value=(lr, "Pitch"), Min=tget("ToolRestPitchMin"), Max=tget("ToolRestPitchMax"))),
              Yaw=R(g.call(KML, "FClamp", Value=(lr, "Yaw"), Min=tget("ToolRestYawMin"), Max=tget("ToolRestYawMax"))))))
rest = g.call(KML, "Add_VectorVector", A=shoulder(), B=R(g.call(KML, "GreaterGreater_VectorRotator", B=torso(),
              A=R(g.call(KML, "Multiply_VectorFloat", A=R(cdir),
                         B=R(g.call(KML, "FClamp", Value=R(g.call(KML, "VSize", A=R(lv))), Min=tget("ToolRestReachMin"), Max=tget("ToolRestReachMax"))))))))
# big tools (Electric cleaner, Foam-jet: radius 55-70) would fill the first-person view at the arm's rest distance:
# they rest lower and a little further out, by ToolRestBigDrop per cm of radius above 20 (sponge .. brush unchanged)
# 2026-12-21 play-through: a squeegee is a thin bar, and at the sponge's rest height it sat just below the view (you
# could not see what you had bought) -> blade tools under ToolRestBladeMaxRadius rest ToolRestBladeLift higher instead
thin = R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_DoubleDouble", A=tget("ToolThickness"), B=0.0)),
                B=R(g.call(KML, "Less_DoubleDouble", A=tget("ToolRadius"), B=tget("ToolRestBladeMaxRadius")))))
big = R(g.call(KML, "SelectFloat", A=0.0, bPickA=thin,
               B=R(g.call(KML, "FMax", A=0.0, B=R(g.call(KML, "Subtract_DoubleDouble", A=tget("ToolRadius"), B=20.0))))))
up = R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "SelectFloat", A=tget("ToolRestBladeLift"), B=0.0, bPickA=thin)),
              B=R(g.call(KML, "Multiply_DoubleDouble", A=big, B=tget("ToolRestBigDrop")))))
rest = g.call(KML, "Add_VectorVector", A=R(rest), B=R(g.call(KML, "Add_VectorVector",
              A=R(g.call(KML, "Multiply_VectorFloat", A=R(g.call("SceneComponent", "GetUpVector", target=camc)), B=up)),
              B=R(g.call(KML, "Multiply_VectorFloat", A=cfwd, B=R(g.call(KML, "Multiply_DoubleDouble", A=big, B=0.3)))))))
sOn = g.set("S_ToolLoc", R(g.call(KML, "SelectVector", A=R(onloc), B=R(rest), bPickA=R(g.get("bCleaning"), "bCleaning"))))
# rest rotation: the view direction, clamped to the same cone relative to the chest (no wrist twisted backwards)
_cr = lambda: R(g.call("SceneComponent", "K2_GetComponentRotation", target=R(g.get("Camera"), "Camera")))
camrot = lambda: R(g.call(KML, "MakeRotator", Roll=0.0,
                          Pitch=R(g.call(KML, "FClamp", Value=R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "BreakRotator", InRot=_cr()), "Pitch"))),
                                         Min=tget("ToolRestPitchMin"), Max=tget("ToolRestPitchMax"))),
                          Yaw=R(g.call(KML, "Add_DoubleDouble", A=tget("S_TorsoYaw"),
                                       B=R(g.call(KML, "FClamp", Min=tget("ToolRestYawMin"), Max=tget("ToolRestYawMax"),
                                                  Value=R(g.call(KML, "NormalizeAxis", Angle=R(g.call(KML, "Subtract_DoubleDouble",
                                                        A=R(g.call(KML, "BreakRotator", InRot=_cr()), "Yaw"), B=tget("S_TorsoYaw")))))))))))
sOnR = g.set("S_ToolRot", R(g.call(KML, "SelectRotator", B=camrot(), bPickA=R(g.get("bCleaning"), "bCleaning"),
                                   A=R(g.call(KML, "MakeRotFromXZ", X=R(g.call(KML, "Multiply_VectorFloat", A=(hit, "Normal"), B=-1.0)),
                                              Z=R(g.get("S_StrokeDir"), "S_StrokeDir"))))))
sOffR = g.set("S_ToolRot", camrot())
moved = g.call(KML, "Vector_Distance", V1=(hit, "Location"), V2=R(g.get("LastToolLoc"), "LastToolLoc"))
c1 = g.call(KML, "Greater_DoubleDouble", A=R(moved), B=0.3)
c2 = g.call(KML, "Less_DoubleDouble", A=R(moved), B=150.0)   # bigger jumps = teleport/panel switch
cond = g.call(KML, "BooleanAND", A=R(g.call(KML, "BooleanAND", A=R(c1), B=R(c2))),
              B=R(g.call(KML, "BooleanAND", A=R(g.get("bToolOnGlass"), "bToolOnGlass"), B=R(g.get("bCleaning"), "bCleaning"))))
stroke = g.branch(R(cond))
# scrub direction: the tool turns about the glass normal so its up axis (squeegee: across the blade) follows the stroke
# line. Sign-free (flipped into the current direction's hemisphere) so back-and-forth scrubbing does not spin it 180 deg.
delta = g.call(KML, "Subtract_VectorVector", A=(hit, "Location"), B=R(g.get("LastToolLoc"), "LastToolLoc"))
same = g.call(KML, "GreaterEqual_DoubleDouble", B=0.0, A=R(g.call(KML, "Dot_VectorVector", A=R(delta), B=R(g.get("S_StrokeDir"), "S_StrokeDir"))))
line = g.call(KML, "SelectVector", A=R(delta), B=R(g.call(KML, "Multiply_VectorFloat", A=R(delta), B=-1.0)), bPickA=R(same))
turn_ok = g.call(KML, "BooleanAND", A=R(cond), B=R(g.call(KML, "Greater_DoubleDouble", A=R(moved), B=R(g.get("StrokeTurnMin"), "StrokeTurnMin"))))
target_dir = g.call(KML, "SelectVector", A=R(g.call(KML, "Normal", A=R(line), Tolerance=0.0001)),
                    B=R(g.get("S_StrokeDir"), "S_StrokeDir"), bPickA=R(turn_ok))
sDir = g.set("S_StrokeDir", R(g.call(KML, "Normal", Tolerance=0.0001,
             A=R(g.call(KML, "VInterpTo", Current=R(g.get("S_StrokeDir"), "S_StrokeDir"), Target=R(target_dir),
                        DeltaTime=(entry, "DeltaTime"), InterpSpeed=R(g.get("StrokeTurnSpeed"), "StrokeTurnSpeed"))))))
# swept stroke from last frame's contact point: a full pass (moved >= 2x stamp radius) adds CleanPower, less adds a share
amount = g.call(KML, "Multiply_DoubleDouble", A=R(g.get("CleanPower"), "CleanPower"),
                B=R(g.call(KML, "FMin", B=1.0, A=R(g.call(KML, "Divide_DoubleDouble", A=R(moved),
                    B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("StampRadius"), "StampRadius"), B=2.0)))))))
rad = R(g.get("StampRadius"), "StampRadius")
hw = R(g.get("StampHalfWidth"), "StampHalfWidth")
auth = g.branch(R(g.call("Actor", "HasAuthority")))
last = R(g.get("LastToolLoc"), "LastToolLoc")
predict = g.call(PANEL, "ApplyStroke", target=panel, From=last, To=(hit, "Location"), Radius=rad, HalfWidth=hw, Amount=R(amount))
# batching (FlushStroke): another panel -> send what is pending first; start a batch at last frame's contact point;
# extend it to this frame's; send when it is StrokeSendInterval old
other = g.branch(R(g.call(KML, "BooleanAND", A=R(g.get("bPend"), "bPend"),
                          B=R(g.call(KML, "NotEqual_ObjectObject", A=R(g.get("PendPanel"), "PendPanel"), B=panel)))))
fl1 = g.key(FS)
fresh = g.branch(R(g.call(KML, "Not_PreBool", A=R(g.get("bPend"), "bPend"))))
st = [g.set("bPend", "true"), g.set("PendPanel", panel), g.set("PendFrom", R(g.get("LastToolLoc"), "LastToolLoc")),
      g.set("PendAt", R(g.call(KSL, "GetGameTimeInSeconds")))]
ext = g.set("PendTo", (hit, "Location"))
old = g.branch(R(g.call(KML, "GreaterEqual_DoubleDouble",
                        A=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KSL, "GetGameTimeInSeconds")), B=R(g.get("PendAt"), "PendAt"))),
                        B=R(g.get("StrokeSendInterval"), "StrokeSendInterval"))))
fl2 = g.key(FS)
rpc = ext   # the chain below continues from here (was: the per-frame ServerStroke call)
glassT = g.set("bToolOnGlass", "true")
sLast = g.set("LastToolLoc", (hit, "Location"))
# not on glass: hold the sponge in front of the camera
sOff = g.set("S_ToolLoc", R(rest))
glassF = g.set("bToolOnGlass", "false")
toolc = lambda: R(g.get("Tool"), "Tool")
# smoothed in the actor's space: walking / riding the gondola / swinging moves the tool with the body at once
actT = lambda: R(g.call("Actor", "GetTransform"))
place = g.call("SceneComponent", "K2_SetWorldLocation", target=toolc(), bSweep="false", bTeleport="true",
               NewLocation=R(g.call(KML, "TransformLocation", T=actT(), Location=R(g.call(KML, "VInterpTo",
                   Current=R(g.call(KML, "InverseTransformLocation", T=actT(), Location=R(g.call("SceneComponent", "K2_GetComponentLocation", target=toolc())))),
                   Target=R(g.call(KML, "InverseTransformLocation", T=actT(), Location=R(g.get("S_ToolLoc"), "S_ToolLoc"))),
                   DeltaTime=(entry, "DeltaTime"), InterpSpeed=28.0)))))
g.exec_((entry, "then"), trace, (cast, "execute"))
g.exec_((cast, "then"), sOn, sDir, sOnR, (stroke, "execute"))
g.exec_((stroke, "then"), (auth, "execute"))
g.exec_((auth, "else"), predict, (other, "execute"))
g.exec_((auth, "then"), (other, "execute"))     # the host is the server: no prediction, its batches apply directly
g.exec_((other, "then"), fl1, (fresh, "execute"))
g.exec_((other, "else"), (fresh, "execute"))
g.exec_((fresh, "then"), *st, ext)
g.exec_((fresh, "else"), ext)
g.exec_(ext, (old, "execute"))
g.exec_((old, "then"), fl2, glassT)
g.exec_((old, "else"), glassT)
fl3 = g.key(FS)                                  # not scrubbing this frame: send what is pending
g.exec_((stroke, "else"), fl3, glassT)
turn = g.call("SceneComponent", "K2_SetWorldRotation", target=toolc(), bSweep="false", bTeleport="true",
              NewRotation=R(g.call(KML, "RInterpTo", Current=R(g.call("SceneComponent", "K2_GetComponentRotation", target=toolc())),
                                   Target=R(g.get("S_ToolRot"), "S_ToolRot"), DeltaTime=(entry, "DeltaTime"), InterpSpeed=18.0)))
spin = g.call("SceneComponent", "K2_AddLocalRotation", target=R(g.get("ToolDisc"), "ToolDisc"), bSweep="false", bTeleport="true",
              DeltaRotation=R(g.call(KML, "MakeRotator", Pitch=0.0, Yaw=0.0,
                  Roll=R(g.call(KML, "Multiply_DoubleDouble", A=(entry, "DeltaTime"),
                                B=R(g.call(KML, "SelectFloat", A=R(g.get("BrushSpin"), "BrushSpin"), B=60.0, bPickA=R(g.get("bCleaning"), "bCleaning"))))))))
g.exec_(glassT, sLast, place)
fl4 = g.key(FS)                                  # off the glass: send what is pending
g.exec_((cast, "CastFailed"), fl4, sOff, sOffR, glassF, place)
g.exec_(place, turn, spin)
g.flush()

# P0 mouse-sponge leftovers
for old in ("ToolOffset", "ToolSensitivity", "ToolRangeX", "ToolMinY", "ToolMaxY", "bFreeLook", "S_Hook", "LookYawLimit"):
    if BS.variable_exists(bp, old):
        print("remove var", old, BS.remove_member_variable(bp, old, False))

# ------------------------------------------------------------------ F1: fall onto the backup line
# StartFall (owner; wind gusts call it later, `ke * DebugFall` in PIE for now): the main rope slips, the backup line
# hangs at the hook's current height (FallZ) and catches the body FallDrop lower (the soft rope's catch = the jolt).
# No winch, no cleaning, slow A/D slide; E within RescueReach of the gondola's boarding spot = rescued (DoBoard).
# ServerFall(Z) + DebugFall
g = G(bp, eg)
ev_fall = g.node("custom_event", {"name": "ServerFall", "replication": "server", "reliable": "true"}, {}, "ce")
ev_dbg = g.node("custom_event", {"name": "DebugFall"}, {}, "ce")
g.flush(layout=False)
ev_fall, ev_dbg = g.ids[ev_fall], g.ids[ev_dbg]
assert BS.add_custom_event_input(bp, eg, ev_fall, "Z", "float")
compile_bp(bp)
F = "StartFall"   # declared (empty) before CheckWind, which calls it; fill it here without recreating it
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
can = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))),
                        B=R(g.call(KML, "Not_PreBool", A=R(g.call(KML, "BooleanOR", A=R(g.get("bFallen"), "bFallen"),
                            B=R(g.call(KML, "BooleanOR", A=R(g.get("bOnGondola"), "bOnGondola"), B=R(g.get("bOnFoot"), "bOnFoot"))))))))))
hook = g.call("Actor", "K2_GetActorLocation", target=R(g.get("Anchor"), "Anchor"))
sZ = g.set("FallZ", R(g.call(KML, "BreakVector", InVec=R(hook)), "Z"))
sF = g.set("bFallen", "true")
sL = g.set("RopeLength", R(g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Vector_Distance", V1=vec_get(g), V2=R(hook))),
                                   B=R(g.get("FallDrop"), "FallDrop"))))
sC = g.set("bCleaning", "false")
orf = g.key("FUNC BP_CleanerCharacter_C::OnRep_bFallen")
note = g.key("FUNC BP_CleanerCharacter_C::Notify", Msg="You slipped! The safety line caught you. Lower the gondola to you, then press E.")
srv = g.call("BP_CleanerCharacter_C", "ServerFall", Z=R(g.get("FallZ"), "FallZ"))
g.exec_((entry, "then"), (can, "execute"))
g.exec_((can, "then"), sZ, sF, sL, sC, orf, note, srv)
g.flush(layout=False)

# OnRep_bFallen (every machine; owner calls it directly): the cable's far end = backup line point or the hook again
F = "OnRep_bFallen"
entry, _ = entry_result(bp, F)
clear_graph(bp, F)
g = G(bp, F)
br = g.branch(R(g.get("bFallen"), "bFallen"))
fp = R(g.get("FallPoint"), "FallPoint")
absl = g.call("SceneComponent", "SetAbsolute", target=fp, bNewAbsoluteLocation="true", bNewAbsoluteRotation="false", bNewAbsoluteScale="false")
ufp = g.key("FUNC BP_CleanerCharacter_C::UpdateFallPoint")
toF = g.call("CableComponent", "SetAttachEndToComponent", target=R(g.get("Rope"), "Rope"), Component=fp)
okA = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Anchor"), "Anchor"))))
toA = g.call("CableComponent", "SetAttachEndToComponent", target=R(g.get("Rope"), "Rope"),
             Component=R(g.call("Actor", "K2_GetRootComponent", target=R(g.get("Anchor"), "Anchor"))))
g.exec_((entry, "then"), (br, "execute"))
g.exec_((br, "then"), absl, ufp, toF)
g.exec_((br, "else"), (okA, "execute"))
g.exec_((okA, "then"), toA)
g.flush(layout=False)

g = G(bp, eg)
g.exec_((ev_fall, "then"), g.set("FallZ", (ev_fall, "Z")), g.set("bFallen", "true"))
loc = g.branch(R(g.call("Pawn", "IsLocallyControlled")))
g.exec_((ev_dbg, "then"), (loc, "execute"))
g.exec_((loc, "then"), g.key("FUNC BP_CleanerCharacter_C::StartFall"))
g.flush(layout=False)
print("fall", compile_bp(bp))

# guard: RPC flags come from the locally patched VibeUE build_graph ("replication" param). A stock/unpatched plugin
# DLL silently creates plain events, which breaks multiplayer without any compile error.
import re as _re
_rpc = {}
for _n in BS.get_nodes_in_graph(bp, "EventGraph", 0, "", False):
    if "CustomEvent" in _n.node_type:
        _first = _n.node_title.splitlines()[0]
        _rpc[_re.match(r"[A-Za-z_]+?(?=RELIABLE|Replicated|$)", _first).group(0)] = _n.node_title
for _ev, _tag in [("ServerStroke", "Executes On Server"), ("MC_Stroke", "Executes On All"), ("ServerRail", "Executes On Server"),
                  ("ServerBoard", "Executes On Server"), ("ServerUnboard", "Executes On Server"), ("ServerLift", "Executes On Server"),
                  ("ServerBuyTool", "Executes On Server"), ("ServerBuyUpgrade", "Executes On Server"), ("ServerPose", "Executes On Server"),
                  ("ClientNotice", "Executes on Owning Client"), ("ServerOnFoot", "Executes On Server"), ("ServerFall", "Executes On Server")]:
    assert _tag in _rpc.get(_ev, ""), f"{_ev} is not an RPC - VibeUE RPC patch not loaded (rebuild the plugin), title={_rpc.get(_ev)!r}"
print("rpc flags ok", len(_rpc))
ok = compile_bp(bp)
print("final", ok)
cmc = unreal.get_default_object(unreal.load_class(None, f"{bp}.BP_CleanerCharacter_C")).get_editor_property("character_movement")
print("cdo check", cmc.get_editor_property("default_land_movement_mode"), cmc.get_editor_property("server_accept_client_authoritative_position"))
if ok[0]:
    EAL.save_asset(bp)
