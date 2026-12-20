"""Cleaner characters for BP_CleanerCharacter, built in Blender from the ithappy City Characters pack (the same pack the
Tidy Pills NPCs use). Run headless:

    "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --python Tools/character/build_cleaners.py

Source pack (not in this repo): a sparse clone of github.com/EYamanS/tidy-pills at SRC below, e.g.
    git clone --filter=blob:none --no-checkout --depth 1 https://github.com/EYamanS/tidy-pills.git C:/Dev/SourceArt/tidy-pills
    git -C C:/Dev/SourceArt/tidy-pills sparse-checkout set --no-cone "/Assets/ithappy/City_Characters/" "!*.meta"
    git -C C:/Dev/SourceArt/tidy-pills checkout

Output (Tools/character/out/, generated, git-ignored):
  SK_Cleaner_<i>.fbx   one merged skinned mesh per player slot (LOOKS), company colours (teal / orange) moved in by
                       shifting UVs on the pack's gradient atlas Textures_4.png (no texture edits)
  A_Cleaner.fbx        armature only, every clip below as its own take, in place (Root locked), 30 fps
  T_CleanerAtlas.png   copy of the atlas
  looks.json           slot -> parts / outfit, clip list with frame counts and loop flags
  preview.png          every look standing with the held tool + sitting on the rope (render check)

Skeleton: the pack's 44-bone Skeleton_Adult (Root, Hips, ... RightHandProp). Male and female share it bone for bone.
The pack's clips (Aminset_Basic.fbx) are on a shorter generic skeleton with the same bone orientations, so local
rotations copy 1:1 and the Hips translation is scaled by the hip-height ratio.

Clips (H = right arm holding the tool forward, baked into the clip so the BP only picks a clip per state):
  Idle, Idle_Look, Walk_F, Walk_B, Walk_L, Walk_R, Run_F, Jump_Start, Jump_Loop, Jump_End, Fall, Climb   pack clips
  Idle_H, Walk_F_H, Walk_B_H, Walk_L_H, Walk_R_H                                                         pack + hold
  Sit_Rope    on the bosun chair, feet towards the glass (-Y = forward in Blender = +X in UE), left hand on the rope
  Sit_Scrub   Sit_Rope with the right arm scrubbing small circles (1 s loop)
"""
import colorsys
import json
import math
import os
import shutil

import bpy
import numpy as np
from mathutils import Matrix, Vector

# the clone lives two folders above the project (C:/Dev/SourceArt next to C:/Dev/Unreal/WindowCleaning); override with
# the WC_TIDY_PILLS environment variable when it is somewhere else
_PROJ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(os.environ.get("WC_TIDY_PILLS", os.path.join(_PROJ, "..", "..", "SourceArt", "tidy-pills")),
                   "Assets", "ithappy", "City_Characters")
MESHES = os.path.join(SRC, "Meshes", "Adult")
ATLAS = os.path.join(SRC, "Textures", "Textures_4.png")
ANIMS = os.path.join(SRC, "Animations", "Animation_Mesh", "Aminset_Basic.fbx")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
FPS = 30

# company colours (Tools/city/palette_gondola.json GondolaTeal / GondolaOrange, as sRGB hue)
TEAL_H = colorsys.rgb_to_hsv(0.06, 0.52, 0.62)[0]
ORANGE_H = colorsys.rgb_to_hsv(0.96, 0.42, 0.06)[0]

