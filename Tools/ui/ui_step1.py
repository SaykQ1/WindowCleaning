"""UI art step 1: import textures + Lilita One font, then probe WidgetService brush slots (log -> Saved/claude_out.txt)."""
import unreal, os, glob, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine
ART, FONTS = "/Game/WindowCleaning/UI/Art", "/Game/WindowCleaning/UI/Fonts"
EAL, WS = unreal.EditorAssetLibrary, unreal.WidgetService
out = []
def log(*a): out.append(" ".join(str(x) for x in a))
try:
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    for f in sorted(glob.glob(ROOT + "/Tools/ui/tex/*.png")):
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f.replace("\\", "/"))
        t.set_editor_property("destination_path", ART)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    for t in tasks:
        for p in t.get_editor_property("imported_object_paths"):
            tex = unreal.load_asset(p)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("never_stream", True)
            EAL.save_asset(p.split(".")[0])
            log("tex", p)
    # font face
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", ROOT + "/Tools/ui/fonts/LilitaOne-Regular.ttf")
    t.set_editor_property("destination_path", FONTS)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    tools.import_asset_tasks([t])
    faces = list(t.get_editor_property("imported_object_paths"))
    log("font import", faces)
    for p in faces:
        a = unreal.load_asset(p); log("  ", p, type(a).__name__)
    face = next((unreal.load_asset(p) for p in faces if isinstance(unreal.load_asset(p), unreal.FontFace)), None)
    fpath = FONTS + "/F_LilitaOne"
    if not EAL.does_asset_exist(fpath):
        font = tools.create_asset("F_LilitaOne", FONTS, unreal.Font, unreal.FontFactory())
    else:
        font = unreal.load_asset(fpath)
    log("font obj", font, [x for x in dir(font) if not x.startswith("_")][:80])
    try:
        font.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
        cf = font.get_editor_property("composite_font")
        log("composite", cf, [x for x in dir(cf) if not x.startswith("_")])
        tf = cf.get_editor_property("default_typeface")
        log("typeface", tf, [x for x in dir(tf) if not x.startswith("_")])
        fd = unreal.FontData()
        log("fontdata dir", [x for x in dir(fd) if not x.startswith("_")])
    except Exception:
        log("font introspect ERR", traceback.format_exc())
    # probe widget props
    for wbp, names in [("/Game/WindowCleaning/UI/WBP_MainMenu", ["Btn_Host", "Panel", "CodeBox", "Title", "Bg"]),
                       ("/Game/WindowCleaning/UI/WBP_HUD", ["InfoBox", "MoneyText"])]:
        snaps = WS.get_widget_snapshot(wbp)
        for s in snaps:
            if s.widget_name in names or wbp.endswith("HUD"):
                log("W", wbp.split("/")[-1], s.widget_name, s.widget_class, "parent=", s.parent_widget, "slot=", s.slot_info.slot_type)
                if s.widget_name in names:
                    log("   props:", [p.property_name for p in s.properties][:120])
except Exception:
    log("ERR", traceback.format_exc())
p = os.path.join(unreal.Paths.project_saved_dir(), "claude_out.txt")
open(p, "w", encoding="utf-8").write("\n".join(out))
print("WCLOG step1 done")
