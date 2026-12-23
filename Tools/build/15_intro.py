"""Intro film (2026-12-23, developer: "the game starts with a lot of text; show its purpose in a short clip instead").

BP_Intro is local (never replicated): WBP_HUD.EnsureIntro spawns one per screen when the player enters the tower level.
It plays the shots of DT_Intro in the engine (no video file), then hands the view back to the player's own eyes:

  1  the dirty, dark tower from the street, tilting up it
  2  a cleaner on a rope wipes one pane; the child's drawing "OPENING SOON!" appears behind the dirt, the lights come on
  3  the camera climbs outside while the floors light up below it (MPC_Stylize.LitZ, the real zone lights)
  4  the roof with the ribbon and the GRAND OPENING banner (BP_Ceremony, 12_ceremony.py)

Space or Enter skips it. The pawn's input is off and the HUD hidden while it plays; the long welcome card of
08_goal_hud is gone (the step line at the bottom stays). Pane, wipe and cleaner are stand-ins: they never touch the
real glass, the money or the save.
Tuning: DT_Intro (one row per shot, played in table order) and the variables of BP_Intro.
Run after 03_panel, 12_ceremony and ui_step2; run 08_goal_hud after it (EnsureIntro).
"""
import unreal, json; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL, GPS, TL = "KismetMathLibrary", "KismetSystemLibrary", "GameplayStatics", "KismetTextLibrary"
WS, ES, DTL = unreal.WidgetService, unreal.EnumStructService, unreal.DataTableFunctionLibrary
BPD, UI, D = "/Game/WindowCleaning/Blueprints", "/Game/WindowCleaning/UI", "/Game/WindowCleaning/Data"
CHAR, AUD = "/Game/WindowCleaning/Characters/Cleaner", "/Game/WindowCleaning/Audio"
CITY, TXT = "/Game/WindowCleaning/Environment/City", "/Game/WindowCleaning/UI/Fonts/F_LilitaOne"
PANEL = "BP_GlassPanel_C"

# ================================================================== FIntroShot + DT_Intro
TOP = 191380.0                                  # roof height (06_level.py `top`)
PANE = (-6.0, 480.0, 1485.0)                    # the stand-in pane: 4th glass row, just in front of the shaft
FIELDS = [("Seconds", ("float",), "4.0"), ("Title", ("FString",), ""), ("Caption", ("FString",), ""),
          ("CamFrom", ("FVector",), ""), ("CamTo", ("FVector",), ""), ("AimFrom", ("FVector",), ""), ("AimTo", ("FVector",), ""),
          ("Fov", ("float",), "75.0"),
          ("LitFrom", ("float",), "0.0"), ("LitTo", ("float",), "0.0"),     # floors below this height are lit
          ("LitStart", ("float",), "0.0"),                                   # part of the shot (0..1) the lights wait for
          ("Wipe", ("int", "int32", "integer"), "0")]                        # 1 = the pane being cleaned
SHOTS = [
    dict(Name="Street", Seconds=4.5, Title="SKYLINE TOWER", Caption="Ten years of dirt. It never opened.",
         CamFrom=(-3600, -2300, 170), CamTo=(-2600, -1700, 200), AimFrom=(0, -300, 1500), AimTo=(0, 0, 5200), Fov=82.0,
         LitFrom=0.0, LitTo=0.0, LitStart=0.0, Wipe=0),
    dict(Name="Wipe", Seconds=6.0, Title="", Caption="You and your crew wipe it clean...",
         CamFrom=(-640, 130, 1530), CamTo=(-540, 220, 1500), AimFrom=(0, 490, 1475), AimTo=(0, 490, 1480), Fov=62.0,
         LitFrom=0.0, LitTo=20000.0, LitStart=0.84, Wipe=1),
    dict(Name="Climb", Seconds=5.5, Title="", Caption="...and every finished zone lights up and takes you higher.",
         CamFrom=(-6000, -6500, 9000), CamTo=(-4500, -5000, 74000), AimFrom=(1160, 0, 12000), AimTo=(1160, 0, 80000), Fov=75.0,
         LitFrom=9000.0, LitTo=80000.0, LitStart=0.0, Wipe=0),
    dict(Name="Roof", Seconds=4.5, Title="", Caption="Reach the roof. The Grand Opening is waiting!",
         CamFrom=(-2800, -1500, TOP + 250), CamTo=(-1500, -800, TOP - 20), AimFrom=(0, 0, TOP - 200), AimTo=(0, 30, TOP - 170), Fov=75.0,
         LitFrom=TOP + 9999, LitTo=TOP + 9999, LitStart=0.0, Wipe=0),
]
spath = f"{D}/FIntroShot"
if not EAL.does_asset_exist(spath):
    spath = ES.create_struct(D, "FIntroShot")
