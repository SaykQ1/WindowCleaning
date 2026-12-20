"""Shop data: row structs + DataTables for tools and upgrades. Rows are only written when a table is first created,
so values edited in the editor survive re-runs. All numbers are provisional (developer-approved draft, 2026-11-03)."""
import json
import unreal
ES = unreal.EnumStructService
EAL = unreal.EditorAssetLibrary
D = "/Game/WindowCleaning/Data"
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")

STRUCTS = {
    "FToolRow": [("DisplayName", "FString", ""), ("Price", "float", "0.0"), ("Radius", "float", "12.0"), ("Power", "float", "0.6"),
                 ("Thickness", "float", "0.0"),    # >0: squeegee blade, Radius = half blade length
                 ("Grip", "FVector", "(X=0,Y=0,Z=0)"),    # hand position on the tool mesh (cm, nominal size)
                 ("GripRot", "FRotator", "(Pitch=0,Yaw=0,Roll=0)"),   # tool rotation in the palm frame (see below)
                 ("HandOpen", "float", "0.0"),    # 0 = fist round a handle, 1 = flat open hand (fingers to the ref pose)
                 ("UnlockZone", "int", "0")],     # 0-based zone the team must have reached before the shop sells it
    "FUpgradeRow": [("DisplayName", "FString", ""), ("bTeamWide", "bool", "false"),
                     ("Price1", "float", "0.0"), ("Price2", "float", "0.0"), ("Price3", "float", "0.0"),
                     ("Mult1", "float", "1.25"), ("Mult2", "float", "1.5"), ("Mult3", "float", "1.75")],
}
for sname, fields in STRUCTS.items():
    path = f"{D}/{sname}"
    if not EAL.does_asset_exist(path):
        path = ES.create_struct(D, sname)
        print("struct", path)
    have = {p.name for p in ES.get_struct_info(path).properties}
    for n, t, dflt in fields:
        if n not in have:
            assert ES.add_struct_property(path, n, t, dflt), f"{sname}.{n}"
    EAL.save_asset(path)

# tool order = upgrade order; each replaces the previous one (GDD 8.1). Radius cm, Power = cleanliness per tool-diameter moved
TOOLS = [("Sponge", "Sponge", 0, 12, 0.6, 0), ("SmallSqueegee", "Small squeegee", 400, 15, 1.0, 3),
         ("LargeSqueegee", "Large squeegee", 1500, 25, 1.0, 3), ("DoubleSqueegee", "Double-headed squeegee", 4000, 35, 1.8, 6),
         ("RotaryBrush", "Rotating brush", 9000, 45, 2.5, 0),
         ("ElectricCleaner", "Electric cleaner", 25000, 55, 3.0, 8), ("FoamJet", "Foam-jet prototype", 70000, 70, 4.0, 0)]
# 2026-12-20 (AI, pending review, docs/decisions.md): money had no use after the first hour (every tool after $14.9k),
# so tools unlock zone by zone and two more tiers sit high up the tower (GDD 8.2: electric cleaner, futuristic tools).
# UNLOCK = 0-based zone (GameState.GoalZone) from which the shop sells the tool.
UNLOCK = {"Sponge": 0, "SmallSqueegee": 0, "LargeSqueegee": 1, "DoubleSqueegee": 3, "RotaryBrush": 5,
          "ElectricCleaner": 7, "FoamJet": 9}
NEW_TOOL_GRIP = {"ElectricCleaner": (-48.0, 0.0, 0.0), "FoamJet": (-47.0, 0.0, 0.0)}   # grip centres on the meshes (build_tools.py)
# 2026-12-19: Double 25 -> 35, Brush 30 -> 45. A blade already cleans a cell in one pass (Power >= 1 is capped at clean),
# so with the Large squeegee's width the Double cleaned no faster; width is what makes a tool better.
UPGRADES = [("Trolley", "Trolley speed", False, 300, 900, 2500), ("Winch", "Rope winch speed", False, 300, 900, 2500),
            ("Push", "Push-off power", False, 300, 900, 2500), ("Lift", "Gondola speed", True, 500, 1500, 4000)]


