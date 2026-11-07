"""
Runs INSIDE the Unreal editor (sent by film.py through Tools/mcp.py). Builds a Level Sequence with one spawnable
vertical cine camera from a shot spec, then renders it with Movie Render Queue (PIE executor) to PNG frames.
When MRQ finishes it writes <frames>/_done.json, which film.py waits for before encoding the mp4.

film.py prepends `SPEC = {...}` (the shot JSON, orbit keys already expanded, paths absolute) before this file.
"""
import json
import math
import os

import unreal

S = SPEC  # noqa: F821 (injected by film.py)
FPS = int(S.get("fps", 60))
W, H = S.get("size", [1080, 1920])
FRAMES = int(round(S["seconds"] * FPS))
OUT = S["_frames_dir"]
PKG = "/Game/Reels/Shots"
NAME = "LS_" + S["name"]


def log(*a):
    print("[reels]", *a)


def actor_by_label(label):
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    raise RuntimeError(f"no actor labelled '{label}' in the open level")


def point(p):
    """[x,y,z] in cm, or {"actor": "Gondola", "offset": [x,y,z]} resolved in the editor world."""
    if isinstance(p, dict):
        loc = actor_by_label(p["actor"]).get_actor_location()
        off = p.get("offset", [0, 0, 0])
        return [loc.x + off[0], loc.y + off[1], loc.z + off[2]]
    return list(p)


def look_rot(src, dst):
    dx, dy, dz = (dst[i] - src[i] for i in range(3))
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return pitch, yaw


# ---- resolve keys: loc, rot (pitch, yaw, roll), optional focal / focus ------------------------------------------
keys = []
for k in S["keys"]:
    loc = point(k["loc"])
    target = k.get("lookAt", S.get("lookAt"))
    if "rot" in k:
        pitch, yaw = k["rot"][0], k["rot"][1]
        roll = k["rot"][2] if len(k["rot"]) > 2 else 0.0
    elif target is not None:
        tgt = point(target)
        pitch, yaw = look_rot(loc, tgt)
        roll = k.get("roll", 0.0)
        k.setdefault("_dist", math.dist(loc, tgt))
    else:
        raise RuntimeError(f"key at t={k['t']} needs 'rot' or a 'lookAt'")
    keys.append(dict(k, loc=loc, pitch=pitch, yaw=yaw, roll=roll))
for a, b in zip(keys, keys[1:]):  # unwrap yaw so the camera turns the short way
    while b["yaw"] - a["yaw"] > 180:
        b["yaw"] -= 360
    while b["yaw"] - a["yaw"] < -180:
        b["yaw"] += 360

# ---- sequence ---------------------------------------------------------------------------------------------------
eal = unreal.EditorAssetLibrary
if eal.does_asset_exist(f"{PKG}/{NAME}"):
    unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_editors_for_asset(eal.load_asset(f"{PKG}/{NAME}"))
    # the previous render's MRQ job still references the sequence: drop finished jobs before deleting
    unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem).get_queue().delete_all_jobs()
    unreal.SystemLibrary.collect_garbage()
    if not eal.delete_asset(f"{PKG}/{NAME}"):
        import time as _t
        old = f"{PKG}/_old/{NAME}_{int(_t.time())}"   # still held somewhere: park it, take the name
        if not eal.rename_asset(f"{PKG}/{NAME}", old):
            raise RuntimeError(f"could not delete or move old {PKG}/{NAME} (open somewhere?)")
seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, PKG, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(FPS, 1))
seq.set_playback_start(0)
seq.set_playback_end(FRAMES)

# camera: configure a temporary level actor, copy it into the sequence as a spawnable, then delete it
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tmp = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*keys[0]["loc"]))
cam = tmp.get_cine_camera_component()
fb = cam.get_editor_property("filmback")
sensor_h = S.get("sensorHeight", 23.76)  # vertical Super-35-ish back, aspect = output aspect
fb.set_editor_property("sensor_height", sensor_h)
fb.set_editor_property("sensor_width", sensor_h * W / H)
cam.set_editor_property("filmback", fb)
cam.set_editor_property("current_focal_length", float(S.get("focal", 18)))
dof = S.get("dof")  # {"aperture": 2.8} turns depth of field on, focused on the lookAt point
focus = cam.get_editor_property("focus_settings")
if dof:
    focus.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
    cam.set_editor_property("current_aperture", float(dof.get("aperture", 2.8)))
else:
    focus.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
cam.set_editor_property("focus_settings", focus)

cam_binding = seq.add_spawnable_from_instance(tmp)
cam_binding.set_display_name("ReelCam")
comp_binding = seq.add_possessable(cam)
comp_binding.set_parent(cam_binding)
eas.destroy_actor(tmp)