have = {p.name for p in ES.get_struct_info(spath).properties}
for n, types, dflt in FIELDS:
    if n not in have:
        assert any(ES.add_struct_property(spath, n, t, dflt) for t in types), f"FIntroShot.{n}"
EAL.save_asset(spath)
TABLE = f"{D}/DT_Intro"
fresh = not EAL.does_asset_exist(TABLE)
if fresh:
    f = unreal.DataTableFactory()
    f.set_editor_property("struct", unreal.load_asset(spath))
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("DT_Intro", D, unreal.DataTable, f)
if fresh or globals().get("INTRO_REFILL"):      # an existing table keeps its edited values
    vec = lambda v: dict(zip("XYZ", v)) if isinstance(v, tuple) else v
    assert DTL.fill_data_table_from_json_string(unreal.load_asset(TABLE), json.dumps([{k: vec(v) for k, v in s.items()} for s in SHOTS])), "DT_Intro"
    EAL.save_asset(TABLE)
print("intro shots", [str(n) for n in DTL.get_data_table_row_names(unreal.load_asset(TABLE))])

# ================================================================== WBP_Intro: black fade, film bars, title, one caption line
W = f"{UI}/WBP_Intro"
if not EAL.does_asset_exist(W):
    f = unreal.WidgetBlueprintFactory(); f.set_editor_property("parent_class", unreal.UserWidget)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("WBP_Intro", UI, unreal.WidgetBlueprint, f)


def wadd(kind, name, parent, var_=True):
    if not WS.widget_exists(W, name):
        assert WS.add_component(W, kind, name, parent, var_), name
    if var_:
        WS.set_property(W, name, "bIsVariable", "True")


def lay(name, x0, x1, y0, y1, ax, ay, px, py, sx, sy, z):
    for k, v in {"Anchor Min X": x0, "Anchor Max X": x1, "Anchor Min Y": y0, "Anchor Max Y": y1, "Alignment X": ax, "Alignment Y": ay,
                 "Position X": px, "Position Y": py, "Size X": sx, "Size Y": sy, "ZOrder": z}.items():
        WS.set_property(W, name, k, str(v))


wadd("CanvasPanel", "Root", "", False)
for n in ("BarTop", "BarBottom", "Fade"):
    wadd("Border", n, "Root")
    WS.set_property(W, n, "BrushColor", "(R=0.0,G=0.0,B=0.0,A=1.0)" if n == "Fade" else "(R=0.0,G=0.005,B=0.02,A=1.0)")
for n, t, size in (("Title", "SKYLINE TOWER", 110), ("Caption", "", 44), ("Skip", "Space: skip", 22)):
    wadd("TextBlock", n, "Root")
    WS.set_property(W, n, "Text", t)
    WS.set_property(W, n, "Font.Size", str(size))
    WS.set_property(W, n, "Justification", "Right" if n == "Skip" else "Center")
lay("BarTop", 0, 1, 0, 0, 0, 0, 0, 0, 0, 96, 1)         # stretched: Size X is the right offset
lay("BarBottom", 0, 1, 1, 1, 0, 1, 0, 0, 0, 150, 1)
lay("Title", 0.5, 0.5, 0.36, 0.36, 0.5, 0.5, 0, 0, 1700, 170, 2)
lay("Caption", 0.5, 0.5, 1, 1, 0.5, 1, 0, -42, 1700, 70, 2)
lay("Fade", 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 3)
lay("Skip", 1, 1, 0, 0, 1, 0, -40, 32, 400, 36, 4)
if EAL.does_asset_exist(TXT):                              # the menu font
    exec(open(WC_ROOT + "/Tools/ui/ui_step2.py", encoding="utf-8").read().split("try:\n    # ----")[0])
    font(W, "Title", 110, color="(R=1.0,G=0.78,B=0.1,A=1.0)", outline=6)
    font(W, "Caption", 44, outline=3)
    font(W, "Skip", 22, outline=2)