# outfits (picked with the developer 2026-11-07: A, B, C, D in company colours)
OUTFITS = {
    "A": {"Male": ["Repairman_Hat", "Cleaner_Shirt", "Cleaner_Pants", "Cleaner_Shoes", "Garbageman_Gloves"]},
    "B": {"Male": ["Builder_Hat_02", "Gardener_Overall", "Builder_Shoes"]},
    "C": {"Male": ["Repairman_Hat", "Repairman_Outwear", "Repairman_Pants", "Repairman_Shoes"]},
    "D": {"Female": ["Worker_Hat", "Cleaner_Shirt", "Cleaner_Pants", "Cleaner_Shoes", "Cleaner_Gloves", "Worker_Belt"]},
}
# player slot -> (gender, outfit, body/skin, hair under the helmet, extras)
LOOKS = [
    ("Male", "A", "Body_01", "Hat_Hairstyle_01", []),
    ("Female", "D", "Body_01", "Hat_Hairstyle_01", []),
    ("Male", "C", "Body_03", "Hat_Hairstyle_04", []),
    ("Male", "B", "Body_02", "Hat_Hairstyle_02", ["Beard_01"]),
    ("Female", "D", "Body_03", "Hat_Hairstyle_03", []),
    ("Male", "A", "Body_04", "Hat_Hairstyle_03", ["Beard_02"]),
    ("Male", "B", "Body_01", "Hat_Hairstyle_05", ["Beard_03"]),
    ("Female", "D", "Body_02", "Hat_Hairstyle_05", []),
]
# recolour per part: "family" = saturated cool hues -> teal, warm -> orange; "teal"/"orange" = force every mid tone
RECOLOUR = {
    "Male:Cleaner_Shirt": "teal", "Male:Repairman_Hat": "orange",
    # gloves one flat colour (developer 2026-11-08: no white finger tips)
    "Male:Garbageman_Gloves": "orange_solid", "Female:Cleaner_Gloves": "orange_solid",
    "Shirt": "family", "Pants": "family", "Overall": "family", "Outwear": "family", "Builder_Hat_02": "family",
}

PACK_CLIPS = {  # ours -> pack action
    "Idle": "Idle_Relaxed", "Idle_Look": "Idle_Look_Around", "Walk_F": "Walk_Forward", "Walk_B": "Walk_Backward",
    "Walk_L": "Strafe_Left", "Walk_R": "Strafe_Right", "Run_F": "Run_Forward", "Run_B": "Run_Backward",
    "Run_L": "Run_Left", "Run_R": "Run_Right", "Jump_Start": "Jump_Start",
    "Jump_Loop": "Jump_Loop", "Jump_End": "Jump_End", "Fall": "Fall", "Climb": "Climb_Ladder",
}
HOLD_CLIPS = {"Idle_H": "Idle", "Walk_F_H": "Walk_F", "Walk_B_H": "Walk_B", "Walk_L_H": "Walk_L", "Walk_R_H": "Walk_R",
              "Run_F_H": "Run_F", "Run_B_H": "Run_B", "Run_L_H": "Run_L", "Run_R_H": "Run_R"}
NO_LOOP = {"Jump_Start", "Jump_End"}


# ------------------------------------------------------------------ helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def part_path(gender, part):
    return os.path.join(MESHES, f"Adult {gender}", f"Adult_{gender}_{part}.fbx")


class Atlas:
    """The gradient atlas, sampled per face; finds where a colour of another hue sits on it."""

    def __init__(self, path):
        img = bpy.data.images.load(path)
        self.w, self.h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(self.h, self.w, 4)[:, :, :3]
        self.px = px
        step = 4
        g = px[::step, : int(self.w * 0.94):step]  # skip the grey / red strip on the right
        gh, gw = g.shape[:2]
        rgb = g.reshape(-1, 3)
        hsv = np.array([colorsys.rgb_to_hsv(*c) for c in rgb], dtype=np.float32)
        self.hsv = hsv
        ys, xs = np.mgrid[0:gh, 0:gw]
        self.uv = np.stack([(xs.ravel() * step + 0.5) / self.w, (ys.ravel() * step + 0.5) / self.h], 1)
        self.cache = {}

    def colour(self, u, v):
        x = min(self.w - 1, max(0, int(u % 1.0 * self.w)))
        y = min(self.h - 1, max(0, int(v % 1.0 * self.h)))
        return colorsys.rgb_to_hsv(*self.px[y, x])

    def find(self, h, s, v):
        key = (round(h, 2), round(s, 2), round(v, 2))
        if key not in self.cache:
            dh = np.abs(self.hsv[:, 0] - h)
            dh = np.minimum(dh, 1 - dh)
            d = 8 * dh ** 2 + (self.hsv[:, 1] - s) ** 2 + 2 * (self.hsv[:, 2] - v) ** 2
            self.cache[key] = self.uv[int(np.argmin(d))]
        return self.cache[key]


