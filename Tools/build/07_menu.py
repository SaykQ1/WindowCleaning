"""O3: main menu + in-game menu over UWCOnlineSubsystem (EOS login, host with join code, join by code, session list).

Builds:
  WBP_SessionRow    one open session: "CODE   3 / 8 players" + Join (JoinFoundSession(Index))
  WBP_MainMenu      login on open, Host, join-code box, session list + Refresh, Quit; status line shows errors
  WBP_GameMenu      in-game overlay (M / Esc): crew code, Resume, Leave to menu (LeaveSession + open L_MainMenu)
  BP_MenuPC / BP_MenuGameMode   menu map: no pawn, menu widget, UI-only input
  BP_CleanerPC      gameplay controller: IA_Menu opens WBP_GameMenu (set as BP_CleanerGameMode's controller)
  WBP_HUD           CodeText top right ("Crew code: XXXXXX" while in a session)
  L_MainMenu        empty map with the menu game mode (GameDefaultMap in DefaultEngine.ini)
Run after 01_input (IA_Menu), 04_state_hud (WBP_HUD) and 06_level (BP_CleanerGameMode); run 14_settings after it.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML, KSL, SL, TL = "KismetMathLibrary", "KismetSystemLibrary", "KismetStringLibrary", "KismetTextLibrary"
WS = unreal.WidgetService
UI, BPD, IN = "/Game/WindowCleaning/UI", "/Game/WindowCleaning/Blueprints", "/Game/WindowCleaning/Input"
MENU_MAP, GAME_MAP = "/Game/WindowCleaning/Maps/L_MainMenu", "/Game/WindowCleaning/Maps/L_P0_Facade"
SUB_KEY = "SPAWN K2Node_GetSubsystem|Get WCOnlineSubsystem"
OS = "WCOnlineSubsystem"
eg = "EventGraph"

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
    raise RuntimeError("the open level has unsaved changes - save it first (a load would pop a save dialog)")


def ensure_widget(path):
    if not EAL.does_asset_exist(path):
        folder, name = path.rsplit("/", 1)
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property("parent_class", unreal.UserWidget)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.WidgetBlueprint, f)


def wadd(w, kind, name, parent, is_var=False):
    if not WS.widget_exists(w, name):
        assert WS.add_component(w, kind, name, parent, is_var), f"widget {name}"


def place(w, name, ax, ay, px, py, sx, sy, alx=None, aly=None):
    for k, v in {"Anchor Min X": ax, "Anchor Max X": ax, "Anchor Min Y": ay, "Anchor Max Y": ay,
                 "Alignment X": ax if alx is None else alx, "Alignment Y": ay if aly is None else aly,
                 "Position X": px, "Position Y": py, "Size X": sx, "Size Y": sy}.items():
        WS.set_property(w, name, k, str(v))


def fill(w, name):
    for k, v in {"Anchor Min X": 0, "Anchor Min Y": 0, "Anchor Max X": 1, "Anchor Max Y": 1,
                 "Offset Left": 0, "Offset Top": 0, "Offset Right": 0, "Offset Bottom": 0}.items():
        WS.set_property(w, name, k, str(v))


def text(w, name, parent, txt, size, is_var=False):
    wadd(w, "TextBlock", name, parent, is_var)
    WS.set_property(w, name, "Text", txt)
    WS.set_property(w, name, "Font.Size", str(size))


def button(w, name, parent, label, size=22):
    wadd(w, "Button", name, parent, True)
    text(w, f"{name}_Txt", name, label, size)
    WS.set_property(w, f"{name}_Txt", "Justification", "Center")


def panel(w, sx, sy):
    wadd(w, "CanvasPanel", "Root", "")
    wadd(w, "Border", "Bg", "Root")
    fill(w, "Bg")
    wadd(w, "Border", "Panel", "Root")
    place(w, "Panel", 0.5, 0.5, 0, 0, sx, sy)
    WS.set_property(w, "Panel", "BrushColor", "(R=0.02,G=0.03,B=0.05,A=0.92)")
    WS.set_property(w, "Panel", "Padding", "(Left=36,Top=28,Right=36,Bottom=28)")
    wadd(w, "VerticalBox", "List", "Panel")


def gap(w, name, top):
    WS.set_property(w, name, "Padding", f"(Left=0,Top={top},Right=0,Bottom=0)")


def set_text(g, widget_var, string_pin):
    return g.call("TextBlock", "SetText", target=R(g.get(widget_var), widget_var),
                  InText=R(g.call(TL, "Conv_StringToText", InString=string_pin)))


def concat(g, a, b):
    return R(g.call(SL, "Concat_StrStr", A=a, B=b))


def online(g):
    return (g.spawn(SUB_KEY), "ReturnValue")


def on_click(w, btn, y):
    ev = BS.create_component_bound_event(w, eg, btn, "OnClicked", 0, y)
    assert ev, f"bind {btn}"
    return ev


def bind(w, delegate, event_name, params, y):
    """Custom event bound to the Online variable's delegate (params must match the C++ signature)."""
    b = BS.add_delegate_bind_on_variable(w, eg, "Online", delegate, 0, y)
    c = BS.add_custom_event_node(w, eg, event_name, 400, y)
    assert b and c, f"bind {delegate}"
    for n, t in params:
        assert BS.add_custom_event_input(w, eg, c, n, t), f"{event_name}.{n}"
    assert BS.connect_nodes(w, eg, c, "OutputDelegate", b, "Delegate"), f"wire {delegate}"
    return b, c