for n in ("BarTop", "BarBottom", "Fade", "Title", "Caption", "Skip"):
    WS.set_property(W, n, "Visibility", "HitTestInvisible")
print("intro widget", compile_bp(W)); EAL.save_asset(W)

# ================================================================== BP_Intro: components
bp = f"{BPD}/BP_Intro"
ensure_bp(bp, unreal.Actor)
BS.set_property(bp, "bReplicates", "False")


def comp(name, cls, parent, **props):
    if not BS.component_exists(bp, name):
        assert BS.add_component(bp, cls, name, parent), name
    for k, v in props.items():
        assert BS.set_component_property(bp, name, k, v), f"{name}.{k}"
    if "Mesh" in cls:
        BS.set_collision_settings(bp, name, "NoCollision", "", "NoCollision", {})


TOOLK = 1.5                                      # large squeegee, a little oversized so the wipe reads on screen
if not BS.component_exists(bp, "Root"):
    BS.add_component(bp, "SceneComponent", "Root")
comp("Cam", "CameraComponent", "Root")
comp("Rig", "SceneComponent", "Root")            # the cleaner's actor frame: offsets as in 05_character (MESH_SIT, CHAIR_LOC)
comp("Body", "SkeletalMeshComponent", "Rig", SkeletalMeshAsset=f"{CHAR}/SK_Cleaner_2.SK_Cleaner_2",
     RelativeLocation="(X=-40,Y=0,Z=-105)", RelativeRotation="(Pitch=0,Yaw=-90,Roll=0)",
     AnimationMode="AnimationBlueprint", AnimClass=f"{CHAR}/ABP_Cleaner.ABP_Cleaner_C")
comp("Chair", "StaticMeshComponent", "Rig", StaticMesh=f"{CITY}/SM_BosunChair.SM_BosunChair", RelativeLocation="(X=-45,Y=0,Z=30)")
comp("Line", "StaticMeshComponent", "Rig", StaticMesh="/Engine/BasicShapes/Cylinder.Cylinder",
     OverrideMaterials='("/Game/WindowCleaning/Materials/MI_CeremonyRed.MI_CeremonyRed")',
     RelativeLocation="(X=-45,Y=0,Z=1530)", RelativeScale3D="(X=0.025,Y=0.025,Z=30)")
comp("ToolM", "StaticMeshComponent", "Root", StaticMesh=f"{CITY}/SM_Tool_SqueegeeLarge.SM_Tool_SqueegeeLarge",
     RelativeScale3D=f"(X={TOOLK},Y={TOOLK},Z={TOOLK})")
for n in ("Rig", "ToolM"):
    BS.set_component_property(bp, n, "bVisible", "False")
for n, t, d, e in [("Stage", "int", "-1", False), ("T", "float", "0.0", False), ("bOut", "bool", "false", False),
                   ("bWiped", "bool", "false", False), ("Sec", "float", "4.0", False), ("CF", "FVector", "", False), ("CT", "FVector", "", False),
                   ("AF", "FVector", "", False), ("AT", "FVector", "", False), ("L0", "float", "0.0", False), ("L1", "float", "0.0", False),
                   ("LS", "float", "0.0", False), ("Wipe", "int", "0", False), ("ToolPos", "FVector", "", False), ("Prev", "FVector", "", False),
                   ("Pane", "BP_GlassPanel", "", False), ("S_P", "BP_GlassPanel", "", False), ("UI", "WBP_Intro", "", False), ("ScrubAC", "UAudioComponent", "", False),
                   ("WaitSeconds", "float", "0.5", True), ("FadeSeconds", "float", "0.45", True), ("OutSeconds", "float", "1.0", True),
                   ("WipePart", "float", "0.80", True), ("Ease", "float", "1.4", True)]:
    var(bp, n, t, d, editable=e)
var(bp, "Rows", "FName", "", array=True)
var(bp, "Panes", "BP_GlassPanel", "", array=True)
compile_bp(bp)