def table(name, struct, rows):
    path = f"{D}/{name}"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    f = unreal.DataTableFactory()
    f.set_editor_property("struct", unreal.load_asset(f"{D}/{struct}"))
    dt = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.DataTable, f)
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt, json.dumps(rows)), name
    EAL.save_asset(path)
    print("created", path)
    return dt


dt_tools = table("DT_Tools", "FToolRow",
                 [{"Name": k, "DisplayName": n, "Price": p, "Radius": r, "Power": w, "Thickness": t} for k, n, p, r, w, t in TOOLS])
# one-time migration: tables created before the Thickness column get the squeegee thickness values
_col = next(c for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt_tools) if str(c).startswith("Thickness"))   # UDS columns carry GUID suffixes
_thk = [float(x) for x in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt_tools, _col)]
if not any(_thk):
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt_tools, json.dumps(
        [{"Name": k, "DisplayName": n, "Price": p, "Radius": r, "Power": w, "Thickness": t} for k, n, p, r, w, t in TOOLS]))
    EAL.save_asset(f"{D}/DT_Tools", False)
    print("migrated DT_Tools Thickness")
# one-time migration: Grip = centre of the glove on each SM_Tool_* mesh (Tools/city/build_tools.py), where the
# cleaner's hand holds it; other players see the tool in the avatar's RightHand with this point in the palm
GRIPS = {"Sponge": (-11.8, -0.7, 0.6),   # palm centred on the sponge back (was the glove centre -11.8, 2.3, 6.6)
         "SmallSqueegee": (-29.7, 0.0, 0.6), "LargeSqueegee": (-29.7, 0.0, 0.6),
         "DoubleSqueegee": (-37.2, 0.0, 0.6), "RotaryBrush": (-37.2, 0.0, 24.6)}
_gcol = next(c for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt_tools) if str(c).startswith("Grip"))
if all("X=0.0" in g and "Y=0.0" in g and "Z=0.0" in g
       for g in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt_tools, _gcol)):
    rows = json.loads(dt_tools.export_to_json_string() if hasattr(dt_tools, "export_to_json_string")
                      else unreal.DataTableFunctionLibrary.export_data_table_to_json_string(dt_tools))
    for r in rows:   # keep every edited value, only fill Grip
        gk = next(k for k in r if k.startswith("Grip"))
        x, y, z = GRIPS.get(r["Name"], (0.0, 0.0, 0.0))
        r[gk] = {"X": x, "Y": y, "Z": z}
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt_tools, json.dumps(rows))
    EAL.save_asset(f"{D}/DT_Tools", False)
    print("migrated DT_Tools Grip")
# one-time migration: GripRot = the tool's rotation in the palm frame (palm frame: +X along the fingers / forearm,
# +Z pinky -> index = up in a thumb-up fist, so the palm faces -Y). Squeegees and the brush are held in line with
# the forearm (identity). The sponge has the palm flat on its back: scrub face (+X) along the palm normal (-Y),
# its glove fingers (+Z) along the hand's +X.
_sponge = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(0, -1, 0), unreal.Vector(1, 0, 0))
GRIPROT = {"Sponge": (_sponge.pitch, _sponge.yaw, _sponge.roll)}
_rcol = next(c for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt_tools) if str(c).startswith("GripRot"))
if all(all(f"{k}=0.0" in r for k in ("Pitch", "Yaw", "Roll"))
       for r in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt_tools, _rcol)):
    rows = json.loads(dt_tools.export_to_json_string() if hasattr(dt_tools, "export_to_json_string")
                      else unreal.DataTableFunctionLibrary.export_data_table_to_json_string(dt_tools))
    for r in rows:
        rk = next(k for k in r if k.startswith("GripRot"))
        p, y, rl = GRIPROT.get(r["Name"], (0.0, 0.0, 0.0))
        r[rk] = {"Pitch": p, "Yaw": y, "Roll": rl}
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt_tools, json.dumps(rows))
    EAL.save_asset(f"{D}/DT_Tools", False)
    print("migrated DT_Tools GripRot")
