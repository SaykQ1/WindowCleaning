"""Renders 1920x1080 stills for the presentation with Reels/ue_film.py (MRQ), one shot after another.
Frames -> C:/WC/Saved/PresShots/<name>/00000.png ; progress -> Saved/claude_out.txt"""
import json, math, os, unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
OUTROOT = ROOT + "/Saved/PresShots"
FILM = open(ROOT + "/Reels/ue_film.py", encoding="utf-8").read()
MAP = "/Game/WindowCleaning/Maps/L_P0_Facade"
G = lambda off: {"actor": "Gondola", "offset": off}
crew = json.load(open(ROOT + "/Reels/shots/crew_gondola.json"))["actors"]
rope = json.load(open(ROOT + "/Reels/shots/rope_scrub.json"))["actors"]
oy = math.radians(195); ctr = [1160, 0, 120000]
SHOTS = [
    dict(name="crew_close", focal=20, keys=[dict(t=0, loc=G([-300, -60, 250]), lookAt=G([0, 60, 130]))], actors=crew),
    dict(name="crew_high", focal=16, keys=[dict(t=0, loc=G([-520, -320, 520]), lookAt=G([0, 40, 80]))], actors=crew),
    dict(name="clouds_far", focal=20, keys=[dict(t=0, loc=[-26000, -14000, 175000], lookAt=[1160, 0, 150000])]),
    dict(name="clouds_down", focal=16, keys=[dict(t=0, loc=[-3000, -2500, 175000], lookAt=[1160, 0, 110000])]),
]
STATE = {"i": 0, "log": []}
unreal.PRES_STATE = STATE

def log(*a):
    STATE["log"].append(" ".join(str(x) for x in a))
    open(ROOT + "/Saved/claude_out.txt", "w", encoding="utf-8").write("\n".join(STATE["log"]))

def start(i):
    if i >= len(SHOTS):
        log("ALL DONE"); return
    s = dict(SHOTS[i])
    s.update(map=MAP, seconds=1 / 30, fps=30, size=[1920, 1080], interp="linear", warmup=150,
             temporalSamples=8, spatialSamples=1, _frames_dir=f"{OUTROOT}/{s['name']}")
    g = {"__name__": "pres_film", "SPEC": s}
    try:
        exec(FILM, g)
    except Exception as e:
        import traceback; log("FAIL", s["name"], traceback.format_exc()); start(i + 1); return
    log("started", s["name"])
    def nxt(executor, success):
        log("finished", s["name"], success)
        STATE["pending"] = i + 1
    unreal.REEL_KEEP["e"].on_executor_finished_delegate.add_callable(nxt)
    unreal.PRES_NEXT = nxt

def tick(dt):
    p = STATE.get("pending")
    if p is None:
        return
    if unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem).is_rendering():
        return
    STATE["pending"] = None
    start(p)
    if p >= len(SHOTS):
        unreal.unregister_slate_post_tick_callback(STATE["tick"])

STATE["tick"] = unreal.register_slate_post_tick_callback(tick)
start(0)