# ================================================================== WBP_SessionRow
row = f"{UI}/WBP_SessionRow"
ensure_widget(row)
wadd(row, "HorizontalBox", "RowBox", "")
text(row, "Label", "RowBox", "CODE   1 / 8 players", 22, True)
WS.set_property(row, "Label", "Size Rule", "Fill")
WS.set_property(row, "Label", "Padding", "(Left=0,Top=6,Right=12,Bottom=6)")
button(row, "Btn_Join", "RowBox", "Join", 18)
compile_bp(row)
var(row, "Index", "int", "0")
clear_graph(row, eg)
func(row, "Setup", inputs=[("InIndex", "int"), ("InLabel", "FString")])
entry, _ = entry_result(row, "Setup")
g = G(row, "Setup")
s = g.set("Index", (entry, "InIndex"))
t = set_text(g, "Label", (entry, "InLabel"))
g.exec_((entry, "then"), s, t)
g.flush()
ev = on_click(row, "Btn_Join", 0)
g = G(row, eg)
on = online(g)
j = g.call(OS, "JoinFoundSession", target=on, Index=R(g.get("Index"), "Index"))
g.exec_((ev, "then"), j)
g.flush(layout=False)
print("session row", compile_bp(row)); EAL.save_asset(row)

# ================================================================== WBP_MainMenu
mm = f"{UI}/WBP_MainMenu"
ensure_widget(mm)
panel(mm, 720, 780)
WS.set_property(mm, "Bg", "BrushColor", "(R=0.18,G=0.42,B=0.75,A=1.0)")
text(mm, "Title", "List", "WINDOW CLEANING CO-OP", 40)
text(mm, "StatusText", "List", "Logging in...", 18, True)
gap(mm, "StatusText", 6)
WS.set_property(mm, "StatusText", "ColorAndOpacity", "(SpecifiedColor=(R=1.0,G=0.85,B=0.2,A=1.0),ColorUseRule=UseColor_Specified)")
WS.set_property(mm, "StatusText", "AutoWrapText", "True")
button(mm, "Btn_Host", "List", "HOST A NEW CREW", 26)
gap(mm, "Btn_Host", 26)
text(mm, "JoinHeader", "List", "Join a crew with its code", 20)
gap(mm, "JoinHeader", 24)
wadd(mm, "HorizontalBox", "JoinRow", "List")
wadd(mm, "EditableTextBox", "CodeBox", "JoinRow", True)
WS.set_property(mm, "CodeBox", "HintText", "ABC123 or host IP")   # LAN mode: the code is the host IP
WS.set_property(mm, "CodeBox", "Size Rule", "Fill")
WS.set_property(mm, "CodeBox", "Padding", "(Left=0,Top=0,Right=12,Bottom=0)")
button(mm, "Btn_Join", "JoinRow", "JOIN")
wadd(mm, "HorizontalBox", "ListHeader", "List")
gap(mm, "ListHeader", 24)
text(mm, "ListTitle", "ListHeader", "Open crews", 20)
WS.set_property(mm, "ListTitle", "Size Rule", "Fill")
button(mm, "Btn_Refresh", "ListHeader", "Refresh", 16)
wadd(mm, "ScrollBox", "ListScroll", "List")
WS.set_property(mm, "ListScroll", "Size Rule", "Fill")
wadd(mm, "VerticalBox", "SessionList", "ListScroll", True)
button(mm, "Btn_Quit", "List", "Quit", 18)
gap(mm, "Btn_Quit", 16)
BS.set_property(mm, "bIsFocusable", "True")
compile_bp(mm)