def recolour(obj, mode, atlas):
    """Faces of one source hue move together by one UV offset (keeps the pack's shading, no seams inside a region).
    family: saturated faces, clustered by hue; cool -> teal, warm -> orange. teal / orange: every face but near-black.
    orange_solid: every face of the part onto the one atlas texel of its orange (no differently painted tips / seams)."""
    solid = mode.endswith("_solid")
    mode = mode.replace("_solid", "")
    me = obj.data
    uvl = me.uv_layers.active.data
    clusters = {}
    for poly in me.polygons:
        loops = list(poly.loop_indices)
        cu = sum(uvl[i].uv[0] for i in loops) / len(loops)
        cv = sum(uvl[i].uv[1] for i in loops) / len(loops)
        h, s, v = atlas.colour(cu, cv)
        if mode == "family":
            if s < 0.2 or v < 0.12:
                continue
            key = int(round(h / 0.08)) % 13
        else:
            if v < 0.1 and not solid:
                continue
            key = 0
        clusters.setdefault(key, []).append((loops, cu, cv, h, s, v))
    moved = 0
    for key, faces in clusters.items():
        h = faces[0][3]
        target = (TEAL_H if 0.22 < h < 0.8 else ORANGE_H) if mode == "family" else (
            TEAL_H if mode == "teal" else ORANGE_H)
        sv = sorted(faces, key=lambda f: f[5])
        ref = sv[len(sv) // 2]  # median brightness face
        s = ref[4] if mode == "family" else max(ref[4], 0.6)
        v = ref[5] if mode == "family" else min(max(ref[5], 0.55), 0.85)
        tu, tv = atlas.find(target, s, v)
        du, dv = tu - ref[1], tv - ref[2]
        for loops, *_ in faces:
            for i in loops:
                uvl[i].uv = (tu, tv) if solid else (uvl[i].uv[0] + du, uvl[i].uv[1] + dv)
        moved += len(faces)
    return moved


def recolour_mode(gender, part):
    if f"{gender}:{part}" in RECOLOUR:
        return RECOLOUR[f"{gender}:{part}"]
    for key, mode in RECOLOUR.items():
        if ":" not in key and key in part and "Hairstyle" not in part:
            return mode
    return None


def atlas_material():
    mat = bpy.data.materials.new("M_Cleaner")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(ATLAS)
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def image_material(base):
    """A pack fabric material (Fabric_N -> Textures/Fabric_N.png), exported as M_Cleaner_<base>."""
    mat = bpy.data.materials.new(f"M_Cleaner_{base}")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(SRC, "Textures", base + ".png"))
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    shutil.copyfile(os.path.join(SRC, "Textures", base + ".png"), os.path.join(OUT, f"T_Cleaner_{base}.png"))
    return mat


# ------------------------------------------------------------------ looks
def build_look(index, look, atlas_path, report):
    gender, outfit, body, hair, extras = look
    reset()
    atlas = Atlas(atlas_path)
    # Face_Usual: open eyes, small smile (developer: no closed crescent eyes)
    parts = [body, "Face_Usual", hair] + extras + OUTFITS[outfit][gender]
    arm, meshes = None, []
    for part in parts:
        path = part_path(gender, part)
        assert os.path.exists(path), path
        new = import_fbx(path)
        a = [o for o in new if o.type == "ARMATURE"][0]
        if arm is None:
            arm = a
        for o in new:
            if o.type != "MESH":
                continue
            mats = {s.material.name.split(".")[0] for s in o.material_slots if s.material}
            assert mats <= {"Color"} | {f"Fabric_{k}" for k in range(1, 15)}, f"{part} uses {mats}"
            mode = recolour_mode(gender, part)
            if mode:
                report.setdefault(f"{gender}:{part}", recolour(o, mode, atlas))
            o.parent = arm
            for md in o.modifiers:
                if md.type == "ARMATURE":
                    md.object = arm
            meshes.append(o)
        if a is not arm:
            bpy.data.objects.remove(a)
    shared = {}
    for o in meshes:
        for slot in o.material_slots:
            base = slot.material.name.split(".")[0] if slot.material else "Color"
            if base not in shared:
                shared[base] = atlas_material() if base == "Color" else image_material(base)
            slot.material = shared[base]
    for o in meshes:  # parts name their UV map differently; join merges layers by name
        uvs = o.data.uv_layers
        keep = uvs.active
        for layer in [l for l in uvs if l != keep]:
            uvs.remove(layer)
        uvs[0].name = "UVMap"
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    name = f"SK_Cleaner_{index}"
    merged.name = merged.data.name = name
    arm.name = "Armature"  # Blender's FBX export folds an object named Armature into the root bone
    to_cm(arm, [merged])
    thumbs(index, arm)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    merged.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
                             object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
                             mesh_smooth_type="FACE", use_armature_deform_only=False)
    return {"slot": index, "gender": gender, "outfit": outfit, "parts": parts, "tris":
            sum(len(p.vertices) - 2 for p in merged.data.polygons)}


