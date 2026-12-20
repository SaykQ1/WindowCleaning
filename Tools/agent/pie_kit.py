"""PIE helpers for verify jobs: exec this file first, then call report() / clean_panes() / input_sub() ...
See .claude/skills/verify-in-editor/SKILL.md."""
import unreal
BPD = "/Game/WindowCleaning/Blueprints"


def cls(n):
    return unreal.load_class(None, f"{BPD}/{n}.{n}_C")


def report(tag):
    worlds = list(unreal.EditorLevelLibrary.get_pie_worlds(False))
    print(tag, "pie worlds", len(worlds))
    for wi, w in enumerate(worlds):
        gs = unreal.GameplayStatics.get_game_state(w)
        if not gs:
            print(" world", wi, "no game state"); continue
        auth = gs.has_authority()
        vals = {k: gs.get_editor_property(k) for k in ("GoalZone", "GoalZones", "GoalDone", "GoalNeed", "GoalTotal", "LiftCap", "Money", "LastNotice")}
        gd = unreal.GameplayStatics.get_actor_of_class(w, cls("BP_Gondola"))
        gm = unreal.GameplayStatics.get_actor_of_class(w, cls("BP_GlassManager"))
        panels = unreal.GameplayStatics.get_all_actors_of_class(w, cls("BP_GlassPanel"))
        rows = sorted({p.get_editor_property("PanelIndex") // 24 for p in panels})
        print(" world", wi, "server" if auth else "client", vals)
        print("   gondola MaxOffset", round(gd.get_editor_property("MaxOffset"), 1), "LiftZ", round(gd.get_editor_property("LiftZ"), 1),
              "| panels", len(panels), "rows", (rows[0], rows[-1]) if rows else None)
        if auth and gm:
            print("   manager CurZone", gm.get_editor_property("CurZone"), "HiCap", gm.get_editor_property("HiCap"),
                  "GondolaMax", round(gm.get_editor_property("GondolaMax"), 1), "ZoneLast", list(gm.get_editor_property("ZoneLast")),
                  "ZoneNeed", list(gm.get_editor_property("ZoneNeed")), "ZoneDone", list(gm.get_editor_property("ZoneDone")))
        huds = unreal.WidgetLibrary.get_all_widgets_of_class(w, unreal.load_class(None, "/Game/WindowCleaning/UI/WBP_HUD.WBP_HUD_C"), False)
        print("   hud goal lines", [str(h.get_editor_property("GoalText").get_text()) for h in huds])
    return worlds


def server_world():
    for w in unreal.EditorLevelLibrary.get_pie_worlds(False):
        gs = unreal.GameplayStatics.get_game_state(w)
        if gs and gs.has_authority():
            return w


def clean_panes(first, count):
    """Server: scrub whole panes through the character's real ServerStroke path (one huge stroke per pane)."""
    w = server_world()
    ch = unreal.GameplayStatics.get_player_character(w, 0)
    ps = sorted(unreal.GameplayStatics.get_all_actors_of_class(w, cls("BP_GlassPanel")), key=lambda p: p.get_editor_property("PanelIndex"))
    todo = [p for p in ps if p.get_editor_property("PanelIndex") >= first][:count]
    for p in todo:
        loc = p.get_actor_location()
        # a real swipe (From != To): the clean mask is painted with stamps ALONG the stroke, so a zero-length stroke
        # cleans the gameplay grid but leaves the picture dirty
        a, b = unreal.Vector(loc.x, loc.y, loc.z - 120.0), unreal.Vector(loc.x, loc.y, loc.z + 120.0)
        ch.call_method("ServerStroke", (p, a, b, 400.0, 400.0, 1.0))
    print("stroked", len(todo), "panes from index", first, "| completed now:",
          sum(1 for p in ps if p.get_editor_property("bCompleted")), "of", len(ps), "| char", ch.get_name())


def client_world():
    for w in unreal.EditorLevelLibrary.get_pie_worlds(False):
        gs = unreal.GameplayStatics.get_game_state(w)
        if gs and not gs.has_authority():
            return w


def input_sub(world):
    for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        try:
            if s.get_world() == world:
                return s
        except Exception:
            pass


def ia(name):
    return unreal.load_asset(f"/Game/WindowCleaning/Input/{name}")