# ------------------------------------------------------------------ graph helpers
add = lambda g, a, b: R(g.call(KML, "Add_DoubleDouble", A=a, B=b))
sub_ = lambda g, a, b: R(g.call(KML, "Subtract_DoubleDouble", A=a, B=b))
mul = lambda g, a, b: R(g.call(KML, "Multiply_DoubleDouble", A=a, B=b))
div = lambda g, a, b: R(g.call(KML, "Divide_DoubleDouble", A=a, B=b))
clamp = lambda g, v, lo=0.0, hi=1.0: R(g.call(KML, "FClamp", Value=v, Min=lo, Max=hi))
gv = lambda g, n: R(g.get(n), n)
vec3 = lambda g, x, y, z: R(g.call(KML, "MakeVector", X=x, Y=y, Z=z))
ui = lambda g, w: (g.node("member_get", {"member": w, "class": "WBP_Intro_C"}, {"self": gv(g, "UI")}, "mg"), w)
opacity = lambda g, w, v: g.call("Widget", "SetRenderOpacity", target=ui(g, w), InOpacity=v)
settext = lambda g, w, s: g.call("TextBlock", "SetText", target=ui(g, w), InText=R(g.call(TL, "Conv_StringToText", InString=s)))
pc = lambda g: R(g.call(GPS, "GetPlayerController", PlayerIndex=0))
pawn = lambda g: R(g.call(GPS, "GetPlayerPawn", PlayerIndex=0))
me = lambda g: R(g.call("ActorComponent", "GetOwner", target=gv(g, "Cam")))
pm = lambda g, m, ref: (g.node("member_get", {"member": m, "class": PANEL}, {"self": ref}, "mg"), m)
visible = lambda g, c, v: g.call("SceneComponent", "SetVisibility", target=gv(g, c), bNewVisibility=v, bPropagateToChildren="true")


def hud_opacity(g, v):
    """(entry cast node, last node): the player's HUD in / out of sight (it keeps running: music, step line)."""
    c = g.node("cast", {"target_class": "BP_CleanerCharacter"}, {"Object": pawn(g)}, "cast")
    h = (g.node("member_get", {"member": "HUD", "class": "BP_CleanerCharacter_C"}, {"self": (c, "AsBP Cleaner Character")}, "mg"), "HUD")
    return c, g.call("Widget", "SetRenderOpacity", target=h, InOpacity=v)


