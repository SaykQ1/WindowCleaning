"""G4: glass on the WHOLE tower, streamed around the gondola (server-authoritative).

BP_GlassManager (placed by 06_level, server only) keeps BP_GlassPanel actors alive only for the rows near the rope
rail (from WindowBelow under the rail to RowsAbove over it, rows = 270 cm). Panels are spawned replicated + always
relevant, so clients get them like placed ones. When a row leaves the window its panels are destroyed; touched panels
(CleanSum > 0) are saved first: CleanBytes go into one flat byte pool (slot k = bytes [k*n, (k+1)*n)), bCompleted into
SaveDone, both indexed through SaveIndex (PanelIndex per slot). A respawned panel gets its bytes back and runs
SyncFromServer (rebuilds Clean + the mask). Panel ids: PanelIndex = row * Cols * 4 + face * Cols + col;
SectionId = (row / 8) * 8 + face * 2 + half (8 floors x half a face = 24 panes per section).
"""
exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL, KAL = "KismetMathLibrary", "KismetSystemLibrary", "KismetArrayLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
PANEL, GSC = "BP_GlassPanel_C", "BP_CleaningGameState_C"
bp = f"{BPD}/BP_GlassManager"
ensure_bp(bp, unreal.Actor)
BS.set_property(bp, "bReplicates", "False")
for n, t, d, arr, ed in [
    ("FaceCenter", "FVector", "", True, True), ("FaceNormal", "FVector", "", True, True), ("FaceYaw", "float", "", True, True),
    ("Cols", "int", "6", False, True), ("Rows", "int", "704", False, True), ("BaseZ", "float", "550.0", False, True),
    ("PW", "float", "300.0", False, True), ("PH", "float", "250.0", False, True), ("Gap", "float", "20.0", False, True),
    ("WindowBelow", "float", "6200.0", False, True), ("RowsAbove", "int", "4", False, True), ("Margin", "int", "2", False, True),
    ("ActiveRows", "int", "", True, False), ("ActivePanels", "BP_GlassPanel", "", True, False),
    ("SaveIndex", "int", "", True, False), ("SaveDone", "bool", "", True, False), ("SavePool", "byte", "", True, False),
    ("CellsPerPanel", "int", "0", False, False),
    ("S_P", "BP_GlassPanel", "", False, False), ("S_Slot", "int", "0", False, False), ("S_Lo", "int", "0", False, False),
    ("S_Hi", "int", "0", False, False), ("S_Bytes", "byte", "", True, False), ("S_Rows", "int", "", True, False),
    ("S_Base", "int", "0", False, False)]:
    var(bp, n, t, d, array=arr, editable=ed)
print("vars", compile_bp(bp)[0])
gv = None


def aget(g, arr, idx):
    n = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
    g.link(R(g.get(arr), arr), (n, "Array"))
    g.link(idx, (n, "Dimension 1"))
    return (n, "Output")


def pm(g, member, ref):
    return (g.node("member_get", {"member": member, "class": PANEL}, {"self": ref}, "mg"), member)


I = lambda g, v: R(g.call(KML, "Conv_IntToDouble", InInt=v))

# ------------------------------------------------------------------ SpawnRow(Row)
func(bp, "SpawnRow", inputs=[("Row", "int")])
entry, _ = entry_result(bp, "SpawnRow")
g = G(bp, "SpawnRow")
gv = lambda n: R(g.get(n), n)
row = (entry, "Row")
lf = g.macro("ForLoop", FirstIndex=0, LastIndex=3)
lc = g.macro("ForLoop", FirstIndex=0, LastIndex=R(g.call(KML, "Subtract_IntInt", A=gv("Cols"), B=1)))
f, c = (lf, "Index"), (lc, "Index")
yaw = aget(g, "FaceYaw", f)
lat = g.call(KML, "MakeVector", X=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "DegSin", A=yaw)), B=-1.0)),
             Y=R(g.call(KML, "DegCos", A=yaw)), Z=0.0)
pitch_w = lambda: R(g.call(KML, "Add_DoubleDouble", A=gv("PW"), B=gv("Gap")))
off = g.call(KML, "Add_DoubleDouble",
             A=R(g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=I(g, gv("Cols")), B=pitch_w())), B=-0.5)),
                        B=R(g.call(KML, "Multiply_DoubleDouble", A=pitch_w(), B=0.5)))),
             B=R(g.call(KML, "Multiply_DoubleDouble", A=I(g, c), B=pitch_w())))
z = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Add_DoubleDouble", A=gv("BaseZ"), B=R(g.call(KML, "Multiply_DoubleDouble", A=gv("PH"), B=0.5)))),
           B=R(g.call(KML, "Multiply_DoubleDouble", A=I(g, row), B=R(g.call(KML, "Add_DoubleDouble", A=gv("PH"), B=gv("Gap"))))))
loc = g.call(KML, "Add_VectorVector",
             A=R(g.call(KML, "Add_VectorVector", A=aget(g, "FaceCenter", f), B=R(g.call(KML, "Multiply_VectorFloat", A=aget(g, "FaceNormal", f), B=4.0)))),
             B=R(g.call(KML, "Add_VectorVector", A=R(g.call(KML, "Multiply_VectorFloat", A=R(lat), B=R(off))),
                        B=R(g.call(KML, "MakeVector", X=0.0, Y=0.0, Z=R(z))))))
xf = g.call(KML, "MakeTransform", Location=R(loc), Rotation=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=0.0, Yaw=yaw)), Scale="(X=1.0,Y=1.0,Z=1.0)")
sp = g.spawn("SPAWN K2Node_SpawnActorFromClass|Spawn Actor from Class")
assert BS.set_node_pin_value(bp, "SpawnRow", sp, "Class", f"{BPD}/BP_GlassPanel.BP_GlassPanel_C"), "spawn class"
g.link(R(xf), (sp, "SpawnTransform"))
BS.set_node_pin_value(bp, "SpawnRow", sp, "CollisionHandlingOverride", "AlwaysSpawn")
sP = g.set("S_P", (sp, "ReturnValue"))
P = lambda: R(g.get("S_P"), "S_P")
pidx = g.call(KML, "Add_IntInt", A=R(g.call(KML, "Add_IntInt", A=R(g.call(KML, "Multiply_IntInt", A=row, B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4)))),
                                            B=R(g.call(KML, "Multiply_IntInt", A=f, B=gv("Cols"))))), B=c)
setI = g.node("member_set", {"member": "PanelIndex", "class": PANEL}, {"self": P(), "PanelIndex": R(pidx)}, "ms")
half = g.call(KML, "SelectInt", A=1, B=0, bPickA=R(g.call(KML, "GreaterEqual_IntInt", A=R(g.call(KML, "Multiply_IntInt", A=c, B=2)), B=gv("Cols"))))
sid = g.call(KML, "Add_IntInt", A=R(g.call(KML, "Multiply_IntInt", A=R(g.call(KML, "Divide_IntInt", A=row, B=8)), B=8)),
             B=R(g.call(KML, "Add_IntInt", A=R(g.call(KML, "Multiply_IntInt", A=f, B=2)), B=R(half))))
setS = g.node("member_set", {"member": "SectionId", "class": PANEL}, {"self": P(), "SectionId": R(sid)}, "ms")
addA = g.call(KAL, "Array_Add", TargetArray=R(g.get("ActivePanels"), "ActivePanels"), NewItem=P())
setN = g.set("CellsPerPanel", R(g.call(KAL, "Array_Length", TargetArray=pm(g, "CleanBytes", P()))))
sSlot = g.set("S_Slot", R(g.call(KAL, "Array_Find", TargetArray=R(g.get("SaveIndex"), "SaveIndex"),
                                  ItemToFind=pm(g, "PanelIndex", P()))))
saved = g.branch(R(g.call(KML, "GreaterEqual_IntInt", A=gv("S_Slot"), B=0)))
clr = g.call(KAL, "Array_Clear", TargetArray=R(g.get("S_Bytes"), "S_Bytes"))
sBase = g.set("S_Base", R(g.call(KML, "Multiply_IntInt", A=gv("S_Slot"), B=gv("CellsPerPanel"))))
lk = g.macro("ForLoop", FirstIndex=0, LastIndex=R(g.call(KML, "Subtract_IntInt", A=gv("CellsPerPanel"), B=1)))
addB = g.call(KAL, "Array_Add", TargetArray=R(g.get("S_Bytes"), "S_Bytes"),
              NewItem=aget(g, "SavePool", R(g.call(KML, "Add_IntInt", A=gv("S_Base"), B=(lk, "Index")))))
