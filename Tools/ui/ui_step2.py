"""UI art step 2: Lilita One font asset + cartoon styling for every Window Cleaning widget.
Only appearance/layout properties change; widget names, variables and graphs are untouched.
Log -> Saved/claude_out.txt, previews -> Saved/WidgetPreviews/*.png"""
import unreal, os, traceback
EAL, WS = unreal.EditorAssetLibrary, unreal.WidgetService
UI, ART, FONTS = "/Game/WindowCleaning/UI", "/Game/WindowCleaning/UI/Art", "/Game/WindowCleaning/UI/Fonts"
FONT = FONTS + "/F_LilitaOne.F_LilitaOne"
NAVY = "(R=0.0110,G=0.0232,B=0.0685,A=1.0)"          # #1B2A4A in linear
WHITE = "(R=1.0,G=1.0,B=1.0,A=1.0)"
out = []
def log(*a): out.append(" ".join(str(x) for x in a))

def tex(name): return f"{ART}/{name}.{name}"

def brush(texname, draw="Box", margin=(0.25, 0.4, 0.25, 0.4), size=(192, 96), tint=WHITE):
    l, t, r, b = margin
    return (f'(ImageSize=(X={size[0]},Y={size[1]}),Margin=(Left={l},Top={t},Right={r},Bottom={b}),'
            f'TintColor=(SpecifiedColor={tint},ColorUseRule=UseColor_Specified),'
            f'ResourceObject="{tex(texname)}",DrawAs={draw})')

def sp(w, comp, prop, val):
    ok = WS.set_property(w, comp, prop, val)
    if not ok: log("  set_property FAILED", w.split("/")[-1], comp, prop, val[:90])
    return ok

def font(w, comp, size, color=WHITE, outline=2, outline_color=NAVY, shadow=True):
    fi = unreal.WidgetFontInfo()
    fi.font_family = FONT
    fi.typeface = "Regular"
    fi.size = size
    fi.color = color
    try:
        fi.outline_size = outline
        fi.outline_color = outline_color
    except Exception as e:
        log("  outline field err", e)
    if shadow:
        fi.shadow_offset = "(X=0.0,Y=3.0)" if outline else "(X=0.0,Y=0.0)"
        fi.shadow_color = "(R=0.0,G=0.0,B=0.0,A=0.35)" if outline else "(R=0.0,G=0.0,B=0.0,A=0.0)"
    ok = WS.set_font(w, comp, fi)
    if not ok: log("  set_font FAILED", w.split("/")[-1], comp)

# soft tick on every styled button press (Tools/audio/make_sfx.py S_UIClick, imported by 09_audio.py)
CLICK = (',PressedSlateSound=(ResourceObject="/Game/WindowCleaning/Audio/S_UIClick.S_UIClick")'
         if EAL.does_asset_exist("/Game/WindowCleaning/Audio/S_UIClick") else "")

def style_button(w, comp, color, text_comp=None, size=24, compact=False):
    # compact: the shop's eleven Buy buttons (the full padding made the list taller than a 720p screen)
    pad_n = "(Left=16,Top=3,Right=16,Bottom=8)" if compact else "(Left=22,Top=10,Right=22,Bottom=18)"
    pad_p = "(Left=16,Top=6,Right=16,Bottom=5)" if compact else "(Left=22,Top=14,Right=22,Bottom=14)"
    st = (f"(Normal={brush(f'T_Btn_{color}_normal')},Hovered={brush(f'T_Btn_{color}_hover')},"
          f"Pressed={brush(f'T_Btn_{color}_pressed')},Disabled={brush(f'T_Btn_{color}_normal', tint='(R=0.6,G=0.6,B=0.6,A=0.6)')},"
          f"NormalPadding={pad_n},PressedPadding={pad_p}{CLICK})")
    if not sp(w, comp, "WidgetStyle", st):
        for slot, state in (("Normal", "normal"), ("Hovered", "hover"), ("Pressed", "pressed")):
            bi = unreal.WidgetBrushInfo()
            bi.resource_path = tex(f"T_Btn_{color}_{state}"); bi.draw_as = "Box"
            bi.margin = "(Left=0.25,Top=0.4,Right=0.25,Bottom=0.4)"; bi.tint_color = WHITE; bi.image_size = "(X=192.0,Y=96.0)"
            for cand in (f"WidgetStyle.{slot}", slot):
                if WS.set_brush(w, comp, cand, bi):
                    log("  set_brush ok via", cand); break
            else:
                log("  set_brush FAILED", comp, slot)
    sp(w, comp, "BackgroundColor", "(R=1.0,G=1.0,B=1.0,A=1.0)")
    if text_comp:
        font(w, text_comp, size)
        sp(w, text_comp, "Justification", "Center")