# ------------------------------------------------------------------ SpawnPanes: nine dirty panes, the middle one gets cleaned
func(bp, "SpawnPanes")
F = "SpawnPanes"
entry, _ = entry_result(bp, F)
g = G(bp, F)
loop = g.macro("ForLoop", FirstIndex=0, LastIndex=8)
ix = lambda fn: R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, fn, A=(loop, "Index"), B=3))))
loc = vec3(g, PANE[0], add(g, mul(g, ix("Percent_IntInt"), 320.0), PANE[1] - 320.0), add(g, mul(g, ix("Divide_IntInt"), 270.0), PANE[2] - 270.0))
sp = g.spawn("SPAWN K2Node_SpawnActorFromClass|Spawn Actor from Class")
assert BS.set_node_pin_value(bp, F, sp, "Class", f"{BPD}/BP_GlassPanel.BP_GlassPanel_C"), "spawn class"
g.link(R(g.call(KML, "MakeTransform", Location=loc)), (sp, "SpawnTransform"))
BS.set_node_pin_value(bp, F, sp, "CollisionHandlingOverride", "AlwaysSpawn")
sP = g.set("S_P", (sp, "ReturnValue"))
norep = g.call("Actor", "SetReplicates", target=gv(g, "S_P"), bInReplicates="false")          # stays on this screen
nocol = g.call("Actor", "SetActorEnableCollision", target=gv(g, "S_P"), bNewActorEnableCollision="false")
keep = g.call("KismetArrayLibrary", "Array_Add", TargetArray=gv(g, "Panes"), NewItem=gv(g, "S_P"))
mid = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=(loop, "Index"), B=4)))
sPane = g.set("Pane", gv(g, "S_P"))
pidx = g.node("member_set", {"member": "PanelIndex", "class": PANEL}, {"self": gv(g, "S_P"), "PanelIndex": 4}, "ms")   # DT_Mystery M01: OPENING SOON!
draw = g.call(PANEL, "ApplyMystery", target=gv(g, "S_P"))
g.exec_((entry, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (sp, "execute"))
g.exec_((sp, "then"), sP, norep, nocol, keep, (mid, "execute"))
g.exec_((mid, "then"), sPane, pidx, draw)
g.flush(); compile_bp(bp)

# ------------------------------------------------------------------ StartShot(Idx): the row's values, texts, sounds
func(bp, "StartShot", inputs=[("Idx", "int")])
F = "StartShot"
entry, _ = entry_result(bp, F)
g = G(bp, F)
gi = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link(gv(g, "Rows"), (gi, "Array")); g.link((entry, "Idx"), (gi, "Dimension 1"))
row, fl = dt_row(g, f"{TABLE}.DT_Intro", (gi, "Output"))
rv = lambda n: (row, fl[n])
sets = [g.set("Stage", (entry, "Idx")), g.set("T", 0.0)] + [g.set(v, rv(n)) for v, n in (
    ("Sec", "Seconds"), ("CF", "CamFrom"), ("CT", "CamTo"), ("AF", "AimFrom"), ("AT", "AimTo"), ("L0", "LitFrom"), ("L1", "LitTo"),
    ("LS", "LitStart"), ("Wipe", "Wipe"))]
fov = g.call("CameraComponent", "SetFieldOfView", target=gv(g, "Cam"), InFieldOfView=rv("Fov"))
isw = g.branch(R(g.call(KML, "Greater_IntInt", A=rv("Wipe"), B=0)))
start = vec3(g, PANE[0] - 4.0, PANE[1] - 112.5, PANE[2] + 112.0)
scrub = g.call(GPS, "SpawnSound2D", Sound=f"{AUD}/S_Scrub.S_Scrub", VolumeMultiplier=0.6, bAutoDestroy="false")
last = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=(entry, "Idx"), B=R(g.call(KML, "Subtract_IntInt", B=1,
                A=R(g.call("KismetArrayLibrary", "Array_Length", TargetArray=gv(g, "Rows"))))))))
g.exec_((entry, "then"), (row, "execute"))
g.exec_((row, "then"), *sets, fov, settext(g, "Title", rv("Title")), settext(g, "Caption", rv("Caption")), (isw, "execute"))
g.exec_((isw, "then"), g.set("ToolPos", start), g.key("FUNC BP_Intro_C::SpawnPanes"), visible(g, "Rig", "true"), visible(g, "ToolM", "true"),
        scrub, g.set("ScrubAC", R(scrub)))
g.exec_((isw, "else"), visible(g, "Rig", "false"), visible(g, "ToolM", "false"), (last, "execute"))
g.exec_((last, "then"), g.call(GPS, "PlaySound2D", Sound=f"{AUD}/S_ZoneClear.S_ZoneClear", VolumeMultiplier=0.7))
g.flush(); compile_bp(bp)

# ------------------------------------------------------------------ UpdateWipe(A, DT): four strokes down / up, then the pane is clean
func(bp, "UpdateWipe", inputs=[("A", "float"), ("DT", "float")])
F = "UpdateWipe"
entry, _ = entry_result(bp, F)
g = G(bp, F)
u = mul(g, clamp(g, div(g, (entry, "A"), gv(g, "WipePart")), 0.0, 0.9999), 4.0)
col = R(g.call(KML, "FFloor", A=u))
frac = R(g.call(KML, "Fraction", A=u))
odd = R(g.call(KML, "EqualEqual_IntInt", A=R(g.call(KML, "Percent_IntInt", A=col, B=2)), B=1))
down = add(g, mul(g, frac, -224.0), 112.0)
up = add(g, mul(g, frac, 224.0), -112.0)
goal = vec3(g, PANE[0] - 4.0, add(g, mul(g, R(g.call(KML, "Conv_IntToDouble", InInt=col)), 75.0), PANE[1] - 112.5),
            add(g, R(g.call(KML, "SelectFloat", A=up, B=down, bPickA=odd)), PANE[2]))