def to_cm(arm, meshes):
    """Scene in centimetres with the rig scaled x100 and applied: UE then gets a Root bone with scale 1 (a metre
    armature exports as Root scale 100, which every attachment to a bone socket would inherit)."""
    bpy.context.scene.unit_settings.scale_length = 0.01
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in [arm] + meshes:
        o.matrix_world = Matrix.Scale(100.0, 4) @ o.matrix_world
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for o in meshes:
        o.parent = arm
        o.matrix_parent_inverse = arm.matrix_world.inverted()
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ poses
def world_dir(arm, pb):
    m = arm.matrix_world @ pb.matrix
    return (m.to_3x3() @ Vector((0, 1, 0))).normalized()


def aim(arm, pb, target):
    """Turn the bone (about its head) so it points along target (Blender world space)."""
    bpy.context.view_layer.update()
    w = arm.matrix_world @ pb.matrix
    head = w.translation.copy()
    q = world_dir(arm, pb).rotation_difference(Vector(target).normalized())
    nw = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ w
    pb.matrix = arm.matrix_world.inverted() @ nw
    bpy.context.view_layer.update()


def curl(arm, pb, deg, axis=(1, 0, 0)):
    """Bend a finger bone about its own local axis."""
    pb.rotation_quaternion = pb.rotation_quaternion @ Matrix.Rotation(math.radians(deg), 4, axis).to_quaternion()
    bpy.context.view_layer.update()


def clear_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


RIGHT_ARM = ["RightShoulder", "RightArm", "RightForeArm", "RightHand"] + [
    f"RightHand{f}{i}" for f in ("Index", "Middle", "Ring", "Pinky", "Thumb") for i in (1, 2)]
LEFT_ARM = [b.replace("Right", "Left") for b in RIGHT_ARM]


def grip(arm, side, deg=75):
    P = arm.pose.bones
    for f in ("Index", "Middle", "Ring", "Pinky"):
        for i in (1, 2):
            curl(arm, P[f"{side}Hand{f}{i}"], deg)
    curl(arm, P[f"{side}HandThumb2"], deg * 0.5)


def hold_pose(arm, scrub=None):
    """scrub None: relaxed carry - upper arm hanging slightly forward, elbow bent, the tool at waist height in front.
    scrub = phase 0..1: arm reaching forward to the glass at chest height, hand drawing a small circle."""
    P = arm.pose.bones
    if scrub is None:
        aim(arm, P["RightArm"], (-0.12, -0.38, -0.92))
        aim(arm, P["RightForeArm"], (0.12, -0.97, 0.18))
        aim(arm, P["RightHand"], (0.05, -1.0, 0.12))
    else:
        a = scrub * 2 * math.pi
        fwd = Vector((-0.18, -1.0, -0.05)) + Vector((0.28 * math.cos(a), 0, 0.22 * math.sin(a)))
        aim(arm, P["RightArm"], fwd + Vector((0, 0, -0.35)))
        aim(arm, P["RightForeArm"], fwd + Vector((0.1, 0, 0.15)))
        aim(arm, P["RightHand"], fwd)
    grip(arm, "Right")


