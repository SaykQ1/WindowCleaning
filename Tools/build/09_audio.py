"""Sound effects into the project (Tools/audio/make_sfx.py -> Tools/audio/out/*.wav, synthesised, ours / CC0).

Imports every WAV into /Game/WindowCleaning/Audio, marks the loops, and makes SA_World (distance falloff for sounds
that sit in the world, like the gondola motor). Who plays what:
  BP_Gondola (04_state_hud.py)  MotorAudio loop while the lift moves (pitch with speed), S_GondolaStop when it stops
  WBP_HUD   (08_goal_hud.py)    S_Scrub while you scrub, S_ZoneClear / S_Find with the note card, S_WindGust when a
                                gust starts, S_Locked with the "gondola is locked" notice, S_RopeCreak when the
                                rope lands or swings fast, S_Buy when a purchase goes through, M_High above the clouds
  Tools/ui/ui_step2.py          S_UIClick as the pressed sound of every styled button
Music (Tools/audio/make_music.py -> Saved/music/*.flac, ACE-Step) is converted to WAV with ffmpeg and imported to
/Game/WindowCleaning/Audio/Music when the files are there: M_Theme (once at the start), M_Work (loop), M_High (loop,
above the clouds), M_Opening
(the Grand Opening). WBP_HUD plays them (08_goal_hud.py UpdateSounds).
Run this before 04_state_hud and 08_goal_hud (they skip the sound parts when the assets are missing).
"""
import os
import unreal
WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")
EAL = unreal.EditorAssetLibrary
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")
AD = "/Game/WindowCleaning/Audio"
SRC = WC_ROOT + "/Tools/audio/out"
LOOPS = {"S_Scrub", "S_GondolaMotor"}
tasks = []
for fn in sorted(os.listdir(SRC)):
    if fn.endswith(".wav"):
        t = unreal.AssetImportTask()
        for k, v in {"filename": os.path.join(SRC, fn), "destination_path": AD, "automated": True,
                     "replace_existing": True, "save": False}.items():
            t.set_editor_property(k, v)
        tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for fn in sorted(os.listdir(SRC)):
    if fn.endswith(".wav"):
        n = fn[:-4]
        w = unreal.load_asset(f"{AD}/{n}")
        w.set_editor_property("looping", n in LOOPS)
        EAL.save_asset(f"{AD}/{n}")
        print("sound", n, round(w.get_editor_property("duration"), 2), "loop" if n in LOOPS else "")
if not EAL.does_asset_exist(f"{AD}/SA_World"):
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("SA_World", AD, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
sa = unreal.load_asset(f"{AD}/SA_World")
st = sa.get_editor_property("attenuation")
st.set_editor_property("attenuation_shape", unreal.AttenuationShape.SPHERE)
st.set_editor_property("attenuation_shape_extents", unreal.Vector(1500.0, 0.0, 0.0))   # full volume within 15 m
st.set_editor_property("falloff_distance", 6000.0)                                     # silent 75 m away
sa.set_editor_property("attenuation", st)
EAL.save_asset(f"{AD}/SA_World")
print("attenuation SA_World 15 m .. 75 m")

# ------------------------------------------------------------------ music (optional: only when it has been generated)
import shutil, subprocess, wave
MSRC = WC_ROOT + "/Saved/music"
MD = AD + "/Music"
MUSIC_LUFS = -17.0                                   # every track at the same loudness (WBP_HUD sets the mix)
SHELF = {"M_Theme": -4, "M_Opening": -2}            # dB above 6 kHz
ffmpeg = shutil.which("ffmpeg")
if os.path.isdir(MSRC) and ffmpeg:
    tasks = []
    for fn in sorted(os.listdir(MSRC)):
        if fn.endswith(".flac"):
            wav = os.path.join(MSRC, fn[:-5] + ".wav")
            # ACE-Step leaves ~5 s of silence at the end, which is heard as a gap when M_Work loops and before M_Work
            # takes over from M_Theme: cut it, then fade in 30 ms / out 1.5 s so the loop seam has no click.
            tmp = wav[:-4] + "_trim.wav"
            # -nostdin + own hidden console: from inside the editor, ffmpeg otherwise sometimes exits with
            # 0xC000013A (console Ctrl+C / close event) half-way through a file
            quiet = dict(check=True, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            subprocess.run([ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-i", os.path.join(MSRC, fn),
                            "-af", "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                            "-ar", "44100", "-ac", "2", tmp], **quiet)
            with wave.open(tmp) as wf:
                dur = wf.getnframes() / wf.getframerate()
            # 2026-12-21 measurements (ebur128): the tracks ranged -13.9 .. -16.4 LUFS, so the music got louder or
            # softer at every hand-over -> each track is now gained to MUSIC_LUFS (plain gain, no compression).
            # M_Theme had 26 % of its energy above 6 kHz (bright, hissy for a calm game) -> gentle high shelf.
            # Loops restarted at full level right after the 1.5 s fade-out (M_High: -46 -> -17 dB in one step)
            # -> loops fade in over 2 s, so each lap swells back in.
            meas = subprocess.run([ffmpeg, "-nostdin", "-hide_banner", "-i", tmp, "-af", "ebur128", "-f", "null", "-"],
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stderr
            lufs = float(meas.rsplit("Integrated loudness:", 1)[1].split("I:", 1)[1].split("LUFS", 1)[0])
            name = fn[:-5]
            fin = 2.0 if name in ("M_Work", "M_High") else 0.03
            chain = [f"volume={MUSIC_LUFS - lufs:.2f}dB"] + ([f"treble=g={SHELF[name]}:f=6000"] if name in SHELF else [])
            chain += [f"afade=t=in:d={fin}", f"afade=t=out:st={dur - 1.5:.3f}:d=1.5", "alimiter=limit=0.89:level=false"]
            subprocess.run([ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-i", tmp, "-af", ",".join(chain), wav], **quiet)
            print("music", name, f"{lufs:.1f} LUFS -> {MUSIC_LUFS}", chain[1:-3])
            os.remove(tmp)
            t = unreal.AssetImportTask()
            for k, v in {"filename": wav, "destination_path": MD, "automated": True, "replace_existing": True, "save": False}.items():
                t.set_editor_property(k, v)
            tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        n = os.path.basename(t.get_editor_property("filename"))[:-4]
        w = unreal.load_asset(f"{MD}/{n}")
        w.set_editor_property("looping", n in ("M_Work", "M_High"))
        EAL.save_asset(f"{MD}/{n}")
        print("music", n, round(w.get_editor_property("duration"), 1), "s", "loop" if n in ("M_Work", "M_High") else "")
else:
    print("music: none yet (run Tools/audio/make_music.py)" if ffmpeg else "music: ffmpeg not found")
