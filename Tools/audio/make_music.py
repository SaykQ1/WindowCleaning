"""Music for WindowCleaning, generated with ACE-Step 1.5 (MIT, runs locally; github.com/ace-step/ACE-Step-1.5).

Start the ACE-Step REST API first (it listens on http://127.0.0.1:8001), then:
    python Tools/audio/make_music.py            -> Saved/music/*.flac   (re-run safe: finished tracks are skipped)
Imported by Tools/build/09_audio.py when the files are there. The FLACs stay out of git (Saved/); the imported
SoundWave assets are the versioned copy. Instrumental only, no vocals. Seeds are fixed so a re-run gives the same
music; change a seed to get another take.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = os.environ.get("ACESTEP_API", "http://127.0.0.1:8001")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "Saved", "music")

# (name, seconds, seed, bpm, key, prompt). The language model step is skipped (use_cot_* off, metas given): with the
# editor sharing an 8 GB GPU it sat at "Generating CoT metadata" for 7+ minutes; DiT-only text2music is enough here.
TRACKS = [
    ("M_Work", 120, 4111, 88, "F major",
     "calm cheerful work music loop, soft electric piano, mellow bass, gentle brush drums, light glockenspiel, warm "
     "sunny city afternoon, relaxed, cozy, cartoon game soundtrack, 88 BPM, instrumental"),
    ("M_Theme", 90, 2207, 104, "C major",
     "playful cartoon city theme, ukulele, pizzicato strings, glockenspiel, whistled melody, light hand percussion, "
     "bouncy and warm, a little mischievous, video game title music, 104 BPM, instrumental"),
    ("M_High", 120, 7303, 80, "F major",
     "airy ambient music high above the clouds, soft synth pads, gentle felt piano, slow harp arpeggios, distant "
     "chimes, wide and spacious, calm wonder, sunny open sky, light and hopeful, cartoon game soundtrack, 80 BPM, "
     "instrumental"),
    ("M_Opening", 45, 909, 96, "D major",
     "triumphant grand opening celebration fanfare, brass section, strings, timpani, cymbals, joyful, emotional, "
     "ribbon cutting ceremony, orchestral, instrumental"),
]


def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def find(obj, key):
    """first value for key anywhere in a nested JSON answer (the API wraps results in a few layers)"""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, str) and obj[:1] in "[{":
        try:
            return find(json.loads(obj), key)
        except ValueError:
            pass
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, dur, seed, bpm, key, prompt in TRACKS:
        dst = os.path.join(OUT, name + ".flac")
        if os.path.exists(dst):
            print(name, "already there"); continue
        t0 = time.time()
        ans = post("/release_task", {"prompt": prompt, "lyrics": "[Instrumental]", "audio_duration": dur,
                                     "audio_format": "flac", "use_random_seed": False, "seed": seed, "batch_size": 1,
                                     "thinking": False, "use_cot_caption": False, "use_cot_language": False,
                                     "use_format": False, "bpm": bpm, "key_scale": key, "time_signature": "4",
                                     "inference_steps": 8})
        tid = find(ans, "task_id")
        print(name, "task", tid, flush=True)
        while True:
            time.sleep(5)
            q = post("/query_result", {"task_id_list": [tid]})
            status = find(q, "status")
            if status == 1:
                break
            if status == 2:
                print(name, "FAILED", json.dumps(q)[:600]); sys.exit(1)
            if time.time() - t0 > 3600:
                print(name, "timed out"); sys.exit(1)
        f = find(q, "file")
        url = f if f.startswith("http") else API + (f if f.startswith("/") else "/v1/audio?path=" + urllib.parse.quote(f, safe=""))
        data = urllib.request.urlopen(url, timeout=120).read()
        open(dst, "wb").write(data)
        print(name, "done", len(data) // 1024, "KB in", int(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
