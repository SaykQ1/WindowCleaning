"""Environment assets: import the OpenSCAD meshes (Tools/scad/out/*.obj, made by `python Tools/scad/build_meshes.py`)
and build the city / tower / ground materials. Re-runnable: meshes are re-imported in place, materials rebuilt."""
import os
import unreal
MEL = unreal.MaterialEditingLibrary
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/interior.py", encoding="utf-8").read())
exec(open(WC_ROOT + "/Tools/build/stylize.py", encoding="utf-8").read())   # shared stylized look
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
OUT = WC_ROOT + "/Tools/scad/out"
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

    def band(src, size_param, thresh_param, y, off_param):
        sh = E(unreal.MaterialExpressionAdd, -900, y)          # pattern offset (align with the glass pane grid)
        MEL.connect_material_expressions(src, "", sh, "A")
        MEL.connect_material_expressions(off_param, "", sh, "B")
        d = E(unreal.MaterialExpressionDivide, -800, y)
        MEL.connect_material_expressions(sh, "", d, "A")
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
    MEL.connect_material_expressions(band(z, floor_h, sill, 0, sparam("FloorOffset", 0.0, -1100, -250)), "", win, "A")
    # horizontal coordinate along the face: Y on faces looking along X, X on faces looking along Y (+ per-axis offsets
    # so our tower's window grid lands on its panes on all four faces)
    fn = E(unreal.MaterialExpressionVertexNormalWS, -1500, 650)
    fax = E(unreal.MaterialExpressionAbs, -1350, 650)
    MEL.connect_material_expressions(fn, "", fax, "")
    fnx = E(unreal.MaterialExpressionComponentMask, -1250, 620)
    fny = E(unreal.MaterialExpressionComponentMask, -1250, 700)
    for e_, ch in ((fnx, "r"), (fny, "g")):
        for c in ("r", "g", "b", "a"):
            e_.set_editor_property(c, c == ch)
        MEL.connect_material_expressions(fax, "", e_, "")
    facex = E(unreal.MaterialExpressionStep, -1100, 650)                 # 1 when |n.x| >= |n.y|
    MEL.connect_material_expressions(fny, "", facex, "Y")
    MEL.connect_material_expressions(fnx, "", facex, "X")
    wpx = E(unreal.MaterialExpressionComponentMask, -1250, 800)
    wpy = E(unreal.MaterialExpressionComponentMask, -1250, 880)
    for e_, ch in ((wpx, "r"), (wpy, "g")):
        for c in ("r", "g", "b", "a"):
            e_.set_editor_property(c, c == ch)
        MEL.connect_material_expressions(wp, "", e_, "")
    hx = E(unreal.MaterialExpressionAdd, -1100, 800)
    MEL.connect_material_expressions(wpx, "", hx, "A"); MEL.connect_material_expressions(sparam("BayOffsetX", 0.0, -1250, 960), "", hx, "B")
    hy = E(unreal.MaterialExpressionAdd, -1100, 880)
    MEL.connect_material_expressions(wpy, "", hy, "A"); MEL.connect_material_expressions(sparam("BayOffset", 0.0, -1250, 1040), "", hy, "B")
    hcoord = E(unreal.MaterialExpressionLinearInterpolate, -950, 820)
    MEL.connect_material_expressions(hx, "", hcoord, "A"); MEL.connect_material_expressions(hy, "", hcoord, "B")
    MEL.connect_material_expressions(facex, "", hcoord, "Alpha")
    zero = E(unreal.MaterialExpressionConstant, -950, 950)
    MEL.connect_material_expressions(band(hcoord, bay_w, mull, 300, zero), "", win, "B")
    pd = E(unreal.MaterialExpressionPixelDepth, -500, 500)
    far = E(unreal.MaterialExpressionSmoothStep, -350, 500)
    far.set_editor_property("const_min", 15000.0); far.set_editor_property("const_max", 90000.0)
    MEL.connect_material_expressions(pd, "", far, "Value")
    winf = E(unreal.MaterialExpressionLinearInterpolate, -200, 300)
    winf.set_editor_property("const_b", 0.4)
    MEL.connect_material_expressions(win, "", winf, "A")
    MEL.connect_material_expressions(far, "", winf, "Alpha")
    win = winf

    wall = vparam("WallColor", (0.32, 0.31, 0.29), -300, -200)
    glass = vparam("WindowColor", (0.03, 0.05, 0.08), -300, -50)
    base = E(unreal.MaterialExpressionLinearInterpolate, -100, -100)
    MEL.connect_material_expressions(wall, "", base, "A")
    # windows show fake rooms (interior mapping) up close, flat window colour far away
    cp = E(unreal.MaterialExpressionCameraPositionWS, -1400, 900)
    c2 = E(unreal.MaterialExpressionAppendVector, -1100, 1000)
    MEL.connect_material_expressions(bay_w, "", c2, "A"); MEL.connect_material_expressions(bay_w, "", c2, "B")
    c3 = E(unreal.MaterialExpressionAppendVector, -1000, 1000)
    MEL.connect_material_expressions(c2, "", c3, "A"); MEL.connect_material_expressions(floor_h, "", c3, "B")
    ioff = vparam("InteriorOffset", (0.0, 0.0, 0.0), -1100, 1150)
    room = interior_node(mat, wp, cp, c3, ioff, -800, 900, fallback=glass)
    rtint = E(unreal.MaterialExpressionLinearInterpolate, -500, 900)
    rtint.set_editor_property("const_alpha", 0.25)                  # a little glass tint over the room
    MEL.connect_material_expressions(room, "", rtint, "A"); MEL.connect_material_expressions(glass, "", rtint, "B")
    ipd = E(unreal.MaterialExpressionPixelDepth, -700, 1150)
    ifar = E(unreal.MaterialExpressionSmoothStep, -550, 1150)
    ifar.set_editor_property("const_min", 6000.0); ifar.set_editor_property("const_max", 30000.0)
    MEL.connect_material_expressions(ipd, "", ifar, "Value")
    inear = E(unreal.MaterialExpressionOneMinus, -400, 1150)
    MEL.connect_material_expressions(ifar, "", inear, "")
    iamt = E(unreal.MaterialExpressionMultiply, -300, 1100)
    MEL.connect_material_expressions(inear, "", iamt, "A"); MEL.connect_material_expressions(sparam("InteriorAmount", 1.0, -450, 1250), "", iamt, "B")
    winc = E(unreal.MaterialExpressionLinearInterpolate, -250, 900)
    MEL.connect_material_expressions(glass, "", winc, "A"); MEL.connect_material_expressions(rtint, "", winc, "B")
    MEL.connect_material_expressions(iamt, "", winc, "Alpha")
    # zone lights (interior.py zone_light): dark windows above the finished zones, lit + warm glow below. Applied
    # after the distance fade, so far floors glow with the flat window colour (no shimmer).
    winc, win_glow = zone_light(mat, winc, wp, -250, 1300)
    glow_w = E(unreal.MaterialExpressionMultiply, 0, 1350)
    MEL.connect_material_expressions(win_glow, "", glow_w, "A"); MEL.connect_material_expressions(win, "", glow_w, "B")
    no_glow = E(unreal.MaterialExpressionConstant3Vector, 0, 1500)
    glow_sw = E(unreal.MaterialExpressionStaticSwitchParameter, 150, 1400)
    glow_sw.set_editor_property("parameter_name", "UseInterior")
    glow_sw.set_editor_property("default_value", False)
    MEL.connect_material_expressions(glow_w, "", glow_sw, "True")
    MEL.connect_material_expressions(no_glow, "", glow_sw, "False")
    # only OUR tower shows rooms (MI_TowerShaft turns UseInterior on); city windows compile without the interior code
    sw = E(unreal.MaterialExpressionStaticSwitchParameter, -150, 900)
    sw.set_editor_property("parameter_name", "UseInterior")
    sw.set_editor_property("default_value", False)
    MEL.connect_material_expressions(winc, "", sw, "True")
    MEL.connect_material_expressions(glass, "", sw, "False")
    MEL.connect_material_expressions(sw, "", base, "B")
    MEL.connect_material_expressions(win, "", base, "Alpha")

    def lerp_const(a, b, y):
        e = E(unreal.MaterialExpressionLinearInterpolate, -100, y)
        e.set_editor_property("const_a", a); e.set_editor_property("const_b", b)
        MEL.connect_material_expressions(win, "", e, "Alpha")
        return e

    stylize(mat, base, extra_emissive=glow_sw)
    MEL.connect_material_property(lerp_const(0.0, 0.0, 100), "", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(lerp_const(0.9, 0.65, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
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
    stylize(mat, c)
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
mi_tower = instance("MI_TowerShaft", m_bld, {"WallColor": (0.55, 0.58, 0.64), "WindowColor": (0.32, 0.58, 0.74)},
                    # same look and grid as the glass panes + frames (320 x 270 pitch, 12 cm frame border; pane rows start at 540 cm)
                    {"FloorHeight": 270.0, "BayWidth": 320.0, "SpandrelFraction": 0.09, "MullionFraction": 0.075,
                     "FloorOffset": -528.0, "BayOffset": 12.0, "BayOffsetX": -188.0})   # side-face joints at x = 200 + 320k
MEL.set_material_instance_static_switch_parameter_value(unreal.load_asset(mi_tower), "UseInterior", True)
MEL.set_material_instance_vector_parameter_value(unreal.load_asset(mi_tower), "InteriorOffset", unreal.LinearColor(-200.0, 0.0, 0.0, 0.0))
EAL.save_asset(mi_tower)
mi_city_a = instance("MI_City_Concrete", m_bld, {"WallColor": (0.62, 0.63, 0.68), "WindowColor": (0.28, 0.45, 0.62)}, {})
mi_city_b = instance("MI_City_Brick", m_bld, {"WallColor": (0.62, 0.28, 0.18), "WindowColor": (0.28, 0.45, 0.62)}, {"BayWidth": 240.0})
mi_city_c = instance("MI_City_Glass", m_bld, {"WallColor": (0.3, 0.55, 0.7), "WindowColor": (0.45, 0.72, 0.88)},
                     {"SpandrelFraction": 0.15, "MullionFraction": 0.05})
m_ground = flat_material("M_Ground", (0.25, 0.25, 0.28), 0.9)
# denser cloud deck than the engine default (coverage -0.2) so the tower clearly pierces a sea of clouds
def clouds_material():
    """M_Clouds = copy of the engine's simple volumetric cloud with a clear bubble around the camera: extinction fades
    to 0 within CloudClearRadius of the viewer (over CloudClearFade), so inside the deck you still see the facade and
    the cloud stays solid further away. MI_CloudsBase copies the engine instance's settings (textures/layout) onto it."""
    path = f"{MATD}/M_Clouds"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(f"{MATD}/MI_Clouds")
        EAL.delete_asset(f"{MATD}/MI_CloudsBase")
        EAL.delete_asset(path)
    EAL.duplicate_asset("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud", path)
    mat = unreal.load_asset(path)
    src = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_SUBSURFACE_COLOR)      # = extinction
    src_out = MEL.get_material_property_input_node_output_name(mat, unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)
    wp = E(unreal.MaterialExpressionWorldPosition, 400, 900)
    cp = E(unreal.MaterialExpressionCameraPositionWS, 400, 1000)
    dist = E(unreal.MaterialExpressionDistance, 600, 950)
    MEL.connect_material_expressions(wp, "", dist, "A"); MEL.connect_material_expressions(cp, "", dist, "B")
    def sp(n, v, y):
        e = E(unreal.MaterialExpressionScalarParameter, 600, y)
        e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", v)
        return e
    r0, fade = sp("CloudClearRadius", 3000.0, 1100), sp("CloudClearFade", 12000.0, 1200)
    sub = E(unreal.MaterialExpressionSubtract, 800, 1000)
    MEL.connect_material_expressions(dist, "", sub, "A"); MEL.connect_material_expressions(r0, "", sub, "B")
    div = E(unreal.MaterialExpressionDivide, 950, 1000)
    MEL.connect_material_expressions(sub, "", div, "A"); MEL.connect_material_expressions(fade, "", div, "B")
    sat = E(unreal.MaterialExpressionSaturate, 1100, 1000)
    MEL.connect_material_expressions(div, "", sat, "")
    mul = E(unreal.MaterialExpressionMultiply, 1250, 900)
    MEL.connect_material_expressions(src, src_out, mul, "A"); MEL.connect_material_expressions(sat, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    base = f"{MATD}/MI_CloudsBase"
    EAL.duplicate_asset("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst", base)
    MEL.set_material_instance_parent(unreal.load_asset(base), mat)
    EAL.save_asset(base)
    print("clouds ok", unreal.MaterialNodeService.get_material_diagnostics(path).is_compiled_ok)
    return base


# stylized toon cloud puffs (Tools/city/build_clouds.py meshes, BP_CloudField) - replaces the volumetric deck
_mc, _mcp = new_material("M_ToonCloud")
toon_cloud_material(_mc)
MEL.recompile_material(_mc)
EAL.save_asset(_mcp)
print("toon cloud", unreal.MaterialNodeService.get_material_diagnostics(_mcp).is_compiled_ok)
# (volumetric deck, unused since L2) stylized: smaller, patchier cloud shapes (gaps show the city / sky), pure white albedo, more multiple scattering
mi_clouds = instance("MI_Clouds", clouds_material(), {"Cloud_AlbedoColor": (1.0, 1.0, 1.0)},
                     {"Cloud_GlobalCoverage": 0.25, "Cloud_GlobalDensity": 0.03, "Layout_CloudGlobalScale": 48.0})
MEL.set_material_instance_vector_parameter_value(unreal.load_asset(mi_clouds), "Multiscatter_Controls", unreal.LinearColor(0.9, 0.4, 0.3, 1.0))
EAL.save_asset(mi_clouds)
# ---------------------------------------------------------------- New York city palette (slots of the Tools/city tiles)
NYC = {
    "Brick": instance("MI_Brick", m_bld, {"WallColor": (0.66, 0.28, 0.17), "WindowColor": (0.3, 0.48, 0.66)},
                      {"FloorHeight": 330.0, "BayWidth": 190.0, "SpandrelFraction": 0.42, "MullionFraction": 0.38}),
    "BrickDark": instance("MI_BrickDark", m_bld, {"WallColor": (0.45, 0.2, 0.15), "WindowColor": (0.28, 0.45, 0.62)},
                          {"FloorHeight": 340.0, "BayWidth": 200.0, "SpandrelFraction": 0.4, "MullionFraction": 0.35}),
    "Brownstone": instance("MI_Brownstone", m_bld, {"WallColor": (0.52, 0.32, 0.22), "WindowColor": (0.3, 0.46, 0.6)},
                           {"FloorHeight": 360.0, "BayWidth": 210.0, "SpandrelFraction": 0.45, "MullionFraction": 0.42}),
    "Limestone": instance("MI_Limestone", m_bld, {"WallColor": (0.9, 0.82, 0.64), "WindowColor": (0.3, 0.5, 0.68)},
                          {"FloorHeight": 380.0, "BayWidth": 230.0, "SpandrelFraction": 0.38, "MullionFraction": 0.3}),
    "Deco": instance("MI_Deco", m_bld, {"WallColor": (0.86, 0.74, 0.55), "WindowColor": (0.32, 0.52, 0.7)},
                     {"FloorHeight": 380.0, "BayWidth": 160.0, "SpandrelFraction": 0.35, "MullionFraction": 0.5}),
    "GlassDark": instance("MI_GlassDark", m_bld, {"WallColor": (0.18, 0.36, 0.52), "WindowColor": (0.32, 0.6, 0.8)},
                          {"FloorHeight": 400.0, "BayWidth": 150.0, "SpandrelFraction": 0.12, "MullionFraction": 0.05}),
    "GlassBlue": instance("MI_GlassBlue", m_bld, {"WallColor": (0.25, 0.55, 0.72), "WindowColor": (0.5, 0.8, 0.95)},
                          {"FloorHeight": 400.0, "BayWidth": 150.0, "SpandrelFraction": 0.1, "MullionFraction": 0.05}),
    "GlassSteel": instance("MI_GlassSteel", m_bld, {"WallColor": (0.62, 0.68, 0.74), "WindowColor": (0.35, 0.62, 0.82)},
                           {"FloorHeight": 400.0, "BayWidth": 150.0, "SpandrelFraction": 0.2, "MullionFraction": 0.12}),
    "Concrete": mi_city_a,
    "Roof": flat_material("M_Roof", (0.42, 0.4, 0.46), 0.9),
    "Sidewalk": flat_material("M_Sidewalk", (0.78, 0.75, 0.7), 0.9),
    "Street": flat_material("M_Street", (0.2, 0.21, 0.25), 0.85),
    "Grass": flat_material("M_Grass", (0.32, 0.62, 0.2), 0.95),
    "Trees": flat_material("M_Trees", (0.22, 0.55, 0.16), 0.9),
    "WoodTank": flat_material("M_WoodTank", (0.6, 0.36, 0.2), 0.85),
    "Metal": flat_material("M_Metal", (0.26, 0.28, 0.34), 0.6),
    "TreesLight": flat_material("M_TreesLight", (0.42, 0.70, 0.22), 0.9),
    "Bark": flat_material("M_Bark", (0.38, 0.24, 0.14), 0.9),
    "Water": flat_material("M_Water", (0.12, 0.42, 0.58), 0.25),
}


def distant_city():
    """World-aligned city texture for land beyond the 3D blocks: 200 x 80 m blocks with 16 m streets (same grid as the
    Tools/city borough blocks, so lines meet), per-block roof tone from a hash, large-scale green patches."""
    mat, path = new_material("M_DistantCity")
    E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)
    wp = E(unreal.MaterialExpressionWorldPosition, -1800, 0)
    xy = E(unreal.MaterialExpressionComponentMask, -1600, 0)
    for c, on in (("r", True), ("g", True), ("b", False), ("a", False)):
        xy.set_editor_property(c, on)
    MEL.connect_material_expressions(wp, "", xy, "")
    cellsz = E(unreal.MaterialExpressionConstant2Vector, -1600, 150)
    cellsz.set_editor_property("r", 20000.0); cellsz.set_editor_property("g", 8000.0)
    div = E(unreal.MaterialExpressionDivide, -1400, 0)
    MEL.connect_material_expressions(xy, "", div, "A"); MEL.connect_material_expressions(cellsz, "", div, "B")
    fr = E(unreal.MaterialExpressionFrac, -1200, 0)
    MEL.connect_material_expressions(div, "", fr, "")
    fl = E(unreal.MaterialExpressionFloor, -1200, 250)
    MEL.connect_material_expressions(div, "", fl, "")

    def comp(src, ch, x, y):
        e = E(unreal.MaterialExpressionComponentMask, x, y)
        for c in ("r", "g", "b", "a"):
            e.set_editor_property(c, c == ch)
        MEL.connect_material_expressions(src, "", e, "")
        return e

    def inside(v, lo, x, y):          # 1 when lo <= v <= 1 - lo
        a = E(unreal.MaterialExpressionStep, x, y)
        a.set_editor_property("const_y", lo)
        MEL.connect_material_expressions(v, "", a, "X")
        b = E(unreal.MaterialExpressionStep, x, y + 80)
        b.set_editor_property("const_x", 1.0 - lo)
        MEL.connect_material_expressions(v, "", b, "Y")
        m = E(unreal.MaterialExpressionMultiply, x + 150, y)
        MEL.connect_material_expressions(a, "", m, "A"); MEL.connect_material_expressions(b, "", m, "B")
        return m

    blk = E(unreal.MaterialExpressionMultiply, -800, 0)
    MEL.connect_material_expressions(inside(comp(fr, "r", -1050, -100), 0.04, -950, -100), "", blk, "A")
    MEL.connect_material_expressions(inside(comp(fr, "g", -1050, 100), 0.1, -950, 100), "", blk, "B")
    seed = E(unreal.MaterialExpressionConstant2Vector, -1200, 400)
    seed.set_editor_property("r", 12.9898); seed.set_editor_property("g", 78.233)
    dot = E(unreal.MaterialExpressionDotProduct, -1000, 300)
    MEL.connect_material_expressions(fl, "", dot, "A"); MEL.connect_material_expressions(seed, "", dot, "B")
    sn = E(unreal.MaterialExpressionSine, -850, 300)
    MEL.connect_material_expressions(dot, "", sn, "")
    big = E(unreal.MaterialExpressionMultiply, -700, 300)
    big.set_editor_property("const_b", 43758.5453)
    MEL.connect_material_expressions(sn, "", big, "A")
    h = E(unreal.MaterialExpressionFrac, -550, 300)
    MEL.connect_material_expressions(big, "", h, "")
    roof = E(unreal.MaterialExpressionLinearInterpolate, -350, 250)
    roof.set_editor_property("const_a", 0.30); roof.set_editor_property("const_b", 0.62)
    MEL.connect_material_expressions(h, "", roof, "Alpha")
    tint = E(unreal.MaterialExpressionConstant3Vector, -350, 400)
    tint.set_editor_property("constant", unreal.LinearColor(1.0, 0.93, 0.85, 1))
    roofc = E(unreal.MaterialExpressionMultiply, -200, 300)
    MEL.connect_material_expressions(roof, "", roofc, "A"); MEL.connect_material_expressions(tint, "", roofc, "B")
    noise = E(unreal.MaterialExpressionNoise, -600, 550)
    noise.set_editor_property("scale", 0.00004)
    noise.set_editor_property("levels", 3)
    noise.set_editor_property("output_min", 0.0); noise.set_editor_property("output_max", 1.0)
    MEL.connect_material_expressions(wp, "", noise, "Position")
    gstep = E(unreal.MaterialExpressionSmoothStep, -400, 550)
    gstep.set_editor_property("const_min", 0.62); gstep.set_editor_property("const_max", 0.72)
    MEL.connect_material_expressions(noise, "", gstep, "Value")
    green = E(unreal.MaterialExpressionConstant3Vector, -200, 500)
    green.set_editor_property("constant", unreal.LinearColor(0.25, 0.50, 0.17, 1))
    land = E(unreal.MaterialExpressionLinearInterpolate, 0, 350)
    MEL.connect_material_expressions(roofc, "", land, "A"); MEL.connect_material_expressions(green, "", land, "B")
    MEL.connect_material_expressions(gstep, "", land, "Alpha")
    street = E(unreal.MaterialExpressionConstant3Vector, 0, 100)
    street.set_editor_property("constant", unreal.LinearColor(0.20, 0.21, 0.25, 1))
    base = E(unreal.MaterialExpressionLinearInterpolate, 200, 100)
    MEL.connect_material_expressions(street, "", base, "A"); MEL.connect_material_expressions(land, "", base, "B")
    MEL.connect_material_expressions(blk, "", base, "Alpha")
    # far away the 80 m street grid is smaller than a pixel -> moire rings; fade to the block/street average instead
    avg = E(unreal.MaterialExpressionLinearInterpolate, 200, -100)
    avg.set_editor_property("const_alpha", 0.75)
    MEL.connect_material_expressions(street, "", avg, "A"); MEL.connect_material_expressions(land, "", avg, "B")
    pdep = E(unreal.MaterialExpressionPixelDepth, 200, -250)
    farf = E(unreal.MaterialExpressionSmoothStep, 350, -250)
    farf.set_editor_property("const_min", 120000.0); farf.set_editor_property("const_max", 450000.0)
    MEL.connect_material_expressions(pdep, "", farf, "Value")
    outc = E(unreal.MaterialExpressionLinearInterpolate, 400, 0)
    MEL.connect_material_expressions(base, "", outc, "A"); MEL.connect_material_expressions(avg, "", outc, "B")
    MEL.connect_material_expressions(farf, "", outc, "Alpha")
    stylize(mat, outc)
    r = E(unreal.MaterialExpressionConstant, 200, 300)
    r.set_editor_property("r", 0.85)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    print("diag distant", unreal.MaterialNodeService.get_material_diagnostics(path).is_compiled_ok)
    return path


NYC["Land"] = distant_city()

# extra flat materials declared by the city generators: Tools/city/palette_*.json {"Slot": [r, g, b, roughness]}
import glob as _glob, json as _json
for _pf in sorted(_glob.glob(WC_ROOT + "/Tools/city/palette_*.json")):
    for _n, _v in _json.load(open(_pf)).items():
        if isinstance(_v, dict):   # facade with windows: {"wall": [r,g,b], "window": [r,g,b], "floor": cm, "bay": cm, "spandrel": 0-1, "mullion": 0-1}
            NYC[_n] = instance("MI_" + _n, m_bld, {"WallColor": tuple(_v["wall"]), "WindowColor": tuple(_v["window"])},
                               {"FloorHeight": _v.get("floor", 360.0), "BayWidth": _v.get("bay", 220.0),
                                "SpandrelFraction": _v.get("spandrel", 0.35), "MullionFraction": _v.get("mullion", 0.3)})
        else:
            NYC[_n] = flat_material("M_" + _n, tuple(_v[:3]), _v[3] if len(_v) > 3 else 0.8)

# ---------------------------------------------------------------- street furniture (D2)
for _n, _rgb, _r in [("Paint", (0.92, 0.92, 0.88), 0.7), ("Awning1", (0.78, 0.16, 0.12), 0.8), ("Awning2", (0.10, 0.48, 0.26), 0.8),
                     ("Awning3", (0.13, 0.22, 0.55), 0.8), ("Awning4", (0.92, 0.52, 0.10), 0.8), ("Sign", (0.96, 0.91, 0.76), 0.6),
                     ("SignalBody", (0.13, 0.14, 0.13), 0.6), ("Hydrant", (0.82, 0.12, 0.08), 0.6), ("BinGreen", (0.10, 0.32, 0.18), 0.7),
                     ("SubwayGreen", (0.10, 0.36, 0.20), 0.5), ("SubwayStairs", (0.30, 0.30, 0.32), 0.8),
                     ("GlobeLight", (0.98, 0.92, 0.60), 0.4), ("LampHead", (0.88, 0.88, 0.78), 0.5)]:
    NYC[_n] = flat_material("M_" + _n, _rgb, _r)


def signal_material(name, lamp, phase, on_rgb):
    """traffic light lens: lit (bright base colour) during its part of the 30 s cycle. Avenue group phase 0, street
    group phase 0.5: avenue green 0-13 s, yellow 13-15 s, red 15-30 s. BP_Traffic uses the same timing."""
    mat, path = new_material(name)
    E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)
    tm = E(unreal.MaterialExpressionTime, -900, 0)
    dv = E(unreal.MaterialExpressionDivide, -750, 0)
    dv.set_editor_property("const_b", 30.0)
    MEL.connect_material_expressions(tm, "", dv, "A")
    ad = E(unreal.MaterialExpressionAdd, -600, 0)
    ad.set_editor_property("const_b", phase)
    MEL.connect_material_expressions(dv, "", ad, "A")
    t = E(unreal.MaterialExpressionFrac, -450, 0)
    MEL.connect_material_expressions(ad, "", t, "")

    def step_ge(edge, y):                      # 1 when t >= edge
        e = E(unreal.MaterialExpressionStep, -300, y)
        e.set_editor_property("const_y", edge)
        MEL.connect_material_expressions(t, "", e, "X")
        return e
    if lamp == "Red":
        on = step_ge(0.5, 0)
    elif lamp == "Yel":
        on = E(unreal.MaterialExpressionSubtract, -150, 0)
        MEL.connect_material_expressions(step_ge(13.0 / 30.0, -100), "", on, "A")
        MEL.connect_material_expressions(step_ge(0.5, 100), "", on, "B")
    else:
        on = E(unreal.MaterialExpressionOneMinus, -150, 0)
        MEL.connect_material_expressions(step_ge(13.0 / 30.0, 0), "", on, "")
    lit = E(unreal.MaterialExpressionConstant3Vector, -150, 200)
    lit.set_editor_property("constant", unreal.LinearColor(*on_rgb, 1))
    off = E(unreal.MaterialExpressionConstant3Vector, -150, 350)
    off.set_editor_property("constant", unreal.LinearColor(*[c * 0.12 for c in on_rgb], 1))
    lp = E(unreal.MaterialExpressionLinearInterpolate, 50, 200)
    MEL.connect_material_expressions(off, "", lp, "A"); MEL.connect_material_expressions(lit, "", lp, "B")
    MEL.connect_material_expressions(on, "", lp, "Alpha")
    MEL.connect_material_property(lp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    em = E(unreal.MaterialExpressionMultiply, 200, 350)
    em.set_editor_property("const_b", 4.0)
    MEL.connect_material_expressions(lp, "", em, "A")
    MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    return path


# ---------------------------------------------------------------- cars (BP_Traffic)
for _n, _rgb, _r in [("CarGlass", (0.10, 0.16, 0.24), 0.2), ("CarTire", (0.04, 0.04, 0.045), 0.8),
                     ("CarHeadlight", (1.0, 0.97, 0.85), 0.3), ("CarTaillight", (0.85, 0.05, 0.05), 0.3),
                     ("TaxiBody", (0.98, 0.72, 0.05), 0.45), ("TaxiSign", (0.95, 0.95, 0.90), 0.5),
                     ("CarHub", (0.70, 0.72, 0.75), 0.35), ("CarTrim", (0.10, 0.10, 0.11), 0.6), ("CarPlate", (0.95, 0.93, 0.80), 0.5),
                     ("TaxiSignText", (0.15, 0.15, 0.18), 0.5), ("VanStripe", (0.15, 0.35, 0.75), 0.5),
                     ("BusBody", (0.93, 0.93, 0.95), 0.45), ("BusStripe", (0.10, 0.30, 0.70), 0.45), ("BusSign", (1.0, 0.65, 0.10), 0.4)]:
    NYC[_n] = flat_material("M_" + _n, _rgb, _r)


def car_body():
    """sedan paint: RGB from the instance's custom data 0..2 (BP_Traffic sets a colour per car)."""
    mat, path = new_material("M_CarBody")
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)
    ch = []
    for i in range(3):
        e = E(unreal.MaterialExpressionPerInstanceCustomData, -600, i * 120)
        e.set_editor_property("data_index", i)
        e.set_editor_property("const_default_value", 0.5)
        ch.append(e)
    rg = E(unreal.MaterialExpressionAppendVector, -400, 0)
    MEL.connect_material_expressions(ch[0], "", rg, "A"); MEL.connect_material_expressions(ch[1], "", rg, "B")
    rgb = E(unreal.MaterialExpressionAppendVector, -250, 60)
    MEL.connect_material_expressions(rg, "", rgb, "A"); MEL.connect_material_expressions(ch[2], "", rgb, "B")
    stylize(mat, rgb)
    r = E(unreal.MaterialExpressionConstant, -250, 250)
    r.set_editor_property("r", 0.35)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    return path


NYC["CarBody"] = car_body()
NYC["Pier"] = flat_material("M_TowerPier", (0.86, 0.82, 0.74), 0.8)     # our tower: columns + beams
NYC["Beam"] = flat_material("M_TowerBeam", (0.78, 0.74, 0.68), 0.8)
for _n, _rgb, _r in [("Granite", (0.13, 0.12, 0.13), 0.25), ("Gold", (0.85, 0.62, 0.22), 0.3),
                     ("FlagRed", (0.75, 0.08, 0.08), 0.8), ("FlagBlue", (0.08, 0.15, 0.50), 0.8), ("FlagWhite", (0.92, 0.92, 0.90), 0.8)]:
    NYC[_n] = flat_material("M_" + _n, _rgb, _r)                                    # grand entrance

for _g, _ph in (("A", 0.0), ("S", 0.5)):
    for _l, _rgb in (("Red", (1.0, 0.08, 0.05)), ("Yel", (1.0, 0.75, 0.05)), ("Grn", (0.1, 1.0, 0.35))):
        NYC[f"Sig{_l}{_g}"] = signal_material(f"M_Sig{_l}{_g}", _l, _ph, _rgb)
print("nyc palette", all(EAL.does_asset_exist(v) for v in NYC.values()))
for p in (m_bld, mi_tower, mi_city_a, mi_city_b, mi_city_c, m_ground, mi_clouds):
    print("material", p, EAL.does_asset_exist(p))
print("diag", unreal.MaterialNodeService.get_material_diagnostics(m_bld).is_compiled_ok)
