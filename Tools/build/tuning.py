"""Shared tuning field list + LoadTuning builder. exec'd by 00_tuning.py, 04_state_hud.py, 05_character.py (after bpkit).

All gameplay numbers live in /Game/WindowCleaning/Data/DA_Tuning (class BP_TuningData). Blueprints keep runtime
copies of the same-named variables and fill them in LoadTuning at BeginPlay, so graphs read plain member variables.
"""
TUNING_BP = "/Game/WindowCleaning/Data/BP_TuningData"
TUNING_DA = "/Game/WindowCleaning/Data/DA_Tuning"
TUNING_CLS = "BP_TuningData_C"

# (name, default, comment) — defaults only seed a NEW DA_Tuning; existing asset values are never overwritten
TUNING = {
    "character": [
        ("MinRope", 150.0, "Rope|cm"), ("MaxRope", 6000.0, "Rope|cm"),
        ("WinchSpeed", 250.0, "Rope|cm/s W/S"),
        ("TrolleySpeed", 300.0, "Rope|cm/s, A/D drives your hook along the roof rail"),
        ("TrolleyAccel", 900.0, "Rope|cm/s2 hook speed-up / slow-down"),
        ("TurnSpeed", 5.0, "Rope|how fast the body turns to face a new wall at corners"),
        ("Gravity", 980.0, "Movement|cm/s2"),
        ("Damping", 0.25, "Movement|velocity fraction lost per second"),
        ("RopeStiffness", 400.0, "Rope|soft rope pull per cm of stretch (1/s2); higher = stiffer, less stretch"),
        ("RopeStretchDamping", 30.0, "Rope|soft rope damping along the rope (1/s); ~2*sqrt(stiffness) = no bounce"),
        ("RopeMaxStretch", 40.0, "Rope|hard limit: cm the rope may stretch past its length"),
        ("RopeSubstepHz", 120.0, "Rope|physics substeps per second (max 8 per frame)"),
        ("FallDrop", 2400.0, "Fall|cm the safety line lets you drop before it catches (6 floors)"),
        ("RescueReach", 600.0, "Fall|cm from the gondola's boarding spot at which a fallen player can grab it with E"),
        ("FallSideMult", 0.5, "Fall|A/D slide speed on the safety line, share of TrolleySpeed"),
        ("GustAccel", 350.0, "Wind|sideways push during a gust, cm/s2"),
        ("GustGrace", 0.35, "Wind|seconds off the glass during a gust before you slip (feet on the glass = safe)"),
        ("GustMinHeight", 1500.0, "Wind|no gusts below this height above the street, cm"),
        ("GustHighMult", 2.0, "Wind|gust push at the roof compared with GustMinHeight (zone hazard: stronger higher up)"),
        ("GustHeightRamp", 150000.0, "Wind|cm above GustMinHeight over which the gust push grows to GustHighMult"),
        ("WallAccel", 900.0, "Movement|A/D accel, feet on glass"),
        ("AirAccel", 200.0, "Movement|A/D accel while swinging"),
        ("PushOut", 650.0, "Movement|Space impulse away from glass"),
        ("PushSide", 500.0, "Movement|extra sideways impulse from A/D during push"),
        ("WallCheckDist", 60.0, "Movement|feet-on-glass trace length"),
        ("LookSensitivity", 0.4, "Look|deg per mouse unit"),
        ("LookPitchLimit", 80.0, "Look|deg up/down"),
        ("ArmReach", 220.0, "Tool|cm from camera"),
        ("ToolIdleDist", 55.0, "Tool|sponge distance in front of camera when not on glass"),
        ("ToolRestRight", 26.0, "Tool|rest pose: cm to the right of the view centre"),
        ("ToolRestDown", 22.0, "Tool|rest pose: cm below the view centre"),
        ("ToolRestBigDrop", 0.15, "Tools|resting big tools sit lower: extra drop (cm) per cm of tool radius above 20, so a 110 cm roller does not fill the view (1.1 hid it completely, 2026-12-21)"),
        ("ToolRestBladeLift", 8.0, "Tool|rest pose: squeegees (blade tools under ToolRestBladeMaxRadius) rest this much higher: a thin blade at the sponge's height is out of view (2026-12-21 play-through)"),
        ("ToolRestBladeMaxRadius", 40.0, "Tool|blade tools below this radius get ToolRestBladeLift and no big-tool drop"),
        ("RopeLandOffset", 60.0, "Rope|stepping off the gondola lands this far (cm) to the side of where you stood: the boarding spot faces a mullion"),
        ("BrushSpin", 720.0, "Tool|rotary brush disc spin while scrubbing, deg/s"),
        ("StrokeTurnMin", 1.0, "Tool|cm moved per frame before the tool turns to the scrub direction"),
        ("StrokeTurnSpeed", 8.0, "Tool|how fast the tool turns to the scrub direction"),
        ("ToolHover", 10.0, "Tool|sponge gap to glass while LMB is up"),
        ("StrokeSendInterval", 0.05, "Network|seconds of scrubbing batched into one stroke sent to the server (0.05 = 20 / s)"),
        ("AvatarWalkMin", 30.0, "Avatar|cm/s: other players' bodies switch from standing to a walk clip above this"),
        ("AvatarHandMin", 20.0, "Avatar|cm: the hand IK target is kept at least this far from the shoulder"),
        ("AvatarHandFwd", 15.0, "Avatar|cm: ... and at least this far in front of the body (no arm folded through the chest)"),
        ("AvatarHeadPitchMax", 50.0, "Avatar|deg: how far heads nod up / down with the look"),
        ("AvatarHeadYawMax", 70.0, "Avatar|deg: how far a seated head turns left / right with the look"),
        ("AvatarTwistK", 0.5, "Avatar|share of the look yaw the seated upper body turns (spine twist on the rope)"),
        ("AvatarTwistMax", 35.0, "Avatar|deg: max seated upper-body twist"),
        ("ToolRestYawMin", -30.0, "Tool|rest pose reach cone: deg left of the chest the right hand may hold the tool"),
        ("ToolRestYawMax", 70.0, "Tool|rest pose reach cone: deg right of the chest"),
        ("ToolRestPitchMin", -60.0, "Tool|rest pose reach cone: deg below the shoulder"),
        ("ToolRestPitchMax", 0.0, "Tool|rest pose reach cone: deg above the shoulder (0: looking up keeps the tool at shoulder height, no arm folded to the chin)"),
        ("ToolRestReachMin", 42.0, "Tool|rest pose: tool at least this far from the shoulder, cm (no arm folded into the face)"),
        ("ToolRestReachMax", 52.0, "Tool|rest pose: tool at most this far from the shoulder, cm (no over-stretched arm)"),
        ("AvatarRunMin", 215.0, "Avatar|cm/s: walk clips below, run clips above (play rate follows the real speed)"),
        ("AvatarScrubMin", 20.0, "Avatar|cm/s of tool motion: bodies on the rope play the scrub loop above this"),
        ("ToolRadius", 12.0, "Tool|sponge radius cm"),
        ("CleanPower", 0.6, "Tool|cleanliness per tool-diameter travelled"),
        ("WalkSpeed", 300.0, "Gondola|walk speed on the gondola, cm/s"),
        ("InteractReach", 300.0, "Gondola|E trace length from camera, cm"),
        ("BoardDistance", 400.0, "Gondola|max distance to the gondola boarding spot to board with E, cm"),
        ("RopeMinHeight", 600.0, "Gondola|gondola must be this high above the street before you can step onto the rope, cm"),
    ],
    "gondola": [
        ("LiftSpeed", 200.0, "Gondola|vertical speed, cm/s"),
        ("LiftAccel", 150.0, "Gondola|vertical speed-up / slow-down, cm/s2"),
        ("SwayIdleDeg", 0.35, "Gondola|idle rocking of the visible cradle, degrees (visual only, 11_gondola_sway)"),
        ("SwayLiftDeg", 1.2, "Gondola|pitch kick when the lift starts or stops, degrees"),
        ("SwayLiftLag", 1.5, "Gondola|how fast the lift kick settles (higher = shorter)"),
        ("SwayGustDeg", 1.8, "Gondola|roll towards the wind during a gust, degrees"),
    ],
    "mist": [
        ("MistBottomZ", 70000.0, "Clouds|world Z where the cloud deck starts (06_level: 0.7 km), cm"),
        ("MistTopZ", 150000.0, "Clouds|world Z where the cloud deck ends (1.5 km), cm"),
        ("MistFadeZ", 15000.0, "Clouds|cm over which the mist builds up at the deck's bottom and thins out at its top"),
        ("MistStart", 1800.0, "Clouds|no mist on anything closer than this, cm (the glass you clean stays clear)"),
        ("MistEnd", 12000.0, "Clouds|distance at which the mist is thickest, cm"),
        ("MistMaxOpacity", 0.88, "Clouds|how much of far things the mist hides inside the deck (0..1)"),
    ],
    "gamestate": [
        ("PricePerM2", 4.0, "Economy|$ per m2 cleaned (one floor = 180 m2)"),
        ("SectionBonus", 120.0, "Economy|one-time $ per finished section (8 floors x half a face)"),
        ("GustIntervalMin", 40.0, "Wind|seconds between gusts (random between min and max)"),
        ("GustIntervalMax", 80.0, "Wind|seconds between gusts, max"),
        ("GustWarnTime", 3.0, "Wind|warning seconds before a gust hits"),
        ("GustDuration", 2.0, "Wind|seconds a gust blows"),
    ],
}


def build_load_tuning(bp, group):
    """Adds a 'Tuning' var (defaults to DA_Tuning) and a LoadTuning function copying every field of `group`."""
    var(bp, "Tuning", "BP_TuningData", "")
    assert BS.set_variable_default_value(bp, "Tuning", f"{TUNING_DA}.DA_Tuning"), "Tuning default"
    compile_bp(bp)
    func(bp, "LoadTuning")
    entry, _ = entry_result(bp, "LoadTuning")
    g = G(bp, "LoadTuning")
    tun = R(g.get("Tuning"), "Tuning")
    ok = g.branch(R(g.call("KismetSystemLibrary", "IsValid", Object=tun)))
    chain = []
    for name, _d, _c in TUNING[group]:
        mg = g.node("member_get", {"member": name, "class": TUNING_CLS}, {"self": R(g.get("Tuning"), "Tuning")}, "mg")
        chain.append(g.set(name, (mg, name)))
    warn = g.call("KismetSystemLibrary", "PrintString", InString="DA_Tuning missing - using Blueprint defaults", Duration=8.0)
    g.exec_((entry, "then"), (ok, "execute"))
    g.exec_((ok, "then"), *chain)
    g.exec_((ok, "else"), warn)
    g.flush()
