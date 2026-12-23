"""G4: glass on the WHOLE tower, streamed around the gondola (server-authoritative).

BP_GlassManager (placed by 06_level, server only) keeps BP_GlassPanel actors alive only for the rows near the rope
rail (from WindowBelow under the rail to RowsAbove over it, rows = 270 cm). Panels are spawned replicated + always
relevant, so clients get them like placed ones. When a row leaves the window its panels are destroyed; touched panels
(CleanSum > 0) are saved first: CleanBytes go into one flat byte pool (slot k = bytes [k*n, (k+1)*n)), bCompleted into
SaveDone, both indexed through SaveIndex (PanelIndex per slot). A respawned panel gets its bytes back and runs
SyncFromServer (rebuilds Clean + the mask). Panel ids: PanelIndex = row * Cols * 4 + face * Cols + col;
SectionId = (row / 8) * 8 + face * 2 + half (8 floors x half a face = 24 panes per section).

Zones (the Grand Opening goal, docs/roadmap.md Phase 1; data: DT_Zones from 00_zone_data.py). The manager also keeps
the zone progress, because it already owns every pane's lifetime: twice a second the server counts panes that just
became bCompleted (PaneDone[PanelIndex] remembers them, so a pane streamed out and back is not counted twice) into
ZoneDone[zone]; a zone with ZoneNeed windows done pays its bonus, posts a team notice and unlocks the next one.
Rows above the zone being worked are not spawned at all, and the gondola's MaxOffset is held at that zone's top, so
nobody can ride or clean past a locked zone. What the HUD and the clients need is published on the GameState
(replicated): GoalZone / GoalZones / GoalDone / GoalNeed / GoalTotal / LiftCap; every machine copies LiftCap onto its
own gondola (ApplyCap), the server for the real lift and the clients for their prediction.

Saving (roadmap Phase 1.6; host only, slot `SaveSlot`, class BP_TowerSave). SaveGame stashes the live panes into the
pool, then writes the team state (money, cleaned area, lift level, section + zone progress, PaneDone, the cleaned-pane
pool) and every player's tool / upgrade levels by player name (kept current by RestorePlayers). It runs every 60 s, right
after a zone is finished and when the host's game ends. LoadGame runs once at BeginPlay after LoadZones; zone counts are recounted from PaneDone,
so editing DT_Zones does not break a save. RestorePlayers gives each player their saved loadout when they appear.
`ke * WipeSave` in the console deletes the save (start over) and stops saving for this session.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL, KAL = "KismetMathLibrary", "KismetSystemLibrary", "KismetArrayLibrary"
BPD = "/Game/WindowCleaning/Blueprints"
PANEL, GSC = "BP_GlassPanel_C", "BP_CleaningGameState_C"
GDC = "BP_Gondola_C"
DT_ZONES = "/Game/WindowCleaning/Data/DT_Zones.DT_Zones"
assert EAL.does_asset_exist("/Game/WindowCleaning/Data/DT_Zones"), "DT_Zones missing (run 00_zone_data first)"
# zone goal state on the GameState: written by the manager on the server, replicated, read by HUDs and client gondolas
gs = f"{BPD}/BP_CleaningGameState"
for _n, _t, _d in [("GoalZone", "int", "0"),      # zone being worked, 0-based; == GoalZones when the whole tower is done
                   ("GoalZones", "int", "0"),     # number of zones (0 = no zone table: nothing is locked)
                   ("GoalDone", "int", "0"), ("GoalNeed", "int", "0"), ("GoalTotal", "int", "0"),   # windows of that zone
                   ("LiftCap", "float", "0.0"),   # highest gondola offset allowed right now, cm (0 = not set)
                   ("LitZ", "float", "0.0"),      # world Z below which the tower's floors are lit (top of the finished zones)
                   ("NoteTitle", "FString", ""), ("NoteText", "FString", ""),   # last story note (owner / finale), HUD card
                   ("NoteSerial", "int", "0"),    # bumped per note: HUDs show the card when it changes
                   ("FoundTotal", "int", "0"),    # mystery windows in DT_Mystery (finds log, roadmap 3.4)
                   ("NoteKind", "int", "0"),      # last note card: 0 zone finished, 1 mystery found, 2 the opening (HUD sound)
                   ("OpenedAt", "float", "0.0")]: # the Grand Opening: 0 not yet, server time it happened, -1 in an earlier session (BP_Ceremony)
    var(gs, _n, _t, _d)
var(gs, "FoundList", "int", "", array=True)        # found mystery rows (DT_Mystery order), saved + replicated
for _n, _t, _d in []:
    var(gs, _n, _t, _d)
compile_bp(gs)
for _n in ("GoalZone", "GoalZones", "GoalDone", "GoalNeed", "GoalTotal", "LiftCap", "LitZ", "NoteTitle", "NoteText", "NoteSerial",
           "FoundTotal", "FoundList", "NoteKind", "OpenedAt"):
    unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gs), _n, unreal.BlueprintVariableReplication.REPLICATED)
_ok = compile_bp(gs)
print("gamestate goal vars", _ok)
if _ok[0]:
    EAL.save_asset(gs)
# save file layout: team state on the GameState (GS_SAVE) and on the manager (MG_SAVE), same names in BP_TowerSave
SAVE, SVC, PSC = f"{BPD}/BP_TowerSave", "BP_TowerSave_C", "BP_CleanerPlayerState_C"
GS_SAVE = [("Money", "float", False), ("TotalCleanedM2", "float", False), ("LiftLvl", "int", False),
           ("PaidSections", "int", True), ("SectionDone", "int", True), ("FoundList", "int", True)]
MG_SAVE = [("CurZone", "int", False), ("bOpened", "bool", False), ("PaneDone", "bool", True), ("SaveIndex", "int", True), ("SaveDone", "bool", True),
           ("SavePool", "byte", True),
           # per player, by name: tool + Trolley / Winch / Push levels (BP_CleanerPlayerState)
           ("PNames", "FString", True), ("PTool", "int", True), ("PTrolley", "int", True), ("PWinch", "int", True), ("PPush", "int", True)]
ensure_bp(SAVE, unreal.SaveGame)
for _n, _t, _arr in GS_SAVE + MG_SAVE:
    var(SAVE, _n, _t, "", array=_arr)
_ok = compile_bp(SAVE)
print("save class", _ok)
if _ok[0]:
    EAL.save_asset(SAVE)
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
    ("S_Base", "int", "0", False, False),
    # zones: per zone (index = order in DT_Zones) last pane row, windows needed / in total, bonus, note, windows done
    ("ZoneLast", "int", "", True, False), ("ZoneNeed", "int", "", True, False), ("ZoneTotal", "int", "", True, False),
    ("ZoneBonus", "float", "", True, False), ("ZoneNote", "FString", "", True, False), ("ZoneDone", "int", "", True, False),
    ("PaneDone", "bool", "", True, False),       # per PanelIndex: already counted into its zone
    ("CurZone", "int", "0", False, False),       # first unfinished zone (== number of zones when all are done)
    ("HiCap", "int", "1000000", False, False),   # highest pane row that may exist right now (top of CurZone)
    ("Gondola", "BP_Gondola", "", False, False), ("GondolaMax", "float", "0.0", False, False),   # the level's own lift limit
    ("S_First", "int", "0", False, False), ("S_Last", "int", "0", False, False), ("S_Total", "int", "0", False, False),
    ("S_Zone", "int", "0", False, False), ("S_I", "int", "0", False, False), ("S_Changed", "bool", "false", False, False),
    ("NagAt", "float", "-100.0", False, False),    # game time of the last "gondola is locked" notice
    ("MysPanel", "int", "", True, False), ("MysTitle", "FString", "", True, False),   # DT_Mystery rows (finds log)
    ("FinaleText", "FString", "On the roof the party is laid out exactly as it was ten years ago. The blue ribbon is "
     "waiting, and so is Victor Lund. \"Every window shines,\" he says. June cuts the ribbon. Skyline Tower is open.",
     False, True),                                 # story finale card (docs/story.md, AI pending review)
    # saving
    ("SaveSlot", "FString", "Tower", False, True), ("SaveObj", "BP_TowerSave", "", False, False),
    ("SaveAt", "float", "0.0", False, False),      # game time of the last save (autosave every 60 s)
    ("bNoSave", "bool", "false", False, False),    # WipeSave was called: do not write a new save this session
    ("bOpened", "bool", "false", False, False),    # the Grand Opening has happened (saved)
    ("PNames", "FString", "", True, False), ("PTool", "int", "", True, False), ("PTrolley", "int", "", True, False),
    ("PWinch", "int", "", True, False), ("PPush", "int", "", True, False),
    ("Restored", "FString", "", True, False),      # players who already got their saved loadout this session
    ("S_Name", "FString", "", False, False), ("S_K", "int", "0", False, False), ("S_PS", "BP_CleanerPlayerState", "", False, False),
    ("SyncQueue", "BP_GlassPanel", "", True, False),   # restored panes waiting for SyncFromServer (PopSync, per frame)
    ("SyncPerFrame", "int", "1", False, True)]:   # 1: a pane rebuild costs ~7.5 ms (2.2 measurement)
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
# the mask / grid rebuild (SyncFromServer, thousands of Blueprint loop steps per pane) is queued and done a few panes
# per frame (PopSync): restoring a whole cleaned row in one go tripped the 1,000,000-iteration runaway-loop guard
sync = g.call(KAL, "Array_Add", TargetArray=R(g.get("SyncQueue"), "SyncQueue"), NewItem=P())
g.exec_((entry, "then"), (lf, "execute"))
g.exec_((lf, "LoopBody"), (lc, "execute"))
g.exec_((lc, "LoopBody"), (sp, "execute"))
amy = g.call(PANEL, "ApplyMystery", target=P())          # the index is set after the spawn: drawing now (3.3)
g.exec_((sp, "then"), sP, setI, amy, setS, addA, setN, sSlot, (saved, "execute"))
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
# ... and never above the zone being worked (HiCap): locked glass does not exist yet
sHi = g.set("S_Hi", R(g.call(KML, "Clamp", Min=0, Max=R(g.call(KML, "Min", A=maxr(), B=gv("HiCap"))),
                             Value=R(g.call(KML, "Add_IntInt", A=rowof((rz, "Z")), B=gv("RowsAbove"))))))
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

# ------------------------------------------------------------------ PopSync (server, every frame): rebuild queued restored panes
func(bp, "PopSync")
entry, _ = entry_result(bp, "PopSync")
g = G(bp, "PopSync")
gv = lambda n: R(g.get(n), n)
loop = g.macro("ForLoop", FirstIndex=1, LastIndex=gv("SyncPerFrame"))
has = g.branch(R(g.call(KML, "Greater_IntInt", A=R(g.call(KAL, "Array_Length", TargetArray=R(g.get("SyncQueue"), "SyncQueue"))), B=0)))
sP = g.set("S_P", aget(g, "SyncQueue", R(g.call(KML, "Add_IntInt", A=0, B=0))))   # aget needs a pin, not a literal
rm = g.call(KAL, "Array_Remove", TargetArray=R(g.get("SyncQueue"), "SyncQueue"), IndexToRemove=0)
ok = g.branch(R(g.call(KSL, "IsValid", Object=gv("S_P"))))
sync = g.call(PANEL, "SyncFromServer", target=gv("S_P"))
g.exec_((entry, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (has, "execute"))
g.exec_((has, "then"), sP, rm, (ok, "execute"))
g.exec_((ok, "then"), sync)
g.flush()
compile_bp(bp)

# ================================================================== zones (Grand Opening)
gsm = lambda g, gsr, m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
alen = lambda g, arr: R(g.call(KAL, "Array_Length", TargetArray=R(g.get(arr), arr)))


def aset(g, arr, idx, item):
    return g.call(KAL, "Array_Set", TargetArray=R(g.get(arr), arr), Index=idx, Item=item, bSizeToFit="false")


def gs_cast(g):
    c = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
    return c, (c, "AsBP Cleaning Game State")


# ------------------------------------------------------------------ EnsureGondola: cache the level's gondola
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

# ------------------------------------------------------------------ LoadZones (server): DT_Zones -> the Zone* arrays
# Row order = zone order from the street. first..last pane row per zone; the table's last row always runs to the
# roof; rows that start above the roof (shortened test towers) are dropped.
func(bp, "LoadZones")
entry, _ = entry_result(bp, "LoadZones")
g = G(bp, "LoadZones")
gv = lambda n: R(g.get(n), n)
clears = [g.call(KAL, "Array_Clear", TargetArray=R(g.get(a_), a_)) for a_ in ("ZoneLast", "ZoneNeed", "ZoneTotal", "ZoneBonus", "ZoneNote", "ZoneDone")]
s0 = g.set("S_First", 0)
names = g.call("DataTableFunctionLibrary", "GetDataTableRowNames", Table=DT_ZONES)
loop = g.macro("ForEachLoop")
g.link((names, "OutRowNames"), (loop, "Array"))
row, f = dt_row(g, DT_ZONES, (loop, "Array Element"))
top = lambda: R(g.call(KML, "Subtract_IntInt", A=gv("Rows"), B=1))
fits = g.branch(R(g.call(KML, "LessEqual_IntInt", A=gv("S_First"), B=top())))
islast = g.call(KML, "EqualEqual_IntInt", A=(loop, "Array Index"),
                B=R(g.call(KML, "Subtract_IntInt", A=R(g.call(KAL, "Array_Length", TargetArray=(names, "OutRowNames"))), B=1)))
byfloors = g.call(KML, "Min", A=top(), B=R(g.call(KML, "Subtract_IntInt", B=1, A=R(g.call(KML, "Add_IntInt", A=gv("S_First"),
                                                                                  B=R(g.call(KML, "Max", A=(row, f["Floors"]), B=1)))))))
sLast = g.set("S_Last", R(g.call(KML, "SelectInt", A=top(), B=R(byfloors), bPickA=R(islast))))
sTot = g.set("S_Total", R(g.call(KML, "Multiply_IntInt", A=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4)),
                                 B=R(g.call(KML, "Add_IntInt", B=1, A=R(g.call(KML, "Subtract_IntInt", A=gv("S_Last"), B=gv("S_First"))))))))
need = g.call(KML, "Clamp", Min=1, Max=gv("S_Total"),
              Value=R(g.call(KML, "FCeil", A=R(g.call(KML, "Multiply_DoubleDouble", A=(row, f["Share"]), B=I(g, gv("S_Total")))))))
adds = [g.call(KAL, "Array_Add", TargetArray=R(g.get("ZoneLast"), "ZoneLast"), NewItem=gv("S_Last")),
        g.call(KAL, "Array_Add", TargetArray=R(g.get("ZoneTotal"), "ZoneTotal"), NewItem=gv("S_Total")),
        g.call(KAL, "Array_Add", TargetArray=R(g.get("ZoneNeed"), "ZoneNeed"), NewItem=R(need)),
        g.call(KAL, "Array_Add", TargetArray=R(g.get("ZoneBonus"), "ZoneBonus"), NewItem=(row, f["Bonus"])),
        g.call(KAL, "Array_Add", TargetArray=R(g.get("ZoneNote"), "ZoneNote"), NewItem=(row, f["Note"])),
        g.call(KAL, "Array_Add", TargetArray=R(g.get("ZoneDone"), "ZoneDone"), NewItem=0)]
sNext = g.set("S_First", R(g.call(KML, "Add_IntInt", A=gv("S_Last"), B=1)))
g.exec_((entry, "then"), *clears, s0, names, (loop, "execute"))
g.exec_((loop, "LoopBody"), (row, "execute"))
g.exec_((row, "then"), (fits, "execute"))
g.exec_((fits, "then"), sLast, sTot, *adds, sNext)
g.flush()

# ------------------------------------------------------------------ ZoneOfRow(Row) -> Zone
func(bp, "ZoneOfRow", inputs=[("Row", "int")], outputs=[("Zone", "int")])
entry, result = entry_result(bp, "ZoneOfRow")
g = G(bp, "ZoneOfRow")
gv = lambda n: R(g.get(n), n)
s0 = g.set("S_Zone", -1)
loop = g.macro("ForEachLoop")
g.link(R(g.get("ZoneLast"), "ZoneLast"), (loop, "Array"))
hit = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Less_IntInt", A=gv("S_Zone"), B=0)),
                        B=R(g.call(KML, "LessEqual_IntInt", A=(entry, "Row"), B=(loop, "Array Element"))))))
sz = g.set("S_Zone", (loop, "Array Index"))
g.exec_((entry, "then"), s0, (loop, "execute"))
g.exec_((loop, "LoopBody"), (hit, "execute"))
g.exec_((hit, "then"), sz)
g.exec_((loop, "Completed"), (result, "execute"))
g.link(R(g.call(KML, "SelectInt", A=R(g.call(KML, "Subtract_IntInt", A=alen(g, "ZoneLast"), B=1)), B=gv("S_Zone"),
                bPickA=R(g.call(KML, "Less_IntInt", A=gv("S_Zone"), B=0)))), (result, "Zone"))
g.flush()

# ------------------------------------------------------------------ Publish (server): goal state -> GameState, HiCap
func(bp, "Publish")
entry, _ = entry_result(bp, "Publish")
g = G(bp, "Publish")
gv = lambda n: R(g.get(n), n)
gsc, gsr = gs_cast(g)
num = lambda: alen(g, "ZoneLast")
has = g.branch(R(g.call(KML, "Greater_IntInt", A=num(), B=0)))
alldone = lambda: R(g.call(KML, "GreaterEqual_IntInt", A=gv("CurZone"), B=num()))
zi = lambda: R(g.call(KML, "Clamp", Value=gv("CurZone"), Min=0, Max=R(g.call(KML, "Subtract_IntInt", A=num(), B=1))))
ztop = g.call(KML, "Add_DoubleDouble", A=gv("BaseZ"),
              B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Add_DoubleDouble", A=gv("PH"), B=gv("Gap"))),
                         B=I(g, R(g.call(KML, "Add_IntInt", A=aget(g, "ZoneLast", zi()), B=1))))))
cap = g.call(KML, "SelectFloat", A=gv("GondolaMax"), B=R(g.call(KML, "FMin", A=gv("GondolaMax"), B=R(ztop))), bPickA=alldone())
sHiCap = g.set("HiCap", R(g.call(KML, "SelectInt", A=1000000, B=aget(g, "ZoneLast", zi()), bPickA=alldone())))
gset = lambda m, v: g.node("member_set", {"member": m, "class": GSC}, {"self": gsr, m: v}, "ms")
# lit floors: up to the top of the last finished zone (nothing at the start, everything when the tower is done)
zp = lambda: R(g.call(KML, "Clamp", Value=R(g.call(KML, "Subtract_IntInt", A=gv("CurZone"), B=1)), Min=0, Max=R(g.call(KML, "Subtract_IntInt", A=num(), B=1))))
ptop = g.call(KML, "Add_DoubleDouble", A=gv("BaseZ"),
              B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Add_DoubleDouble", A=gv("PH"), B=gv("Gap"))),
                         B=I(g, R(g.call(KML, "Add_IntInt", A=aget(g, "ZoneLast", zp()), B=1))))))
litz = g.call(KML, "SelectFloat", A=0.0, bPickA=R(g.call(KML, "LessEqual_IntInt", A=gv("CurZone"), B=0)),
              B=R(g.call(KML, "SelectFloat", A=100000000.0, B=R(ptop), bPickA=alldone())))
sets = [gset("GoalZones", num()), gset("GoalZone", gv("CurZone")), gset("GoalDone", aget(g, "ZoneDone", zi())),
        gset("GoalNeed", aget(g, "ZoneNeed", zi())), gset("GoalTotal", aget(g, "ZoneTotal", zi())), gset("LiftCap", R(cap)),
        gset("LitZ", R(litz))]
g.exec_((entry, "then"), (has, "execute"))
g.exec_((has, "then"), sHiCap, (gsc, "execute"))
g.exec_((gsc, "then"), *sets)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ Advance (server): finished zones pay + unlock
func(bp, "Advance")
entry, _ = entry_result(bp, "Advance")
g = G(bp, "Advance")
gv = lambda n: R(g.get(n), n)
gsc, gsr = gs_cast(g)
SL = "KismetStringLibrary"
loop = g.macro("ForLoop", FirstIndex=0, LastIndex=R(g.call(KML, "Subtract_IntInt", A=alen(g, "ZoneLast"), B=1)))
i = (loop, "Index")
done = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "EqualEqual_IntInt", A=i, B=gv("CurZone"))),
                         B=R(g.call(KML, "GreaterEqual_IntInt", A=aget(g, "ZoneDone", i), B=aget(g, "ZoneNeed", i))))))
gset = lambda m, v: g.node("member_set", {"member": m, "class": GSC}, {"self": gsr, m: v}, "ms")
pay = gset("Money", R(g.call(KML, "Add_DoubleDouble", A=gsm(g, gsr, "Money"), B=aget(g, "ZoneBonus", i))))
cat = lambda a_, b_: R(g.call(SL, "Concat_StrStr", A=a_, B=b_))
zn = R(g.call(SL, "Conv_IntToString", InInt=R(g.call(KML, "Add_IntInt", A=i, B=1))))
text = cat(cat(cat(cat("Zone ", zn), " is clean!  Team bonus +$"),
               R(g.call(SL, "Conv_IntToString", InInt=R(g.call(KML, "Round", A=aget(g, "ZoneBonus", i)))))),
           "   The gondola can go higher now.")   # play-through: players did not know what to do next
islastz = g.call(KML, "EqualEqual_IntInt", A=i, B=R(g.call(KML, "Subtract_IntInt", A=alen(g, "ZoneLast"), B=1)))
text = R(g.call(KML, "SelectString", bPickA=R(islastz), B=text,
                A=cat("The whole tower is clean!  Ride to the roof: the Grand Opening is waiting.  Team bonus +$",
                      R(g.call(SL, "Conv_IntToString", InInt=R(g.call(KML, "Round", A=aget(g, "ZoneBonus", i))))))))
msg = gset("LastNotice", text)
bump = gset("NoticeSerial", R(g.call(KML, "Add_IntInt", A=gsm(g, gsr, "NoticeSerial"), B=1)))
# the owner's note for this zone goes to a card on every HUD (only when the zone has one)
hasnote = g.branch(R(g.call(KML, "Greater_IntInt", A=R(g.call(SL, "Len", S=aget(g, "ZoneNote", i))), B=0)))
nT = gset("NoteTitle", cat(cat("A note from the owner  -  zone ", zn), " clean"))
nX = gset("NoteText", aget(g, "ZoneNote", i))
nK = gset("NoteKind", 0)
nS = gset("NoteSerial", R(g.call(KML, "Add_IntInt", A=gsm(g, gsr, "NoteSerial"), B=1)))
nxt = g.set("CurZone", R(g.call(KML, "Add_IntInt", A=gv("CurZone"), B=1)))
savesoon = g.set("SaveAt", -1000.0)     # a finished zone is saved on the next tick
pub = g.key("FUNC BP_GlassManager_C::Publish")
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (done, "execute"))
g.exec_((done, "then"), pay, msg, bump, (hasnote, "execute"))
g.exec_((hasnote, "then"), nT, nX, nK, nS, nxt)
g.exec_((hasnote, "else"), nxt)
g.exec_(nxt, savesoon)
g.exec_((loop, "Completed"), pub)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ finds log (roadmap 3.4, server)
# LoadMystery: DT_Mystery -> MysPanel / MysTitle, GameState.FoundTotal. CheckFind(Pane): a finished pane that is a
# mystery window and not found yet joins GameState.FoundList (replicated, saved) and shows on every HUD's note card.
DT_MYSTERY = "/Game/WindowCleaning/Data/DT_Mystery.DT_Mystery"
func(bp, "LoadMystery")
entry, _ = entry_result(bp, "LoadMystery")
g = G(bp, "LoadMystery")
gsc, gsr = gs_cast(g)
clears = [g.call(KAL, "Array_Clear", TargetArray=R(g.get(a_), a_)) for a_ in ("MysPanel", "MysTitle")]
names = g.call("DataTableFunctionLibrary", "GetDataTableRowNames", Table=DT_MYSTERY)
loop = g.macro("ForEachLoop")
g.link((names, "OutRowNames"), (loop, "Array"))
row, f = dt_row(g, DT_MYSTERY, (loop, "Array Element"))
adds = [g.call(KAL, "Array_Add", TargetArray=R(g.get("MysPanel"), "MysPanel"), NewItem=(row, f["PanelIndex"])),
        g.call(KAL, "Array_Add", TargetArray=R(g.get("MysTitle"), "MysTitle"), NewItem=(row, f["Title"]))]
stot = g.node("member_set", {"member": "FoundTotal", "class": GSC}, {"self": gsr, "FoundTotal": alen(g, "MysPanel")}, "ms")
g.exec_((entry, "then"), *clears, names, (loop, "execute"))
g.exec_((loop, "LoopBody"), (row, "execute"))
g.exec_((row, "then"), *adds)
g.exec_((loop, "Completed"), (gsc, "execute"))
g.exec_((gsc, "then"), stot)
g.flush()
compile_bp(bp)

func(bp, "CheckFind", inputs=[("Pane", "int")])
entry, _ = entry_result(bp, "CheckFind")
g = G(bp, "CheckFind")
gsc, gsr = gs_cast(g)
SL = "KismetStringLibrary"
idx = g.call(KAL, "Array_Find", TargetArray=R(g.get("MysPanel"), "MysPanel"), ItemToFind=(entry, "Pane"))
flist = lambda: (g.node("member_get", {"member": "FoundList", "class": GSC}, {"self": gsr}, "mg"), "FoundList")
isnew = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_IntInt", A=(idx, "ReturnValue"), B=0)),
                          B=R(g.call(KML, "Not_PreBool", A=R(g.call(KAL, "Array_Contains", TargetArray=flist(), ItemToFind=(idx, "ReturnValue"))))))))
addf = g.call(KAL, "Array_Add", TargetArray=flist(), NewItem=(idx, "ReturnValue"))
# re-set the array on the GameState so it replicates even if the in-place add is not seen as a change
resend = g.node("member_set", {"member": "FoundList", "class": GSC}, {"self": gsr, "FoundList": flist()}, "ms")
cnt = R(g.call(SL, "Conv_IntToString", InInt=R(g.call(KAL, "Array_Length", TargetArray=flist()))))
tot = R(g.call(SL, "Conv_IntToString", InInt=alen(g, "MysPanel")))
cat = lambda a_, b_: R(g.call(SL, "Concat_StrStr", A=a_, B=b_))
gset = lambda m, v: g.node("member_set", {"member": m, "class": GSC}, {"self": gsr, m: v}, "ms")
nT = gset("NoteTitle", cat(cat(cat("Found on the inside of the glass  -  ", cnt), " / "), tot))
nX = gset("NoteText", cat(aget(g, "MysTitle", (idx, "ReturnValue")), "  (someone wrote this from inside the sealed tower)"))
nS = gset("NoteSerial", R(g.call(KML, "Add_IntInt", A=gsm(g, gsr, "NoteSerial"), B=1)))
soon = g.set("SaveAt", -1000.0)
nK = gset("NoteKind", 1)
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (isnew, "execute"))
g.exec_((isnew, "then"), addf, resend, nT, nX, nK, nS, soon)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ CountDone (server, 2 Hz): newly finished panes
func(bp, "CountDone")
entry, _ = entry_result(bp, "CountDone")
g = G(bp, "CountDone")
gv = lambda n: R(g.get(n), n)
any_ = g.branch(R(g.call(KML, "Greater_IntInt", A=alen(g, "ZoneLast"), B=0)))
sC = g.set("S_Changed", "false")
loop = g.macro("ForEachLoop")
g.link(R(g.get("ActivePanels"), "ActivePanels"), (loop, "Array"))
el = (loop, "Array Element")
valid = g.branch(R(g.call(KSL, "IsValid", Object=el)))
fresh = g.branch(R(g.call(KML, "BooleanAND", A=pm(g, "bCompleted", el),
                          B=R(g.call(KML, "Not_PreBool", A=aget(g, "PaneDone", pm(g, "PanelIndex", el)))))))
mark = aset(g, "PaneDone", pm(g, "PanelIndex", el), "true")
zr = g.key("FUNC BP_GlassManager_C::ZoneOfRow",
           Row=R(g.call(KML, "Divide_IntInt", A=pm(g, "PanelIndex", el), B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4)))))
sI = g.set("S_I", (zr, "Zone"))
inc = aset(g, "ZoneDone", gv("S_I"), R(g.call(KML, "Add_IntInt", A=aget(g, "ZoneDone", gv("S_I")), B=1)))
ch = g.set("S_Changed", "true")
after = g.branch(gv("S_Changed"))
adv = g.key("FUNC BP_GlassManager_C::Advance")
g.exec_((entry, "then"), (any_, "execute"))
g.exec_((any_, "then"), sC, (loop, "execute"))
g.exec_((loop, "LoopBody"), (valid, "execute"))
g.exec_((valid, "then"), (fresh, "execute"))
find = g.key("FUNC BP_GlassManager_C::CheckFind", Pane=pm(g, "PanelIndex", el))
g.exec_((fresh, "then"), mark, find, zr, sI, inc, ch)
g.exec_((loop, "Completed"), (after, "execute"))
g.exec_((after, "then"), adv)
g.flush()

# ------------------------------------------------------------------ NagLocked (server, 2 Hz): someone holds UP at the cap
# Team notice "The gondola is locked ...: N more windows" while the lift is held up against a locked zone, at most
# every 5 s (HUD notices stay 4 s).
func(bp, "NagLocked")
entry, _ = entry_result(bp, "NagLocked")
g = G(bp, "NagLocked")
gv = lambda n: R(g.get(n), n)
SL = "KismetStringLibrary"
ens = g.key("FUNC BP_GlassManager_C::EnsureGondola")
okg = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
gsc, gsr = gs_cast(g)
gdm = lambda m: (g.node("member_get", {"member": m, "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg"), m)
now = lambda: R(g.call(KSL, "GetGameTimeInSeconds"))
locked = g.call(KML, "Less_IntInt", A=gv("CurZone"), B=alen(g, "ZoneLast"))
pushing = g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_IntInt", A=gdm("UpHolds"), B=0)),
                 B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=gdm("LiftZ"), B=R(g.call(KML, "Subtract_DoubleDouble", A=gsm(g, gsr, "LiftCap"), B=100.0)))))
due = g.call(KML, "GreaterEqual_DoubleDouble", A=R(g.call(KML, "Subtract_DoubleDouble", A=now(), B=gv("NagAt"))), B=5.0)
nag = g.branch(R(g.call(KML, "BooleanAND", A=R(locked), B=R(g.call(KML, "BooleanAND", A=R(pushing), B=R(due))))))
left = g.call(KML, "Max", B=1, A=R(g.call(KML, "Subtract_IntInt", A=gsm(g, gsr, "GoalNeed"), B=gsm(g, gsr, "GoalDone"))))
cat = lambda a_, b_: R(g.call(SL, "Concat_StrStr", A=a_, B=b_))
text = cat(cat(cat(cat("The gondola is locked above zone ", R(g.call(SL, "Conv_IntToString", InInt=R(g.call(KML, "Add_IntInt", A=gv("CurZone"), B=1))))),
                       ":  clean "), R(g.call(SL, "Conv_IntToString", InInt=R(left)))), " more windows here first")
gset = lambda m, v: g.node("member_set", {"member": m, "class": GSC}, {"self": gsr, m: v}, "ms")
msg = gset("LastNotice", text)
bump = gset("NoticeSerial", R(g.call(KML, "Add_IntInt", A=gsm(g, gsr, "NoticeSerial"), B=1)))
sAt = g.set("NagAt", now())
g.exec_((entry, "then"), ens, (okg, "execute"))
g.exec_((okg, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (nag, "execute"))
g.exec_((nag, "then"), msg, bump, sAt)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ CheckOpening (server, 2 Hz): the finale
# Every zone done and the gondola at the top: the Grand Opening. Team notice, a save, once per tower (bOpened is
# saved). Free play goes on afterwards.
func(bp, "CheckOpening")
entry, _ = entry_result(bp, "CheckOpening")
g = G(bp, "CheckOpening")
gv = lambda n: R(g.get(n), n)
SL = "KismetStringLibrary"
ens = g.key("FUNC BP_GlassManager_C::EnsureGondola")
okg = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
gsc, gsr = gs_cast(g)
gdm = lambda m: (g.node("member_get", {"member": m, "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg"), m)
ready = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Not_PreBool", A=gv("bOpened"))),
                 B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_IntInt", A=alen(g, "ZoneLast"), B=0)),
                    B=R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_IntInt", A=gv("CurZone"), B=alen(g, "ZoneLast"))),
                       B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=gdm("LiftZ"), B=R(g.call(KML, "Subtract_DoubleDouble", A=gv("GondolaMax"), B=100.0)))))))))))
sO = g.set("bOpened", "true")
m2 = R(g.call(SL, "Conv_IntToString", InInt=R(g.call(KML, "Round", A=gsm(g, gsr, "TotalCleanedM2")))))
text = R(g.call(SL, "Concat_StrStr", A=R(g.call(SL, "Concat_StrStr", A="SKYLINE TOWER IS OPEN!  Your crew cleaned ", B=m2)),
            B=" m2 of glass."))
gset = lambda m, v: g.node("member_set", {"member": m, "class": GSC}, {"self": gsr, m: v}, "ms")
msg = gset("LastNotice", text)
bump = gset("NoticeSerial", R(g.call(KML, "Add_IntInt", A=gsm(g, gsr, "NoticeSerial"), B=1)))
sv = g.set("SaveAt", -1000.0)
fT = gset("NoteTitle", "THE GRAND OPENING")
fX = gset("NoteText", gv("FinaleText"))
fS = gset("NoteSerial", R(g.call(KML, "Add_IntInt", A=gsm(g, gsr, "NoteSerial"), B=1)))
g.exec_((entry, "then"), ens, (okg, "execute"))
g.exec_((okg, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (ready, "execute"))
fK = gset("NoteKind", 2)
fA = gset("OpenedAt", R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsr)))   # BP_Ceremony: ribbon, lights, confetti
g.exec_((ready, "then"), sO, msg, bump, fT, fX, fK, fA, fS, sv)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ ApplyCap (every machine, 2 Hz): GameState.LiftCap -> gondola, LitZ -> materials
func(bp, "ApplyCap")
entry, _ = entry_result(bp, "ApplyCap")
g = G(bp, "ApplyCap")
ens = g.key("FUNC BP_GlassManager_C::EnsureGondola")
okg = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
gsc, gsr = gs_cast(g)
okc = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=gsm(g, gsr, "LiftCap"), B=0.0)))
setc = g.node("member_set", {"member": "MaxOffset", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola"), "MaxOffset": gsm(g, gsr, "LiftCap")}, "ms")
# zone lights: the tower's materials read MPC_Stylize.LitZ (interior.py zone_light)
lit = g.call("KismetMaterialLibrary", "SetScalarParameterValue", ParameterName="LitZ", ParameterValue=gsm(g, gsr, "LitZ"),
             Collection="/Game/WindowCleaning/Environment/Materials/MPC_Stylize.MPC_Stylize")
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), lit, ens, (okg, "execute"))
g.exec_((okg, "then"), (okc, "execute"))
g.exec_((okc, "then"), setc)
g.flush()
compile_bp(bp)

# ================================================================== saving (host)
svm = lambda g, m: (g.node("member_get", {"member": m, "class": SVC}, {"self": R(g.get("SaveObj"), "SaveObj")}, "mg"), m)
svset = lambda g, m, v: g.node("member_set", {"member": m, "class": SVC}, {"self": R(g.get("SaveObj"), "SaveObj"), m: v}, "ms")
slot = lambda g: R(g.get("SaveSlot"), "SaveSlot")


def players(g, gsr):
    """ForEach over the GameState's PlayerArray; returns (loop, cast to BP_CleanerPlayerState, its output pin)."""
    pa = g.node("member_get", {"member": "PlayerArray", "class": "GameStateBase"}, {"self": gsr}, "mg")
    loop = g.macro("ForEachLoop")
    g.link((pa, "PlayerArray"), (loop, "Array"))
    c = g.node("cast", {"target_class": "BP_CleanerPlayerState"}, {"Object": (loop, "Array Element")}, "cast")
    return loop, c, (c, "AsBP Cleaner Player State")