var(mm, "Online", OS)
compile_bp(mm)
for gname in [x.graph_name for x in BS.list_graphs(mm)]:
    if gname == "SetStatus":
        unreal.BlueprintEditorLibrary.remove_function_graph(unreal.load_asset(mm), gname)
clear_graph(mm, eg)
func(mm, "SetStatus", inputs=[("Msg", "FString")])
entry, _ = entry_result(mm, "SetStatus")
g = G(mm, "SetStatus")
g.exec_((entry, "then"), set_text(g, "StatusText", (entry, "Msg")))
g.flush()
compile_bp(mm)


def status(g, msg):
    return g.key("FUNC WBP_MainMenu_C::SetStatus", Msg=msg)


def find_all(g):
    return g.call(OS, "FindSessions", target=R(g.get("Online"), "Online"), JoinCode="")


# Construct: cache the subsystem, bind its events, leave a stale session (kicked client), log in or list sessions
b_login, c_login = bind(mm, "OnLoginComplete", "OnLogin", [("bSuccess", "bool"), ("Error", "FString")], 600)
b_host, c_host = bind(mm, "OnHostComplete", "OnHost", [("bSuccess", "bool"), ("JoinCode", "FString"), ("Error", "FString")], 900)
b_find, c_find = bind(mm, "OnFindComplete", "OnFind", [("bSuccess", "bool"), ("Count", "int"), ("Error", "FString")], 1200)
b_join, c_join = bind(mm, "OnJoinComplete", "OnJoin", [("bSuccess", "bool"), ("Error", "FString")], 1500)
g = G(mm, eg)
con = g.event("Construct")
sub = g.spawn(SUB_KEY)
sOn = g.set("Online", (sub, "ReturnValue"))
onl = R(g.get("Online"), "Online")
for b in (b_login, b_host, b_find, b_join):
    g.link(onl, (b, "self"))
stale = g.branch(R(g.call(OS, "IsInSession", target=onl)))
leave = g.call(OS, "LeaveSession", target=onl)
st = g.call(OS, "GetLoginState", target=onl)
logged = g.branch(R(g.call(KML, "EqualEqual_ByteByte", A=R(st), B=2)))   # EWCLoginState::LoggedIn
s_ok = status(g, "Online. Host a crew or join one.")
s_in = status(g, "Logging in to Epic Online Services...")
login = g.call(OS, "Login", target=onl)
g.exec_((con, "then"), sOn, b_login, b_host, b_find, b_join, (stale, "execute"))
g.exec_((stale, "then"), leave, (logged, "execute"))
g.exec_((stale, "else"), (logged, "execute"))
g.exec_((logged, "then"), s_ok, find_all(g))
g.exec_((logged, "else"), s_in, login)
g.flush()

# OnLogin -> list sessions or show the error
g = G(mm, eg)
br = g.branch((c_login, "bSuccess"))
g.exec_((c_login, "then"), (br, "execute"))
g.exec_((br, "then"), status(g, "Online. Host a crew or join one."), find_all(g))
g.exec_((br, "else"), status(g, concat(g, "Login failed: ", (c_login, "Error"))))
g.flush(layout=False)

# OnHost: success travels to the game map (C++); only failures land here
g = G(mm, eg)
br = g.branch((c_host, "bSuccess"))
g.exec_((c_host, "then"), (br, "execute"))
g.exec_((br, "else"), status(g, concat(g, "Could not host: ", (c_host, "Error"))))
g.flush(layout=False)

