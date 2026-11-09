import unreal
IS = unreal.InputService
EAL = unreal.EditorAssetLibrary
D = "/Game/WindowCleaning/Input"
acts = {"IA_Move": "Axis2D", "IA_Push": "Boolean", "IA_Look": "Axis2D", "IA_Clean": "Boolean", "IA_Interact": "Boolean",
        "IA_Lift": "Axis1D", "IA_Leave": "Boolean", "IA_Menu": "Boolean"}
for n, t in acts.items():
    p = f"{D}/{n}"
    if not EAL.does_asset_exist(p):
        r = IS.create_action(n, D, t); print(n, r.success, r.error_message)
ctx = f"{D}/IMC_Cleaner"
if not EAL.does_asset_exist(ctx):
    r = IS.create_mapping_context("IMC_Cleaner", D, 0); print("IMC", r.success, r.error_message)

def add(action, key, mods=()):
    IS.add_key_mapping(ctx, f"{D}/{action}", key)
    idx = len(IS.get_mappings(ctx)) - 1
    for m in mods:
        IS.add_modifier(ctx, idx, m)

# rebuild the mapping list from scratch so re-runs stay idempotent
while IS.get_mappings(ctx):
    assert IS.remove_mapping(ctx, len(IS.get_mappings(ctx)) - 1)
add("IA_Move", "W", ["SwizzleAxis"])            # Y+ = winch up
add("IA_Move", "S", ["SwizzleAxis", "Negate"])  # Y- = winch down
add("IA_Move", "D")                             # X+ = right
add("IA_Move", "A", ["Negate"])                 # X- = left
add("IA_Push", "SpaceBar")
add("IA_Look", "Mouse2D")                       # mouse = camera look
add("IA_Clean", "LeftMouseButton")              # hold to scrub where the crosshair hits the glass
add("IA_Interact", "E")                         # board the gondola, use the shop screen
add("IA_Lift", "R")                             # hold: gondola up (while on it)
add("IA_Lift", "F", ["Negate"])                 # hold: gondola down
add("IA_Menu", "M")                             # in-game menu (resume / leave to main menu); Esc also works outside PIE
add("IA_Menu", "Escape")
add("IA_Leave", "E")                            # hold 1 s on the gondola: step off (rope / street)
assert IS.add_trigger(ctx, len(IS.get_mappings(ctx)) - 1, "Hold", '{"HoldTimeThreshold": 1.0, "bIsOneShot": true}'), "leave hold trigger"
for i, m in enumerate(IS.get_mappings(ctx)):
    print(i, m.action_name, m.key_name, [x.type_name for x in IS.get_modifiers(ctx, i)])
for p in [f"{D}/{n}" for n in acts] + [ctx]:
    EAL.save_asset(p)
# legacy actions from P0 (mouse-driven sponge / RMB free look)
for old in ("IA_Tool", "IA_FreeLook"):
    p = f"{D}/{old}"
    if EAL.does_asset_exist(p):
        refs = [r for r in EAL.find_package_referencers_for_asset(p, False) if not r.startswith(D)]
        print("delete", old, EAL.delete_asset(p) if not refs else f"skipped, still referenced by {refs} (re-run after 05)")