# ------------------------------------------------------------------ StashPanels: live panes -> the pool (as DespawnRow, without destroying)
func(bp, "StashPanels")
entry, _ = entry_result(bp, "StashPanels")
g = G(bp, "StashPanels")
gv = lambda n: R(g.get(n), n)
loop = g.macro("ForEachLoop")
g.link(R(g.get("ActivePanels"), "ActivePanels"), (loop, "Array"))
el = (loop, "Array Element")
valid = g.branch(R(g.call(KSL, "IsValid", Object=el)))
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
g.exec_((entry, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (valid, "execute"))
g.exec_((valid, "then"), (touched, "execute"))
g.exec_((touched, "then"), sSlot, (isnew, "execute"))
g.exec_((isnew, "then"), addI, newSlot, addD, grow, cpy)
g.exec_((isnew, "else"), cpy)
g.exec_(cpy, sBase, (lk, "execute"))
g.exec_((lk, "LoopBody"), put)
g.exec_((lk, "Completed"), setD)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ SaveGame (server)
func(bp, "SaveGame")
entry, _ = entry_result(bp, "SaveGame")
g = G(bp, "SaveGame")
gv = lambda n: R(g.get(n), n)
gsc, gsr = gs_cast(g)
worth = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Not_PreBool", A=gv("bNoSave"))),
                          B=R(g.call(KML, "BooleanOR", A=R(g.call(KML, "Greater_DoubleDouble", A=gsm(g, gsr, "TotalCleanedM2"), B=0.0)),
                                     B=R(g.call(KML, "Greater_DoubleDouble", A=gsm(g, gsr, "Money"), B=0.0)))))))
