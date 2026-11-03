"""Environment assets: import the OpenSCAD meshes (Tools/scad/out/*.obj, made by `python Tools/scad/build_meshes.py`)
and build the city / tower / ground materials. Re-runnable: meshes are re-imported in place, materials rebuilt."""
import os
import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
OUT = r"C:/Dev/Unreal/WindowCleaning/Tools/scad/out"
MD, MATD = "/Game/WindowCleaning/Environment/Meshes", "/Game/WindowCleaning/Environment/Materials"

# ---------------------------------------------------------------- meshes
tasks = []
for fn in sorted(os.listdir(OUT)):
    if fn.endswith(".obj"):
        t = unreal.AssetImportTask()
        for k, v in {"filename": os.path.join(OUT, fn), "destination_path": MD, "automated": True,
                     "replace_existing": True, "save": True}.items():
            t.set_editor_property(k, v)
        tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    print("mesh", list(t.get_editor_property("imported_object_paths")))


# ---------------------------------------------------------------- materials
def new_material(name):
    path = f"{MATD}/{name}"
    if EAL.does_asset_exist(path):
        refs = [r for r in EAL.find_package_referencers_for_asset(path, False)]
        mat = unreal.load_asset(path)
        MEL.delete_all_material_expressions(mat)   # rebuild in place, keep references
        return mat, path
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MATD, unreal.Material, unreal.MaterialFactoryNew()), path


def building_material():
    """World-aligned curtain wall: floor bands every FloorHeight, window columns every BayWidth along X+Y
    (works on faces facing X or Y), so stretched boxes and every OpenSCAD block get correct-size windows."""
    mat, path = new_material("M_Building")
    E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)

    def vparam(n, rgb, x, y):
        e = E(unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property("parameter_name", n)
        e.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.0))
        return e

    def sparam(n, v, x, y):
        e = E(unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property("parameter_name", n)
        e.set_editor_property("default_value", v)
        return e

    wp = E(unreal.MaterialExpressionWorldPosition, -1400, 0)
    z = E(unreal.MaterialExpressionComponentMask, -1200, 0)
    for c, on in (("r", False), ("g", False), ("b", True), ("a", False)):
        z.set_editor_property(c, on)
    MEL.connect_material_expressions(wp, "", z, "")
    xy = E(unreal.MaterialExpressionComponentMask, -1200, 200)
    for c, on in (("r", True), ("g", True), ("b", False), ("a", False)):
        xy.set_editor_property(c, on)
    MEL.connect_material_expressions(wp, "", xy, "")
    xsum = E(unreal.MaterialExpressionDotProduct, -1000, 200)       # X + Y
    one2 = E(unreal.MaterialExpressionConstant2Vector, -1200, 350)
    one2.set_editor_property("r", 1.0); one2.set_editor_property("g", 1.0)
    MEL.connect_material_expressions(xy, "", xsum, "A")
    MEL.connect_material_expressions(one2, "", xsum, "B")

    def band(src, size_param, thresh_param, y):
        d = E(unreal.MaterialExpressionDivide, -800, y)
        MEL.connect_material_expressions(src, "", d, "A")
        MEL.connect_material_expressions(size_param, "", d, "B")
        f = E(unreal.MaterialExpressionFrac, -650, y)
        MEL.connect_material_expressions(d, "", f, "")
        s = E(unreal.MaterialExpressionStep, -500, y)                # 1 where frac >= threshold
        MEL.connect_material_expressions(thresh_param, "", s, "Y")
        MEL.connect_material_expressions(f, "", s, "X")
        return s

    floor_h = sparam("FloorHeight", 380.0, -1000, -150)
    bay_w = sparam("BayWidth", 300.0, -1000, 450)
    sill = sparam("SpandrelFraction", 0.32, -800, -250)
    mull = sparam("MullionFraction", 0.12, -800, 550)
    win = E(unreal.MaterialExpressionMultiply, -300, 100)
    MEL.connect_material_expressions(band(z, floor_h, sill, 0), "", win, "A")
    MEL.connect_material_expressions(band(xsum, bay_w, mull, 300), "", win, "B")

    wall = vparam("WallColor", (0.32, 0.31, 0.29), -300, -200)
    glass = vparam("WindowColor", (0.03, 0.05, 0.08), -300, -50)
    base = E(unreal.MaterialExpressionLinearInterpolate, -100, -100)
    MEL.connect_material_expressions(wall, "", base, "A")
    MEL.connect_material_expressions(glass, "", base, "B")
    MEL.connect_material_expressions(win, "", base, "Alpha")

    def lerp_const(a, b, y):
        e = E(unreal.MaterialExpressionLinearInterpolate, -100, y)
        e.set_editor_property("const_a", a); e.set_editor_property("const_b", b)
        MEL.connect_material_expressions(win, "", e, "Alpha")
        return e

    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(lerp_const(0.0, 0.7, 100), "", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(lerp_const(0.85, 0.08, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    return path


def flat_material(name, rgb, rough):
    mat, path = new_material(name)
    c = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -400, 0)
    c.set_editor_property("parameter_name", "Color")
    c.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.0))
    r = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    r.set_editor_property("r", rough)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    return path


def instance(name, parent, vectors, scalars):
    path = f"{MATD}/{name}"
    if not EAL.does_asset_exist(path):
        f = unreal.MaterialInstanceConstantFactoryNew()
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MATD, unreal.MaterialInstanceConstant, f)
    mi = unreal.load_asset(path)
    MEL.set_material_instance_parent(mi, unreal.load_asset(parent))
    for k, v in vectors.items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1.0))
    for k, v in scalars.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    EAL.save_asset(path)
    return path


m_bld = building_material()
mi_tower = instance("MI_TowerShaft", m_bld, {"WallColor": (0.55, 0.58, 0.62), "WindowColor": (0.05, 0.09, 0.14)},
                    {"FloorHeight": 420.0, "BayWidth": 320.0, "SpandrelFraction": 0.18, "MullionFraction": 0.06})
mi_city_a = instance("MI_City_Concrete", m_bld, {"WallColor": (0.36, 0.34, 0.31)}, {})
mi_city_b = instance("MI_City_Brick", m_bld, {"WallColor": (0.30, 0.17, 0.12), "WindowColor": (0.04, 0.05, 0.06)}, {"BayWidth": 240.0})
mi_city_c = instance("MI_City_Glass", m_bld, {"WallColor": (0.20, 0.24, 0.28), "WindowColor": (0.06, 0.10, 0.14)},
                     {"SpandrelFraction": 0.15, "MullionFraction": 0.05})
m_ground = flat_material("M_Ground", (0.045, 0.045, 0.05), 0.9)
# denser cloud deck than the engine default (coverage -0.2) so the tower clearly pierces a sea of clouds
mi_clouds = instance("MI_Clouds", "/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst", {},   # child of the engine instance: keeps its textures/layout
                     {"Cloud_GlobalCoverage": 0.12, "Cloud_GlobalDensity": 0.01})
for p in (m_bld, mi_tower, mi_city_a, mi_city_b, mi_city_c, m_ground, mi_clouds):
    print("material", p, EAL.does_asset_exist(p))
print("diag", unreal.MaterialNodeService.get_material_diagnostics(m_bld).is_compiled_ok)