# one-time migration: HandOpen = the sponge is held with a flat open hand on its back, handles in a fist
_hcol = next(c for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt_tools) if str(c).startswith("HandOpen"))
if not any(float(x) for x in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt_tools, _hcol)):
    rows = json.loads(dt_tools.export_to_json_string() if hasattr(dt_tools, "export_to_json_string")
                      else unreal.DataTableFunctionLibrary.export_data_table_to_json_string(dt_tools))
    for r in rows:
        hk = next(k for k in r if k.startswith("HandOpen"))
        r[hk] = 1.0 if r["Name"] == "Sponge" else 0.0
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt_tools, json.dumps(rows))
    EAL.save_asset(f"{D}/DT_Tools", False)
    print("migrated DT_Tools HandOpen")
# migration (2026-12-20): append tool rows added to TOOLS later (keeps every edited value of the existing rows), then
# fill UnlockZone once while the whole column is still 0
def _key(r, base):
    return next(k for k in r if k == base or k.startswith(base + "_"))


def _rows(dt):
    return json.loads(dt.export_to_json_string() if hasattr(dt, "export_to_json_string")
                      else unreal.DataTableFunctionLibrary.export_data_table_to_json_string(dt))


_names = [str(n) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(dt_tools)]
_missing = [t for t in TOOLS if t[0] not in _names]
if _missing:
    rows = _rows(dt_tools)
    tmpl = rows[-1]
    for k, n, p, r, w, t in _missing:
        nr = {kk: vv for kk, vv in tmpl.items()}
        nr["Name"] = k
        nr[_key(nr, "DisplayName")], nr[_key(nr, "Price")], nr[_key(nr, "Radius")] = n, p, r
        nr[_key(nr, "Power")], nr[_key(nr, "Thickness")] = w, t
        x, y, z = NEW_TOOL_GRIP.get(k, (0.0, 0.0, 0.0))
        nr[_key(nr, "Grip")] = {"X": x, "Y": y, "Z": z}
        nr[_key(nr, "GripRot")] = {"Pitch": 0.0, "Yaw": 0.0, "Roll": 0.0}
        nr[_key(nr, "HandOpen")] = 0.0
        if any(kk == "UnlockZone" or kk.startswith("UnlockZone_") for kk in nr):
            nr[_key(nr, "UnlockZone")] = UNLOCK.get(k, 0)
        rows.append(nr)
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt_tools, json.dumps(rows))
    EAL.save_asset(f"{D}/DT_Tools", False)
    print("migrated DT_Tools: added", [t[0] for t in _missing])
_ucol = next(c for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt_tools) if str(c).startswith("UnlockZone"))
_names = [str(n) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(dt_tools)]
_uz = dict(zip(_names, (int(float(x)) for x in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt_tools, _ucol))))
# once: while none of the tools that existed before the column has a zone yet (the new rows came with theirs)
if not any(_uz.get(n, 0) for n in ("LargeSqueegee", "DoubleSqueegee", "RotaryBrush")):
    rows = _rows(dt_tools)
    for r in rows:
        r[_key(r, "UnlockZone")] = UNLOCK.get(r["Name"], 0)
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt_tools, json.dumps(rows))
    EAL.save_asset(f"{D}/DT_Tools", False)
    print("migrated DT_Tools UnlockZone")
dt_up = table("DT_Upgrades", "FUpgradeRow",
              [{"Name": k, "DisplayName": n, "bTeamWide": t, "Price1": a, "Price2": b, "Price3": c, "Mult1": 1.25, "Mult2": 1.5, "Mult3": 1.75}
               for k, n, t, a, b, c in UPGRADES])
for dt in (dt_tools, dt_up):
    names = unreal.DataTableFunctionLibrary.get_data_table_row_names(dt)
    cols = unreal.DataTableFunctionLibrary.get_data_table_column_names(dt)
    print(dt.get_name(), [str(n) for n in names])
    for c in cols:
        print("   ", c, list(unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt, c)))