stash = g.key("FUNC BP_GlassManager_C::StashPanels")
mk = g.call("GameplayStatics", "CreateSaveGameObject", SaveGameClass=f"{SAVE}.BP_TowerSave_C")
scast = g.node("cast", {"target_class": "BP_TowerSave"}, {"Object": R(mk)}, "cast")
sObj = g.set("SaveObj", (scast, "AsBP Tower Save"))
writes = [svset(g, n_, gsm(g, gsr, n_)) for n_, _t, _a in GS_SAVE] + [svset(g, n_, gv(n_)) for n_, _t, _a in MG_SAVE]
tofile = g.call("GameplayStatics", "SaveGameToSlot", SaveGameObject=R(g.get("SaveObj"), "SaveObj"), SlotName=slot(g), UserIndex=0)
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (worth, "execute"))
g.exec_((worth, "then"), stash, mk, (scast, "execute"))
g.exec_((scast, "then"), sObj, *writes, tofile)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ LoadGame (server, once, after LoadZones)
func(bp, "LoadGame")
entry, _ = entry_result(bp, "LoadGame")
g = G(bp, "LoadGame")
gv = lambda n: R(g.get(n), n)
has_save = g.call("GameplayStatics", "DoesSaveGameExist", SlotName=slot(g), UserIndex=0)   # not pure in 5.8: needs exec
exists = g.branch(R(has_save))
ld = g.call("GameplayStatics", "LoadGameFromSlot", SlotName=slot(g), UserIndex=0)
scast = g.node("cast", {"target_class": "BP_TowerSave"}, {"Object": R(ld)}, "cast")
sObj = g.set("SaveObj", (scast, "AsBP Tower Save"))
reads = [g.set(n_, svm(g, n_)) for n_, _t, _a in MG_SAVE]
panes = lambda: R(g.call(KML, "Multiply_IntInt", A=gv("Rows"), B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4))))
size = g.call(KAL, "Array_Resize", TargetArray=R(g.get("PaneDone"), "PaneDone"), Size=panes())
gsc, gsr = gs_cast(g)
gsets = [g.node("member_set", {"member": n_, "class": GSC}, {"self": gsr, n_: svm(g, n_)}, "ms") for n_, _t, _a in GS_SAVE]
# zone counts from PaneDone (LoadZones left them at 0): survives a changed zone table
# (only over the saved panes: a counted pane is always in the pool; looping all 16,896 cost runaway-guard budget)
lp = g.macro("ForEachLoop")
g.link(R(g.get("SaveIndex"), "SaveIndex"), (lp, "Array"))
isdone = g.branch(aget(g, "PaneDone", (lp, "Array Element")))
zr = g.key("FUNC BP_GlassManager_C::ZoneOfRow",
           Row=R(g.call(KML, "Divide_IntInt", A=(lp, "Array Element"), B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4)))))
