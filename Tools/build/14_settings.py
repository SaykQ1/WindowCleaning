"""Settings menu (2026-12-23): graphics quality, frame limit, full screen, volume.

Why: the packaged game started at the highest quality with no frame limit and had no way to change it.
Config/DefaultGameUserSettings.ini now starts every PC at Medium / 60 fps; this script adds the menu.

Builds:
  Mix_User          sound mix; its override on the engine's Master sound class is the master volume
  BP_SettingsSave   save slot "Settings": Volume (graphics settings are saved by the engine's GameUserSettings)
  BP_SettingsLib    ApplyVolume, ApplyShadows (virtual shadow maps only at High: the city has many non-Nanite shadow
                    casters), ApplyStored (both, called on BeginPlay by BP_MenuPC and BP_CleanerPC)
  WBP_Settings      the panel; Btn_Settings on WBP_MainMenu and WBP_GameMenu opens it. The chosen quality is read from
                    the shadow group: GetOverallScalabilityLevel says -1 as soon as one group differs (seen in the
                    first packaged build: the default ini's ResolutionQuality is not a preset value)
Local only: nothing here is replicated, every player has their own settings.
Run after 07_menu and Tools/ui/ui_step2.py (styling helpers). Safe to re-run.
"""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
_menu_src = open(WC_ROOT + "/Tools/build/07_menu.py", encoding="utf-8").read()
_cut = lambda s, a, b: s[s.index(a):s.index(b)]
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
exec(_cut(_menu_src, "KML, KSL", "les = unreal"))                       # names of the menu builder
exec(_cut(_menu_src, "def ensure_widget", "# ================================================================== WBP_SessionRow"))
AUD = "/Game/WindowCleaning/Audio"
MIX, SAVE, LIB, SET = f"{AUD}/Mix_User", f"{BPD}/BP_SettingsSave", f"{BPD}/BP_SettingsLib", f"{UI}/WBP_Settings"
MASTER = "/Engine/EngineSounds/Master.Master"
SLOT = "Settings"
GUS, GPS = "GameUserSettings", "GameplayStatics"

# ================================================================== assets
if not EAL.does_asset_exist(MIX):
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("Mix_User", AUD, unreal.SoundMix, unreal.SoundMixFactory())
    EAL.save_asset(MIX)
assert unreal.load_asset(MASTER), "engine master sound class"
ensure_bp(SAVE, unreal.SaveGame)
var(SAVE, "Volume", "float", "1.0")
print("settings save", compile_bp(SAVE)); EAL.save_asset(SAVE)

# ================================================================== BP_SettingsLib
ensure_bp(LIB, unreal.BlueprintFunctionLibrary)
func(LIB, "ApplyVolume", inputs=[("Vol", "float")])
entry, _ = entry_result(LIB, "ApplyVolume")
g = G(LIB, "ApplyVolume")
ov = g.call(GPS, "SetSoundMixClassOverride", InSoundMixModifier=f"{MIX}.Mix_User", InSoundClass=MASTER, Volume=(entry, "Vol"),
            Pitch=1.0, FadeInTime=0.0, bApplyToChildren="true")
g.exec_((entry, "then"), ov, g.call(GPS, "PushSoundMixModifier", InSoundMixModifier=f"{MIX}.Mix_User"))
g.flush()
func(LIB, "ApplyShadows")
entry, _ = entry_result(LIB, "ApplyShadows")
g = G(LIB, "ApplyShadows")
us = g.call(GUS, "GetGameUserSettings")                                   # has exec pins in 5.8: it must be in the chain
lvl = R(g.call(GUS, "GetShadowQuality", target=R(us)))
cmd = R(g.call(KML, "SelectString", A="r.Shadow.Virtual.Enable 1", B="r.Shadow.Virtual.Enable 0",
               bPickA=R(g.call(KML, "GreaterEqual_IntInt", A=lvl, B=2))))