def sit_pose(arm):
    """Bosun chair: thighs forward, shins down-forward, feet against the glass, leaning back, left hand on the rope."""
    P = arm.pose.bones
    aim(arm, P["Spine"], (0, 0.18, 1))
    for side, x in (("Left", 0.18), ("Right", -0.18)):
        aim(arm, P[f"{side}UpLeg"], (x, -1, -0.08))
        aim(arm, P[f"{side}Leg"], (x * 0.5, -0.75, -0.65))
        aim(arm, P[f"{side}Foot"], (0, -0.35, 1))
    # left hand on the rope: it rises from the chair's hang point, ~50 cm over the hips, straight above the body
    aim(arm, P["LeftArm"], (0.05, -0.15, 1))
    aim(arm, P["LeftForeArm"], (-0.45, -0.05, 0.9))
    grip(arm, "Left")


def snapshot(arm, bones):
    return {b: arm.pose.bones[b].rotation_quaternion.copy() for b in bones}


# ------------------------------------------------------------------ clips
def build_clips():
    reset()
    import_fbx(part_path("Male", "Body_01"))
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    arm.name = "Armature"
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o)
    to_cm(arm, [])  # the Hips ratio below then carries the x100 into the clips' translations
    new = import_fbx(ANIMS)
    src = [o for o in new if o.type == "ARMATURE"][0]
    for o in new:
        if o.type == "MESH":
            bpy.data.objects.remove(o)
    ratio = arm.data.bones["Hips"].head_local.y / src.data.bones["Hips"].head_local.y
    sc = bpy.context.scene
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for pb in src.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # held-arm and sitting poses as local rotations
    clear_pose(arm)
    hold_pose(arm)
    hold = snapshot(arm, RIGHT_ARM)
    clear_pose(arm)
    sit_pose(arm)
    sit_bones = ["Spine", "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot"] + LEFT_ARM
    sit = snapshot(arm, sit_bones)
    scrub_frames = []
    for k in range(FPS):
        clear_pose(arm)
        hold_pose(arm, scrub=k / FPS)
        scrub_frames.append(snapshot(arm, RIGHT_ARM))
    clear_pose(arm)

    clips = {}
    arm.animation_data_create()

    def new_action(name):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        return act

    def key_all(frame, overrides=None, hips_loc=None):
        for pb in arm.pose.bones:
            if overrides and pb.name in overrides:
                pb.rotation_quaternion = overrides[pb.name]
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            if pb.name == "Hips":
                pb.location = hips_loc if hips_loc is not None else (0, 0, 0)
                pb.keyframe_insert("location", frame=frame)

    for ours, theirs in PACK_CLIPS.items():
        sact = bpy.data.actions[f"Skeleton|{theirs}"]
        src.animation_data.action = sact
        src.animation_data.action_slot = sact.slots[0]
        f0, f1 = (int(round(x)) for x in sact.frame_range)
        frames, root = [], []
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            frames.append(({pb.name: pb.rotation_quaternion.copy() for pb in src.pose.bones},
                           src.pose.bones["Hips"].location * ratio))
            root.append(src.matrix_world @ src.pose.bones["Root"].head)
        # ground speed the clip was authored for (its root motion, removed below): the BP scales the play rate by
        # the real speed / this, so the feet do not slide
        # (the pack armature's world comes in at x100 next to the metre Hips height that `ratio` divides by)
        speed = (root[-1] - root[0]).length * ratio / 100.0 / max((len(root) - 1) / FPS, 1e-3)
        for name, extra in [(ours, None)] + [(h, hold) for h, base in HOLD_CLIPS.items() if base == ours]:
            new_action(name)
            for i, (rots, hips) in enumerate(frames):
                rots = dict(rots)
                rots.pop("Root", None)
                if extra:
                    rots.update(extra)
                clear_pose(arm)
                key_all(i, rots, hips)
            clips[name] = {"frames": len(frames), "loop": name not in NO_LOOP, "speed": round(speed, 1)}

    # Sit_Rope: 2 s breathing loop (spine bob), Sit_Scrub: 1 s circle
    new_action("Sit_Rope")
    for i in range(2 * FPS + 1):
        clear_pose(arm)
        rots = dict(sit)
        rots.update(hold)  # tool carried in the lap while not scrubbing
        rots["Spine1"] = Matrix.Rotation(math.radians(1.5 * math.sin(i / FPS * math.pi)), 4, "X").to_quaternion()
        key_all(i, rots)
    clips["Sit_Rope"] = {"frames": 2 * FPS + 1, "loop": True}
    new_action("Sit_Scrub")
    for i in range(FPS + 1):
        clear_pose(arm)
        rots = dict(sit)
        rots.update(scrub_frames[i % FPS])
        key_all(i, rots)
    clips["Sit_Scrub"] = {"frames": FPS + 1, "loop": True}

    # only our actions on our armature
    for a in list(bpy.data.actions):
        if a.name.startswith("Skeleton|"):
            bpy.data.actions.remove(a)
    bpy.data.objects.remove(src)
    for a in bpy.data.actions:
        a.use_fake_user = True
    bpy.data.libraries.write(os.path.join(OUT, "clips.blend"), set(bpy.data.actions), fake_user=True)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "A_Cleaner.fbx"), use_selection=True,
                             object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True,
                             bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                             bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                             use_armature_deform_only=False)
    return clips


