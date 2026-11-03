exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/bpkit.py", encoding="utf-8").read())
KML = "KismetMathLibrary"
PANEL = "BP_GlassPanel_C"
BPD = "/Game/WindowCleaning/Blueprints"

# ---------------------------------------------------------------- BP_RopeAnchor
anc = f"{BPD}/BP_RopeAnchor"
ensure_bp(anc, unreal.Actor)
if not BS.component_exists(anc, "Mesh"):
    BS.add_component(anc, "StaticMeshComponent", "Mesh")
BS.set_component_property(anc, "Mesh", "StaticMesh", "/Engine/BasicShapes/Cube.Cube")
BS.set_component_property(anc, "Mesh", "RelativeScale3D", "(X=0.12,Y=0.12,Z=0.12)")  # one small hook per player
var(anc, "HookIndex", "int", "0", editable=True)   # server hands out free hooks lowest index first
var(anc, "bTaken", "bool", "false")               # server-only bookkeeping: hook already handed out
BS.set_property(anc, "bReplicates", "True")        # characters replicate a reference to their hook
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

# ---------------------------------------------------------------- BP_CleaningGameState
gs = f"{BPD}/BP_CleaningGameState"
ensure_bp(gs, unreal.GameStateBase)
var(gs, "Money", "float", "0.0")
unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(gs), "Money", unreal.BlueprintVariableReplication.REPLICATED)  # server-owned, HUD reads it on clients
var(gs, "PricePerM2", "float", "25.0", editable=True)      # $ per m2 of glass cleaned
var(gs, "SectionBonus", "float", "500.0", editable=True)   # one-time bonus per finished section
var(gs, "PaidSections", "int", "", array=True)
var(gs, "S_AllDone", "bool", "true")
var(gs, "S_Sum", "float", "0.0")
var(gs, "S_Count", "int", "0")
compile_bp(gs)
exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/tuning.py", encoding="utf-8").read())
build_load_tuning(gs, "gamestate")
clear_graph(gs, "EventGraph")
g = G(gs, "EventGraph")
g.exec_(g.event("ReceiveBeginPlay"), g.key("FUNC BP_CleaningGameState_C::LoadTuning"))
g.flush()