g.exec_((entry, "then"), us, g.call(KSL, "ExecuteConsoleCommand", Command=cmd))
g.flush()
compile_bp(LIB)
func(LIB, "ApplyStored")
entry, _ = entry_result(LIB, "ApplyStored")
g = G(LIB, "ApplyStored")
has = g.call(GPS, "DoesSaveGameExist", SlotName=SLOT, UserIndex=0)
br = g.branch(R(has))
ld = g.call(GPS, "LoadGameFromSlot", SlotName=SLOT, UserIndex=0)
ca = g.node("cast", {"target_class": "BP_SettingsSave"}, {"Object": R(ld)}, "cast")
vol = (g.node("member_get", {"member": "Volume", "class": "BP_SettingsSave_C"}, {"self": (ca, "AsBP Settings Save")}, "mg"), "Volume")
g.exec_((entry, "then"), g.call("BP_SettingsLib_C", "ApplyShadows"), has, (br, "execute"))
g.exec_((br, "then"), ld, (ca, "execute"))
g.exec_((ca, "then"), g.call("BP_SettingsLib_C", "ApplyVolume", Vol=vol))
g.flush()
print("settings lib", compile_bp(LIB)); EAL.save_asset(LIB)

# ================================================================== WBP_Settings: layout
ensure_widget(SET)
panel(SET, 860, 640)
text(SET, "Title", "List", "SETTINGS", 46)
ROWS = [("Gfx", "Graphics", [("Low", "Low"), ("Med", "Medium"), ("High", "High")]),
        ("Fps", "Frame limit", [("30", "30"), ("60", "60"), ("Max", "No limit")]),
        ("Scr", "Full screen", [("On", "On"), ("Off", "Off")]),
        ("Vol", "Volume", [("Down", "-"), ("Up", "+")])]
for r, label, opts in ROWS:
    wadd(SET, "HorizontalBox", f"Row_{r}", "List")
    gap(SET, f"Row_{r}", 20)
    text(SET, f"Lbl_{r}", f"Row_{r}", label, 28)
    WS.set_property(SET, f"Lbl_{r}", "Size Rule", "Fill")
    WS.set_property(SET, f"Lbl_{r}", "Vertical Alignment", "VAlign_Center")
    for i, (o, t) in enumerate(opts):
        if r == "Vol" and i == 1:
            text(SET, "VolText", f"Row_{r}", "100 %", 28, True)
            WS.set_property(SET, "VolText", "Padding", "(Left=18,Top=0,Right=8,Bottom=0)")
            WS.set_property(SET, "VolText", "Vertical Alignment", "VAlign_Center")
        button(SET, f"Btn_{r}{o}", f"Row_{r}", t, 22)
        WS.set_property(SET, f"Btn_{r}{o}", "Padding", "(Left=10,Top=0,Right=0,Bottom=0)")
button(SET, "Btn_Back", "List", "Back", 26)
gap(SET, "Btn_Back", 30)
BS.set_property(SET, "bIsFocusable", "True")
compile_bp(SET)
var(SET, "Volume", "float", "1.0")
compile_bp(SET)
clear_graph(SET, eg)

# ================================================================== WBP_Settings: graphs
ON, OFF = "(R=1.0,G=1.0,B=1.0,A=1.0)", "(R=0.38,G=0.42,B=0.52,A=1.0)"      # chosen option: full colour, others dimmed


def tint(g, btn, cond):
    return g.call("Button", "SetBackgroundColor", target=R(g.get(btn), btn),
                  InBackgroundColor=R(g.call(KML, "SelectColor", A=ON, B=OFF, bPickA=cond)))