sI = g.set("S_I", (zr, "Zone"))
inc = aset(g, "ZoneDone", gv("S_I"), R(g.call(KML, "Add_IntInt", A=aget(g, "ZoneDone", gv("S_I")), B=1)))
haszones = g.branch(R(g.call(KML, "Greater_IntInt", A=alen(g, "ZoneLast"), B=0)))
clampz = g.set("CurZone", R(g.call(KML, "Clamp", Value=gv("CurZone"), Min=0, Max=alen(g, "ZoneLast"))))
ensg = g.key("FUNC BP_GlassManager_C::EnsureGondola")
okg = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
lift = g.call(GDC, "ApplyLiftLevel", target=R(g.get("Gondola"), "Gondola"), Level=svm(g, "LiftLvl"))
note = g.call(KSL, "PrintString", InString="Saved tower loaded", bPrintToScreen="false", Duration=4.0)   # log only: it showed over the intro film
g.exec_((entry, "then"), has_save, (exists, "execute"))
g.exec_((exists, "then"), ld, (scast, "execute"))
g.exec_((scast, "then"), sObj, *reads, size, (gsc, "execute"))
sOpenedOld = g.node("member_set", {"member": "OpenedAt", "class": GSC},
                    {"self": gsr, "OpenedAt": R(g.call(KML, "SelectFloat", A=-1.0, B=0.0, bPickA=gv("bOpened")))}, "ms")