def panel_bg(w, comp, texname="T_Panel_Cream", margin=0.36, tint=WHITE):
    if not sp(w, comp, "Background", brush(texname, margin=(margin,) * 4, size=(256, 256), tint=tint)):
        bi = unreal.WidgetBrushInfo(); bi.resource_path = tex(texname); bi.draw_as = "Box"
        bi.margin = f"(Left={margin},Top={margin},Right={margin},Bottom={margin})"; bi.tint_color = tint; bi.image_size = "(X=256.0,Y=256.0)"
        log("  set_brush Background", WS.set_brush(w, comp, "Background", bi))
    sp(w, comp, "BrushColor", WHITE)

def place(w, name, ax, ay, px, py, sx, sy, alx=None, aly=None):
    for k, v in {"Anchor Min X": ax, "Anchor Max X": ax, "Anchor Min Y": ay, "Anchor Max Y": ay,
                 "Alignment X": ax if alx is None else alx, "Alignment Y": ay if aly is None else aly,
                 "Position X": px, "Position Y": py, "Size X": sx, "Size Y": sy}.items():
        sp(w, name, k, str(v))

def finish(w):
    a = unreal.load_asset(w)
    unreal.BlueprintEditorLibrary.compile_blueprint(a)
    EAL.save_asset(w)
    r = WS.capture_preview(w, 1920, 1080)
    log("saved+preview", w.split("/")[-1], r.success, r.output_path, r.error_message if not r.success else "")
    # the preview runs WBP_HUD's Construct in the editor world, whose Ensure* functions then spawn the local
    # BP_WindStreaks / BP_Ceremony / BP_CloudMist into the level open in the editor: remove them again
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in sub.get_all_level_actors():
        if a.get_class().get_name() in ("BP_WindStreaks_C", "BP_Ceremony_C", "BP_CloudMist_C", "BP_Intro_C"):
            log("preview leftover removed", a.get_name()); sub.destroy_actor(a)