# AddCleanedArea(AreaM2)
func(gs, "AddCleanedArea", inputs=[("AreaM2", "float")])
entry, _ = entry_result(gs, "AddCleanedArea")
g = G(gs, "AddCleanedArea")
earn = g.call(KML, "Multiply_DoubleDouble", A=(entry, "AreaM2"), B=R(g.get("PricePerM2"), "PricePerM2"))
s = g.set("Money", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Money"), "Money"), B=R(earn))))
g.exec_((entry, "then"), s)
g.flush()

# PanelCompleted(SectionId): pay the section bonus once every panel of that section is complete
func(gs, "PanelCompleted", inputs=[("SectionId", "int")])
entry, _ = entry_result(gs, "PanelCompleted")
g = G(gs, "PanelCompleted")
s1 = g.set("S_AllDone", "true")
all_ = g.call("GameplayStatics", "GetAllActorsOfClass", ActorClass="/Game/WindowCleaning/Blueprints/BP_GlassPanel.BP_GlassPanel_C")
loop = g.macro("ForEachLoop")
g.link((all_, "OutActors"), (loop, "Array"))
cast = g.node("cast", {"target_class": "BP_GlassPanel"}, {"Object": (loop, "Array Element")}, "cast")
sid = g.node("member_get", {"member": "SectionId", "class": PANEL}, {"self": (cast, "AsBP Glass Panel")}, "mg")
pfrac = g.call(PANEL, "GetCleanFraction", target=(cast, "AsBP Glass Panel"))
same = g.call(KML, "EqualEqual_IntInt", A=(sid, "SectionId"), B=(entry, "SectionId"))
cond = g.call(KML, "BooleanAND", A=R(same), B=R(g.call(KML, "Less_DoubleDouble", A=(pfrac, "Fraction"), B=0.98)))
br = g.branch(R(cond))
s2 = g.set("S_AllDone", "false")
paid = g.call("KismetArrayLibrary", "Array_Contains", TargetArray=R(g.get("PaidSections"), "PaidSections"), ItemToFind=(entry, "SectionId"))
ok = g.branch(R(g.call(KML, "BooleanAND", A=R(g.get("S_AllDone"), "S_AllDone"), B=R(g.call(KML, "Not_PreBool", A=R(paid))))))
add = g.call("KismetArrayLibrary", "Array_Add", TargetArray=R(g.get("PaidSections"), "PaidSections"), NewItem=(entry, "SectionId"))
s3 = g.set("Money", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Money"), "Money"), B=R(g.get("SectionBonus"), "SectionBonus"))))
msg = g.call("KismetSystemLibrary", "PrintString", InString="Section complete! Bonus paid.", Duration=4.0,
             TextColor="(R=0.2,G=1.0,B=0.3,A=1.0)")
g.exec_((entry, "then"), s1, all_, (loop, "execute"))
g.exec_((loop, "LoopBody"), (cast, "execute"))
g.exec_((cast, "then"), (br, "execute"))
g.exec_((br, "then"), s2)
g.exec_((loop, "Completed"), (ok, "execute"))
g.exec_((ok, "then"), add, s3, msg)
g.flush()

# GetFacadeCleanFraction -> Fraction (average over all panels)
func(gs, "GetFacadeCleanFraction", outputs=[("Fraction", "float")])
entry, result = entry_result(gs, "GetFacadeCleanFraction")
g = G(gs, "GetFacadeCleanFraction")
z1, z2 = g.set("S_Sum", 0.0), g.set("S_Count", 0)
all_ = g.call("GameplayStatics", "GetAllActorsOfClass", ActorClass="/Game/WindowCleaning/Blueprints/BP_GlassPanel.BP_GlassPanel_C")
loop = g.macro("ForEachLoop")
g.link((all_, "OutActors"), (loop, "Array"))
cast = g.node("cast", {"target_class": "BP_GlassPanel"}, {"Object": (loop, "Array Element")}, "cast")
fr = g.call(PANEL, "GetCleanFraction", target=(cast, "AsBP Glass Panel"))
sS = g.set("S_Sum", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("S_Sum"), "S_Sum"), B=(fr, "Fraction"))))
sC = g.set("S_Count", R(g.call(KML, "Add_IntInt", A=R(g.get("S_Count"), "S_Count"), B=1)))
cnt = g.call(KML, "FMax", A=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.get("S_Count"), "S_Count"))), B=1.0)
avg = g.call(KML, "Divide_DoubleDouble", A=R(g.get("S_Sum"), "S_Sum"), B=R(cnt))
g.exec_((entry, "then"), z1, z2, all_, (loop, "execute"))
g.exec_((loop, "LoopBody"), (cast, "execute"))
g.exec_((cast, "then"), sS, sC)
g.exec_((loop, "Completed"), (result, "execute"))
g.link(R(avg), (result, "Fraction"))
g.flush()
print("gamestate", compile_bp(gs)); EAL.save_asset(gs)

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
if not WS.widget_exists(hud, "Crosshair"):
    WS.add_component(hud, "TextBlock", "Crosshair", "Root", False)
WS.set_property(hud, "Crosshair", "Text", "+")
WS.set_property(hud, "Crosshair", "Font.Size", "22")
WS.set_property(hud, "Crosshair", "ShadowOffset", "(X=1.0,Y=1.0)")
WS.set_property(hud, "Crosshair", "Justification", "Center")
for k, v in {"Anchor Min X": "0.5", "Anchor Max X": "0.5", "Anchor Min Y": "0.5", "Anchor Max Y": "0.5",
             "Alignment X": "0.5", "Alignment Y": "0.5", "Position X": "0", "Position Y": "0", "Size X": "40", "Size Y": "40"}.items():
    WS.set_property(hud, "Crosshair", k, v)
WS.set_property(hud, "HelpText", "Text", "W/S: rope up/down   A/D: sideways   Space: push off   Mouse: look   Hold left mouse: scrub")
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
t2 = line("Facade clean: ", num(R(pct), 1), " %")
m = g.call(KML, "Divide_DoubleDouble", A=(entry, "RopeLength"), B=100.0)
t3 = line("Rope: ", num(R(m), 1), " m")
c1 = g.call("TextBlock", "SetText", target=R(g.get("MoneyText"), "MoneyText"), InText=R(t1))
c2 = g.call("TextBlock", "SetText", target=R(g.get("CleanText"), "CleanText"), InText=R(t2))
c3 = g.call("TextBlock", "SetText", target=R(g.get("RopeText"), "RopeText"), InText=R(t3))
g.exec_((entry, "then"), c1, c2, c3)
g.flush()
print("hud", compile_bp(hud)); EAL.save_asset(hud)
