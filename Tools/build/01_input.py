import unreal
IS = unreal.InputService
EAL = unreal.EditorAssetLibrary
D = "/Game/WindowCleaning/Input"
acts = {"IA_Move": "Axis2D", "IA_Push": "Boolean", "IA_Tool": "Axis2D", "IA_FreeLook": "Boolean"}
for n, t in acts.items():
    p = f"{D}/{n}"
    if not EAL.does_asset_exist(p):
        r = IS.create_action(n, D, t); print(n, r.success, r.error_message)
ctx = f"{D}/IMC_Cleaner"
if not EAL.does_asset_exist(ctx):
    r = IS.create_mapping_context("IMC_Cleaner", D, 0); print("IMC", r.success, r.error_message)
mv = f"{D}/IA_Move"
def add(action, key, mods=()):
    IS.add_key_mapping(ctx, f"{D}/{action}", key)
    idx = len(IS.get_mappings(ctx)) - 1
    for m in mods:
        IS.add_modifier(ctx, idx, m)
if not IS.get_mappings(ctx):
    add("IA_Move", "W", ["SwizzleAxis"])            # Y+ = winch up
    add("IA_Move", "S", ["SwizzleAxis", "Negate"])  # Y- = winch down
    add("IA_Move", "D")                             # X+ = right
    add("IA_Move", "A", ["Negate"])                 # X- = left
    add("IA_Push", "SpaceBar")
    add("IA_Tool", "Mouse2D")
    add("IA_FreeLook", "RightMouseButton")
for i, m in enumerate(IS.get_mappings(ctx)):
    print(i, m.action_name, m.key_name, [x.type_name for x in IS.get_modifiers(ctx, i)])
print(unreal.InputService.get_available_modifier_types())
for p in [f"{D}/{n}" for n in acts] + [ctx]:
    EAL.save_asset(p)
