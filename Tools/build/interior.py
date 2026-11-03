"""Interior mapping with pre-rendered room cubemaps (Spider-Man style) for OUR tower's windows only.
exec'd by 02_material.py (M_Glass, panes) and 02b_environment.py (M_Building, behind the UseInterior static switch that
only MI_TowerShaft turns on). Cubemaps TC_Room_* are baked by 02e_rooms.py from Tools/city/build_rooms.py.

The facade is cut into rooms of Cell (bay width x room depth x floor height). For each pixel the view ray enters its room
through the window plane; in room space normalised to the unit cube [-1, 1]^3 it is traced to the far wall / floor /
ceiling, and that hit point is the lookup direction into the room's cubemap (captured from the centre of a cube-shaped
room, so the parallax is exact). Per room (hash of the room cell + facade side): one of the baked room types, mirrored or not,
some with the lights off.
"""
def room_types():
    """every baked room cubemap (TC_Room_*), sorted, so new rooms from build_rooms.py are picked up automatically."""
    import unreal
    names = [p.split("/")[-1].split(".")[0] for p in unreal.EditorAssetLibrary.list_assets("/Game/WindowCleaning/Interiors", False, False)]
    return sorted(n[8:] for n in names if n.startswith("TC_Room_"))


def interior_hlsl(n_rooms):
    return r"""
if (WP.z < MinZ) return Fallback;               // lobby floors: plain glazing, no rooms
float3 n = normalize(float3(N.x, N.y, 0.0001));
float3 f = -n;                                   // into the building
float3 r = normalize(cross(float3(0, 0, 1), f)); // viewer's right
float3 V = normalize(WP - CP);
float3 P = WP + Off;
float u = dot(P, r) / Cell.x, w = P.z / Cell.z;
float3 pos = float3(frac(u) * 2.0 - 1.0, -1.0, frac(w) * 2.0 - 1.0);
float3 d = float3(dot(V, r) / Cell.x, dot(V, f) / Cell.y, V.z / Cell.z) * 2.0;
d += (abs(d) < 1e-5) * 1e-5;
float3 tt = (sign(d) - pos) / d;
float t = min(min(tt.x, tt.y), tt.z);
float3 hit = pos + d * t;
float h = frac(sin(dot(float3(floor(u), floor(w), dot(round(n.xy), float2(3.0, 7.0))), float3(12.9898, 78.233, 37.719))) * 43758.5453);
float flip = frac(h * 17.31) < 0.5 ? -1.0 : 1.0;
float3 dir = float3(-hit.x * flip, hit.y, hit.z);
float k = floor(frac(h * 7.77) * """ + f"{n_rooms}.0 - 0.001" + r""");
float3 c = TA.SampleLevel(TASampler, float4(dir, k), 0).rgb;   // TCA_Rooms: one cubemap per room type
float3 tint = lerp(float3(1, 1, 1), float3(frac(h * 3.1), frac(h * 5.3), frac(h * 9.7)) * 0.6 + 0.6, 0.18);   // a little per-room colour shift
return c * tint * (frac(h * 31.7) < 0.15 ? 0.4 : 1.0);   // some rooms with the lights off
"""


def interior_node(mat, wp, cp, cell, off, x=-800, y=900, fallback=None):
    """Adds the Custom node (+ normal and 6 room cubemap objects) and returns it (float3 room colour)."""
    import unreal
    MEL = unreal.MaterialEditingLibrary
    n = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    rooms = room_types()
    assert rooms, "no TC_Room_* cubemaps - run 02e_rooms.py (twice) first"
    n.set_editor_property("code", interior_hlsl(len(rooms)))
    n.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    n.set_editor_property("description", "InteriorMapping")
    names = ["WP", "CP", "N", "Cell", "Off", "TA", "MinZ", "Fallback"]
    ins = []
    for nm in names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    n.set_editor_property("inputs", ins)
    nrm = MEL.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, x - 300, y + 150)
    mz = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x - 300, y + 350)
    mz.set_editor_property("parameter_name", "InteriorMinZ")
    mz.set_editor_property("default_value", 1890.0)          # first five floors (540 + 5 x 270) = lobby
    MEL.connect_material_expressions(mz, "", n, "MinZ")
    MEL.connect_material_expressions(fallback, "", n, "Fallback")
    for nm, src in (("WP", wp), ("CP", cp), ("N", nrm), ("Cell", cell), ("Off", off)):
        MEL.connect_material_expressions(src, "", n, nm)
    to = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureObject, x - 300, y + 250)
    to.set_editor_property("texture", unreal.load_asset("/Game/WindowCleaning/Interiors/TCA_Rooms"))
    MEL.connect_material_expressions(to, "", n, "TA")
    return n