try:
    # ------------------------------------------------------------ font asset (composite with one Regular face)
    f = unreal.load_asset(FONT)
    if f.get_editor_property("font_cache_type") != unreal.FontCacheType.RUNTIME:
        f.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
    cf = f.get_editor_property("composite_font")
    face = "/Game/WindowCleaning/UI/Fonts/LilitaOne-Regular.LilitaOne-Regular"
    txt = ('(DefaultTypeface=(Fonts=((Name="Regular",Font=(FontFilename="",Hinting=Default,LoadingPolicy=LazyLoad,'
           f'SubFaceIndex=0,FontFaceAsset="{face}")))),FallbackTypeface=(Typeface=(Fonts=())),SubTypefaces=())')
    # Rewrite it only when it is not already set up: re-importing the composite while the font is loaded (e.g. after
    # 08_goal_hud saved WBP_HUD in the same session) left dangling font-face pointers and crashed the editor twice
    # (2026-12-20: thumbnail paint of WBP_Shop, then "Cast of K2Node_CallFunction to FontFaceInterface failed").
    if face not in cf.export_text():
        cf.import_text(txt)
        f.set_editor_property("composite_font", cf)
        try:
            f.set_editor_property("legacy_font_name", "Regular")
        except Exception:
            pass
        EAL.save_asset(FONT.split(".")[0])
        log("font composite:", f.get_editor_property("composite_font").export_text()[:400])
    else:
        log("font composite already set (kept)")

    # ------------------------------------------------------------ main menu
    mm = f"{UI}/WBP_MainMenu"
    sp(mm, "Bg", "Background", brush("T_MenuBackground", draw="Image", margin=(0, 0, 0, 0), size=(1920, 1080)))
    sp(mm, "Bg", "BrushColor", WHITE)
    if not WS.widget_exists(mm, "Logo"):
        log("add Logo", WS.add_component(mm, "Image", "Logo", "Root", False))
    sp(mm, "Logo", "Brush", brush("T_Logo", draw="Image", margin=(0, 0, 0, 0), size=(1200, 420)))
    place(mm, "Logo", 0, 0, 50, 36, 840, 294)
    place(mm, "Panel", 1, 0.5, -90, 30, 640, 820)
    panel_bg(mm, "Panel")
    sp(mm, "Panel", "Padding", "(Left=44,Top=34,Right=44,Bottom=40)")
    sp(mm, "Title", "Text", "CREW LOBBY")
    font(mm, "Title", 46, color=NAVY, outline=0)
    sp(mm, "Title", "Justification", "Center")
    font(mm, "StatusText", 20, color="(R=0.80,G=0.30,B=0.02,A=1.0)", outline=0)
    sp(mm, "StatusText", "Justification", "Center")
    style_button(mm, "Btn_Host", "Orange", "Btn_Host_Txt", 32)
    font(mm, "JoinHeader", 22, color=NAVY, outline=0)
    style_button(mm, "Btn_Join", "Teal", "Btn_Join_Txt", 24)
    est = ('(BackgroundImageNormal={b},BackgroundImageHovered={b},BackgroundImageFocused={b},BackgroundImageReadOnly={b},'
           'Padding=(Left=20,Top=12,Right=20,Bottom=12),'
           f'TextStyle=(Font=(FontObject="{FONT}",TypefaceFontName="Regular",Size=26),'
           f'ColorAndOpacity=(SpecifiedColor={NAVY},ColorUseRule=UseColor_Specified)),'
           f'ForegroundColor=(SpecifiedColor={NAVY},ColorUseRule=UseColor_Specified),'
           'FocusedForegroundColor=(SpecifiedColor=(R=0.0,G=0.0,B=0.0,A=1.0),ColorUseRule=UseColor_Specified))'
           ).replace("{b}", brush("T_Field", margin=(0.3, 0.4, 0.3, 0.4)))
    sp(mm, "CodeBox", "WidgetStyle", est)
    font(mm, "ListTitle", 22, color=NAVY, outline=0)
    style_button(mm, "Btn_Refresh", "Blue", "Btn_Refresh_Txt", 18)
    style_button(mm, "Btn_Quit", "Red", "Btn_Quit_Txt", 22)
    if WS.widget_exists(mm, "Btn_Settings"):                      # Tools/build/14_settings.py
        style_button(mm, "Btn_Settings", "Blue", "Btn_Settings_Txt", 22)
    finish(mm)

    # ------------------------------------------------------------ session row
    row = f"{UI}/WBP_SessionRow"
    font(row, "Label", 24, color=NAVY, outline=0)
    style_button(row, "Btn_Join", "Green", "Btn_Join_Txt", 20)
    finish(row)

    # ------------------------------------------------------------ in-game menu
    gm = f"{UI}/WBP_GameMenu"
    sp(gm, "Bg", "BrushColor", "(R=0.0,G=0.02,B=0.06,A=0.55)")
    place(gm, "Panel", 0.5, 0.5, 0, 0, 580, 530 if WS.widget_exists(gm, "Btn_Settings") else 470)
    panel_bg(gm, "Panel")
    sp(gm, "Panel", "Padding", "(Left=46,Top=34,Right=46,Bottom=40)")
    sp(gm, "Title", "Text", "PAUSED")
    font(gm, "Title", 52, color=NAVY, outline=0)
    sp(gm, "Title", "Justification", "Center")
    font(gm, "CodeText", 24, color="(R=0.02,G=0.45,B=0.40,A=1.0)", outline=0)
    sp(gm, "CodeText", "Justification", "Center")
    style_button(gm, "Btn_Resume", "Orange", "Btn_Resume_Txt", 30)
    style_button(gm, "Btn_Leave", "Red", "Btn_Leave_Txt", 24)
    if WS.widget_exists(gm, "Btn_Settings"):
        style_button(gm, "Btn_Settings", "Blue", "Btn_Settings_Txt", 24)
    finish(gm)

    # ------------------------------------------------------------ settings (Tools/build/14_settings.py)
    st = f"{UI}/WBP_Settings"
    if EAL.does_asset_exist(st):
        sp(st, "Bg", "BrushColor", "(R=0.0,G=0.02,B=0.06,A=0.55)")
        place(st, "Panel", 0.5, 0.5, 0, 0, 900, 680)
        panel_bg(st, "Panel")
        sp(st, "Panel", "Padding", "(Left=50,Top=34,Right=50,Bottom=40)")
        font(st, "Title", 50, color=NAVY, outline=0)
        sp(st, "Title", "Justification", "Center")
        for n in ("Lbl_Gfx", "Lbl_Fps", "Lbl_Scr", "Lbl_Vol", "VolText"):
            font(st, n, 30, color=NAVY, outline=0)
        for n in ("Btn_GfxLow", "Btn_GfxMed", "Btn_GfxHigh", "Btn_Fps30", "Btn_Fps60", "Btn_FpsMax", "Btn_ScrOn", "Btn_ScrOff"):
            style_button(st, n, "Orange", f"{n}_Txt", 24)
        for n in ("Btn_VolDown", "Btn_VolUp"):
            style_button(st, n, "Teal", f"{n}_Txt", 26)
        style_button(st, "Btn_Back", "Red", "Btn_Back_Txt", 26)
        finish(st)

    # ------------------------------------------------------------ shop
    shop = f"{UI}/WBP_Shop"
    n_tools = len(unreal.DataTableFunctionLibrary.get_data_table_row_names(unreal.load_asset("/Game/WindowCleaning/Data/DT_Tools")))
    place(shop, "Panel", 0.5, 0.5, 0, 0, 960, 760 + 55 * max(0, n_tools - 5))   # 7 tools since 2026-12-20: 870 px, compact rows
    panel_bg(shop, "Panel")
    sp(shop, "Panel", "Padding", "(Left=44,Top=32,Right=44,Bottom=36)")
    font(shop, "Title", 46, color=NAVY, outline=0)
    sp(shop, "Title", "Justification", "Center")
    font(shop, "MoneyText", 26, color="(R=0.05,G=0.42,B=0.08,A=1.0)", outline=0)
    sp(shop, "MoneyText", "Justification", "Center")
    for h in ("ToolsHeader", "UpHeader"):
        font(shop, h, 22, color="(R=0.80,G=0.30,B=0.02,A=1.0)", outline=0)
    for r in [f"Tool{i}" for i in range(n_tools)] + ["UpTrolley", "UpWinch", "UpPush", "UpLift"]:
        font(shop, f"Txt_{r}", 20, color=NAVY, outline=0)
        style_button(shop, f"Btn_{r}", "Green", f"BtnTxt_{r}", 18, compact=True)
        sp(shop, f"Txt_{r}", "Slot.Padding", "(Left=0,Top=2,Right=12,Bottom=2)")
    style_button(shop, "Btn_Close", "Red", "BtnTxt_Close", 24)
    finish(shop)

    # ------------------------------------------------------------ HUD
    hud = f"{UI}/WBP_HUD"
    if not WS.widget_exists(hud, "InfoBg"):
        log("add InfoBg", WS.add_component(hud, "Border", "InfoBg", "Root", False))
    goal = WS.widget_exists(hud, "GoalText")     # fourth info line (Tools/build/08_goal_hud.py)
    finds = WS.widget_exists(hud, "FindsText")   # fifth: mysteries found (08_goal_hud.py)
    place(hud, "InfoBg", 0, 0, 22, 18, 540, 286 if finds else 200 if goal else 158)
    panel_bg(hud, "InfoBg", "T_Panel_Dark", margin=0.3, tint="(R=1.0,G=1.0,B=1.0,A=0.88)")
    sp(hud, "InfoBg", "ZOrder", "0")
    sp(hud, "InfoBox", "ZOrder", "5")
    place(hud, "InfoBox", 0, 0, 52, 30, 500, 250 if finds else 182 if goal else 140)
    for n in ("MoneyText", "CleanText", "RopeText"):
        font(hud, n, 28)
    if goal:
        font(hud, "GoalText", 28, color="(R=1.0,G=0.78,B=0.1,A=1.0)")
    if finds:
        font(hud, "FindsText", 22, color="(R=0.75,G=0.9,B=1.0,A=1.0)")
    font(hud, "NoticeText", 36, color="(R=1.0,G=0.78,B=0.1,A=1.0)", outline=3)
    font(hud, "HelpText", 18, outline=2)
    font(hud, "CodeText", 26, outline=2)
    finish(hud)
except Exception:
    log("ERR", traceback.format_exc())
p = os.path.join(unreal.Paths.project_saved_dir(), "claude_out.txt")
open(p, "w", encoding="utf-8").write("\n".join(out))
print("WCLOG step2 done")