g.exec_((gsc, "then"), *gsets, sOpenedOld, (haszones, "execute"))
g.exec_((gsc, "CastFailed"), (haszones, "execute"))
g.exec_((haszones, "then"), (lp, "execute"))
g.exec_((haszones, "else"), ensg)
g.exec_((lp, "LoopBody"), (isdone, "execute"))
g.exec_((isdone, "then"), zr, sI, inc)
g.exec_((lp, "Completed"), clampz, ensg)
g.exec_(ensg, (okg, "execute"))
g.exec_((okg, "then"), lift, note)
g.exec_((okg, "else"), note)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ RestorePlayers (server, 2 Hz): loadouts by player name
# A player seen for the first time this session gets their saved tool / upgrade levels; after that their record is
# kept current every tick (the save cannot read PlayerStates at EndPlay: they are gone by then).
func(bp, "RestorePlayers")
entry, _ = entry_result(bp, "RestorePlayers")
g = G(bp, "RestorePlayers")
gv = lambda n: R(g.get(n), n)
gsc, gsr = gs_cast(g)
loop, pcast, psr = players(g, gsr)
PL = [("PTool", "ToolIndex"), ("PTrolley", "TrolleyLvl"), ("PWinch", "WinchLvl"), ("PPush", "PushLvl")]
psm = lambda m: (g.node("member_get", {"member": m, "class": PSC}, {"self": R(g.get("S_PS"), "S_PS")}, "mg"), m)
sPS = g.set("S_PS", psr)
sName = g.set("S_Name", R(g.call("PlayerState", "GetPlayerName", target=psr)))
named = g.branch(R(g.call(KML, "Greater_IntInt", A=R(g.call("KismetStringLibrary", "Len", S=gv("S_Name"))), B=0)))
sK = g.set("S_K", R(g.call(KAL, "Array_Find", TargetArray=R(g.get("PNames"), "PNames"), ItemToFind=gv("S_Name"))))
fresh = g.branch(R(g.call(KML, "Not_PreBool", A=R(g.call(KAL, "Array_Contains", TargetArray=R(g.get("Restored"), "Restored"), ItemToFind=gv("S_Name"))))))
seen = g.call(KAL, "Array_Add", TargetArray=R(g.get("Restored"), "Restored"), NewItem=gv("S_Name"))
known = g.branch(R(g.call(KML, "GreaterEqual_IntInt", A=gv("S_K"), B=0)))
gives = [g.node("member_set", {"member": m_, "class": PSC}, {"self": R(g.get("S_PS"), "S_PS"), m_: aget(g, a_, gv("S_K"))}, "ms") for a_, m_ in PL]
isnew = g.branch(R(g.call(KML, "Less_IntInt", A=gv("S_K"), B=0)))
adds = [g.call(KAL, "Array_Add", TargetArray=R(g.get("PNames"), "PNames"), NewItem=gv("S_Name"))] + \
       [g.call(KAL, "Array_Add", TargetArray=R(g.get(a_), a_), NewItem=psm(m_)) for a_, m_ in PL]
