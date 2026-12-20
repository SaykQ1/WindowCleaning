"""Gondola sway (roadmap: "gondola sway", decision: sway only on the visual mesh, never on the collision).

BP_Gondola gets a SwayPivot scene component (at the Root, identity) that carries everything you SEE: the cradle body,
the buttons, the shop screen, their labels and the name plate. The hidden collision cubes (Floor, walls, Console), the
hoist cable and the boarding point stay on the Root, so players walk on a level floor while the cradle rocks a little
around the cable's lifting eye.

UpdateSway (every machine, every frame, from replicated values only, so all players see the same motion):
  idle  : slow roll / pitch drift, SwayIdleDeg
  lift  : pitch that lags behind speed changes (starting / stopping kicks the cradle), SwayLiftDeg, SwayLiftLag
  gust  : roll towards GameState.GustDir while a gust blows, fading out 1.5 s after it, SwayGustDeg
Numbers are in DA_Tuning (group "gondola", Tools/build/tuning.py). Run after 04_state_hud (it also re-hooks the call
into the tick if 04_state_hud rebuilt the EventGraph); 04_state_hud keeps the hook on its own once UpdateSway exists.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML = "KismetMathLibrary"
gd = "/Game/WindowCleaning/Blueprints/BP_Gondola"
GSC = "BP_CleaningGameState_C"

# ------------------------------------------------------------------ components
if not BS.component_exists(gd, "SwayPivot"):
    assert BS.add_component(gd, "SceneComponent", "SwayPivot", "Root"), "SwayPivot"
BS.set_component_property(gd, "SwayPivot", "RelativeLocation", "(X=0,Y=0,Z=0)")
BS.set_component_property(gd, "SwayPivot", "RelativeRotation", "(Pitch=0,Yaw=0,Roll=0)")
VISUAL = ("Body", "BtnUp", "BtnDown", "Screen", "LabelUp", "LabelDown", "LabelScreen", "NamePlate")
for c in VISUAL:
    if BS.component_exists(gd, c):
        print("reparent", c, BS.reparent_component(gd, c, "SwayPivot"))
try:
    print("hierarchy", str(BS.get_component_hierarchy(gd))[:600])
except Exception as e:
    print("hierarchy n/a", e)

# ------------------------------------------------------------------ tuning (DA_Tuning group "gondola")
exec(open(WC_ROOT + "/Tools/build/tuning.py", encoding="utf-8").read())
for n, d, _c in TUNING["gondola"]:
    var(gd, n, "float", str(d), editable=True)
var(gd, "S_SwayLift", "float", "0.0")
compile_bp(gd)
build_load_tuning(gd, "gondola")

# ------------------------------------------------------------------ UpdateSway(DeltaTime)
func(gd, "UpdateSway", inputs=[("DeltaTime", "float")])
entry, _ = entry_result(gd, "UpdateSway")
g = G(gd, "UpdateSway")
gv = lambda n: R(g.get(n), n)
MUL = lambda a, b: R(g.call(KML, "Multiply_DoubleDouble", A=a, B=b))
ADD = lambda a, b: R(g.call(KML, "Add_DoubleDouble", A=a, B=b))
SUB = lambda a, b: R(g.call(KML, "Subtract_DoubleDouble", A=a, B=b))
SIN = lambda a: R(g.call(KML, "Sin", A=a))
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
mg = lambda m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
now = R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsr))
# lift: normalised speed and a lagging copy of it; the difference kicks the pitch when the lift starts or stops
vn = R(g.call(KML, "Divide_DoubleDouble", A=gv("LiftVel"), B=R(g.call(KML, "FMax", A=gv("LiftSpeed"), B=1.0))))
sLag = g.set("S_SwayLift", R(g.call(KML, "FInterpTo", Current=gv("S_SwayLift"), Target=vn,
                                       DeltaTime=(entry, "DeltaTime"), InterpSpeed=gv("SwayLiftLag"))))
liftPitch = MUL(SUB(vn, gv("S_SwayLift")), gv("SwayLiftDeg"))
idleRoll = MUL(gv("SwayIdleDeg"), SIN(MUL(now, 0.9)))
idlePitch = MUL(MUL(gv("SwayIdleDeg"), 0.7), SIN(ADD(MUL(now, 0.63), 1.3)))
# gust: 0 -> 1 -> 0 over [GustStartAt, GustEndAt + 1.5 s], towards GustDir
span = R(g.call(KML, "FMax", A=SUB(ADD(mg("GustEndAt"), 1.5), mg("GustStartAt")), B=0.1))
k = R(g.call(KML, "FClamp", Value=R(g.call(KML, "Divide_DoubleDouble", A=SUB(now, mg("GustStartAt")), B=span)), Min=0.0, Max=1.0))
env = SIN(MUL(k, 3.14159265))
gustRoll = MUL(MUL(mg("GustDir"), gv("SwayGustDeg")), env)
rot = g.call(KML, "MakeRotator", Roll=ADD(idleRoll, gustRoll), Pitch=ADD(idlePitch, liftPitch), Yaw=0.0)
# rotate about the cable's lifting eye, not the floor: location = eye - rot(eye)
eye = R(g.call(KML, "MakeVector", X=-33.0, Y=0.0, Z=gv("CableBaseZ")))
loc = g.call(KML, "Subtract_VectorVector", A=eye, B=R(g.call(KML, "GreaterGreater_VectorRotator", A=eye, B=R(rot))))
setp = g.call("SceneComponent", "K2_SetRelativeLocationAndRotation", target=gv("SwayPivot"),
              NewLocation=R(loc), NewRotation=R(rot), bSweep="false", bTeleport="true")
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), sLag, setp)
g.flush()
print("sway", compile_bp(gd))

# ------------------------------------------------------------------ hook: Tick ... UpdateMotor/UpdateCable -> UpdateSway
eg = "EventGraph"
nodes = BS.get_nodes_in_graph(gd, eg, 0, "", False)
title = lambda n: (n.node_title or "").splitlines()[0] if n.node_title else ""
if any(title(n) == "Update Sway" for n in nodes):
    print("sway hook already in the tick")
else:
    last = next((n for n in nodes if title(n) == "Update Motor"), None) or next(n for n in nodes if title(n) == "Update Cable")
    tick = next(n for n in nodes if title(n) == "Event Tick")
    g = G(gd, eg)
    us = g.key("FUNC BP_Gondola_C::UpdateSway", DeltaTime=(tick.node_id, "DeltaSeconds"))
    g.exec_((last.node_id, "then"), us)
    g.flush()
# test helper (like BP_GlassManager's DebugFinishZone): `ke * DebugFastLift` makes the lift 50x faster this session,
# so the roof (1.9 km) is reached in seconds when testing the finale; server only, nothing is saved
nodes = BS.get_nodes_in_graph(gd, eg, 0, "", False)
if not any(title(n) == "DebugFastLift" for n in nodes):
    g = G(gd, eg)
    dfl = g.node("custom_event", {"name": "DebugFastLift"}, {}, "ce")
    g.exec_(dfl, g.set("LiftSpeed", R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Base_LiftSpeed"), "Base_LiftSpeed"), B=50.0))),
            g.set("LiftAccel", 5000.0))
    g.flush()
ok = compile_bp(gd)
print("gondola sway", ok)
if ok[0]:
    EAL.save_asset(gd)
