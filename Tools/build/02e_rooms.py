"""Bake the window-interior cubemaps (Spider-Man style): import the rooms from Tools/city/build_rooms.py, capture each
one from its centre with a SceneCaptureCube into a render target, and save static TextureCubes TC_Room_<Type> under
/Game/WindowCleaning/Interiors. Run as two calls: `02e_rooms` (import + capture) then `02e_rooms` again with the
captures done -> it bakes and cleans up (state is detected from the temp actors in the level).
Rooms use unlit vertex-colour materials with baked toon shading, so the bake does not depend on scene lighting."""
import os
import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
SRC = WC_ROOT + "/Tools/city/out/rooms"
D = "/Game/WindowCleaning/Interiors"
ROOMS = sorted(f[8:-4] for f in os.listdir(SRC) if f.startswith("SM_Room_") and f.endswith(".glb"))   # every room built by build_rooms.py
CAP_Z = -50000.0
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
temp = [a for a in eas.get_all_level_actors() if a.get_actor_label().startswith("RoomBake_")]


def material(name, glow):
    path = f"{D}/{name}"
    if EAL.does_asset_exist(path):
        mat = unreal.load_asset(path)
        MEL.delete_all_material_expressions(mat)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    E = lambda cls, x, y: MEL.create_material_expression(mat, cls, x, y)
    vc = E(unreal.MaterialExpressionVertexColor, -700, 0)
    if glow:
        out = E(unreal.MaterialExpressionMultiply, -300, 0)
        out.set_editor_property("const_b", 1.35)
        MEL.connect_material_expressions(vc, "", out, "A")
    else:   # toon shading baked into the colour: two bands from a fixed "room light" direction
        nrm = E(unreal.MaterialExpressionVertexNormalWS, -900, 200)
        ld = E(unreal.MaterialExpressionConstant3Vector, -900, 320)
        ld.set_editor_property("constant", unreal.LinearColor(0.35, -0.45, 0.82, 0))
        dp = E(unreal.MaterialExpressionDotProduct, -700, 250)
        MEL.connect_material_expressions(nrm, "", dp, "A"); MEL.connect_material_expressions(ld, "", dp, "B")
        band = E(unreal.MaterialExpressionSmoothStep, -550, 250)
        band.set_editor_property("const_min", -0.15); band.set_editor_property("const_max", 0.05)
        MEL.connect_material_expressions(dp, "", band, "Value")
        sh = E(unreal.MaterialExpressionLinearInterpolate, -400, 250)
        sh.set_editor_property("const_a", 0.72); sh.set_editor_property("const_b", 1.0)
        MEL.connect_material_expressions(band, "", sh, "Alpha")
        out = E(unreal.MaterialExpressionMultiply, -250, 0)
        MEL.connect_material_expressions(vc, "", out, "A"); MEL.connect_material_expressions(sh, "", out, "B")
    MEL.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_asset(path)
    return path


if not temp:
    # ---------------------------------------------------------------- pass 1: import + capture
    m_room, m_glow = material("M_RoomUnlit", False), material("M_RoomGlow", True)
    flags = [("Fog", False), ("VolumetricFog", False), ("Atmosphere", False), ("Cloud", False), ("Bloom", False),
             ("EyeAdaptation", False), ("PostProcessing", False), ("AmbientOcclusion", False)]
    for i, name in enumerate(ROOMS):
        t = unreal.AssetImportTask()
        for k, v in {"filename": os.path.join(SRC, f"SM_Room_{name}.glb"), "destination_path": f"{D}/_import/{name}",
                     "automated": True, "replace_existing": True, "save": False}.items():
            t.set_editor_property(k, v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        smp = next(p for p in t.get_editor_property("imported_object_paths") if "/StaticMeshes/" in p).split(".")[0]
        final = f"{D}/SM_Room_{name}"
        if EAL.does_asset_exist(final):
            EAL.delete_asset(final)
        assert EAL.rename_asset(smp, final), name
        sm = unreal.load_asset(final)
        ns = sm.get_editor_property("nanite_settings"); ns.enabled = False; sm.set_editor_property("nanite_settings", ns)
        for si, sl in enumerate(sm.get_editor_property("static_materials")):
            sm.set_material(si, unreal.load_asset(m_glow if str(sl.material_slot_name) == "Glow" else m_room))
        EAL.save_asset(final)
        EAL.delete_directory(f"{D}/_import/{name}")
        loc = unreal.Vector(i * 3000.0, 0, CAP_Z)
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, loc)
        a.set_actor_label(f"RoomBake_Mesh_{name}")
        a.static_mesh_component.set_static_mesh(sm)
        a.set_actor_scale3d(unreal.Vector(-1.0, 1.0, 160.0 / 135.0))      # viewer-right = -X, floor height stretched to a cube
        rtp = f"{D}/RT_Room_{name}"
        if not EAL.does_asset_exist(rtp):
            unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"RT_Room_{name}", D, unreal.TextureRenderTargetCube,
                                                                    unreal.TextureRenderTargetCubeFactoryNew())
        rt = unreal.load_asset(rtp)
        rt.set_editor_property("size_x", 256)          # toon rooms: 8-bit, 256 px per face is plenty behind a pane
        rt.set_editor_property("hdr", False)
        cap = eas.spawn_actor_from_class(unreal.SceneCaptureCube, loc)
        cap.set_actor_label(f"RoomBake_Cap_{name}")
        c = cap.get_component_by_class(unreal.SceneCaptureComponentCube)
        c.set_editor_property("texture_target", rt)
        c.set_editor_property("capture_every_frame", False)
        c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR)
        c.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
        c.show_only_actor_components(a, False)
        sfs = []
        for fn, en in flags:
            s = unreal.EngineShowFlagsSetting()
            s.set_editor_property("show_flag_name", fn)
            s.set_editor_property("enabled", en)
            sfs.append(s)
        c.set_editor_property("show_flag_settings", sfs)
        c.capture_scene()
    print("rooms captured (run 02e_rooms again to bake)")
else:
    # ---------------------------------------------------------------- pass 2: bake static cubemaps, remove temp actors
    for name in ROOMS:
        rt = unreal.load_asset(f"{D}/RT_Room_{name}")
        tc = f"{D}/TC_Room_{name}"
        if EAL.does_asset_exist(tc):
            EAL.delete_asset(tc)
        out = unreal.RenderingLibrary.render_target_create_static_texture_cube_editor_only(rt, tc)
        EAL.save_asset(tc)
        print("baked", name, out is not None)
    # one TextureCubeArray with every room (a single sampler in the glass shader, any number of rooms)
    tca = f"{D}/TCA_Rooms"
    if EAL.does_asset_exist(tca):
        EAL.delete_asset(tca)
    arr = unreal.AssetToolsHelpers.get_asset_tools().create_asset("TCA_Rooms", D, unreal.TextureCubeArray, unreal.TextureCubeArrayFactory())
    arr.set_editor_property("source_textures", [unreal.load_asset(f"{D}/TC_Room_{n}") for n in ROOMS])
    EAL.save_asset(tca)
    print("baked array", len(ROOMS), arr.blueprint_get_built_texture_size())
    for a in temp:
        eas.destroy_actor(a)
    print("rooms baked, temp actors removed")