upds = [aset(g, a_, gv("S_K"), psm(m_)) for a_, m_ in PL]
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (pcast, "execute"))
g.exec_((pcast, "then"), sPS, sName, (named, "execute"))
g.exec_((named, "then"), sK, (fresh, "execute"))
g.exec_((fresh, "then"), seen, (known, "execute"))
g.exec_((known, "then"), *gives)
g.exec_((fresh, "else"), (isnew, "execute"))
g.exec_((isnew, "then"), *adds)
g.exec_((isnew, "else"), *upds)
g.flush()
compile_bp(bp)

# ------------------------------------------------------------------ EventGraph: every 0.5 s; server streams panes + counts zones, everyone caps the gondola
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
# zones (server): remember the level's own lift limit before any cap, size PaneDone, load the table, publish the goal
ensg = g.key("FUNC BP_GlassManager_C::EnsureGondola")
okg = g.branch(R(g.call(KSL, "IsValid", Object=R(g.get("Gondola"), "Gondola"))))
sMax = g.set("GondolaMax", R(g.node("member_get", {"member": "MaxOffset", "class": GDC}, {"self": R(g.get("Gondola"), "Gondola")}, "mg"), "MaxOffset"))
size = g.call(KAL, "Array_Resize", TargetArray=R(g.get("PaneDone"), "PaneDone"),
              Size=R(g.call(KML, "Multiply_IntInt", A=gv("Rows"), B=R(g.call(KML, "Multiply_IntInt", A=gv("Cols"), B=4)))))
