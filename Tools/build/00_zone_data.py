"""Zone data for the Grand Opening goal (docs/roadmap.md Phase 1): row struct FZoneRow + DataTable DT_Zones.

The tower is cleaned zone by zone, from the street up. A zone is a run of floors (pane rows); it is finished when
`Share` of its windows are clean, which pays `Bonus` to the team pool, shows `Note` and lets the gondola rise into the
next zone (BP_GlassManager, 04b_glass.py). Rows are in order from the street; the last row always reaches the roof,
whatever its Floors says. Rows are only written when the table is first created, so values edited in the editor
survive re-runs. All numbers are provisional (AI, pending review 2026-12-19): small zones first so the first unlock
comes quickly, growing as tools improve. To refill the table from ZONES, delete DT_Zones and re-run.
"""
import json
import unreal
ES = unreal.EnumStructService
EAL = unreal.EditorAssetLibrary
D = "/Game/WindowCleaning/Data"
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")

FIELDS = [("Floors", ("int", "int32", "integer"), "8"),      # pane rows in this zone
          ("Share", ("float",), "0.85"),                      # part of the zone's windows that must be clean (0..1)
          ("Bonus", ("float",), "0.0"),                       # one-time team bonus when the zone is finished
          ("Note", ("FString",), "")]                         # the owner's note shown with the bonus (roadmap Phase 3)
path = f"{D}/FZoneRow"
if not EAL.does_asset_exist(path):
    path = ES.create_struct(D, "FZoneRow")
    print("struct", path)
have = {p.name for p in ES.get_struct_info(path).properties}
for n, types, dflt in FIELDS:
    if n not in have:
        assert any(ES.add_struct_property(path, n, t, dflt) for t in types), f"FZoneRow.{n}"
EAL.save_asset(path)
print("FZoneRow", [(p.name, str(getattr(p, "type", ""))) for p in ES.get_struct_info(path).properties])

# (floors, bonus) per zone, from the street up: 704 pane rows in the 1.9 km tower (06_level.py), one floor = 24 windows
# = 180 m2. The first zone is a single floor so the first unlock comes after minutes, not an hour (one player with the
# sponge: roughly a minute a pane, to be measured); zones grow as tools improve. Bonus = about a quarter of what
# cleaning the zone pays at $4 / m2 (DA_Tuning PricePerM2).
ZONES = [(1, 150), (2, 300), (3, 450), (5, 750), (8, 1200), (12, 1800), (20, 3000), (32, 5000), (48, 7500), (64, 10000),
         (96, 15000), (128, 20000), (144, 22000), (141, 25000)]
name = "DT_Zones"
if not EAL.does_asset_exist(f"{D}/{name}"):
    f = unreal.DataTableFactory()
    f.set_editor_property("struct", unreal.load_asset(path))
    dt = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.DataTable, f)
    rows = [{"Name": f"Z{i + 1:02d}", "Floors": fl, "Share": 0.85, "Bonus": b, "Note": ""} for i, (fl, b) in enumerate(ZONES)]
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt, json.dumps(rows)), name
    EAL.save_asset(f"{D}/{name}")
    print("created", f"{D}/{name}")
dt = unreal.load_asset(f"{D}/{name}")
print(name, [str(n) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(dt)])
for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt):
    print("   ", c, list(unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt, c)))
