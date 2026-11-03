import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
D = "/Game/WindowCleaning/Materials"
P = f"{D}/M_Glass"
if EAL.does_asset_exist(P):
    EAL.delete_asset(P)
mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Glass", D, unreal.Material, unreal.MaterialFactoryNew())

def expr(cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)

# Clean mask (render target set at runtime; R channel: 0 = dirty, 1 = clean)
mask = expr(unreal.MaterialExpressionTextureSampleParameter2D, -900, 0)
mask.set_editor_property("parameter_name", "CleanMask")
blk = unreal.load_asset("/Engine/EngineResources/Black")
print("black srgb", blk.get_editor_property("srgb"))
mask.set_editor_property("texture", blk)
mask.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if blk.get_editor_property("srgb") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

def vparam(name, rgb, x, y):
    e = expr(unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.0))
    return e
def sparam(name, v, x, y):
    e = expr(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e

dirtA = vparam("DirtColorA", (0.50, 0.42, 0.28), -900, 300)
dirtB = vparam("DirtColorB", (0.36, 0.30, 0.20), -900, 450)
glass = vparam("GlassColor", (0.02, 0.03, 0.05), -900, 600)

noise = expr(unreal.MaterialExpressionNoise, -900, 800)
noise.set_editor_property("scale", 0.01)
noise.set_editor_property("output_min", 0.0)
noise.set_editor_property("output_max", 1.0)
noise.set_editor_property("levels", 4)

dirt = expr(unreal.MaterialExpressionLinearInterpolate, -600, 350)
MEL.connect_material_expressions(dirtA, "", dirt, "A")
MEL.connect_material_expressions(dirtB, "", dirt, "B")
MEL.connect_material_expressions(noise, "", dirt, "Alpha")

base = expr(unreal.MaterialExpressionLinearInterpolate, -300, 0)
MEL.connect_material_expressions(dirt, "", base, "A")
MEL.connect_material_expressions(glass, "", base, "B")
MEL.connect_material_expressions(mask, "R", base, "Alpha")

def lerp_const(a, b, y):
    e = expr(unreal.MaterialExpressionLinearInterpolate, -300, y)
    e.set_editor_property("const_a", a); e.set_editor_property("const_b", b)
    MEL.connect_material_expressions(mask, "R", e, "Alpha")
    return e
metal = lerp_const(0.0, 0.85, 200)
rough = lerp_const(0.9, 0.03, 350)
spec = lerp_const(0.2, 1.0, 500)

MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(mat)
EAL.save_asset(P)
diag = unreal.MaterialNodeService.get_material_diagnostics(P)
print("compiled", diag.is_compiled_ok, list(diag.compile_errors), diag.expression_count)
