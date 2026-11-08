"""ABP_Cleaner: the cleaner avatar's Animation Blueprint (skeleton SKEL_Cleaner, 02f_characters).

AnimGraph:  11 Sequence Players (CLIPS order, looping)  ->  Blend Poses by Int (ActiveChildIndex = ClipId, 0.15 s)
            -> Local To Component -> Modify Bone Spine1 (additive world yaw = SpineDelta, seated twist) -> Two Bone IK on RightHand (effector = HandLoc, world space, Alpha = IKAlpha)
            -> Modify Bone RightHand (rotation replace, world space = HandRot, Alpha = IKAlpha)
            -> Component To Local -> Output Pose
BP_CleanerCharacter.UpdateAvatar writes ClipId / HandLoc / HandRot / IKAlpha every frame: on the owner the right
hand reaches its tool (wherever the mouse put it on the glass); other players keep IKAlpha 0 (their tool is attached
to the hand instead). The clip play rate is the mesh's GlobalAnimRateScale (set by the character).
"""
import unreal

exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/bpkit.py", encoding="utf-8").read())
AG = unreal.AnimGraphService
CHAR = "/Game/WindowCleaning/Characters/Cleaner"
PATH = f"{CHAR}/ABP_Cleaner"
NAME = "ABP_Cleaner"
G_ = "AnimGraph"
CLIPS = ["Idle_H", "Walk_F_H", "Walk_B_H", "Walk_L_H", "Walk_R_H", "Sit_Rope", "Sit_Scrub",
         "Run_F_H", "Run_B_H", "Run_L_H", "Run_R_H"]   # same order as 05_character.py CLIPS
BLEND = 0.15

if not EAL.does_asset_exist(PATH):
    f = unreal.AnimBlueprintFactory()
    f.set_editor_property("target_skeleton", unreal.load_asset(f"{CHAR}/SKEL_Cleaner"))
    f.set_editor_property("parent_class", unreal.AnimInstance)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, CHAR, unreal.AnimBlueprint, f)
    print("created", PATH)

for n, t, d in [("ClipId", "int", "0"), ("IKAlpha", "float", "0.0"), ("HandLoc", "FVector", ""), ("HandRot", "FRotator", ""),
                ("HeadDelta", "FRotator", ""), ("SpineDelta", "FRotator", "")]:
    var(PATH, n, t, d)
print("vars", compile_bp(PATH)[0])

# rebuild the AnimGraph from scratch (keeps the Output Pose node)
out_id = AG.get_output_pose_node_id(PATH, G_)
for nd in BS.get_nodes_in_graph(PATH, G_, 0, "", False):
    if nd.node_id != out_id:
        BS.delete_node(PATH, G_, nd.node_id)


def _objs(cls_name):
    return {i: o for i in range(0, 256)
            for o in [unreal.find_object(None, f"{PATH}.{NAME}:{G_}.{cls_name}_{i}")] if o}


def made(cls_name, create):
    """Runs create() (a VibeUE add-node call returning a GUID) and returns (guid, the new node object): struct settings
    live on the node object. Deleted nodes linger as objects under the graph, so the new one is the one not there before."""
    before = _objs(cls_name)
    guid = create()
    new = [o for i, o in _objs(cls_name).items() if i not in before]
    assert guid and len(new) == 1, (cls_name, guid, len(new))
    return guid, new[0]


def getter(v, x, y):
    hit = next(h for h in BS.discover_nodes(PATH, v, "", 40) if h.display_name == f"Get {v}")
    return BS.create_node_by_key(PATH, G_, hit.spawner_key, x, y)


players = [AG.add_sequence_player(PATH, G_, f"{CHAR}/A_Cleaner_{c}", -1400, -900 + 170 * i) for i, c in enumerate(CLIPS)]
assert all(players), players
blend, bo = made("AnimGraphNode_BlendListByInt", lambda: AG.add_blend_by_int(PATH, G_, len(CLIPS), -1000, 0))
# add_blend_by_int makes 2 inputs whatever NumPoses says: size the node's arrays as text, then rebuild its pins
bn = bo.get_editor_property("node")
txt = bn.export_text()
txt = txt.replace("BlendPose=((),())", "BlendPose=(" + ",".join(["()"] * len(CLIPS)) + ")")
txt = txt.replace("BlendTime=(0.100000,0.100000)", "BlendTime=(" + ",".join([f"{BLEND:.6f}"] * len(CLIPS)) + ")")
bn.import_text(txt)
bo.set_editor_property("node", bn)
BS.refresh_node(PATH, G_, blend)
bpins = [p[0] for p in pins(PATH, G_, blend)]
assert f"BlendPose_{len(CLIPS) - 1}" in bpins, bpins
for i, p in enumerate(players):
    assert AG.connect_anim_nodes(PATH, G_, p, "Pose", blend, f"BlendPose_{i}"), f"player {i}"
assert BS.connect_nodes(PATH, G_, getter("ClipId", -1250, 300), "ClipId", blend, "ActiveChildIndex"), "ClipId"

