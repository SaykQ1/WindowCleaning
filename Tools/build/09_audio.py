"""Sound effects into the project (Tools/audio/make_sfx.py -> Tools/audio/out/*.wav, synthesised, ours / CC0).

Imports every WAV into /Game/WindowCleaning/Audio, marks the loops, and makes SA_World (distance falloff for sounds
that sit in the world, like the gondola motor). Who plays what:
  BP_Gondola (04_state_hud.py)  MotorAudio loop while the lift moves (pitch with speed), S_GondolaStop when it stops
  WBP_HUD   (08_goal_hud.py)    S_Scrub while you scrub, S_ZoneClear / S_Find with the note card, S_WindGust when a
                                gust starts, S_Locked with the "gondola is locked" notice
Music (Tools/audio/make_music.py -> Saved/music/*.flac, ACE-Step) is converted to WAV with ffmpeg and imported to
/Game/WindowCleaning/Audio/Music when the files are there: M_Theme (once at the start), M_Work (loop), M_Opening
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
import shutil, subprocess
MSRC = WC_ROOT + "/Saved/music"
MD = AD + "/Music"
ffmpeg = shutil.which("ffmpeg")
if os.path.isdir(MSRC) and ffmpeg:
    tasks = []
    for fn in sorted(os.listdir(MSRC)):
        if fn.endswith(".flac"):
            wav = os.path.join(MSRC, fn[:-5] + ".wav")
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", os.path.join(MSRC, fn), "-ar", "44100", "-ac", "2", wav], check=True)
            t = unreal.AssetImportTask()
            for k, v in {"filename": wav, "destination_path": MD, "automated": True, "replace_existing": True, "save": False}.items():
                t.set_editor_property(k, v)
            tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        n = os.path.basename(t.get_editor_property("filename"))[:-4]
        w = unreal.load_asset(f"{MD}/{n}")
        w.set_editor_property("looping", n == "M_Work")
        EAL.save_asset(f"{MD}/{n}")
        print("music", n, round(w.get_editor_property("duration"), 1), "s", "loop" if n == "M_Work" else "")
else:
    print("music: none yet (run Tools/audio/make_music.py)" if ffmpeg else "music: ffmpeg not found")
