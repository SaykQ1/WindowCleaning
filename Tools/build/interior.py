"""Interior mapping ("fake rooms behind the glass", as in Spider-Man) shared by M_Building and M_Glass.
exec'd by 02_material.py / 02b_environment.py after they define MEL.

World-space version: the facade is cut into a 3D grid of rooms (Cell = bay width x bay width x floor height); the view ray
is traced inside the room it enters and hits one plane (floor / ceiling / side wall / back wall), which is shaded
procedurally: per-room hashed wall colour, wood or carpet floor, ceiling panel light, furniture band along the walls,
a picture on the wall, blinds pulled down part of the window, lights on/off. No textures, works on any axis-aligned face.
"""

INTERIOR_HLSL = r"""
float3 S = max(Cell, float3(1, 1, 1));
float3 V = normalize(WP - CP);
float3 P = WP + Off + V * 0.5;
float3 cell = floor(P / S);
float3 lo = cell * S;
float3 Vs = V + (abs(V) < 1e-4) * 1e-4;
float3 t3 = (lo + step(0.0, Vs) * S - P) / Vs;
float t = min(t3.x, min(t3.y, t3.z));
float3 H = P + V * t;
float3 uvw = saturate((H - lo) / S);
float3 e = saturate((P - lo) / S);                         // where the ray entered (window coords)
float h = frac(sin(dot(cell, float3(12.9898, 78.233, 37.719))) * 43758.5453);
float h2 = frac(h * 7.137), h3 = frac(h * 13.71), h4 = frac(h * 29.3);
float3 wall = lerp(lerp(float3(0.93, 0.86, 0.70), float3(0.62, 0.78, 0.86), step(0.5, h2)),
                   lerp(float3(0.90, 0.68, 0.62), float3(0.74, 0.86, 0.66), step(0.5, h3)), step(0.6, h4));
float3 c;
bool hz = (t3.z <= t3.x && t3.z <= t3.y);
if (hz && V.z > 0) {                                       // ceiling + light panel
    float lamp = step(abs(uvw.x - 0.5), 0.18) * step(abs(uvw.y - 0.5), 0.18);
    c = lerp(float3(0.92, 0.92, 0.90), float3(1.0, 0.98, 0.85) * 1.15, lamp);
} else if (hz) {                                           // floor: wood or carpet, a rug
    float3 fl = lerp(float3(0.55, 0.36, 0.22), float3(0.45, 0.50, 0.58), step(0.55, h3));
    float rug = step(abs(uvw.x - 0.5), 0.25) * step(abs(uvw.y - 0.5), 0.2);
    c = lerp(fl, float3(0.70, 0.30, 0.25), rug * step(0.5, h2));
} else {                                                   // walls (x- or y-facing): furniture band + picture
    bool wx = t3.x < t3.y;
    float hor = wx ? uvw.y : uvw.x;
    c = wall * (wx ? 1.0 : 0.88);
    float seg = frac(hor * 2.0 + h);
    if (uvw.z < 0.32 && seg < 0.62) c = lerp(float3(0.30, 0.22, 0.18), float3(0.25, 0.35, 0.55), step(0.5, h4));   // desk / sofa / cupboard
    if (uvw.z > 0.48 && uvw.z < 0.70 && abs(hor - 0.5) < 0.12) c = lerp(float3(0.85, 0.55, 0.20), float3(0.30, 0.55, 0.75), h3);  // picture
}
c *= lerp(0.5, 1.0, step(0.3, h));                          // some rooms with the lights off
float blinds = lerp(0.0, 0.7, step(0.55, h4) * h2);         // blinds pulled down from the top
if (e.z > 1.0 - blinds) c = float3(0.88, 0.86, 0.80) * (0.85 + 0.15 * step(0.5, frac(e.z * 40.0)));
return c;
"""


def interior_node(mat, wp, cp, cell, off, x=-800, y=900):
    """Adds the Custom node (inputs WP, CP, Cell, Off: expressions) and returns it (float3 room colour)."""
    import unreal
    MEL = unreal.MaterialEditingLibrary
    n = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    n.set_editor_property("code", INTERIOR_HLSL)
    n.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    n.set_editor_property("description", "InteriorMapping")
    ins = []
    for nm in ("WP", "CP", "Cell", "Off"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    n.set_editor_property("inputs", ins)
    for nm, src in (("WP", wp), ("CP", cp), ("Cell", cell), ("Off", off)):
        MEL.connect_material_expressions(src, "", n, nm)
    return n
