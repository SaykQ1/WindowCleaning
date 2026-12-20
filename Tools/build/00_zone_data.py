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
# June Lund's notes, one per zone (docs/story.md, AI pending review 2026-12-20). Written into the table only while its
# Note column is still empty, so notes rewritten in the editor survive re-runs. Zone ends (floors): 1 3 6 11 19 31 51
# 83 131 195 291 419 563 704, so a note may only point at floors above its own zone.
NOTES = [
    "Thank you for taking this job. Nobody has touched this glass in ten years. My father built this tower; I was twelve "
    "the night the opening was cancelled.  - June Lund, owner",
    "The lobby used to glow like a lantern. Dad promised we would open it \"when every window shines\". I'm holding him "
    "to it, even if he isn't here.",
    "Odd thing: the old caretaker log shows lights switching on at night on floor 9, years after we sealed it. "
    "A faulty timer, probably. Probably.",
    "If you see anything written on the inside of the glass, tell me. Kids, I suppose. Kids who can get through three "
    "locked doors.",
    "The canteen board up there still has the opening week menu. Someone crossed out FISH and wrote NO FISH. EVER. "
    "My father hated fish.",
    "I found the guest list. 400 names. Mine is on it, in his handwriting: \"June - front row. She'll pretend she's "
    "bored.\"",
    "Security says no door was ever forced. Whoever writes on the glass has a key. Only three keys were ever made.",
    "Key one is mine. Key two went to the bank. Key three was in Dad's coat, and Dad left town the morning after. "
    "That's what everyone told me.",
    "The plants on floor 150 are alive. Ten years without water. I'm no gardener, but that is not how plants work.",
    "I read his old letters. He wrote that he had let everyone down and could not face the opening. He never wrote "
    "that he would leave.",
    "The writing gets newer the higher you climb. Less dust on it. Someone is still up there, isn't he?",
    "I'm not angry. I want you to know that, in case he can read this somehow. Just keep climbing.",
    "The ribbon was blue. I remember because I chose it. If you see a blue ribbon up there, don't cut it. That's my job.",
    "Every window shines. Take me to the roof.",
]
assert len(NOTES) == len(ZONES), "one note per zone"
name = "DT_Zones"
if not EAL.does_asset_exist(f"{D}/{name}"):
    f = unreal.DataTableFactory()
    f.set_editor_property("struct", unreal.load_asset(path))
    dt = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.DataTable, f)
    rows = [{"Name": f"Z{i + 1:02d}", "Floors": fl, "Share": 0.85, "Bonus": b, "Note": NOTES[i]} for i, (fl, b) in enumerate(ZONES)]
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt, json.dumps(rows)), name
    EAL.save_asset(f"{D}/{name}")
    print("created", f"{D}/{name}")
dt = unreal.load_asset(f"{D}/{name}")
DFL = unreal.DataTableFunctionLibrary
_names = [str(n) for n in DFL.get_data_table_row_names(dt)]
_col = lambda c: list(DFL.get_data_table_column_as_string(dt, c))
if len(_names) == len(NOTES) and not any(n.strip() for n in _col("Note")):
    # keep the rows' numbers as they are (maybe tuned in the editor), add the notes
    fl, sh, bo = _col("Floors"), _col("Share"), _col("Bonus")
    rows = [{"Name": _names[i], "Floors": int(fl[i]), "Share": float(sh[i]), "Bonus": float(bo[i]), "Note": NOTES[i]}
            for i in range(len(_names))]
    assert DFL.fill_data_table_from_json_string(dt, json.dumps(rows)), "notes"
    EAL.save_asset(f"{D}/{name}")
    print("notes written")
print(name, [str(n) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(dt)])
for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt):
    print("   ", c, list(unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt, c)))