sPrev = g.set("Prev", gv(g, "ToolPos"))
sPos = g.set("ToolPos", R(g.call(KML, "VInterpTo", Current=gv(g, "ToolPos"), Target=goal, DeltaTime=(entry, "DT"), InterpSpeed=18.0)))
place_t = g.call("SceneComponent", "K2_SetWorldLocationAndRotation", target=gv(g, "ToolM"), NewLocation=gv(g, "ToolPos"),
                 NewRotation=R(g.call(KML, "MakeRotator", Roll=0.0, Pitch=22.0, Yaw=0.0)), bSweep="false", bTeleport="true")
tp = g.call(KML, "BreakVector", InVec=gv(g, "ToolPos"))
rig = vec3(g, PANE[0] - 38.0, add(g, mul(g, sub_(g, (tp, "Y"), PANE[1]), 0.94), PANE[1] - 15.0),
           add(g, mul(g, sub_(g, (tp, "Z"), PANE[2]), 0.82), PANE[2] - 25.0))
place_r = g.call("SceneComponent", "K2_SetWorldLocation", target=gv(g, "Rig"), NewLocation=rig, bSweep="false", bTeleport="true")
okp = g.branch(R(g.call(KSL, "IsValid", Object=gv(g, "Pane"))))
stroke = g.call(PANEL, "ApplyStroke", target=gv(g, "Pane"), From=gv(g, "Prev"), To=gv(g, "ToolPos"), Radius=6.0, HalfWidth=36.0, Amount=1.0)
fin = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "GreaterEqual_DoubleDouble", A=(entry, "A"), B=add(g, gv(g, "WipePart"), 0.03))),
                        B=R(g.call(KML, "Not_PreBool", A=gv(g, "bWiped"))))))
clear = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=pm(g, "MID", gv(g, "Pane")), ParameterName="DirtOpacity", Value=0.0)
hush = g.call("AudioComponent", "FadeOut", target=gv(g, "ScrubAC"), FadeOutDuration=0.25, FadeVolumeLevel=0.0)
sparkle = g.call(GPS, "PlaySound2D", Sound=f"{AUD}/S_Find.S_Find", VolumeMultiplier=0.8)
g.exec_((entry, "then"), sPrev, sPos, place_t, place_r, (okp, "execute"))
g.exec_((okp, "then"), stroke, (fin, "execute"))
g.exec_((fin, "then"), g.set("bWiped", "true"), clear, hush, sparkle)
g.flush(); compile_bp(bp)

# ------------------------------------------------------------------ EndIntro: also the skip; back to the player's eyes under a fade
func(bp, "EndIntro")
F = "EndIntro"
entry, _ = entry_result(bp, F)
g = G(bp, F)
once = g.branch(gv(g, "bOut"))
loop = g.macro("ForEachLoop")
g.link(gv(g, "Panes"), (loop, "Array"))
kill = g.call("Actor", "K2_DestroyActor", target=(loop, "Array Element"))
okac = g.branch(R(g.call(KSL, "IsValid", Object=gv(g, "ScrubAC"))))
hush = g.call("AudioComponent", "FadeOut", target=gv(g, "ScrubAC"), FadeOutDuration=0.2, FadeVolumeLevel=0.0)
back = g.call("PlayerController", "SetViewTargetWithBlend", target=pc(g), NewViewTarget=pawn(g), BlendTime=0.0)
okw = g.branch(R(g.call(KSL, "IsValid", Object=pawn(g))))
inp = g.call("Actor", "EnableInput", target=pawn(g), PlayerController=pc(g))
hc, ho = hud_opacity(g, 1.0)
hide = [opacity(g, w, 0.0) for w in ("BarTop", "BarBottom", "Title", "Caption", "Skip")]
g.exec_((entry, "then"), (once, "execute"))
g.exec_((once, "else"), g.set("bOut", "true"), g.set("T", 0.0), opacity(g, "Fade", 1.0), *hide, visible(g, "Rig", "false"), visible(g, "ToolM", "false"),
        (loop, "execute"))
g.exec_((loop, "LoopBody"), kill)
g.exec_((loop, "Completed"), (okac, "execute"))
g.exec_((okac, "then"), hush, (okw, "execute"))
g.exec_((okac, "else"), (okw, "execute"))
g.exec_((okw, "then"), back, inp, (hc, "execute"))
g.exec_((hc, "then"), ho)
g.flush(); compile_bp(bp)

