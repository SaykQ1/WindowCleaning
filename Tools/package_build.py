"""Package the Windows game and zip it (one command, no editor needed).

  python Tools/package_build.py <engine folder> <output .zip> [--shipping]
  e.g. python Tools/package_build.py <UE_5.8 folder>/Engine <any folder>/TeamName_Build.zip

Compiles the game target, cooks the maps of ProjectPackagingSettings, stages to Saved/StagedBuilds/Windows, then zips
that folder. Log: Saved/Logs/package_build.log, last line PACKAGE_OK or PACKAGE_FAILED. Close the editor first if the PC
is short of memory. Config/UserEngine.ini (EOS secret) must never reach a player: the script stops if it is staged.
"""
import os, shutil, subprocess, sys, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(args) != 2:
    sys.exit(__doc__)
engine, out_zip = os.path.abspath(args[0]), os.path.abspath(args[1])
config = "Shipping" if "--shipping" in sys.argv else "Development"
uat = os.path.join(engine, "Build", "BatchFiles", "RunUAT.bat")
staged = os.path.join(ROOT, "Saved", "StagedBuilds", "Windows")
log_path = os.path.join(ROOT, "Saved", "Logs", "package_build.log")
os.makedirs(os.path.dirname(log_path), exist_ok=True)
log = open(log_path, "w", encoding="utf-8", errors="replace")


def say(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True); log.write(line + "\n"); log.flush()


def fail(why):
    say(why); say("PACKAGE_FAILED"); sys.exit(1)


if not os.path.exists(uat):
    fail("no RunUAT.bat under " + engine)
cmd = [uat, "BuildCookRun", "-project=" + os.path.join(ROOT, "WindowCleaning.uproject"), "-target=WindowCleaning", "-platform=Win64",
       "-clientconfig=" + config, "-noP4", "-utf8output", "-unattended", "-installed", "-nocompileeditor", "-skipbuildeditor",
       "-nocompile", "-nocompileuat", "-build", "-cook", "-stage", "-pak", "-iostore", "-compressed", "-package", "-prereqs", "-nodebuginfo"]
say("packaging", config)
shutil.rmtree(os.path.join(staged, "WindowCleaning", "Saved"), ignore_errors=True)
p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                     text=True, encoding="utf-8", errors="replace")
for line in p.stdout:
    print(line, end="", flush=True); log.write(line); log.flush()
if p.wait() != 0:
    fail(f"RunUAT exit code {p.returncode}")

own = os.path.join(staged, "WindowCleaning", "Saved")            # written by a test run started from the staged folder
files = [os.path.join(d, f) for d, _, fs in os.walk(staged) for f in fs
         if not d.startswith(own) and not f.endswith(".pdb") and not f.startswith("Manifest_")]
if not files:
    fail("nothing staged in " + staged)
if any(os.path.basename(f).lower() == "userengine.ini" for f in files):
    fail("Config/UserEngine.ini was staged: do not share this build")
os.makedirs(os.path.dirname(out_zip), exist_ok=True)
top = os.path.splitext(os.path.basename(out_zip))[0]             # unzips into one folder
with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
    for f in files:
        z.write(f, os.path.join(top, os.path.relpath(f, staged)))
bad = zipfile.ZipFile(out_zip).testzip()
if bad:
    fail("zip test failed at " + bad)
say("zip", len(files), "files", round(os.path.getsize(out_zip) / 2**20), "MB")
say("PACKAGE_OK")