setB = g.node("member_set", {"member": "CleanBytes", "class": PANEL}, {"self": P(), "CleanBytes": R(g.get("S_Bytes"), "S_Bytes")}, "ms")
setD = g.node("member_set", {"member": "bCompleted", "class": PANEL}, {"self": P(), "bCompleted": aget(g, "SaveDone", gv("S_Slot"))}, "ms")
sync = g.call(PANEL, "SyncFromServer", target=P())
g.exec_((entry, "then"), (lf, "execute"))
g.exec_((lf, "LoopBody"), (lc, "execute"))
g.exec_((lc, "LoopBody"), (sp, "execute"))
g.exec_((sp, "then"), sP, setI, setS, addA, setN, sSlot, (saved, "execute"))
g.exec_((saved, "then"), clr, sBase, (lk, "execute"))
g.exec_((lk, "LoopBody"), addB)
g.exec_((lk, "Completed"), setB, setD, sync)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ DespawnRow(Row)
func(bp, "DespawnRow", inputs=[("Row", "int")])
entry, _ = entry_result(bp, "DespawnRow")
g = G(bp, "DespawnRow")
gv = lambda n: R(g.get(n), n)
loop = g.macro("ReverseForEachLoop")
g.link(R(g.get("ActivePanels"), "ActivePanels"), (loop, "Array"))
el = (loop, "Array Element")
valid = g.branch(R(g.call(KSL, "IsValid", Object=el)))
mine = g.branch(R(g.call(KML, "EqualEqual_IntInt", B=(entry, "Row"),
                         A=R(g.call(KML, "Divide_IntInt", A=pm(g, "PanelIndex", el), B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4)))))))
touched = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=pm(g, "CleanSum", el), B=0.0)))
sSlot = g.set("S_Slot", R(g.call(KAL, "Array_Find", TargetArray=R(g.get("SaveIndex"), "SaveIndex"), ItemToFind=pm(g, "PanelIndex", el))))
isnew = g.branch(R(g.call(KML, "Less_IntInt", A=gv("S_Slot"), B=0)))
addI = g.call(KAL, "Array_Add", TargetArray=R(g.get("SaveIndex"), "SaveIndex"), NewItem=pm(g, "PanelIndex", el))
newSlot = g.set("S_Slot", R(addI))
addD = g.call(KAL, "Array_Add", TargetArray=R(g.get("SaveDone"), "SaveDone"), NewItem="false")
grow = g.call(KAL, "Array_Resize", TargetArray=R(g.get("SavePool"), "SavePool"),
              Size=R(g.call(KML, "Multiply_IntInt", A=R(g.call(KAL, "Array_Length", TargetArray=R(g.get("SaveIndex"), "SaveIndex"))), B=gv("CellsPerPanel"))))
cpy = g.set("S_Bytes", pm(g, "CleanBytes", el))
sBase = g.set("S_Base", R(g.call(KML, "Multiply_IntInt", A=gv("S_Slot"), B=gv("CellsPerPanel"))))
lk = g.macro("ForLoop", FirstIndex=0, LastIndex=R(g.call(KML, "Subtract_IntInt", A=R(g.call(KAL, "Array_Length", TargetArray=R(g.get("S_Bytes"), "S_Bytes"))), B=1)))
put = g.call(KAL, "Array_Set", TargetArray=R(g.get("SavePool"), "SavePool"), Index=R(g.call(KML, "Add_IntInt", A=gv("S_Base"), B=(lk, "Index"))),
             Item=aget(g, "S_Bytes", (lk, "Index")), bSizeToFit="false")