loadz = g.key("FUNC BP_GlassManager_C::LoadZones")
pub = g.key("FUNC BP_GlassManager_C::Publish")
g.exec_(bpl, (auth, "execute"))
g.exec_((auth, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), setA, ensg)
g.exec_((gsc, "CastFailed"), ensg)
g.exec_(ensg, (okg, "execute"))
g.exec_((okg, "then"), sMax, size)
g.exec_((okg, "else"), size)
now = lambda: R(g.call(KSL, "GetGameTimeInSeconds"))
g.exec_(size, loadz, g.key("FUNC BP_GlassManager_C::LoadMystery"), g.key("FUNC BP_GlassManager_C::LoadGame"),
        g.set("SaveAt", now()), pub, upd, tmr)
g.exec_((auth, "else"), tmr)            # clients: only the gondola cap
tauth = g.branch(R(g.call("Actor", "HasAuthority")))
capS, capC = g.key("FUNC BP_GlassManager_C::ApplyCap"), g.key("FUNC BP_GlassManager_C::ApplyCap")
# saving: loadouts for new arrivals, autosave every 60 s (a finished zone resets SaveAt, so it is saved at once)
due = g.branch(R(g.call(KML, "GreaterEqual_DoubleDouble", A=R(g.call(KML, "Subtract_DoubleDouble", A=now(), B=gv("SaveAt"))), B=60.0)))
g.exec_(tick, (tauth, "execute"))
g.exec_((tauth, "then"), g.key("FUNC BP_GlassManager_C::UpdateWindow"), g.key("FUNC BP_GlassManager_C::CountDone"), capS,
        g.key("FUNC BP_GlassManager_C::NagLocked"), g.key("FUNC BP_GlassManager_C::CheckOpening"),
        g.key("FUNC BP_GlassManager_C::RestorePlayers"), (due, "execute"))
