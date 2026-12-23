"""HUD goal line for the Grand Opening (docs/roadmap.md Phase 1.3): "Zone 2 / 14:  41 / 102 windows", plus the
start-of-game guidance (welcome card + "next step" line, see the guidance section below).

Adds GoalText as a fourth line of WBP_HUD's info box and UpdateGoal, which reads the replicated goal state from the
GameState (GoalZone / GoalZones / GoalDone / GoalNeed, written by BP_GlassManager on the server, 04b_glass.py), so the
line is right on the host, on clients and after a late join. The widget refreshes itself four times a second from its
own timer (Construct -> RefreshGoal): nothing in the character or in UpdateHUD changes.

Additive: touches only its own widget, function and event nodes. Run after 04_state_hud (WBP_HUD), 04b_glass (goal
variables) and 07_menu; re-run it after any of those. The cartoon skin (Tools/ui/ui_step2.py) knows GoalText too.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL, SL, TL = "KismetMathLibrary", "KismetSystemLibrary", "KismetStringLibrary", "KismetTextLibrary"
WS = unreal.WidgetService
GSC = "BP_CleaningGameState_C"
hud = "/Game/WindowCleaning/UI/WBP_HUD"
eg = "EventGraph"
assert BS.variable_exists("/Game/WindowCleaning/Blueprints/BP_CleaningGameState", "FoundTotal"), "goal / finds variables missing (run 04b_glass first)"

# ------------------------------------------------------------------ widget
if not WS.widget_exists(hud, "GoalText"):
    assert WS.add_component(hud, "TextBlock", "GoalText", "InfoBox", True), "GoalText"
WS.set_property(hud, "GoalText", "Text", "")
WS.set_property(hud, "GoalText", "Font.Size", "26")
WS.set_property(hud, "GoalText", "ShadowOffset", "(X=2.0,Y=2.0)")
WS.set_property(hud, "GoalText", "ShadowColorAndOpacity", "(R=0.0,G=0.0,B=0.0,A=0.8)")
WS.set_property(hud, "GoalText", "ColorAndOpacity", "(SpecifiedColor=(R=1.0,G=0.85,B=0.2,A=1.0),ColorUseRule=UseColor_Specified)")
WS.set_property(hud, "InfoBox", "Size Y", "240")      # five lines now (04_state_hud sets 160 for three)
# finds log (roadmap 3.4): "Mysteries found: 2 / 7" from GameState.FoundList / FoundTotal
if not WS.widget_exists(hud, "FindsText"):
    assert WS.add_component(hud, "TextBlock", "FindsText", "InfoBox", True), "FindsText"
WS.set_property(hud, "FindsText", "Text", "")
WS.set_property(hud, "FindsText", "Font.Size", "20")
WS.set_property(hud, "FindsText", "ShadowOffset", "(X=2.0,Y=2.0)")
WS.set_property(hud, "FindsText", "ColorAndOpacity", "(SpecifiedColor=(R=0.75,G=0.9,B=1.0,A=1.0),ColorUseRule=UseColor_Specified)")
compile_bp(hud)

# ------------------------------------------------------------------ UpdateGoal: GameState goal -> GoalText
func(hud, "UpdateGoal")
entry, _ = entry_result(hud, "UpdateGoal")
g = G(hud, "UpdateGoal")
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
mg = lambda m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
istr = lambda v: R(g.call(SL, "Conv_IntToString", InInt=v))
cat = lambda a, b: R(g.call(SL, "Concat_StrStr", A=a, B=b))
work = cat(cat(cat(cat(cat(cat(cat("Zone ", istr(R(g.call(KML, "Add_IntInt", A=mg("GoalZone"), B=1)))), " / "), istr(mg("GoalZones"))),
                       ":  "), istr(mg("GoalDone"))), " / "), cat(istr(mg("GoalNeed")), " windows"))
line = g.call(KML, "SelectString", A="", bPickA=R(g.call(KML, "LessEqual_IntInt", A=mg("GoalZones"), B=0)),
              B=R(g.call(KML, "SelectString", A="Tower clean - ride to the roof!", B=work,
                         bPickA=R(g.call(KML, "GreaterEqual_IntInt", A=mg("GoalZone"), B=mg("GoalZones"))))))
# after the Grand Opening (GameState.OpenedAt != 0, also after a reload) the goal is done: say so
line = g.call(KML, "SelectString", A="Skyline Tower is open! Free play", B=R(line),
              bPickA=R(g.call(KML, "NotEqual_DoubleDouble", A=mg("OpenedAt"), B=0.0)))
st = g.call("TextBlock", "SetText", target=R(g.get("GoalText"), "GoalText"), InText=R(g.call(TL, "Conv_StringToText", InString=R(line))))
nf = R(g.call("KismetArrayLibrary", "Array_Length", TargetArray=mg("FoundList")))
finds = g.call(KML, "SelectString", A="", bPickA=R(g.call(KML, "LessEqual_IntInt", A=mg("FoundTotal"), B=0)),
               B=cat(cat(cat("Mysteries found: ", istr(nf)), " / "), istr(mg("FoundTotal"))))
sf = g.call("TextBlock", "SetText", target=R(g.get("FindsText"), "FindsText"), InText=R(g.call(TL, "Conv_StringToText", InString=R(finds))))
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), st, sf)
g.flush()
compile_bp(hud)

# ================================================================== start-of-game guidance (developer, 2026-12-20:
# "no guidance at game start"). Welcome card (centre): story + goal, shown WelcomeSeconds after the HUD appears and gone
# at once when the player first steps onto the gondola. Step line (bottom centre): the next thing to do, from the
# owning character's state (street -> gondola -> rope). Both refreshed by the same 4 Hz timer (UpdateGuide).
CHC = "BP_CleanerCharacter_C"
TITLE = "SKYLINE TOWER  -  THE GRAND OPENING"
BODY = ("Ten years ago the tower's opening was cancelled the night before. Now the owner wants it open, "
        "and your crew has the job of a lifetime: every window, from the street to the roof.")
GOAL = ("Clean zone by zone. The gondola only rises once a zone is clean enough, "
        "and every finished zone lights up.")
STEP_FOOT = "Walk to the gondola and press E to step on"
STEP_GONDOLA = "R / F: gondola up / down   -   from 6 m up, hold E to climb onto your rope"
STEP_ROPE = "A / D: slide   -   W / S: rope   -   hold left mouse: clean   -   E by the gondola: get back on"

# ------------------------------------------------------------------ guide widgets (welcome card + step line)
def add(kind, name, parent):
    if not WS.widget_exists(hud, name):
        assert WS.add_component(hud, kind, name, parent, True), name
    WS.set_property(hud, name, "bIsVariable", "True")     # the graph reads them (SetVisibility / SetText)


def lay(name, ax, ay, px, py, sx, sy):
    for k, v in {"Anchor Min X": ax, "Anchor Max X": ax, "Anchor Min Y": ay, "Anchor Max Y": ay,
                 "Alignment X": ax, "Alignment Y": ay, "Position X": px, "Position Y": py, "Size X": sx, "Size Y": sy}.items():
        WS.set_property(hud, name, k, str(v))


add("Border", "WelcomeBg", "Root")
add("VerticalBox", "WelcomeBox", "Root")
for n in ("WelcomeTitle", "WelcomeBody", "WelcomeGoal", "WelcomeStart"):
    add("TextBlock", n, "WelcomeBox")
add("Border", "StepBg", "Root")
add("TextBlock", "StepText", "Root")
lay("WelcomeBg", 0.5, 0.42, 0, 0, 900, 360)
lay("WelcomeBox", 0.5, 0.42, 0, 0, 820, 300)
# wide enough for the longest step on one line (it wrapped into the key help line below at 1080 px, 2026-12-20)
lay("StepBg", 0.5, 1, 0, -58, 1360, 56)
lay("StepText", 0.5, 1, 0, -66, 1320, 40)
for n, z in (("WelcomeBg", 20), ("WelcomeBox", 21), ("StepBg", 10), ("StepText", 11)):
    WS.set_property(hud, n, "ZOrder", str(z))
for n, t in (("WelcomeTitle", TITLE), ("WelcomeBody", BODY), ("WelcomeGoal", GOAL), ("WelcomeStart", "Start: " + STEP_FOOT + ".")):
    WS.set_property(hud, n, "Text", t)
    WS.set_property(hud, n, "Justification", "Center")
    WS.set_property(hud, n, "AutoWrapText", "True")
WS.set_property(hud, "StepText", "Justification", "Center")
WS.set_property(hud, "StepText", "Text", "")
WS.set_property(hud, "StepText", "AutoWrapText", "True")   # never spill past the bar
for n in ("WelcomeBg", "WelcomeBox", "StepBg"):
    WS.set_property(hud, n, "Visibility", "HitTestInvisible")
# plain look first (works without the skin)
WS.set_property(hud, "WelcomeBg", "BrushColor", "(R=0.02,G=0.03,B=0.08,A=0.85)")
WS.set_property(hud, "StepBg", "BrushColor", "(R=0.02,G=0.03,B=0.08,A=0.7)")
for n, size in (("WelcomeTitle", 34), ("WelcomeBody", 22), ("WelcomeGoal", 22), ("WelcomeStart", 24), ("StepText", 24)):
    WS.set_property(hud, n, "Font.Size", str(size))
    WS.set_property(hud, n, "ShadowOffset", "(X=2.0,Y=2.0)")
YELLOW = "(SpecifiedColor=(R=1.0,G=0.78,B=0.1,A=1.0),ColorUseRule=UseColor_Specified)"
for n in ("WelcomeTitle", "WelcomeStart", "StepText"):
    WS.set_property(hud, n, "ColorAndOpacity", YELLOW)
compile_bp(hud)

# cartoon skin, when it is there (helpers only; ui_step2 itself is not run)
if EAL.does_asset_exist("/Game/WindowCleaning/UI/Fonts/F_LilitaOne"):
    exec(open(WC_ROOT + "/Tools/ui/ui_step2.py", encoding="utf-8").read().split("try:\n    # ----")[0])
    panel_bg(hud, "WelcomeBg", "T_Panel_Dark", margin=0.3, tint="(R=1.0,G=1.0,B=1.0,A=0.94)")
    panel_bg(hud, "StepBg", "T_Panel_Dark", margin=0.3, tint="(R=1.0,G=1.0,B=1.0,A=0.82)")
    font(hud, "WelcomeTitle", 38, color="(R=1.0,G=0.78,B=0.1,A=1.0)", outline=3)
    font(hud, "WelcomeBody", 24)
    font(hud, "WelcomeGoal", 24)
    font(hud, "WelcomeStart", 26, color="(R=1.0,G=0.78,B=0.1,A=1.0)")
    font(hud, "StepText", 24, color="(R=1.0,G=0.78,B=0.1,A=1.0)")
    print("skin", out)
for n, pad in (("WelcomeTitle", "(Left=0,Top=0,Right=0,Bottom=14)"), ("WelcomeBody", "(Left=0,Top=0,Right=0,Bottom=12)"),
               ("WelcomeGoal", "(Left=0,Top=0,Right=0,Bottom=18)")):
    WS.set_property(hud, n, "Slot.Padding", pad)
compile_bp(hud)

# ------------------------------------------------------------------ variables
var(hud, "WelcomeUntil", "float", "-1.0")       # game time the welcome card hides at (-1 = not started)
var(hud, "WelcomeSeconds", "float", "16.0", editable=True)
# the intro film (15_intro.py) tells the story and the goal now: the text card only shows without it
var(hud, "bWelcomeDone", "bool", "true" if EAL.does_asset_exist("/Game/WindowCleaning/Blueprints/BP_Intro") else "false")
compile_bp(hud)

# ------------------------------------------------------------------ UpdateGuide: welcome card + step line
func(hud, "UpdateGuide")
entry, _ = entry_result(hud, "UpdateGuide")
g = G(hud, "UpdateGuide")
gv = lambda n: R(g.get(n), n)
now = lambda: R(g.call(KSL, "GetGameTimeInSeconds"))
vis = lambda w, v: g.call("Widget", "SetVisibility", target=R(g.get(w), w), InVisibility=v)
pawn = g.call("UserWidget", "GetOwningPlayerPawn")
cast = g.node("cast", {"target_class": "BP_CleanerCharacter"}, {"Object": R(pawn)}, "cast")
ch = (cast, "AsBP Cleaner Character")
cm = lambda m: (g.node("member_get", {"member": m, "class": CHC}, {"self": ch}, "mg"), m)
# welcome: start the clock on the first update; done after WelcomeSeconds or once the player is on the gondola
first = g.branch(R(g.call(KML, "Less_DoubleDouble", A=gv("WelcomeUntil"), B=0.0)))
sUntil = g.set("WelcomeUntil", R(g.call(KML, "Add_DoubleDouble", A=now(), B=gv("WelcomeSeconds"))))
over = g.branch(R(g.call(KML, "BooleanOR", A=cm("bOnGondola"),
                         B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=now(), B=gv("WelcomeUntil"))))))
sDone = g.set("bWelcomeDone", "true")
hideW = [vis("WelcomeBg", "Collapsed"), vis("WelcomeBox", "Collapsed")]
showW = [vis("WelcomeBg", "HitTestInvisible"), vis("WelcomeBox", "HitTestInvisible")]
done = g.branch(gv("bWelcomeDone"))
# step line from the character's state
# gondola wins over on-foot: SpawnInGondola leaves bOnFoot set, so check it first
step = g.call(KML, "SelectString", A=STEP_GONDOLA, bPickA=cm("bOnGondola"),
              B=R(g.call(KML, "SelectString", A=STEP_FOOT, B=STEP_ROPE, bPickA=cm("bOnFoot"))))
st = g.call("TextBlock", "SetText", target=gv("StepText"), InText=R(g.call(TL, "Conv_StringToText", InString=R(step))))
showS = [vis("StepBg", "HitTestInvisible"), vis("StepText", "HitTestInvisible")]
hideS = [vis("StepBg", "Collapsed"), vis("StepText", "Collapsed")]
g.exec_((entry, "then"), (cast, "execute"))      # GetOwningPlayerPawn is pure
g.exec_((cast, "CastFailed"), *hideS, *hideW)
g.exec_((cast, "then"), (first, "execute"))
g.exec_((first, "then"), sUntil, (done, "execute"))
g.exec_((first, "else"), (done, "execute"))
g.exec_((done, "else"), (over, "execute"))
g.exec_((over, "then"), sDone, *hideW, st)
g.exec_((over, "else"), *showW, st)
g.exec_((done, "then"), *hideW, st)
g.exec_(st, *showS)
g.flush()
compile_bp(hud)

# ------------------------------------------------------------------ EventGraph: Construct -> 4 Hz timer -> UpdateGoal
# our own nodes from an earlier run go first (07_menu's Tick chain for the crew code is left alone)
# ================================================================== story note card (roadmap 3.2): June's note for a
# finished zone and the finale, from the replicated GameState NoteTitle / NoteText / NoteSerial (04b_glass.py). Shown
# NoteSeconds on every HUD when NoteSerial changes; a late joiner sees nothing old (SeenNote starts at the current one).
add("Border", "NoteBg", "Root")
add("VerticalBox", "NoteBox", "Root")
for n in ("NoteHead", "NoteBody"):
    add("TextBlock", n, "NoteBox")
# the notice line (04_state_hud: 1000 px, one line) ran off both screen edges with long team notices: wrap it in a
# column that clears the info panel (x 22..562 of 1920), up to 3 lines, and put the note card below that
lay("NoticeText", 0.5, 0, 0, 62, 780, 160)
WS.set_property(hud, "NoticeText", "AutoWrapText", "True")
lay("NoteBg", 0.5, 0, 0, 232, 860, 285)   # below the notice lines (NoticeText, top centre)
lay("NoteBox", 0.5, 0, 0, 254, 780, 245)     # four lines of note (June's first note, the finale) + the heading
for n, z in (("NoteBg", 18), ("NoteBox", 19)):
    WS.set_property(hud, n, "ZOrder", str(z))
for n in ("NoteHead", "NoteBody"):
    WS.set_property(hud, n, "Text", "")
    WS.set_property(hud, n, "Justification", "Center")
    WS.set_property(hud, n, "AutoWrapText", "True")
    WS.set_property(hud, n, "ShadowOffset", "(X=2.0,Y=2.0)")
WS.set_property(hud, "NoteHead", "Font.Size", "22")
WS.set_property(hud, "NoteHead", "ColorAndOpacity", YELLOW)
WS.set_property(hud, "NoteHead", "Slot.Padding", "(Left=0,Top=0,Right=0,Bottom=10)")
WS.set_property(hud, "NoteBody", "Font.Size", "22")
WS.set_property(hud, "NoteBg", "BrushColor", "(R=0.02,G=0.03,B=0.08,A=0.85)")
for n in ("NoteBg", "NoteBox"):
    WS.set_property(hud, n, "Visibility", "Collapsed")
if EAL.does_asset_exist("/Game/WindowCleaning/UI/Fonts/F_LilitaOne"):
    exec(open(WC_ROOT + "/Tools/ui/ui_step2.py", encoding="utf-8").read().split("try:\n    # ----")[0])
    panel_bg(hud, "NoteBg", "T_Panel_Dark", margin=0.3, tint="(R=1.0,G=1.0,B=1.0,A=0.94)")
    font(hud, "NoteHead", 24, color="(R=1.0,G=0.78,B=0.1,A=1.0)")
    font(hud, "NoteBody", 24)
compile_bp(hud)
var(hud, "SeenNote", "int", "-1")          # -1 = not synced yet: the first update only remembers the current note
var(hud, "NoteUntil", "float", "-1.0")
var(hud, "NoteSeconds", "float", "18.0", editable=True)
compile_bp(hud)

func(hud, "UpdateNote")
entry, _ = entry_result(hud, "UpdateNote")
g = G(hud, "UpdateNote")
gv = lambda n: R(g.get(n), n)
now = lambda: R(g.call(KSL, "GetGameTimeInSeconds"))
vis = lambda w, v: g.call("Widget", "SetVisibility", target=R(g.get(w), w), InVisibility=v)
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
mg = lambda m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
first = g.branch(R(g.call(KML, "Less_IntInt", A=gv("SeenNote"), B=0)))
sync = g.set("SeenNote", mg("NoteSerial"))
fresh = g.branch(R(g.call(KML, "NotEqual_IntInt", A=mg("NoteSerial"), B=gv("SeenNote"))))
seen = g.set("SeenNote", mg("NoteSerial"))
txt = lambda w, m: g.call("TextBlock", "SetText", target=R(g.get(w), w), InText=R(g.call(TL, "Conv_StringToText", InString=mg(m))))
tH, tB = txt("NoteHead", "NoteTitle"), txt("NoteBody", "NoteText")
until = g.set("NoteUntil", R(g.call(KML, "Add_DoubleDouble", A=now(), B=gv("NoteSeconds"))))
showing = g.branch(R(g.call(KML, "Less_DoubleDouble", A=now(), B=gv("NoteUntil"))))
show = [vis("NoteBg", "HitTestInvisible"), vis("NoteBox", "HitTestInvisible")]
hide = [vis("NoteBg", "Collapsed"), vis("NoteBox", "Collapsed")]
g.exec_((entry, "then"), (gsc, "execute"))
g.exec_((gsc, "then"), (first, "execute"))
g.exec_((first, "then"), sync, (showing, "execute"))
g.exec_((first, "else"), (fresh, "execute"))
AUD = "/Game/WindowCleaning/Audio"
HAS_AUDIO = EAL.does_asset_exist(f"{AUD}/S_Find")
if HAS_AUDIO:   # a found mystery sparkles, a finished zone / the opening gets the fanfare
    isfind = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=mg("NoteKind"), B=1)))
    pfind = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/S_Find.S_Find")
    pzone = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/S_ZoneClear.S_ZoneClear")
    g.exec_((fresh, "then"), seen, tH, tB, until, (isfind, "execute"))
    g.exec_((isfind, "then"), pfind, (showing, "execute"))
    if EAL.does_asset_exist(f"{AUD}/Music/M_Opening"):
        for _n, _t, _d in (("MusicAC", "UAudioComponent", ""), ("MusicStage", "int", "0")):
            var(hud, _n, _t, _d)          # also declared with UpdateSounds below; UpdateNote is built first
        isopen = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=mg("NoteKind"), B=2)))
        fade = g.call("AudioComponent", "FadeOut", target=R(g.get("MusicAC"), "MusicAC"), FadeOutDuration=2.0, FadeVolumeLevel=0.0)
        popen = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/Music/M_Opening.M_Opening", VolumeMultiplier=0.8)
        sOpen = g.set("MusicStage", 3)
        g.exec_((isfind, "else"), (isopen, "execute"))
        g.exec_((isopen, "then"), fade, popen, sOpen, (showing, "execute"))
        g.exec_((isopen, "else"), pzone, (showing, "execute"))
    else:
        g.exec_((isfind, "else"), pzone, (showing, "execute"))
else:
    g.exec_((fresh, "then"), seen, tH, tB, until, (showing, "execute"))
g.exec_((fresh, "else"), (showing, "execute"))
g.exec_((showing, "then"), *show)
g.exec_((showing, "else"), *hide)
g.flush()
compile_bp(hud)

# ================================================================== sounds that belong to this player's screen (09_audio):
# S_Scrub loops while the owning cleaner scrubs with the tool on the glass (paused otherwise); S_WindGust when a gust
# starts (GameState.GustStartAt, server clock); S_Locked with the team notice "The gondola is locked ...".
if HAS_AUDIO:
    var(hud, "ScrubAC", "UAudioComponent")
    var(hud, "MusicAC", "UAudioComponent")
    var(hud, "MusicStage", "int", "0")          # 0 nothing yet, 1 theme playing, 2 work loop, 3 opening
    var(hud, "MusicVolume", "float", "0.35", editable=True)
    var(hud, "SeenGust", "float", "0.0")
    var(hud, "SeenNotice", "int", "-1")
    compile_bp(hud)
    MUS = AUD + "/Music"
    HAS_MUSIC = EAL.does_asset_exist(f"{MUS}/M_Work") and EAL.does_asset_exist(f"{MUS}/M_Theme")
    HAS_HIGH = EAL.does_asset_exist(f"{MUS}/M_High")
    var(hud, "MusicHighZ", "float", "70000.0", editable=True)    # cm: the cloud deck starts at 0.7 km (06_level.py)
    var(hud, "MusicFade", "float", "3.0", editable=True)          # s, cross-fade between the work loop and M_High
    compile_bp(hud)
    if HAS_MUSIC:
        # stage 0 -> theme once (1); theme over -> work loop (2); above MusicHighZ -> M_High (4) and back below
        # MusicHighZ - 50 m -> work loop again; stage 3 (the opening) is set by UpdateNote and never left.
        func(hud, "UpdateMusic")
        entry, _ = entry_result(hud, "UpdateMusic")
        g = G(hud, "UpdateMusic")
        gv = lambda n: R(g.get(n), n)
        st0 = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=gv("MusicStage"), B=0)))
        st1 = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "EqualEqual_IntInt", A=gv("MusicStage"), B=1)),
                                 B=R(g.call(KML, "Not_PreBool", A=R(g.call("AudioComponent", "IsPlaying", target=gv("MusicAC"))))))))
        th = g.call("GameplayStatics", "SpawnSound2D", Sound=f"{MUS}/M_Theme.M_Theme", VolumeMultiplier=gv("MusicVolume"), bAutoDestroy="false")
        s1 = [g.set("MusicAC", (th, "ReturnValue")), g.set("MusicStage", 1)]
        wk = g.call("GameplayStatics", "SpawnSound2D", Sound=f"{MUS}/M_Work.M_Work", VolumeMultiplier=gv("MusicVolume"), bAutoDestroy="false")
        s2 = [g.set("MusicAC", (wk, "ReturnValue")), g.set("MusicStage", 2)]
        g.exec_((entry, "then"), (st0, "execute"))
        g.exec_((st0, "then"), th, *s1)
        g.exec_((st0, "else"), (st1, "execute"))
        g.exec_((st1, "then"), wk, *s2)
        if HAS_HIGH:
            pawn = R(g.call("UserWidget", "GetOwningPlayerPawn"))
            okp = g.branch(R(g.call(KSL, "IsValid", Object=pawn)))
            z = (g.node("function_call", {"class": KML, "function": "BreakVector"},
                        {"InVec": R(g.call("Actor", "K2_GetActorLocation", target=pawn))}, "c"), "Z")
            up = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "EqualEqual_IntInt", A=gv("MusicStage"), B=2)),
                                   B=R(g.call(KML, "Greater_DoubleDouble", A=z, B=gv("MusicHighZ"))))))
            down = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "EqualEqual_IntInt", A=gv("MusicStage"), B=4)),
                                     B=R(g.call(KML, "Less_DoubleDouble", A=z,
                                                B=R(g.call(KML, "Subtract_DoubleDouble", A=gv("MusicHighZ"), B=5000.0)))))))
            fo1 = g.call("AudioComponent", "FadeOut", target=gv("MusicAC"), FadeOutDuration=gv("MusicFade"), FadeVolumeLevel=0.0)
            hi = g.call("GameplayStatics", "SpawnSound2D", Sound=f"{MUS}/M_High.M_High", VolumeMultiplier=gv("MusicVolume"), bAutoDestroy="false")
            fi1 = g.call("AudioComponent", "FadeIn", target=(hi, "ReturnValue"), FadeInDuration=gv("MusicFade"), FadeVolumeLevel=1.0)
            s4 = [g.set("MusicAC", (hi, "ReturnValue")), g.set("MusicStage", 4)]
            fo2 = g.call("AudioComponent", "FadeOut", target=gv("MusicAC"), FadeOutDuration=gv("MusicFade"), FadeVolumeLevel=0.0)
            wk2 = g.call("GameplayStatics", "SpawnSound2D", Sound=f"{MUS}/M_Work.M_Work", VolumeMultiplier=gv("MusicVolume"), bAutoDestroy="false")
            fi2 = g.call("AudioComponent", "FadeIn", target=(wk2, "ReturnValue"), FadeInDuration=gv("MusicFade"), FadeVolumeLevel=1.0)
            s2b = [g.set("MusicAC", (wk2, "ReturnValue")), g.set("MusicStage", 2)]
            g.exec_((st1, "else"), (okp, "execute"))
            g.exec_((okp, "then"), (up, "execute"))
            g.exec_((up, "then"), fo1, hi, fi1, *s4)
            g.exec_((up, "else"), (down, "execute"))
            g.exec_((down, "then"), fo2, wk2, fi2, *s2b)
        g.flush()
        compile_bp(hud)
    func(hud, "UpdateSounds")
    entry, _ = entry_result(hud, "UpdateSounds")
    g = G(hud, "UpdateSounds")
    gv = lambda n: R(g.get(n), n)
    gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
    gsr = (gsc, "AsBP Cleaning Game State")
    mg = lambda m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
    pc = g.node("cast", {"target_class": "BP_CleanerCharacter"}, {"Object": R(g.call("UserWidget", "GetOwningPlayerPawn"))}, "cast")
    ch = (pc, "AsBP Cleaner Character")
    cm = lambda m: (g.node("member_get", {"member": m, "class": CHC}, {"self": ch}, "mg"), m)
    # scrub loop
    want = g.call(KML, "BooleanAND", A=cm("bCleaning"), B=cm("bToolOnGlass"))
    has = g.branch(R(g.call(KSL, "IsValid", Object=gv("ScrubAC"))))
    mk = g.call("GameplayStatics", "SpawnSound2D", Sound=f"{AUD}/S_Scrub.S_Scrub", VolumeMultiplier=0.7, bAutoDestroy="false")
    sAC = g.set("ScrubAC", (mk, "ReturnValue"))
    pause = g.call("AudioComponent", "SetPaused", target=gv("ScrubAC"), bPause=R(g.call(KML, "Not_PreBool", A=R(want))))
    # wind gust
    now = R(g.call("GameStateBase", "GetServerWorldTimeSeconds", target=gsr))
    gust = g.branch(R(g.call(KML, "BooleanAND",
                             A=R(g.call(KML, "Greater_DoubleDouble", A=mg("GustStartAt"), B=R(g.get("SeenGust"), "SeenGust"))),
                             B=R(g.call(KML, "GreaterEqual_DoubleDouble", A=now, B=mg("GustStartAt"))))))
    sGust = g.set("SeenGust", mg("GustStartAt"))
    wplay = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/S_WindGust.S_WindGust", VolumeMultiplier=0.6)
    # locked notice
    first = g.branch(R(g.call(KML, "Less_IntInt", A=gv("SeenNotice"), B=0)))
    sync = g.set("SeenNotice", mg("NoticeSerial"))
    newn = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "NotEqual_IntInt", A=mg("NoticeSerial"), B=gv("SeenNotice"))),
                             B=R(g.call("KismetStringLibrary", "StartsWith", SourceString=mg("LastNotice"), InPrefix="The gondola is locked")))))
    seenN = g.set("SeenNotice", mg("NoticeSerial"))
    seenO = g.set("SeenNotice", mg("NoticeSerial"))
    lplay = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/S_Locked.S_Locked", VolumeMultiplier=0.6)
    g.exec_((entry, "then"), (gsc, "execute"))
    g.exec_((gsc, "then"), (pc, "execute"))
    g.exec_((pc, "then"), (has, "execute"))
    g.exec_((pc, "CastFailed"), (gust, "execute"))
    g.exec_((has, "else"), mk, sAC, pause, (gust, "execute"))
    g.exec_((has, "then"), pause, (gust, "execute"))
    g.exec_((gust, "then"), sGust, wplay, (first, "execute"))
    g.exec_((gust, "else"), (first, "execute"))
    g.exec_((first, "then"), sync)
    g.exec_((first, "else"), (newn, "execute"))
    g.exec_((newn, "then"), seenN, lplay)
    g.exec_((newn, "else"), seenO)
    if HAS_MUSIC:   # stage 0 -> theme once; theme over -> work loop (stage 3, the opening, is set by UpdateNote)
        tail = g.key("FUNC WBP_HUD_C::UpdateMusic")
        for src in (sync, lplay, seenO):
            g.exec_(src, tail)
    g.flush()
    compile_bp(hud)

# ================================================================== rope creak + purchase ding (09_audio), local only:
# S_RopeCreak (a light zip + clink) when this player's feet land on the glass from a swing, at most every 2.5-4 s and
# quiet. It used to fire on fast swings too, i.e. all the way down a rappel, and sounded like a growl (developer);
# S_Buy when the local player's tool / upgrade levels or the team's lift level go up (a purchase went through).
HAS_FEEL = HAS_AUDIO and EAL.does_asset_exist(f"{AUD}/S_RopeCreak") and EAL.does_asset_exist(f"{AUD}/S_Buy")
if HAS_FEEL:
    var(hud, "PrevOnWall", "bool", "false")
    var(hud, "CreakNext", "float", "0.0")
    var(hud, "CreakSpeed", "float", "300.0", editable=True)     # cm/s swing speed that makes the rope creak
    var(hud, "SeenBuy", "int", "-1")
    compile_bp(hud)
    func(hud, "UpdateFeel")
    entry, _ = entry_result(hud, "UpdateFeel")
    g = G(hud, "UpdateFeel")
    gv = lambda n: R(g.get(n), n)
    pc = g.node("cast", {"target_class": "BP_CleanerCharacter"}, {"Object": R(g.call("UserWidget", "GetOwningPlayerPawn"))}, "cast")
    ch = (pc, "AsBP Cleaner Character")
    cm = lambda m: (g.node("member_get", {"member": m, "class": CHC}, {"self": ch}, "mg"), m)
    NOT = lambda a: R(g.call(KML, "Not_PreBool", A=a))
    AND = lambda a, b: R(g.call(KML, "BooleanAND", A=a, B=b))
    onrope = AND(AND(NOT(cm("bOnGondola")), NOT(cm("bOnFoot"))), NOT(cm("bFallen")))
    now = R(g.call("GameplayStatics", "GetTimeSeconds"))
    land = AND(cm("bOnWall"), NOT(gv("PrevOnWall")))
    creak = g.branch(AND(AND(onrope, land), R(g.call(KML, "Greater_DoubleDouble", A=now, B=gv("CreakNext")))))
    cplay = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/S_RopeCreak.S_RopeCreak", VolumeMultiplier=0.35,
                   PitchMultiplier=R(g.call(KML, "RandomFloatInRange", Min=0.95, Max=1.08)))
    cnext = g.set("CreakNext", R(g.call(KML, "Add_DoubleDouble", A=now, B=R(g.call(KML, "RandomFloatInRange", Min=2.5, Max=4.0)))))
    pwall = g.set("PrevOnWall", cm("bOnWall"))
    # purchases: sum of the local player's levels + the team lift level
    psc = g.node("cast", {"target_class": "BP_CleanerPlayerState"},
                 {"Object": (g.node("member_get", {"member": "PlayerState", "class": "Pawn"}, {"self": ch}, "mg"), "PlayerState")}, "cast")
    ps = (psc, "AsBP Cleaner Player State")
    pm = lambda m: (g.node("member_get", {"member": m, "class": "BP_CleanerPlayerState_C"}, {"self": ps}, "mg"), m)
    gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
    lift = (g.node("member_get", {"member": "LiftLvl", "class": GSC}, {"self": (gsc, "AsBP Cleaning Game State")}, "mg"), "LiftLvl")
    ADD = lambda a, b: R(g.call(KML, "Add_IntInt", A=a, B=b))
    sig = ADD(ADD(ADD(pm("ToolIndex"), pm("TrolleyLvl")), ADD(pm("WinchLvl"), pm("PushLvl"))), lift)
    bought = g.branch(AND(R(g.call(KML, "GreaterEqual_IntInt", A=gv("SeenBuy"), B=0)),
                          R(g.call(KML, "Greater_IntInt", A=sig, B=gv("SeenBuy")))))
    bplay = g.call("GameplayStatics", "PlaySound2D", Sound=f"{AUD}/S_Buy.S_Buy", VolumeMultiplier=0.55)
    sb1, sb2 = g.set("SeenBuy", sig), g.set("SeenBuy", sig)
    g.exec_((entry, "then"), (pc, "execute"))
    g.exec_((pc, "then"), (creak, "execute"))
    g.exec_((creak, "then"), cplay, cnext, pwall)
    g.exec_((creak, "else"), pwall)
    g.exec_(pwall, (psc, "execute"))
    g.exec_((psc, "then"), (gsc, "execute"))
    g.exec_((gsc, "then"), (bought, "execute"))
    g.exec_((bought, "then"), bplay, sb1)
    g.exec_((bought, "else"), sb2)
    g.flush()
    compile_bp(hud)

# ================================================================== wind streaks (10_wind_fx.py): one local
# BP_WindStreaks per player screen, spawned when the HUD is built if there is none yet
WIND = "/Game/WindowCleaning/Blueprints/BP_WindStreaks"
if EAL.does_asset_exist(WIND):
    wcls = f"{WIND}.BP_WindStreaks_C"
    func(hud, "EnsureWind")
    entry, _ = entry_result(hud, "EnsureWind")
    g = G(hud, "EnsureWind")
    gac = g.call("GameplayStatics", "GetActorOfClass", ActorClass=wcls)     # not pure in 5.8: needs the exec wire
    have = g.branch(R(g.call(KSL, "IsValid", Object=R(gac))))
    sp = g.spawn("SPAWN K2Node_SpawnActorFromClass|Spawn Actor from Class")
    assert BS.set_node_pin_value(hud, "EnsureWind", sp, "Class", wcls), "wind spawn class"
    g.link(R(g.call(KML, "MakeTransform")), (sp, "SpawnTransform"))      # identity; the actor follows the camera
    BS.set_node_pin_value(hud, "EnsureWind", sp, "CollisionHandlingOverride", "AlwaysSpawn")
    g.exec_((entry, "then"), gac, (have, "execute"))
    g.exec_((have, "else"), (sp, "execute"))
    g.flush()
    compile_bp(hud)

# ================================================================== more local, per-screen actors, spawned once like the
# wind streaks: BP_Ceremony (12_ceremony.py, the Grand Opening on the roof, reads GameState.OpenedAt) and BP_CloudMist
# (13_cloud_mist.py, low visibility inside the cloud deck). Each gets an Ensure<Name> function run from Construct.
LOCAL_ACTORS = [(fn, f"/Game/WindowCleaning/Blueprints/{bpn}") for fn, bpn in (("EnsureCeremony", "BP_Ceremony"), ("EnsureMist", "BP_CloudMist"), ("EnsureIntro", "BP_Intro"))
                if EAL.does_asset_exist(f"/Game/WindowCleaning/Blueprints/{bpn}")]
for fn, path in LOCAL_ACTORS:
    ccls = f"{path}.{path.rsplit('/', 1)[1]}_C"
    func(hud, fn)
    entry, _ = entry_result(hud, fn)
    g = G(hud, fn)
    gac = g.call("GameplayStatics", "GetActorOfClass", ActorClass=ccls)
    have = g.branch(R(g.call(KSL, "IsValid", Object=R(gac))))
    sp = g.spawn("SPAWN K2Node_SpawnActorFromClass|Spawn Actor from Class")
    assert BS.set_node_pin_value(hud, fn, sp, "Class", ccls), f"{fn} spawn class"
    g.link(R(g.call(KML, "MakeTransform")), (sp, "SpawnTransform"))     # each one places itself
    BS.set_node_pin_value(hud, fn, sp, "CollisionHandlingOverride", "AlwaysSpawn")
    g.exec_((entry, "then"), gac, (have, "execute"))
    g.exec_((have, "else"), (sp, "execute"))
    g.flush()
    compile_bp(hud)

for n in BS.get_nodes_in_graph(hud, eg, 0, "", False):
    t = (n.node_title or "").splitlines()[0] if n.node_title else ""
    if t in ("Event Construct", "RefreshGoal", "Set Timer by Event", "Update Goal", "Update Guide", "Update Note", "Update Sounds", "Ensure Wind",
             "Update Feel", "Ensure Ceremony", "Ensure Mist", "Ensure Intro"):
        BS.delete_node(hud, eg, n.node_id)
g = G(hud, eg)
con = g.event("Construct")
tmr = g.call(KSL, "K2_SetTimerDelegate", Time=0.25, bLooping="true")
ev = g.node("custom_event", {"name": "RefreshGoal"}, {}, "ce")
g.link((ev, "OutputDelegate"), (tmr, "Delegate"))
upd0, upd1 = g.key("FUNC WBP_HUD_C::UpdateGoal"), g.key("FUNC WBP_HUD_C::UpdateGoal")
gd0, gd1 = g.key("FUNC WBP_HUD_C::UpdateGuide"), g.key("FUNC WBP_HUD_C::UpdateGuide")
nt0, nt1 = g.key("FUNC WBP_HUD_C::UpdateNote"), g.key("FUNC WBP_HUD_C::UpdateNote")
if EAL.does_asset_exist("/Game/WindowCleaning/Blueprints/BP_WindStreaks"):
    _ew = g.key("FUNC WBP_HUD_C::EnsureWind")
    g.exec_(con, _ew)
    con = _ew                         # Construct -> EnsureWind -> the rest
for _fn, _p in LOCAL_ACTORS:              # Construct -> EnsureWind -> EnsureCeremony -> EnsureMist -> the rest
    _ec = g.key(f"FUNC WBP_HUD_C::{_fn}")
    g.exec_(con, _ec)
    con = _ec
if HAS_AUDIO:
    g.exec_(con, upd0, gd0, nt0, tmr)
    _snd = [g.key("FUNC WBP_HUD_C::UpdateSounds")] + ([g.key("FUNC WBP_HUD_C::UpdateFeel")] if HAS_FEEL else [])
    g.exec_(ev, upd1, gd1, nt1, *_snd)
else:
    g.exec_(con, upd0, gd0, nt0, tmr)
    g.exec_(ev, upd1, gd1, nt1)
g.flush()

# same look as the other info lines when the cartoon skin is there (helpers only; ui_step2 itself is not run)
if EAL.does_asset_exist("/Game/WindowCleaning/UI/Fonts/F_LilitaOne") and WS.widget_exists(hud, "InfoBg"):
    exec(open(WC_ROOT + "/Tools/ui/ui_step2.py", encoding="utf-8").read().split("try:\n    # ----")[0])
    place(hud, "InfoBg", 0, 0, 22, 18, 540, 286)
    place(hud, "InfoBox", 0, 0, 52, 30, 500, 250)
    font(hud, "GoalText", 26, color="(R=1.0,G=0.78,B=0.1,A=1.0)")
    font(hud, "FindsText", 22, color="(R=0.75,G=0.9,B=1.0,A=1.0)")
    print("skin", out)
ok = compile_bp(hud)
print("goal hud", ok, [(n.node_type, (n.node_title or "").splitlines()[0]) for n in BS.get_nodes_in_graph(hud, eg, 0, "", False)
                       if (n.node_title or "").splitlines()[0] in ("Event Construct", "RefreshGoal", "Set Timer by Event", "Update Goal")])
if ok[0]:
    EAL.save_asset(hud)