INTERP = {"auto": unreal.MovieSceneKeyInterpolation.AUTO, "linear": unreal.MovieSceneKeyInterpolation.LINEAR,
          "smart": unreal.MovieSceneKeyInterpolation.SMART_AUTO}[S.get("interp", "smart")]


def frame(t):
    return unreal.FrameNumber(int(round(t * FPS)))


def bounded(track):
    sec = track.add_section()
    sec.set_range(0, FRAMES)
    return sec


xf = bounded(cam_binding.add_track(unreal.MovieScene3DTransformTrack))
ch = xf.get_all_channels()  # Location XYZ, Rotation XYZ (roll, pitch, yaw), Scale XYZ
for k in keys:
    vals = [*k["loc"], k["roll"], k["pitch"], k["yaw"]]
    for c, v in zip(ch[:6], vals):
        c.add_key(frame(k["t"]), float(v), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, INTERP)


def float_track(prop, path, values):
    tr = comp_binding.add_track(unreal.MovieSceneFloatTrack)
    tr.set_property_name_and_path(prop, path)
    c = bounded(tr).get_all_channels()[0]
    for t, v in values:
        c.add_key(frame(t), float(v), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, INTERP)


if any("focal" in k for k in keys):
    float_track("CurrentFocalLength", "CurrentFocalLength",
                [(k["t"], k.get("focal", S.get("focal", 18))) for k in keys])
if dof:
    float_track("ManualFocusDistance", "FocusSettings.ManualFocusDistance",
                [(k["t"], k.get("focus", k.get("_dist", 1000))) for k in keys])

# ---- actors: spawnables that exist only while the sequence plays (the level is not touched) ---------------------
#   {"mesh": "SK_Cleaner_2", "anim": "Idle_H", "loc": [..] | {"actor":..,"offset":..}, "yaw": 0, "tool": "Sponge",
#    "animOffset": 0.4}        a cleaner (assets in /Game/WindowCleaning/Characters/Cleaner), tool = DT_Tools row
#   {"static": "/Game/.../SM_BosunChair", "loc": [..], "rot": [pitch, yaw, roll], "scale": [x, y, z]}   a prop
CHAR = "/Game/WindowCleaning/Characters/Cleaner"
TOOL_MESH = {"Sponge": "SM_Tool_Sponge", "SmallSqueegee": "SM_Tool_SqueegeeSmall", "LargeSqueegee": "SM_Tool_SqueegeeLarge",
             "DoubleSqueegee": "SM_Tool_SqueegeeDouble", "RotaryBrush": "SM_Tool_BrushBody"}
# palm frame in the RightHand bone, same as BP_CleanerCharacter (Tools/build/05_character.py HAND_LOC / HAND_ROT)
HAND = unreal.Transform(unreal.Vector(0.76, -5.94, 0.30), unreal.Rotator(-1.34, 2.86, -82.71), unreal.Vector(1, 1, 1))


def tool_grip(row):
    dt = unreal.load_asset("/Game/WindowCleaning/Data/DT_Tools")
    names = [str(n) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(dt)]
    col = next(c for c in unreal.DataTableFunctionLibrary.get_data_table_column_names(dt) if str(c).startswith("Grip"))
    s = unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt, col)[names.index(row)]
    x, y, z = (float(p.split("=")[1]) for p in s.strip("()").split(","))
    return unreal.Vector(x, y, z)


def key_transform(binding, loc, rot):
    c = bounded(binding.add_track(unreal.MovieScene3DTransformTrack)).get_all_channels()
    for ch_, v in zip(c[:6], [loc.x, loc.y, loc.z, rot.roll, rot.pitch, rot.yaw]):
        ch_.add_key(frame(0), float(v), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, INTERP)