setD = g.call(KAL, "Array_Set", TargetArray=R(g.get("SaveDone"), "SaveDone"), Index=gv("S_Slot"), Item=pm(g, "bCompleted", el), bSizeToFit="false")
kill = g.call("Actor", "K2_DestroyActor", target=el)
rem = g.call(KAL, "Array_Remove", TargetArray=R(g.get("ActivePanels"), "ActivePanels"), IndexToRemove=(loop, "Array Index"))
g.exec_((entry, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (valid, "execute"))
g.exec_((valid, "then"), (mine, "execute"))
g.exec_((valid, "else"), rem)
g.exec_((mine, "then"), (touched, "execute"))
g.exec_((touched, "then"), sSlot, (isnew, "execute"))
g.exec_((isnew, "then"), addI, newSlot, addD, grow, cpy)
g.exec_((isnew, "else"), cpy)
g.exec_(cpy, sBase, (lk, "execute"))
g.exec_((lk, "LoopBody"), put)
g.exec_((lk, "Completed"), setD, kill)
g.exec_((touched, "else"), kill)
g.exec_(kill, rem)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ UpdateWindow (server)
func(bp, "UpdateWindow")
entry, _ = entry_result(bp, "UpdateWindow")
g = G(bp, "UpdateWindow")
gv = lambda n: R(g.get(n), n)
rail = g.call("GameplayStatics", "GetActorOfClass", ActorClass=f"{BPD}/BP_RoofRail.BP_RoofRail_C")
ok = g.branch(R(g.call(KSL, "IsValid", Object=R(rail))))
rz = g.call(KML, "BreakVector", InVec=R(g.call("Actor", "K2_GetActorLocation", target=R(rail))))
pitch = lambda: R(g.call(KML, "Add_DoubleDouble", A=gv("PH"), B=gv("Gap")))
maxr = lambda: R(g.call(KML, "Subtract_IntInt", A=gv("Rows"), B=1))
rowof = lambda zexpr: R(g.call(KML, "FFloor", A=R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Subtract_DoubleDouble", A=zexpr, B=gv("BaseZ"))), B=pitch()))))
sLo = g.set("S_Lo", R(g.call(KML, "Clamp", Min=0, Max=maxr(), Value=R(g.call(KML, "Subtract_IntInt", B=1,
                         A=rowof(R(g.call(KML, "Subtract_DoubleDouble", A=(rz, "Z"), B=gv("WindowBelow")))))))))
sHi = g.set("S_Hi", R(g.call(KML, "Clamp", Min=0, Max=maxr(), Value=R(g.call(KML, "Add_IntInt", A=rowof((rz, "Z")), B=gv("RowsAbove"))))))
cp = g.set("S_Rows", R(g.get("ActiveRows"), "ActiveRows"))
lr = g.macro("ForEachLoop")
g.link(R(g.get("S_Rows"), "S_Rows"), (lr, "Array"))
r_ = (lr, "Array Element")
outside = g.branch(R(g.call(KML, "BooleanOR",
                            A=R(g.call(KML, "Less_IntInt", A=r_, B=R(g.call(KML, "Subtract_IntInt", A=gv("S_Lo"), B=gv("Margin"))))),
                            B=R(g.call(KML, "Greater_IntInt", A=r_, B=R(g.call(KML, "Add_IntInt", A=gv("S_Hi"), B=gv("Margin"))))))))
des = g.key("FUNC BP_GlassManager_C::DespawnRow", Row=r_)
remr = g.call(KAL, "Array_RemoveItem", TargetArray=R(g.get("ActiveRows"), "ActiveRows"), Item=r_)
ln = g.macro("ForLoop", FirstIndex=gv("S_Lo"), LastIndex=gv("S_Hi"))
n_ = (ln, "Index")
missing = g.branch(R(g.call(KML, "Not_PreBool", A=R(g.call(KAL, "Array_Contains", TargetArray=R(g.get("ActiveRows"), "ActiveRows"), ItemToFind=n_)))))
spr = g.key("FUNC BP_GlassManager_C::SpawnRow", Row=n_)
addr = g.call(KAL, "Array_Add", TargetArray=R(g.get("ActiveRows"), "ActiveRows"), NewItem=n_)
g.exec_((entry, "then"), rail, (ok, "execute"))
g.exec_((ok, "then"), sLo, sHi, cp, (lr, "execute"))
g.exec_((lr, "LoopBody"), (outside, "execute"))
g.exec_((outside, "then"), des, remr)
g.exec_((lr, "Completed"), (ln, "execute"))
g.exec_((ln, "LoopBody"), (missing, "execute"))
g.exec_((missing, "then"), spr, addr)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ EventGraph: server only, every 0.5 s; publish the total glass area
clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
gv = lambda n: R(g.get(n), n)
bpl = g.event("ReceiveBeginPlay")
auth = g.branch(R(g.call("Actor", "HasAuthority")))
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
area = g.call(KML, "Divide_DoubleDouble", B=10000.0,
              A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("PW"), B=gv("PH"))),
                         B=I(g, R(g.call(KML, "Multiply_IntInt", A=gv("Rows"), B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4))))))))
setA = g.node("member_set", {"member": "TotalGlassM2", "class": GSC}, {"self": (gsc, "AsBP Cleaning Game State"), "TotalGlassM2": R(area)}, "ms")
upd = g.key("FUNC BP_GlassManager_C::UpdateWindow")
tmr = g.call(KSL, "K2_SetTimerDelegate", Time=0.5, bLooping="true")
tick = g.node("custom_event", {"name": "WindowTick"}, {}, "ce")
g.link((tick, "OutputDelegate"), (tmr, "Delegate"))
g.exec_(bpl, (auth, "execute"))
g.exec_((auth, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), setA, upd, tmr)
g.exec_((gsc, "CastFailed"), upd)
g.exec_(tick, g.key("FUNC BP_GlassManager_C::UpdateWindow"))
g.flush()
ok = compile_bp(bp)
print("final", ok)
if ok[0]:
    EAL.save_asset(bp)
