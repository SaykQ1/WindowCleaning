# PIE only: scrub a zig-zag patch on the glass in front of the camera through the character's own ServerStroke RPC
import unreal, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
w = unreal.UnrealEditorSubsystem().get_game_world()
out = []
try:
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    p = pc.get_controlled_pawn()
    cm = pc.player_camera_manager
    cl, cr = cm.get_camera_location(), cm.get_camera_rotation()
    fwd = cr.get_forward_vector()
    end = cl + fwd * 600.0
    hit = unreal.SystemLibrary.line_trace_single(w, cl, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [p],
                                                 unreal.DrawDebugTrace.NONE, True)
    hr = hit[1] if isinstance(hit, tuple) else hit
    t = hr.to_tuple()
    actor = next((x for x in t if isinstance(x, unreal.Actor)), None)
    vecs = [x for x in t if isinstance(x, unreal.Vector)]
    out.append(f"hit actor={actor.get_class().get_name() if actor else None} vecs={len(vecs)}")
    loc, nrm = vecs[1], vecs[3]          # impact point, impact normal
    panels = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == "BP_GlassPanel_C"]
    actor = min(panels, key=lambda a: (a.get_actor_location() - loc).length())
    out.append(f"panels={len(panels)} nearest={actor.get_name()} d={(actor.get_actor_location() - loc).length():.0f}")
    up = unreal.Vector(0, 0, 1)
    right = up.cross(nrm).normal()
    base = loc + nrm * 1.0
    R, HW, AMT = 26.0, 26.0, 1.0
    rows, width, step = 6, 190.0, 30.0
    pts = []
    for r in range(rows):
        z = 80.0 - r * step
        xs = (-width / 2, width / 2) if r % 2 == 0 else (width / 2, -width / 2)
        pts += [base + right * xs[0] + up * z, base + right * xs[1] + up * z]
    n = 0
    for a, b in zip(pts, pts[1:]):
        segs = 8
        for i in range(segs):
            f0, f1 = i / segs, (i + 1) / segs
            pa = a + (b - a) * f0; pb = a + (b - a) * f1
            p.call_method("ServerStroke", (actor, pa, pb, R, HW, AMT)); n += 1
    out.append(f"strokes={n} money?")
except Exception:
    out.append(traceback.format_exc())
open(ROOT + "/Saved/claude_lift.txt", "w").write("\n".join(out))
