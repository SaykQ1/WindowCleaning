"""BP_CloudField: the stylized cloud deck around the tower. One ISM per cloud mesh variant (Tools/city/build_clouds.py,
material M_ToonCloud); 06_level places one actor and fills the instances (seeded scatter). Purely visual: no collision,
no shadows, not replicated (every machine has the same placed instances)."""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
bp = "/Game/WindowCleaning/Blueprints/BP_CloudField"
ensure_bp(bp, unreal.Actor)
if not BS.component_exists(bp, "Root"):
    BS.add_component(bp, "SceneComponent", "Root")
for v in range(6):   # Nanite: ~1500 clusters x 4-6 k tris (masked dither works with Nanite)
    _sm = unreal.load_asset(f"/Game/WindowCleaning/Environment/City/SM_Cloud_{v}")
    _ns = _sm.get_editor_property("nanite_settings")
    if not _ns.enabled:
        _ns.enabled = True
        _sm.set_editor_property("nanite_settings", _ns)
        EAL.save_asset(_sm.get_path_name())
for v in range(6):
    name, mesh = f"Clouds{v}", f"SM_Cloud_{v}"
    if not BS.component_exists(bp, name):
        assert BS.add_component(bp, "InstancedStaticMeshComponent", name, "Root"), name
    assert BS.set_component_property(bp, name, "StaticMesh", f"/Game/WindowCleaning/Environment/City/{mesh}.{mesh}"), f"{mesh} (run 02c_city)"
    BS.set_collision_settings(bp, name, "NoCollision", "", "NoCollision", {})
    BS.set_component_property(bp, name, "CastShadow", "False")
BS.set_property(bp, "bReplicates", "False")
print("clouds bp", compile_bp(bp))
EAL.save_asset(bp)
