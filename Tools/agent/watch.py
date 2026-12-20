# Job runner for one editor session, for agents that cannot reach the editor's MCP port (e.g. a cloud session that
# only shares files with this PC). Start it from the editor console:
#   py exec(open(unreal.Paths.project_dir() + "Tools/agent/watch.py", encoding="utf-8").read())
# Once a second it looks for Saved/claude/job.py, runs it
# inside the editor and writes what it printed to Saved/claude/out.txt. Stops when the editor closes.
import unreal, os, io, time, traceback, contextlib
_WC_D = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()).rstrip("/") + "/claude"
os.makedirs(_WC_D, exist_ok=True)
_wc_st = {"t": 0.0}


def _wc_job_tick(dt):
    _wc_st["t"] += dt
    if _wc_st["t"] < 1.0:
        return
    _wc_st["t"] = 0.0
    job = _WC_D + "/job.py"
    if not os.path.exists(job):
        return
    try:
        src = open(job, encoding="utf-8").read()
    except Exception:
        return
    if not src.rstrip().endswith("# END-OF-JOB"):      # still being written
        return
    try:
        os.replace(job, _WC_D + "/job.last.py")
    except Exception:
        return
    jid = src.split("\n", 1)[0].strip()
    buf, ok, t0 = io.StringIO(), True, time.time()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, "job.py", "exec"), {"__name__": "__wcjob__", "unreal": unreal})
    except BaseException:
        ok = False
        buf.write("\n" + traceback.format_exc())
    with open(_WC_D + "/out.txt", "w", encoding="utf-8") as f:
        f.write(f"{jid}\n{'OK' if ok else 'FAIL'} {time.time() - t0:.1f}s\n{buf.getvalue()}")


if "_wc_job_handle" in globals():
    unreal.unregister_slate_post_tick_callback(_wc_job_handle)
_wc_job_handle = unreal.register_slate_post_tick_callback(_wc_job_tick)
print("WCCHECK watcher on", _WC_D)