g.exec_((due, "then"), g.set("SaveAt", now()), g.key("FUNC BP_GlassManager_C::SaveGame"))
g.exec_((tauth, "else"), capC)
# every frame (server): a few queued pane restores
ftick = g.event("ReceiveTick")
fauth = g.branch(R(g.call("Actor", "HasAuthority")))
g.exec_((ftick, "then"), (fauth, "execute"))
g.exec_((fauth, "then"), g.key("FUNC BP_GlassManager_C::PopSync"))
# the host's game ends (leave to menu, quit, PIE stop): save
ep = g.event("ReceiveEndPlay")
epa = g.branch(R(g.call("Actor", "HasAuthority")))
g.exec_((ep, "then"), (epa, "execute"))
g.exec_((epa, "then"), g.key("FUNC BP_GlassManager_C::SaveGame"))
# `ke * DebugFinishZone`: count the current zone as done (testing the zone chain / the finale without scrubbing)
dfz = g.node("custom_event", {"name": "DebugFinishZone"}, {}, "ce")
dfa = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call("Actor", "HasAuthority")),
                        B=R(g.call(KML, "Less_IntInt", A=gv("CurZone"), B=R(g.call(KAL, "Array_Length", TargetArray=R(g.get("ZoneLast"), "ZoneLast"))))))))
dset = g.call(KAL, "Array_Set", TargetArray=R(g.get("ZoneDone"), "ZoneDone"), Index=gv("CurZone"), Item=aget(g, "ZoneNeed", gv("CurZone")), bSizeToFit="false")
g.exec_(dfz, (dfa, "execute"))
g.exec_((dfa, "then"), dset, g.key("FUNC BP_GlassManager_C::Advance"))
# `ke * WipeSave`: delete the save and stop saving this session (start over on the next launch)
wipe = g.node("custom_event", {"name": "WipeSave"}, {}, "ce")
g.exec_(wipe, g.call("GameplayStatics", "DeleteGameInSlot", SlotName=R(g.get("SaveSlot"), "SaveSlot"), UserIndex=0), g.set("bNoSave", "true"))
g.flush()
ok = compile_bp(bp)
print("final", ok)
if ok[0]:
    EAL.save_asset(bp)