func(SET, "Refresh")
entry, _ = entry_result(SET, "Refresh")
g = G(SET, "Refresh")
us = g.call(GUS, "GetGameUserSettings")
s = R(us)
lvl = R(g.call(GUS, "GetShadowQuality", target=s))
fps = R(g.call(KML, "Round", A=R(g.call(GUS, "GetFrameRateLimit", target=s))))
win = R(g.call(KML, "EqualEqual_ByteByte", A=R(g.call(GUS, "GetFullscreenMode", target=s)), B=2))     # EWindowMode::Windowed
IEQ = lambda a, b: R(g.call(KML, "EqualEqual_IntInt", A=a, B=b))
steps = [tint(g, "Btn_GfxLow", IEQ(lvl, 0)), tint(g, "Btn_GfxMed", IEQ(lvl, 1)),
         tint(g, "Btn_GfxHigh", R(g.call(KML, "GreaterEqual_IntInt", A=lvl, B=2))),
         tint(g, "Btn_Fps30", IEQ(fps, 30)), tint(g, "Btn_Fps60", IEQ(fps, 60)), tint(g, "Btn_FpsMax", IEQ(fps, 0)),
         tint(g, "Btn_ScrOn", R(g.call(KML, "Not_PreBool", A=win))), tint(g, "Btn_ScrOff", win)]