# OnFind -> rebuild the session list
g = G(mm, eg)
clr = g.call("PanelWidget", "ClearChildren", target=R(g.get("SessionList"), "SessionList"))
br = g.branch((c_find, "bSuccess"))
loop = g.macro("ForEachLoop")
g.link(R(g.call(OS, "GetFoundSessions", target=R(g.get("Online"), "Online"))), (loop, "Array"))
brk = g.spawn("SPAWN K2Node_BreakStruct|Break WCSession Result")
g.link((loop, "Array Element"), (brk, "WCSessionResult"))
cw = g.spawn("SPAWN K2Node_CreateWidget|Create Widget")
BS.set_node_pin_value(mm, eg, cw, "Class", f"{UI}/WBP_SessionRow.WBP_SessionRow_C")
g.link(R(g.call("UserWidget", "GetOwningPlayer")), (cw, "OwningPlayer"))
lbl = concat(g, (brk, "JoinCode"), "     ")
lbl = concat(g, lbl, R(g.call(SL, "Conv_IntToString", InInt=(brk, "Players"))))
lbl = concat(g, lbl, " / ")
lbl = concat(g, lbl, R(g.call(SL, "Conv_IntToString", InInt=(brk, "MaxPlayers"))))
lbl = concat(g, lbl, " players")
setup = g.call("WBP_SessionRow_C", "Setup", target=(cw, "ReturnValue"), InIndex=(brk, "Index"), InLabel=lbl)
add = g.call("PanelWidget", "AddChild", target=R(g.get("SessionList"), "SessionList"), Content=(cw, "ReturnValue"))
none = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=(c_find, "Count"), B=0)))
g.exec_((c_find, "then"), clr, (br, "execute"))
g.exec_((br, "then"), (loop, "execute"))
g.exec_((loop, "LoopBody"), (cw, "execute"))
g.exec_((cw, "then"), setup, add)
g.exec_((loop, "Completed"), (none, "execute"))
g.exec_((none, "then"), status(g, "No open crews right now. Host one, or join with a code."))
g.exec_((none, "else"), status(g, "Online. Host a crew or join one."))
g.exec_((br, "else"), status(g, concat(g, "Search failed: ", (c_find, "Error"))))
g.flush(layout=False)

# OnJoin: success travels (C++); failures land here
g = G(mm, eg)
br = g.branch((c_join, "bSuccess"))
g.exec_((c_join, "then"), (br, "execute"))
g.exec_((br, "then"), status(g, "Joining..."))
g.exec_((br, "else"), status(g, concat(g, "Could not join: ", (c_join, "Error"))))
g.flush(layout=False)

# buttons
ev = on_click(mm, "Btn_Host", 1900)
g = G(mm, eg)
host = g.call(OS, "HostSession", target=R(g.get("Online"), "Online"), MapPath=GAME_MAP, MaxPlayers=8)
g.exec_((ev, "then"), status(g, "Creating your crew..."), host)
g.flush(layout=False)

ev = on_click(mm, "Btn_Join", 2100)
g = G(mm, eg)
code = g.call(SL, "ToUpper", SourceString=R(g.call(SL, "Trim", SourceString=R(g.call(TL, "Conv_TextToString",
              InText=R(g.call("EditableTextBox", "GetText", target=R(g.get("CodeBox"), "CodeBox"))))))))
empty = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=R(g.call(SL, "Len", S=R(code))), B=0)))
jb = g.call(OS, "JoinByCode", target=R(g.get("Online"), "Online"), JoinCode=R(code))
g.exec_((ev, "then"), (empty, "execute"))
g.exec_((empty, "then"), status(g, "Type the crew's join code first."))
g.exec_((empty, "else"), status(g, concat(g, "Looking for crew ", R(code))), jb)
g.flush(layout=False)

ev = on_click(mm, "Btn_Refresh", 2300)
g = G(mm, eg)
g.exec_((ev, "then"), status(g, "Searching..."), find_all(g))
g.flush(layout=False)

ev = on_click(mm, "Btn_Quit", 2500)
g = G(mm, eg)
q = g.call(KSL, "QuitGame", SpecificPlayer=R(g.call("UserWidget", "GetOwningPlayer")), QuitPreference="Quit", bIgnorePlatformRestrictions="false")
g.exec_((ev, "then"), q)
g.flush(layout=False)
print("main menu", compile_bp(mm)); EAL.save_asset(mm)

# ================================================================== WBP_GameMenu (in-game overlay)
gmw = f"{UI}/WBP_GameMenu"
ensure_widget(gmw)
panel(gmw, 520, 360)
WS.set_property(gmw, "Bg", "BrushColor", "(R=0.0,G=0.0,B=0.0,A=0.45)")
text(gmw, "Title", "List", "MENU", 34)
text(gmw, "CodeText", "List", "", 20, True)
gap(gmw, "CodeText", 6)
button(gmw, "Btn_Resume", "List", "Resume", 24)
gap(gmw, "Btn_Resume", 24)
button(gmw, "Btn_Leave", "List", "Leave to main menu", 24)
gap(gmw, "Btn_Leave", 14)
BS.set_property(gmw, "bIsFocusable", "True")
compile_bp(gmw)
clear_graph(gmw, eg)