# ------------------------------------------------------------------ StepShot(DT): camera move, lights, fades of the shot that is playing
func(bp, "StepShot", inputs=[("DT", "float")])
F = "StepShot"
entry, _ = entry_result(bp, F)
g = G(bp, F)
a = lambda: clamp(g, div(g, gv(g, "T"), R(g.call(KML, "FMax", A=gv(g, "Sec"), B=0.1))))
e = R(g.call(KML, "FInterpEaseInOut", A=0.0, B=1.0, Alpha=a(), Exponent=gv(g, "Ease")))
loc = R(g.call(KML, "VLerp", A=gv(g, "CF"), B=gv(g, "CT"), Alpha=e))
aim = R(g.call(KML, "VLerp", A=gv(g, "AF"), B=gv(g, "AT"), Alpha=e))
cam = g.call("SceneComponent", "K2_SetWorldLocationAndRotation", target=gv(g, "Cam"), NewLocation=loc,
             NewRotation=R(g.call(KML, "FindLookAtRotation", Start=loc, Target=aim)), bSweep="false", bTeleport="true")
mine = g.branch(R(g.call(KML, "NotEqual_ObjectObject", A=R(g.call("Controller", "GetViewTarget", target=pc(g))), B=me(g))))
take = g.call("PlayerController", "SetViewTargetWithBlend", target=pc(g), NewViewTarget=me(g), BlendTime=0.0)
la = clamp(g, div(g, sub_(g, e, gv(g, "LS")), R(g.call(KML, "FMax", A=sub_(g, 1.0, gv(g, "LS")), B=0.01))))
lit = g.call("KismetMaterialLibrary", "SetScalarParameterValue", ParameterName="LitZ",
             ParameterValue=R(g.call(KML, "Lerp", A=gv(g, "L0"), B=gv(g, "L1"), Alpha=la)),
             Collection="/Game/WindowCleaning/Environment/Materials/MPC_Stylize.MPC_Stylize")
fi = sub_(g, 1.0, div(g, gv(g, "T"), gv(g, "FadeSeconds")))
fo = div(g, sub_(g, gv(g, "T"), sub_(g, gv(g, "Sec"), gv(g, "FadeSeconds"))), gv(g, "FadeSeconds"))
fade = opacity(g, "Fade", clamp(g, R(g.call(KML, "FMax", A=fi, B=fo))))
isw = g.branch(R(g.call(KML, "Greater_IntInt", A=gv(g, "Wipe"), B=0)))
g.exec_((entry, "then"), cam, (mine, "execute"))
g.exec_((mine, "then"), take, lit)
g.exec_((mine, "else"), lit)
g.exec_(lit, fade, (isw, "execute"))
g.exec_((isw, "then"), g.key("FUNC BP_Intro_C::UpdateWipe", A=a(), DT=(entry, "DT")))
g.flush(); compile_bp(bp)

# ------------------------------------------------------------------ BeginPlay + Tick
# hand on the tool: the cleaner's ABP takes the hand bone in the tool's own space (05_character HAND_LOC / HAND_ROT, DT_Tools Grip)
hand = unreal.Transform(unreal.Vector(0.76, -5.94, 0.30), unreal.Rotator(pitch=2.86, yaw=-82.71, roll=-1.34), unreal.Vector(1, 1, 1)).inverse()
hr = hand.rotation.rotator()
HL = (-29.7 + hand.translation.x / TOOLK, hand.translation.y / TOOLK, 0.6 + hand.translation.z / TOOLK)
clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
bpl = g.event("ReceiveBeginPlay")
grp = g.call("Actor", "SetTickGroup", NewTickGroup="TG_PostUpdateWork")      # after the timers: ApplyCap (2 Hz) also writes LitZ
names = g.call("DataTableFunctionLibrary", "GetDataTableRowNames", Table=f"{TABLE}.DT_Intro")
cw = g.spawn("SPAWN K2Node_CreateWidget|Create Widget")
BS.set_node_pin_value(bp, "EventGraph", cw, "Class", f"{W}.WBP_Intro_C")
g.link(pc(g), (cw, "OwningPlayer"))
view = g.call("UserWidget", "AddToViewport", target=(cw, "ReturnValue"), ZOrder=40)
abp = g.node("cast", {"target_class": "ABP_Cleaner"}, {"Object": R(g.call("SkeletalMeshComponent", "GetAnimInstance", target=gv(g, "Body")))}, "cast")
an = lambda m, v: g.node("member_set", {"member": m, "class": "ABP_Cleaner_C"}, {"self": (abp, "AsABP Cleaner"), m: v}, "ms")
g.exec_(bpl, grp, names, g.set("Rows", (names, "OutRowNames")), (cw, "execute"))
g.exec_((cw, "then"), g.set("UI", (cw, "ReturnValue")), view, (abp, "execute"))
g.exec_((abp, "then"), an("ClipId", 5), an("IKAlpha", 1.0), an("ToolComp", gv(g, "ToolM")), an("HandToolLoc", vec3(g, *HL)),
        an("HandToolRot", R(g.call(KML, "MakeRotator", Roll=hr.roll, Pitch=hr.pitch, Yaw=hr.yaw))))