pct = R(g.call(KML, "Round", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Volume"), "Volume"), B=100.0))))
g.exec_((entry, "then"), us, *steps, set_text(g, "VolText", concat(g, R(g.call(SL, "Conv_IntToString", InInt=pct)), " %")))
g.flush()
compile_bp(SET)

func(SET, "Commit")                                                       # apply + save the engine's settings, then redraw
entry, _ = entry_result(SET, "Commit")
g = G(SET, "Commit")
us = g.call(GUS, "GetGameUserSettings")
g.exec_((entry, "then"), us, g.call(GUS, "ApplySettings", target=R(us), bCheckForCommandLineOverrides="false"),
        g.call("BP_SettingsLib_C", "ApplyShadows"), g.key("FUNC WBP_Settings_C::Refresh"))
g.flush()

func(SET, "StepVolume", inputs=[("Delta", "float")])
entry, _ = entry_result(SET, "StepVolume")
g = G(SET, "StepVolume")
sv = g.set("Volume", R(g.call(KML, "FClamp", Value=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Volume"), "Volume"), B=(entry, "Delta"))),
                              Min=0.0, Max=1.0)))
ap = g.call("BP_SettingsLib_C", "ApplyVolume", Vol=R(g.get("Volume"), "Volume"))
mk = g.call(GPS, "CreateSaveGameObject", SaveGameClass=f"{SAVE}.BP_SettingsSave_C")
ca = g.node("cast", {"target_class": "BP_SettingsSave"}, {"Object": R(mk)}, "cast")
ms = g.node("member_set", {"member": "Volume", "class": "BP_SettingsSave_C"},
            {"self": (ca, "AsBP Settings Save"), "Volume": R(g.get("Volume"), "Volume")}, "ms")
sf = g.call(GPS, "SaveGameToSlot", SaveGameObject=(ca, "AsBP Settings Save"), SlotName=SLOT, UserIndex=0)
g.exec_((entry, "then"), sv, ap, mk, (ca, "execute"))
g.exec_((ca, "then"), ms, sf, g.key("FUNC WBP_Settings_C::Refresh"))
g.flush()
compile_bp(SET)

g = G(SET, eg)                                                            # Construct: stored volume, then show the state
con = g.event("Construct")
has = g.call(GPS, "DoesSaveGameExist", SlotName=SLOT, UserIndex=0)
br = g.branch(R(has))
ld = g.call(GPS, "LoadGameFromSlot", SlotName=SLOT, UserIndex=0)
ca = g.node("cast", {"target_class": "BP_SettingsSave"}, {"Object": R(ld)}, "cast")
vol = (g.node("member_get", {"member": "Volume", "class": "BP_SettingsSave_C"}, {"self": (ca, "AsBP Settings Save")}, "mg"), "Volume")
sv, rf = g.set("Volume", vol), g.key("FUNC WBP_Settings_C::Refresh")
g.exec_((con, "then"), has, (br, "execute"))
g.exec_((br, "then"), ld, (ca, "execute"))
g.exec_((ca, "then"), sv, rf)
g.exec_((br, "else"), rf)
g.flush()

HANDLERS = {"Btn_GfxLow": ("SetOverallScalabilityLevel", {"Value": 0}), "Btn_GfxMed": ("SetOverallScalabilityLevel", {"Value": 1}),
            "Btn_GfxHigh": ("SetOverallScalabilityLevel", {"Value": 2}),
            "Btn_Fps30": ("SetFrameRateLimit", {"NewLimit": 30.0}), "Btn_Fps60": ("SetFrameRateLimit", {"NewLimit": 60.0}),
            "Btn_FpsMax": ("SetFrameRateLimit", {"NewLimit": 0.0}),
            "Btn_ScrOn": ("SetFullscreenMode", {"InFullscreenMode": "WindowedFullscreen"}),
            "Btn_ScrOff": ("SetFullscreenMode", {"InFullscreenMode": "Windowed"})}
y = 700
for btn, (fn, args) in HANDLERS.items():
    ev = on_click(SET, btn, y); y += 250
    g = G(SET, eg)
    us = g.call(GUS, "GetGameUserSettings")
    chain = [us, g.call(GUS, fn, target=R(us), **args)]
    if btn == "Btn_ScrOn":
        chain.append(g.call(GUS, "SetScreenResolution", target=R(us), Resolution=R(g.call(GUS, "GetDesktopResolution", target=R(us)))))
    g.exec_((ev, "then"), *chain, g.key("FUNC WBP_Settings_C::Commit"))
    g.flush(layout=False)
for btn, d in (("Btn_VolDown", -0.1), ("Btn_VolUp", 0.1)):
    ev = on_click(SET, btn, y); y += 250
    g = G(SET, eg)
    g.exec_((ev, "then"), g.key("FUNC WBP_Settings_C::StepVolume", Delta=d))
    g.flush(layout=False)
ev = on_click(SET, "Btn_Back", y)
g = G(SET, eg)
g.exec_((ev, "then"), g.call("Widget", "RemoveFromParent"))
g.flush(layout=False)
print("settings widget", compile_bp(SET)); EAL.save_asset(SET)

# ================================================================== "Settings" button on both menus
for w, after in ((f"{UI}/WBP_MainMenu", "Btn_Quit"), (f"{UI}/WBP_GameMenu", "Btn_Leave")):
    first = not WS.widget_exists(w, "Btn_Settings")
    button(w, "Btn_Settings", "List", "Settings", 24)
    gap(w, "Btn_Settings", 14)
    if first:                                                             # above Quit / Leave
        idx = {"Btn_Quit": 7, "Btn_Leave": 3}[after]                      # main menu: below the session list
        print("reorder", w.split("/")[-1], WS.reorder_component(w, "Btn_Settings", idx))
    compile_bp(w)
    if not any("Btn_Settings" in (n.node_title or "") for n in BS.get_nodes_in_graph(w, eg, 0, "", False)):
        ev = on_click(w, "Btn_Settings", 3000)
        g = G(w, eg)
        cw = g.spawn("SPAWN K2Node_CreateWidget|Create Widget")
        BS.set_node_pin_value(w, eg, cw, "Class", f"{SET}.WBP_Settings_C")
        g.link(R(g.call("UserWidget", "GetOwningPlayer")), (cw, "OwningPlayer"))
        g.exec_((ev, "then"), (cw, "execute"))
        g.exec_((cw, "then"), g.call("UserWidget", "AddToViewport", target=(cw, "ReturnValue"), ZOrder=50))
        g.flush(layout=False)
    print("settings button", w.split("/")[-1], compile_bp(w)); EAL.save_asset(w)

# ================================================================== BeginPlay of both controllers applies the stored settings
exec(_cut(_menu_src, "# ================================================================== controllers + game modes",
          "# ================================================================== L_MainMenu"))