def code_line(g):
    c = g.call(OS, "GetJoinCode", target=online(g))
    return R(g.call(KML, "SelectString", A=concat(g, "Crew code: ", R(c)), B="Offline (no session)",
                    bPickA=R(g.call(KML, "Greater_IntInt", A=R(g.call(SL, "Len", S=R(c))), B=0))))


g = G(gmw, eg)
con = g.event("Construct")
g.exec_((con, "then"), set_text(g, "CodeText", code_line(g)))
g.flush()


def close_menu(g, after=None):
    pc = R(g.call("UserWidget", "GetOwningPlayer"))
    rm = g.call("Widget", "RemoveFromParent")
    mode = g.call("WidgetBlueprintLibrary", "SetInputMode_GameOnly", PlayerController=pc, bFlushInput="true")
    cur = g.node("member_set", {"member": "bShowMouseCursor", "class": "PlayerController"}, {"self": pc, "bShowMouseCursor": "false"}, "ms")
    return [rm, mode, cur]


ev = on_click(gmw, "Btn_Resume", 600)
g = G(gmw, eg)
g.exec_((ev, "then"), *close_menu(g))
g.flush(layout=False)

ev = on_click(gmw, "Btn_Leave", 900)
g = G(gmw, eg)
lv = g.call(OS, "LeaveSession", target=online(g))
ol = g.call("GameplayStatics", "OpenLevel", LevelName=MENU_MAP, bAbsolute="true", Options="")
g.exec_((ev, "then"), lv, ol)
g.flush(layout=False)
print("game menu", compile_bp(gmw)); EAL.save_asset(gmw)

# ================================================================== HUD: crew code top right
hud = f"{UI}/WBP_HUD"
if not WS.widget_exists(hud, "CodeText"):
    WS.add_component(hud, "TextBlock", "CodeText", "Root", True)
place(hud, "CodeText", 1, 0, -40, 30, 500, 40)
WS.set_property(hud, "CodeText", "Font.Size", "24")
WS.set_property(hud, "CodeText", "Justification", "Right")
WS.set_property(hud, "CodeText", "ShadowOffset", "(X=2.0,Y=2.0)")
WS.set_property(hud, "CodeText", "Text", "")
WS.set_property(hud, "HelpText", "Text", "W/S: rope up/down   A/D: sideways   Space: push off   Mouse: look   Hold left mouse: scrub   E: gondola (board / hold UP-DOWN / leave)   M: menu")
compile_bp(hud)
for n in BS.get_nodes_in_graph(hud, eg, 0, "", False):
    if "Tick" in (n.node_title or "") or "Tick" in n.node_type:
        BS.delete_node(hud, eg, n.node_id)
g = G(hud, eg)
tick = g.event("Tick")
g.exec_((tick, "then"), set_text(g, "CodeText", code_line(g)))
g.flush()
print("hud code", compile_bp(hud)); EAL.save_asset(hud)

# ================================================================== controllers + game modes
def stored_settings(g):
    """BP_SettingsLib.ApplyStored (volume, shadow mode; Tools/build/14_settings.py) once that library exists."""
    return [g.call("BP_SettingsLib_C", "ApplyStored")] if EAL.does_asset_exist(f"{BPD}/BP_SettingsLib") else []


def local_pc(g):
    # the controller itself: these graphs only run on the local controller, which is player 0 on its machine
    return R(g.call("GameplayStatics", "GetPlayerController", PlayerIndex=0))


# BP_MenuPC: menu widget on BeginPlay (local only)
mpc = f"{BPD}/BP_MenuPC"
ensure_bp(mpc, unreal.PlayerController)
compile_bp(mpc)
clear_graph(mpc, eg)
g = G(mpc, eg)
bp_ev = g.event("ReceiveBeginPlay")
loc = g.branch(R(g.call("Controller", "IsLocalController")))
cw = g.spawn("SPAWN K2Node_CreateWidget|Create Widget")
BS.set_node_pin_value(mpc, eg, cw, "Class", f"{UI}/WBP_MainMenu.WBP_MainMenu_C")
g.link(local_pc(g), (cw, "OwningPlayer"))
view = g.call("UserWidget", "AddToViewport", target=(cw, "ReturnValue"), ZOrder=0)
mode = g.call("WidgetBlueprintLibrary", "SetInputMode_UIOnlyEx", PlayerController=local_pc(g),
              InWidgetToFocus=(cw, "ReturnValue"), InMouseLockMode="DoNotLock")
