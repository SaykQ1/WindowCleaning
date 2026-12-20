"""Mystery windows (docs/roadmap.md 3.3, story in docs/story.md): row struct FMysteryRow + DataTable DT_Mystery.

Each row puts one of Victor's dust drawings (an atlas cell of T_MysteryAtlas, Tools/textures/make_mystery.py) on the
inside of one pane. PanelIndex = row * 24 + face * 6 + col (BP_GlassManager; faces in rail order Front, Right, Back,
Left; Front is the gondola's face; row 0 = the lowest floor). BP_GlassPanel looks its own index up when it is made
(every machine: the index replicates), so all players see the same drawing on the same pane, also after the pane
streams out and back. Title is for the finds log (3.4). Rows are written only when the table is created, so panes
moved in the editor survive re-runs (AI pending review 2026-12-20: one drawing per two zones, each a few floors into
its zone, mostly on the gondola's face; zone ends in rows: 0 2 5 10 18 30 50 82 130 194 290 418 562 703).
"""
import json
import unreal
ES = unreal.EnumStructService
EAL = unreal.EditorAssetLibrary
D = "/Game/WindowCleaning/Data"
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")

FIELDS = [("PanelIndex", ("int", "int32", "integer"), "0"),   # which pane
          ("Image", ("int", "int32", "integer"), "0"),        # atlas cell 0..7
          ("Title", ("FString",), "")]                         # finds log line
path = f"{D}/FMysteryRow"
if not EAL.does_asset_exist(path):
    path = ES.create_struct(D, "FMysteryRow")
have = {p.name for p in ES.get_struct_info(path).properties}
for n, types, dflt in FIELDS:
    if n not in have:
        assert any(ES.add_struct_property(path, n, t, dflt) for t in types), f"FMysteryRow.{n}"
EAL.save_asset(path)


def pane(row, face, col):
    return row * 24 + face * 6 + col


MYSTERY = [  # (pane, atlas cell, title)
    (pane(0, 0, 4), 0, "A child's drawing: OPENING SOON!"),        # zone 1, beside the parked gondola (col 3 is behind it)
    (pane(14, 0, 1), 1, "NO FISH"),                                  # zone 5, the canteen floors
    (pane(40, 1, 4), 2, "Tally marks: hundreds of days"),            # zone 7
    (pane(100, 0, 2), 3, "A hand print"),                            # zone 9
    (pane(250, 2, 3), 4, "A girl with a blue ribbon"),               # zone 11
    (pane(450, 0, 4), 5, "I'M SORRY"),                               # zone 13
    (pane(690, 3, 2), 6, "SOON"),                                    # zone 14, near the roof
]
name = "DT_Mystery"
if not EAL.does_asset_exist(f"{D}/{name}"):
    f = unreal.DataTableFactory()
    f.set_editor_property("struct", unreal.load_asset(path))
    dt = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.DataTable, f)
    rows = [{"Name": f"M{i + 1:02d}", "PanelIndex": p, "Image": im, "Title": t} for i, (p, im, t) in enumerate(MYSTERY)]
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt, json.dumps(rows)), name
    EAL.save_asset(f"{D}/{name}")
    print("created", f"{D}/{name}")
dt = unreal.load_asset(f"{D}/{name}")
for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt):
    print("   ", str(c).split("_")[0], list(unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt, c)))