# component space: IK the right hand to HandLoc, then turn it to HandRot
L2C = "SPAWN AnimGraphNode_LocalToComponentSpace|Local To Component"
C2L = "SPAWN AnimGraphNode_ComponentToLocalSpace|Component To Local"
l2c = BS.create_node_by_key(PATH, G_, L2C, -700, 0)
assert AG.connect_anim_nodes(PATH, G_, blend, "Pose", l2c, "LocalPose"), "l2c"
# seated upper-body twist towards the look (SpineDelta, world-space yaw added to Spine1) before the hand IK, so the
# arm reaches from where the shoulder really is
sb, so = made("AnimGraphNode_ModifyBone", lambda: AG.add_modify_bone_node(PATH, G_, "Spine1", -550, -250))
sn = so.get_editor_property("node")
sn.set_editor_property("rotation_mode", unreal.BoneModificationMode.BMM_ADDITIVE)
sn.set_editor_property("rotation_space", unreal.BoneControlSpace.BCS_WORLD_SPACE)
sn.set_editor_property("translation_mode", unreal.BoneModificationMode.BMM_IGNORE)
sn.set_editor_property("scale_mode", unreal.BoneModificationMode.BMM_IGNORE)
so.set_editor_property("node", sn)
BS.refresh_node(PATH, G_, sb)
assert AG.connect_anim_nodes(PATH, G_, l2c, "ComponentPose", sb, "ComponentPose"), "spine in"
assert BS.connect_nodes(PATH, G_, getter("SpineDelta", -700, -100), "SpineDelta", sb, "Rotation"), "SpineDelta"
ik, io = made("AnimGraphNode_TwoBoneIK", lambda: AG.add_two_bone_ik_node(PATH, G_, -400, 0))
inode = io.get_editor_property("node")
txt = inode.export_text()
for a, b in [('IKBone=(BoneName="")', 'IKBone=(BoneName="RightHand")'),
             ("EffectorLocationSpace=BCS_ComponentSpace", "EffectorLocationSpace=BCS_WorldSpace"),
             # pole = the animated elbow, so the arm keeps the clip's bend plane
             ('JointTarget=(bUseSocket=False,BoneReference=(BoneName="")', 'JointTarget=(bUseSocket=False,BoneReference=(BoneName="RightForeArm")'),
             ("JointTargetLocationSpace=BCS_ComponentSpace", "JointTargetLocationSpace=BCS_BoneSpace"),
             ("bAllowStretching=False", "bAllowStretching=True"), ("MaxStretchScale=1.200000", "MaxStretchScale=1.250000")]:
    assert a in txt, a
    txt = txt.replace(a, b)
inode.import_text(txt)
io.set_editor_property("node", inode)
assert AG.connect_anim_nodes(PATH, G_, sb, "Pose", ik, "ComponentPose"), "ik in"
assert BS.connect_nodes(PATH, G_, getter("HandLoc", -650, 250), "HandLoc", ik, "EffectorLocation"), "HandLoc"
assert BS.connect_nodes(PATH, G_, getter("IKAlpha", -650, 400), "IKAlpha", ik, "Alpha"), "IKAlpha ik"

mb, mo = made("AnimGraphNode_ModifyBone", lambda: AG.add_modify_bone_node(PATH, G_, "RightHand", -100, 0))
mn = mo.get_editor_property("node")
mn.set_editor_property("rotation_mode", unreal.BoneModificationMode.BMM_REPLACE)
mn.set_editor_property("rotation_space", unreal.BoneControlSpace.BCS_WORLD_SPACE)
mn.set_editor_property("translation_mode", unreal.BoneModificationMode.BMM_IGNORE)
mn.set_editor_property("scale_mode", unreal.BoneModificationMode.BMM_IGNORE)
mo.set_editor_property("node", mn)
BS.refresh_node(PATH, G_, mb)
assert AG.connect_anim_nodes(PATH, G_, ik, "Pose", mb, "ComponentPose"), "mb in"
assert BS.connect_nodes(PATH, G_, getter("HandRot", -350, 250), "HandRot", mb, "Rotation"), "HandRot"
assert BS.connect_nodes(PATH, G_, getter("IKAlpha", -350, 400), "IKAlpha", mb, "Alpha"), "IKAlpha mb"

# where the player looks: HeadDelta (world-space rotation, built by the character from its replicated look) added to
# the Head bone, so everyone can see who looks where
hb, ho = made("AnimGraphNode_ModifyBone", lambda: AG.add_modify_bone_node(PATH, G_, "Head", 150, 0))
hn = ho.get_editor_property("node")
hn.set_editor_property("rotation_mode", unreal.BoneModificationMode.BMM_ADDITIVE)
hn.set_editor_property("rotation_space", unreal.BoneControlSpace.BCS_WORLD_SPACE)
hn.set_editor_property("translation_mode", unreal.BoneModificationMode.BMM_IGNORE)
hn.set_editor_property("scale_mode", unreal.BoneModificationMode.BMM_IGNORE)
ho.set_editor_property("node", hn)
BS.refresh_node(PATH, G_, hb)
assert AG.connect_anim_nodes(PATH, G_, mb, "Pose", hb, "ComponentPose"), "head in"
assert BS.connect_nodes(PATH, G_, getter("HeadDelta", -50, 250), "HeadDelta", hb, "Rotation"), "HeadDelta"

c2l = BS.create_node_by_key(PATH, G_, C2L, 450, 0)
assert AG.connect_anim_nodes(PATH, G_, hb, "Pose", c2l, "ComponentPose"), "c2l"
assert AG.connect_to_output_pose(PATH, G_, c2l, "Pose"), "output"
ok, errs, warns = compile_bp(PATH)
print("anim compiled", ok, errs, [w for w in warns][:5])
assert ok and not errs
EAL.save_asset(PATH)
