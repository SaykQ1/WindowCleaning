"""BP_Traffic: cosmetic street traffic around the tower (cars + yellow cabs) obeying the street signals.

Lanes and cars come from Tools/city/out/traffic.json via 06_level.py (arrays set on the placed actor). Everything runs
locally on every machine (not replicated: purely visual, no network cost); signal timing matches the M_Sig* materials
(30 s cycle, avenue green 0-13 s, yellow 13-15 s, cross streets half a cycle later).
Per car (StepCar): follow the car ahead in the lane (fixed cyclic order, no overtaking), brake for the next stop line
while the signal is red / yellow (unless too close to stop on yellow), wrap to the lane start at the lane end.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL, KAL = "KismetMathLibrary", "KismetSystemLibrary", "KismetArrayLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
bp = f"{BPD}/BP_Traffic"
ensure_bp(bp, unreal.Actor)
ISM = "InstancedStaticMeshComponent"
if not BS.component_exists(bp, "Root"):
    BS.add_component(bp, "SceneComponent", "Root")
# one ISM per vehicle type; CarType indexes the Meshes array (0 sedan, 1 taxi, 2 SUV, 3 van, 4 bus)
TYPES = [("CarsISM", "SM_Car"), ("TaxiISM", "SM_Taxi"), ("SuvISM", "SM_Suv"), ("VanISM", "SM_Van"), ("BusISM", "SM_Bus")]
for name, mesh in TYPES:
    if not BS.component_exists(bp, name):
        assert BS.add_component(bp, ISM, name, "Root"), name
    assert BS.set_component_property(bp, name, "StaticMesh", f"/Game/WindowCleaning/Environment/City/{mesh}.{mesh}"), mesh
    BS.set_collision_settings(bp, name, "NoCollision", "", "NoCollision", {})
    BS.set_component_property(bp, name, "NumCustomDataFloats", "3")
BS.set_property(bp, "bReplicates", "False")

for n, t, d, arr, ed in [
    ("LaneStart", "FVector", "", True, True), ("LaneDir", "FVector", "", True, True), ("LaneLen", "float", "", True, True),
    ("LaneGroup", "int", "", True, True), ("LaneStopFirst", "int", "", True, True), ("LaneStopCount", "int", "", True, True),
    ("StopS", "float", "", True, True),
    ("CarLane", "int", "", True, True), ("CarS", "float", "", True, True), ("CarV", "float", "", True, True),
    ("CarLeader", "int", "", True, True), ("CarNext", "int", "", True, True), ("CarType", "int", "", True, True), ("CarHalf", "float", "", True, True),
    ("Meshes", "InstancedStaticMeshComponent", "", True, False),
    ("CarColor", "FVector", "", True, True), ("CarInst", "int", "", True, True),
    ("MaxSpeed", "float", "1100.0", False, True), ("Accel", "float", "260.0", False, True), ("Decel", "float", "700.0", False, True),
    ("MinGap", "float", "250.0", False, True), ("StopBuffer", "float", "150.0", False, True),
    ("Cycle", "float", "30.0", False, True), ("AveGreen", "float", "13.0", False, True),
    ("S_Lane", "int", "0", False, False), ("S_S", "float", "0.0", False, False), ("S_V", "float", "0.0", False, False),
    ("S_Len", "float", "0.0", False, False), ("S_Gap", "float", "0.0", False, False), ("S_Target", "float", "0.0", False, False),
    ("S_Next", "int", "0", False, False), ("S_Dist", "float", "0.0", False, False), ("S_Phase", "float", "0.0", False, False),
    ("S_Idx", "int", "0", False, False)]:
    var(bp, n, t, d, array=arr, editable=ed)
if BS.variable_exists(bp, "CarTaxi"):
    BS.remove_member_variable(bp, "CarTaxi", False)
print("vars", compile_bp(bp)[0])


def aget(g, arr, idx):
    n = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
    g.link(R(g.get(arr), arr), (n, "Array"))
    g.link(idx, (n, "Dimension 1"))
    return (n, "Output")


def aset(g, arr, idx, val):
    return g.call(KAL, "Array_Set", TargetArray=R(g.get(arr), arr), Index=idx, Item=val, bSizeToFit="false")


gv = None

# ------------------------------------------------------------------ CarTransform(I) (pure)
func(bp, "CarTransform", inputs=[("I", "int")], outputs=[("T", "FTransform")], pure=True)
entry, result = entry_result(bp, "CarTransform")
g = G(bp, "CarTransform")
lane = aget(g, "CarLane", (entry, "I"))
d = aget(g, "LaneDir", lane)
loc = g.call(KML, "Add_VectorVector", A=aget(g, "LaneStart", lane),
             B=R(g.call(KML, "Multiply_VectorFloat", A=d, B=aget(g, "CarS", (entry, "I")))))
tr = g.call(KML, "MakeTransform", Location=R(loc), Rotation=R(g.call(KML, "MakeRotFromX", X=aget(g, "LaneDir", aget(g, "CarLane", (entry, "I"))))),
            Scale="(X=1.0,Y=1.0,Z=1.0)")
g.exec_((entry, "then"), (result, "execute"))
g.link(R(tr), (result, "T"))
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ StepCar(I, DT)
func(bp, "StepCar", inputs=[("I", "int"), ("DT", "float")])
entry, _ = entry_result(bp, "StepCar")
g = G(bp, "StepCar")
I, DT = (entry, "I"), (entry, "DT")
gv = lambda n: R(g.get(n), n)
s1 = g.set("S_Lane", aget(g, "CarLane", I))
s2 = g.set("S_S", aget(g, "CarS", I))
s3 = g.set("S_V", aget(g, "CarV", I))
s4 = g.set("S_Len", aget(g, "LaneLen", gv("S_Lane")))
raw0 = g.call(KML, "Subtract_DoubleDouble", A=aget(g, "CarS", aget(g, "CarLeader", I)), B=gv("S_S"))
raw = g.call(KML, "Subtract_DoubleDouble", A=R(raw0),
             B=R(g.call(KML, "Add_DoubleDouble", A=aget(g, "CarHalf", I), B=aget(g, "CarHalf", aget(g, "CarLeader", I)))))
s5 = g.set("S_Gap", R(g.call(KML, "SelectFloat", A=R(g.call(KML, "Add_DoubleDouble", A=R(raw), B=gv("S_Len"))), B=R(raw),
                                bPickA=R(g.call(KML, "Less_DoubleDouble", A=R(raw0), B=1.0)))))
s6 = g.set("S_Target", R(g.call(KML, "FMin", A=gv("MaxSpeed"),
                                B=R(g.call(KML, "Multiply_DoubleDouble", B=1.5,
                                           A=R(g.call(KML, "FMax", B=0.0, A=R(g.call(KML, "Subtract_DoubleDouble", A=gv("S_Gap"), B=gv("MinGap"))))))))))
phase = g.call(KML, "Fraction", A=R(g.call(KML, "Add_DoubleDouble",
                                       A=R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KSL, "GetGameTimeInSeconds")), B=gv("Cycle"))),
                                       B=R(g.call(KML, "Multiply_DoubleDouble", B=0.5,
                                                  A=R(g.call(KML, "Conv_IntToDouble", InInt=aget(g, "LaneGroup", gv("S_Lane")))))))))
s7 = g.set("S_Phase", R(phase))
s8 = g.set("S_Next", aget(g, "CarNext", I))
has = g.branch(R(g.call(KML, "GreaterEqual_IntInt", A=gv("S_Next"), B=0)))
s9 = g.set("S_Dist", R(g.call(KML, "Subtract_DoubleDouble", B=gv("StopBuffer"),
                              A=R(g.call(KML, "Subtract_DoubleDouble", A=aget(g, "StopS", gv("S_Next")),
                                         B=R(g.call(KML, "Add_DoubleDouble", A=gv("S_S"), B=aget(g, "CarHalf", I))))))))
passed = g.branch(R(g.call(KML, "Less_DoubleDouble", A=gv("S_Dist"), B=R(g.call(KML, "Multiply_DoubleDouble", A=gv("StopBuffer"), B=-1.0)))))
nn = g.call(KML, "Add_IntInt", A=gv("S_Next"), B=1)
lastIdx = g.call(KML, "Add_IntInt", A=aget(g, "LaneStopFirst", gv("S_Lane")), B=aget(g, "LaneStopCount", gv("S_Lane")))
adv = g.set("S_Next", R(g.call(KML, "SelectInt", A=R(nn), B=-1, bPickA=R(g.call(KML, "Less_IntInt", A=R(nn), B=R(lastIdx))))))
green = g.call(KML, "Less_DoubleDouble", A=gv("S_Phase"), B=R(g.call(KML, "Divide_DoubleDouble", A=gv("AveGreen"), B=gv("Cycle"))))
red = g.branch(R(g.call(KML, "Not_PreBool", A=R(green))))
goy = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Less_DoubleDouble", A=gv("S_Phase"), B=0.5)),
                        B=R(g.call(KML, "Less_DoubleDouble", A=gv("S_Dist"),
                                   B=R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_V"), B=gv("S_V"))),
                                              B=R(g.call(KML, "Multiply_DoubleDouble", A=gv("Decel"), B=2.0)))))))))
brake = g.set("S_Target", R(g.call(KML, "FMin", A=gv("S_Target"), B=R(g.call(KML, "FMax", B=0.0, A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_Dist"), B=1.2)))))))
# move
mv1 = g.set("S_V", R(g.call(KML, "FInterpTo_Constant", Current=gv("S_V"), Target=gv("S_Target"), DeltaTime=DT,
                            InterpSpeed=R(g.call(KML, "SelectFloat", A=gv("Decel"), B=gv("Accel"),
                                                 bPickA=R(g.call(KML, "Less_DoubleDouble", A=gv("S_Target"), B=gv("S_V"))))))))
mv2 = g.set("S_S", R(g.call(KML, "Add_DoubleDouble", A=gv("S_S"), B=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_V"), B=DT)))))
wrap = g.branch(R(g.call(KML, "GreaterEqual_DoubleDouble", A=gv("S_S"), B=gv("S_Len"))))
w1 = g.set("S_S", R(g.call(KML, "Subtract_DoubleDouble", A=gv("S_S"), B=gv("S_Len"))))
w2 = g.set("S_Next", R(g.call(KML, "SelectInt", A=aget(g, "LaneStopFirst", gv("S_Lane")), B=-1,
                              bPickA=R(g.call(KML, "Greater_IntInt", A=aget(g, "LaneStopCount", gv("S_Lane")), B=0)))))
st1, st2, st3 = aset(g, "CarS", I, gv("S_S")), aset(g, "CarV", I, gv("S_V")), aset(g, "CarNext", I, gv("S_Next"))
g.exec_((entry, "then"), s1, s2, s3, s4, s5, s6, s7, s8, (has, "execute"))
g.exec_((has, "then"), s9, (passed, "execute"))
g.exec_((has, "else"), mv1)
g.exec_((passed, "then"), adv, mv1)
g.exec_((passed, "else"), (red, "execute"))
g.exec_((red, "then"), (goy, "execute"))
g.exec_((red, "else"), mv1)
g.exec_((goy, "then"), mv1)
g.exec_((goy, "else"), brake, mv1)
g.exec_(mv1, mv2, (wrap, "execute"))
g.exec_((wrap, "then"), w1, w2, st1)
g.exec_((wrap, "else"), st1)
g.exec_(st1, st2, st3)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ EventGraph
clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
CT = "FUNC BP_Traffic_C::CarTransform"
last = lambda: R(g.call(KML, "Subtract_IntInt", A=R(g.call(KAL, "Array_Length", TargetArray=R(g.get("CarLane"), "CarLane"))), B=1))
# BeginPlay: one instance per car (sedans get their paint colour as custom data)
bpl = g.event("ReceiveBeginPlay")
adds = [g.call(KAL, "Array_Add", TargetArray=R(g.get("Meshes"), "Meshes"), NewItem=R(g.get(nm), nm)) for nm, _m in TYPES]
loop = g.macro("ForLoop", FirstIndex=0, LastIndex=last())
i = (loop, "Index")
ism = lambda: aget(g, "Meshes", aget(g, "CarType", i))
add = g.call(ISM, "AddInstance", target=ism(), InstanceTransform=(g.key(CT, I=i), "T"), bWorldSpace="true")
setC = g.set("S_Idx", R(add))
setC2 = aset(g, "CarInst", i, R(g.get("S_Idx"), "S_Idx"))
col = g.call(KML, "BreakVector", InVec=aget(g, "CarColor", i))
cds = [g.call(ISM, "SetCustomDataValue", target=ism(), InstanceIndex=R(g.get("S_Idx"), "S_Idx"),
              CustomDataIndex=k, CustomDataValue=(col, c), bMarkRenderStateDirty="true") for k, c in enumerate(("X", "Y", "Z"))]
g.exec_(bpl, *adds, (loop, "execute"))
g.exec_((loop, "LoopBody"), add, setC, setC2, *cds)
# Tick: step + move every car
tick = g.event("ReceiveTick")
tl = g.macro("ForLoop", FirstIndex=0, LastIndex=last())
ti = (tl, "Index")
step = g.key("FUNC BP_Traffic_C::StepCar", I=ti, DT=(tick, "DeltaSeconds"))
upd = g.call(ISM, "UpdateInstanceTransform", target=aget(g, "Meshes", aget(g, "CarType", ti)), InstanceIndex=aget(g, "CarInst", ti),
             NewInstanceTransform=(g.key(CT, I=ti), "T"), bWorldSpace="true", bMarkRenderStateDirty="true", bTeleport="true")
g.exec_((tick, "then"), (tl, "execute"))
g.exec_((tl, "LoopBody"), step, upd)
g.flush()
ok = compile_bp(bp)
print("final", ok)
if ok[0]:
    EAL.save_asset(bp)