for i, a in enumerate(S.get("actors", [])):
    p = point(a["loc"])
    if "static" in a:
        r = a.get("rot", [0, 0, 0])
        tmp = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*p), unreal.Rotator(r[2], r[0], r[1]))
        smc = tmp.static_mesh_component
        smc.set_static_mesh(unreal.load_asset(a["static"]))
        smc.set_collision_profile_name("NoCollision")
        tmp.set_actor_scale3d(unreal.Vector(*a.get("scale", [1, 1, 1])))
        seq.add_spawnable_from_instance(tmp).set_display_name(f"Prop{i}")
        eas.destroy_actor(tmp)
        continue
    tmp = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(*p), unreal.Rotator(0, 0, a.get("yaw", 0)))
    skc = tmp.skeletal_mesh_component
    skc.set_skeletal_mesh_asset(unreal.load_asset(f"{CHAR}/{a['mesh']}"))
    skc.set_collision_profile_name("NoCollision")
    cb = seq.add_spawnable_from_instance(tmp)
    cb.set_display_name(f"Cleaner{i}")
    eas.destroy_actor(tmp)
    sec = bounded(cb.add_track(unreal.MovieSceneSkeletalAnimationTrack))
    prm = sec.get_editor_property("params")
    anim = unreal.load_asset(f"{CHAR}/A_Cleaner_{a['anim']}")
    prm.set_editor_property("animation", anim)
    tr_ = seq.get_tick_resolution()   # the offset is in the sequence's tick resolution
    prm.set_editor_property("first_loop_start_frame_offset",
                            unreal.FrameNumber(int(a.get("animOffset", 0.0) * tr_.numerator / tr_.denominator)))
    sec.set_editor_property("params", prm)
    if a.get("tool"):
        row = a["tool"]
        tmp = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*p))
        tmp.static_mesh_component.set_static_mesh(unreal.load_asset(f"/Game/WindowCleaning/Environment/City/{TOOL_MESH[row]}"))
        tmp.static_mesh_component.set_collision_profile_name("NoCollision")
        tb = seq.add_spawnable_from_instance(tmp)
        tb.set_display_name(f"Tool{i}")
        eas.destroy_actor(tmp)
        att = bounded(tb.add_track(unreal.MovieScene3DAttachTrack))
        att.set_constraint_binding_id(seq.get_binding_id(cb))
        att.set_editor_property("attach_socket_name", "RightHand")
        att.set_editor_property("attach_component_name", "SkeletalMeshComponent0")
        # the tool's grip point onto the palm: relative to the RightHand bone = (-grip) then the palm frame
        rel = unreal.Transform(-tool_grip(row), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1)).multiply(HAND)
        key_transform(tb, rel.translation, rel.rotation.rotator())
    log("actor", a.get("mesh"), a.get("anim"), a.get("tool"), [round(v) for v in p])

cut = bounded(seq.add_track(unreal.MovieSceneCameraCutTrack))
cut.set_camera_binding_id(seq.get_binding_id(cam_binding))
eal.save_loaded_asset(seq)
log("sequence", seq.get_path_name(), FRAMES, "frames")

# ---- Movie Render Queue -----------------------------------------------------------------------------------------
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith(".png") or f == "_done.json":
        os.remove(os.path.join(OUT, f))

mqs = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
if mqs.is_rendering():
    raise RuntimeError("Movie Render Queue is already rendering")
queue = unreal.MoviePipelineQueue()  # our own queue: the one in the MRQ window is left alone
job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
job.job_name = "reel_" + S["name"]
level = S["map"]
job.map = unreal.SoftObjectPath(level if "." in level else f"{level}.{level.rsplit('/', 1)[1]}")
job.sequence = unreal.SoftObjectPath(seq.get_path_name())
cfg = job.get_configuration()

out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
out.output_resolution = unreal.IntPoint(int(W), int(H))
out.output_directory = unreal.DirectoryPath(OUT)
out.file_name_format = "{frame_number}"
out.zero_pad_frame_numbers = 5
out.override_existing_output = True
out.use_custom_frame_rate = True
out.output_frame_rate = unreal.FrameRate(FPS, 1)
out.output_frame_step = int(S.get("_frame_step", 1))
cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
cfg.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)  # cinematic scalability, flush streaming

aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
aa.spatial_sample_count = int(S.get("spatialSamples", 1))
aa.temporal_sample_count = int(S.get("temporalSamples", 1))  # 8 = film-like motion blur, ~8x slower
aa.engine_warm_up_count = int(S.get("warmup", 60))  # frames the game ticks first (glass panes stream in)
aa.render_warm_up_count = int(S.get("warmup", 60))

if S.get("cvars"):
    cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    for name, value in S["cvars"].items():
        cv.add_or_update_console_variable(name, float(value))

_reel_keep = {}  # keeps the executor alive until the render ends


def _finished(executor, success):
    with open(os.path.join(OUT, "_done.json"), "w") as f:
        json.dump({"success": bool(success), "frames": len([p for p in os.listdir(OUT) if p.endswith(".png")])}, f)
    log("render finished, success =", success)
    _reel_keep.clear()


executor = unreal.MoviePipelinePIEExecutor(mqs)
executor.on_executor_finished_delegate.add_callable_unique(_finished)
_reel_keep["e"], _reel_keep["q"] = executor, queue
unreal.REEL_KEEP = _reel_keep  # survive this exec() scope
mqs.render_queue_instance_with_executor_instance(queue, executor)
log("render started ->", OUT)