tick = g.event("ReceiveTick")
dt = (tick, "DeltaSeconds")
sT = g.set("T", add(g, gv(g, "T"), dt))
out = g.branch(gv(g, "bOut"))
wait = g.branch(R(g.call(KML, "Less_IntInt", A=gv(g, "Stage"), B=0)))
# fade back into the game, then sleep (the actor stays, so the HUD never starts a second film)
ofade = opacity(g, "Fade", clamp(g, sub_(g, 1.0, div(g, gv(g, "T"), gv(g, "OutSeconds")))))
over = g.branch(R(g.call(KML, "GreaterEqual_DoubleDouble", A=gv(g, "T"), B=gv(g, "OutSeconds"))))
gone = g.call("Widget", "RemoveFromParent", target=gv(g, "UI"))
sleep = g.call("Actor", "SetActorTickEnabled", bEnabled="false")
# wait for the pawn, then take over
ready = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_DoubleDouble", A=gv(g, "T"), B=gv(g, "WaitSeconds"))),
                          B=R(g.call(KSL, "IsValid", Object=pawn(g))))))
noinp = g.call("Actor", "DisableInput", target=pawn(g), PlayerController=pc(g))
hc, ho = hud_opacity(g, 0.0)
first = g.key("FUNC BP_Intro_C::StartShot", Idx=0)
# play: skip key -> end; shot over -> the next one or the end
key = lambda k: R(g.call("PlayerController", "WasInputKeyJustPressed", target=pc(g), Key=k))
skip = g.branch(R(g.call(KML, "BooleanOR", A=key("SpaceBar"), B=key("Enter"))))
step = g.key("FUNC BP_Intro_C::StepShot", DT=dt)
done = g.branch(R(g.call(KML, "GreaterEqual_DoubleDouble", A=gv(g, "T"), B=gv(g, "Sec"))))
nxt = R(g.call(KML, "Add_IntInt", A=gv(g, "Stage"), B=1))
more = g.branch(R(g.call(KML, "Less_IntInt", A=nxt, B=R(g.call("KismetArrayLibrary", "Array_Length", TargetArray=gv(g, "Rows"))))))
g.exec_(tick, sT, (out, "execute"))
g.exec_((out, "then"), ofade, (over, "execute"))
g.exec_((over, "then"), gone, sleep)
g.exec_((out, "else"), (wait, "execute"))
g.exec_((wait, "then"), (ready, "execute"))
g.exec_((ready, "then"), noinp, (hc, "execute"))
g.exec_((hc, "then"), ho, first)
g.exec_((hc, "CastFailed"), first)
g.exec_((wait, "else"), (skip, "execute"))
g.exec_((skip, "then"), g.key("FUNC BP_Intro_C::EndIntro"))
g.exec_((skip, "else"), step, (done, "execute"))
g.exec_((done, "then"), (more, "execute"))
g.exec_((more, "then"), g.key("FUNC BP_Intro_C::StartShot", Idx=nxt))
g.exec_((more, "else"), g.key("FUNC BP_Intro_C::EndIntro"))
g.flush()
ok = compile_bp(bp)
print("intro", ok)
if ok[0]:
    EAL.save_asset(bp)