# ------------------------------------------------------------------ preview
PREVIEW = (("Idle_H", 10), ("Walk_F_H", 8), ("Sit_Scrub", 8))
TW, TH = 360, 560


def thumbs(index, arm):
    """Render this look in a few clips on the pack armature (rest poses match) -> out/thumbs/<slot>_<clip>.png."""
    with bpy.data.libraries.load(os.path.join(OUT, "clips.blend")) as (src, dst):
        dst.actions = [a for a in src.actions if a in dict(PREVIEW)]
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 230  # the rig is in centimetres here (to_cm)
    cam.data.clip_end = 100000
    cam.location = (-260, -420, 100)
    cam.rotation_euler = (math.radians(88), 0, math.radians(-32))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sun.data.energy = 4
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.85, 1, 1)
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = TW, TH
    arm.animation_data_create()
    os.makedirs(os.path.join(OUT, "thumbs"), exist_ok=True)
    for clip, frame in PREVIEW:
        act = bpy.data.actions[clip]
        arm.animation_data.action = act
        arm.animation_data.action_slot = act.slots[0]
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(OUT, "thumbs", f"{index}_{clip}.png")
        bpy.ops.render.render(write_still=True)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    for o in (cam, sun):
        bpy.data.objects.remove(o)


def sheet(n_looks):
    """Tile out/thumbs into out/preview.png: one row per clip, one column per look."""
    rows = []
    for clip, _ in PREVIEW:
        row = []
        for i in range(n_looks):
            img = bpy.data.images.load(os.path.join(OUT, "thumbs", f"{i}_{clip}.png"))
            row.append(np.array(img.pixels[:], dtype=np.float32).reshape(TH, TW, 4))
        rows.append(np.concatenate(row, 1))
    full = np.concatenate(rows[::-1], 0)  # Blender images are bottom-up
    out = bpy.data.images.new("preview", full.shape[1], full.shape[0], alpha=True)
    out.pixels = full.ravel()
    out.filepath_raw = os.path.join(OUT, "preview.png")
    out.file_format = "PNG"
    out.save()


def main():
    os.makedirs(OUT, exist_ok=True)
    shutil.copyfile(ATLAS, os.path.join(OUT, "T_CleanerAtlas.png"))
    clips = build_clips()
    report, looks = {}, []
    for i, look in enumerate(LOOKS):
        looks.append(build_look(i, look, ATLAS, report))
    with open(os.path.join(OUT, "looks.json"), "w") as f:
        json.dump({"looks": looks, "clips": clips, "fps": FPS, "recoloured_faces": report}, f, indent=1)
    reset()
    sheet(len(LOOKS))
    print("[cleaners] looks", len(looks), "clips", len(clips), "recoloured", report)


main()