cur = g.node("member_set", {"member": "bShowMouseCursor", "class": "PlayerController"}, {"self": local_pc(g), "bShowMouseCursor": "true"}, "ms")
g.exec_((bp_ev, "then"), (loc, "execute"))
g.exec_((loc, "then"), *stored_settings(g), (cw, "execute"))
g.exec_((cw, "then"), view, mode, cur)
g.flush()
print("menu pc", compile_bp(mpc)); EAL.save_asset(mpc)

mgm = f"{BPD}/BP_MenuGameMode"
ensure_bp(mgm, unreal.GameModeBase)
compile_bp(mgm)
assert BS.set_property(mgm, "DefaultPawnClass", "None"), "menu pawn"
assert BS.set_property(mgm, "PlayerControllerClass", f"{BPD}/BP_MenuPC.BP_MenuPC_C"), "menu pc"
print("menu gamemode", compile_bp(mgm)); EAL.save_asset(mgm)

# BP_CleanerPC: IA_Menu (M / Esc) opens the in-game menu
cpc = f"{BPD}/BP_CleanerPC"
ensure_bp(cpc, unreal.PlayerController)
compile_bp(cpc)
clear_graph(cpc, eg)
g = G(cpc, eg)
ia = g.input_action(f"{IN}/IA_Menu.IA_Menu")
loc = g.branch(R(g.call("Controller", "IsLocalController")))
cw = g.spawn("SPAWN K2Node_CreateWidget|Create Widget")
BS.set_node_pin_value(cpc, eg, cw, "Class", f"{UI}/WBP_GameMenu.WBP_GameMenu_C")
g.link(local_pc(g), (cw, "OwningPlayer"))
view = g.call("UserWidget", "AddToViewport", target=(cw, "ReturnValue"), ZOrder=20)
mode = g.call("WidgetBlueprintLibrary", "SetInputMode_UIOnlyEx", PlayerController=local_pc(g),
              InWidgetToFocus=(cw, "ReturnValue"), InMouseLockMode="DoNotLock")
cur = g.node("member_set", {"member": "bShowMouseCursor", "class": "PlayerController"}, {"self": local_pc(g), "bShowMouseCursor": "true"}, "ms")
g.exec_((ia, "Started"), (loc, "execute"))
g.exec_((loc, "then"), (cw, "execute"))
g.exec_((cw, "then"), view, mode, cur)
g.flush()
# BeginPlay: game input + hidden cursor. The input mode lives on the game viewport and survives the travel from the
# main menu (UI only + cursor there), so without this the game map came up with the mouse stuck in "UI only".
g = G(cpc, eg)
bp_ev = g.event("ReceiveBeginPlay")
loc = g.branch(R(g.call("Controller", "IsLocalController")))
gmode = g.call("WidgetBlueprintLibrary", "SetInputMode_GameOnly", PlayerController=local_pc(g), bFlushInput="true")
gcur = g.node("member_set", {"member": "bShowMouseCursor", "class": "PlayerController"}, {"self": local_pc(g), "bShowMouseCursor": "false"}, "ms")
g.exec_((bp_ev, "then"), (loc, "execute"))
g.exec_((loc, "then"), *stored_settings(g), gmode, gcur)
g.flush(layout=False)
print("cleaner pc", compile_bp(cpc)); EAL.save_asset(cpc)

gm = f"{BPD}/BP_CleanerGameMode"
assert BS.set_property(gm, "PlayerControllerClass", f"{BPD}/BP_CleanerPC.BP_CleanerPC_C"), "game pc"
print("game mode pc", compile_bp(gm)); EAL.save_asset(gm, False)

# ================================================================== L_MainMenu
cur_map = unreal.EditorLevelLibrary.get_editor_world().get_path_name().split(".")[0]
if not EAL.does_asset_exist(MENU_MAP):
    les.new_level(MENU_MAP, False)
else:
    les.load_level(MENU_MAP)
ws = unreal.EditorLevelLibrary.get_editor_world().get_world_settings()
ws.set_editor_property("default_game_mode", unreal.load_object(None, f"{BPD}/BP_MenuGameMode.BP_MenuGameMode_C"))
les.save_current_level()
print("menu level saved")
if cur_map != MENU_MAP and EAL.does_asset_exist(cur_map):
    les.load_level(cur_map)
