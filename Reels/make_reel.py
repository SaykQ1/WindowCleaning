"""
Cuts a vertical reel from a spec: AI voice-over (Chatterbox, or edge-tts), the game clips under it line by line,
word-by-word captions, the game's music ducked under the voice, and an end card.

Chatterbox and Whisper each live in their own venv (C:/Tools/chatterbox, C:/Tools/whisper; see tts/). Chatterbox gives
no word timings, so Whisper listens to each line for them, and a line it does not hear as written (a dropped or
garbled word) is voiced again with another seed.

    python make_reel.py reels/01_health.json

Spec (paths relative to this folder):
{
  "name": "01_health",                      # output: out/final/<name>.mp4
  "engine": "chatterbox", "exaggeration": 0.5, "cfg": 0.5,   # or "engine": "edge" with the three below
  "voice": "en-US-AndrewNeural", "rate": "+8%", "pitch": "+0Hz",
  "music": "music/theme.wav", "musicVolume": 0.35,
  "title": "optional text pinned at the top for the first seconds",
  "captionY": 0.76,                         # caption height (fraction of the screen from the top)
  "stings": [ {"file": "music/sting.wav", "line": 2, "volume": 0.6} ],
  "lines": [ {"text": "...", "clip": "out/a.mp4", "from": 0.0, "pad": 0.25, "vf": "optional extra ffmpeg filters"} ],
  "loop": true,                             # the end runs straight back into the start (see main)
  "endCard": {"title": "GooGoo", "lines": ["Should we bring it to Steam?", "leoinix.itch.io/googoo"],
              "say": "optional call to action, voiced over the card", "clip": "out/a.mp4", "from": 0.0, "seconds": 2.5}
}
"""
import asyncio
import difflib
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import edge_tts

HERE = Path(__file__).resolve().parent
FFMPEG = next((Path.home() / "AppData/Local/Microsoft/WinGet/Packages").glob("Gyan.FFmpeg*/*/bin/ffmpeg.exe"))
FFPROBE = FFMPEG.with_name("ffprobe.exe")
W, H, FPS = 1080, 1920, 60
FONT = "Impact"
CHATTERBOX = Path("C:/Tools/chatterbox/Scripts/python.exe")
WHISPER = Path("C:/Tools/whisper/Scripts/python.exe")


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def duration(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


async def speak(text, voice, rate, pitch, mp3):
    """Writes the line to mp3 and returns its words as (start, end, word) in seconds."""
    words = []
    com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    with open(mp3, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append((start, start + chunk["duration"] / 1e7, chunk["text"]))
    return words


def tokens(text):
    return re.findall(r"[a-z0-9']+", text.lower().replace("-", " "))


NUMBER_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                   "sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety "
                   "hundred thousand".split())


def heard_right(text, words):
    """Whether Whisper heard the line as written (numbers come back as digits or words, so both are left out)."""
    def plain(ts):
        return [w for w in ts if not w.isdigit() and w not in NUMBER_WORDS]
    want = plain(tokens(text))
    got = plain(tokens(" ".join(w for _, _, w in words)))
    return difflib.SequenceMatcher(None, want, got).ratio() >= 0.8


def voice_edge(texts, spec, work):
    voice, rate, pitch = spec.get("voice", "en-US-AndrewNeural"), spec.get("rate", "+0%"), spec.get("pitch", "+0Hz")
    out = []
    for i, text in enumerate(texts):
        mp3 = work / f"voice{i:02d}.mp3"
        for attempt in range(4):  # the service now and then sends nothing back
            try:
                out.append((mp3, asyncio.run(speak(text, voice, rate, pitch, mp3))))
                break
            except edge_tts.exceptions.NoAudioReceived:
                if attempt == 3:
                    raise
    return out


def voice_chatterbox(texts, spec, work):
    """Each line voiced once and kept (by a hash of its text and settings), re-voiced until Whisper hears it right."""
    ex, cfg, ref = spec.get("exaggeration", 0.5), spec.get("cfg", 0.5), spec.get("ref")
    cache = work.parent.parent / "voicecache"
    cache.mkdir(parents=True, exist_ok=True)
    keys = [hashlib.sha1(f"{t}|{ex}|{cfg}|{ref}".encode()).hexdigest()[:16] for t in texts]
    timings = {}
    for seed in range(4):
        todo = [(t, k) for t, k in zip(texts, keys) if k not in timings]
        if not todo:
            break
        missing = [(t, k) for t, k in todo if seed > 0 or not (cache / f"{k}.wav").exists()]
        if missing:
            jobs = work / "chatterbox_jobs.json"
            jobs.write_text(json.dumps({"ref": str(HERE / ref) if ref else None, "items": [
                {"text": t, "out": str(cache / f"{k}.wav"), "exaggeration": ex, "cfg": cfg, "seed": seed}
                for t, k in missing]}), encoding="utf-8")
            run(CHATTERBOX, "-I", HERE / "tts" / "chatterbox_say.py", jobs)
        heard = work / "whisper_words.json"
        run(WHISPER, "-I", HERE / "tts" / "whisper_words.py", heard, *[cache / f"{k}.wav" for _, k in todo])
        result = json.loads(heard.read_text(encoding="utf-8"))
        for t, k in todo:
            words = [tuple(w) for w in result[str(cache / f"{k}.wav")]]
            if heard_right(t, words) or seed == 3:
                if not heard_right(t, words):
                    print(f"warning: still not heard as written: {t!r} -> {' '.join(w for _, _, w in words)!r}")
                # The caption shows the line as written: on Whisper's word times when it split it the same way,
                # else spread over the time it heard speech, each word by its length.
                written = t.split()
                if len(written) == len(words):
                    words = [(s, e, w) for (s, e, _), w in zip(words, written)]
                elif words:
                    start, end = words[0][0], words[-1][1]
                    size = sum(len(w) + 1 for w in written)
                    spread, at = [], start
                    for w in written:
                        step = (end - start) * (len(w) + 1) / size
                        spread.append((at, at + step, w))
                        at += step
                    words = spread
                timings[k] = words
    return [(cache / f"{k}.wav", timings[k]) for k in keys]


def ass_time(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass_escape(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")")


def captions(groups, title, end_card, total, loop=False, caption_y=0.76):
    """Captions as ASS: up to three words at a time, the one being said in gold and popped bigger."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,7,4,5,60,60,0,1
Style: Title,{FONT},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,6,3,8,70,70,170,1
Style: Big,{FONT},190,&H0000C8FF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,4,0,1,9,5,5,40,40,0,1
Style: Sub,{FONT},74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,6,3,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    gold = r"{\c&H00C8FF&\fscx112\fscy112}"
    plain = r"{\c&HFFFFFF&\fscx100\fscy100}"
    pos = rf"{{\pos({W // 2},{int(H * caption_y)})}}"
    lines = []
    for k, g in enumerate(groups):
        last = min(g[-1][1] + 0.25, groups[k + 1][0][0]) if k + 1 < len(groups) else g[-1][1] + 0.25
        for i, (s, e, _) in enumerate(g):
            end = g[i + 1][0] if i + 1 < len(g) else last
            text = " ".join((gold if j == i else plain) + ass_escape(w).upper() for j, (_, _, w) in enumerate(g))
            pop = r"{\t(0,80,\fscx104\fscy104)}" if i == 0 else ""
            lines.append(f"Dialogue: 1,{ass_time(s)},{ass_time(end)},Cap,,0,0,0,,{pos}{pop}{text}")
    if title:
        lines.append(f"Dialogue: 0,{ass_time(0)},{ass_time(title['seconds'])},Title,,0,0,0,,"
                     rf"{{\fad(150,250)}}{ass_escape(title['text']).upper()}")
    if end_card:
        s = total - end_card["seconds"]
        # Looping, the card sits over live play at the top, out of the action's way; otherwise mid-screen on a dimmed frame.
        top, gap = (0.17, 0.27) if loop else (0.44, 0.53)
        lines.append(f"Dialogue: 2,{ass_time(s)},{ass_time(total)},Big,,0,0,0,,"
                     rf"{{\pos({W // 2},{int(H * end_card.get('titleY', top))})\fs{end_card.get('titleSize', 190)}"
                     rf"\fad(200,0)\t(0,250,\fscx108\fscy108)\t(250,400,\fscx100\fscy100)}}{ass_escape(end_card['title'])}")
        subs = end_card.get("lines") or [end_card.get("sub", "")]
        for k, sub in enumerate(subs):
            # The last line is the link: kept as written (lower case) and in gold.
            link = k == len(subs) - 1 and "." in sub
            text = ass_escape(sub) if link else ass_escape(sub).upper()
            colour = r"\c&H00C8FF&" if link else ""
            lines.append(f"Dialogue: 2,{ass_time(s + 0.35 + 0.25 * k)},{ass_time(total)},Sub,,0,0,0,,"
                         rf"{{\pos({W // 2},{int(H * (gap + 0.055 * k))})\fad(200,0){colour}}}{text}")
    return head + "\n".join(lines) + "\n"


def group_words(words, offset, size=3):
    """Splits a line's words into groups of `size`, breaking early after punctuation."""
    groups, cur = [], []
    for s, e, w in words:
        cur.append((s + offset, e + offset, w))
        if len(cur) >= size or w[-1:] in ",.?!:;":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def main(spec_path):
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    name = spec["name"]
    work = HERE / "out" / "work" / name
    work.mkdir(parents=True, exist_ok=True)
    final = HERE / "out" / "final" / f"{name}.mp4"
    final.parent.mkdir(parents=True, exist_ok=True)

    loop = spec.get("loop", True)
    end_card = spec.get("endCard")
    texts = [line["text"] for line in spec["lines"]]
    if end_card and end_card.get("say"):
        texts.append(end_card["say"])
    voiced = (voice_chatterbox if spec.get("engine", "chatterbox") == "chatterbox" else voice_edge)(texts, spec, work)

    t = 0.0
    segments, voice_parts, groups, starts = [], [], [], []
    for i, line in enumerate(spec["lines"]):
        mp3, words = voiced[i]
        length = duration(mp3) + line.get("pad", 0.2)
        if "seconds" in line:
            length = max(length, line["seconds"])
        segments.append((HERE / line["clip"], line.get("from", 0.0), length, line.get("speed", 1.0), line.get("vf")))
        starts.append(t)
        voice_parts.append((mp3, t))
        groups += group_words(words, t, line.get("words", 3))
        t += length

    if end_card:
        if end_card.get("say"):
            mp3, cta_words = voiced[-1]
            voice_parts.append((mp3, t + 0.2))
            # Looping, the call runs straight on into the hook, so it gets no tail of its own.
            end_card["seconds"] = max(end_card.get("seconds", 2.5), duration(mp3) + (0.35 if loop else 1.2))
            if loop:
                groups += group_words(cta_words, t + 0.2)
        clip, start = HERE / end_card.get("clip", spec["lines"][0]["clip"]), end_card.get("from", 0.0)
        if loop:
            # The picture before the first line's: its last frame is the one the reel opens on.
            first = spec["lines"][0]
            clip, start = HERE / first["clip"], first.get("from", 0.0) - end_card["seconds"]
            if start < 0:
                print(f"warning: the first line's clip starts {first.get('from', 0.0)} s in; it needs "
                      f"{end_card['seconds']:.1f} s before it for a seamless loop")
                start = 0.0
        segments.append((clip, start, end_card["seconds"], 1.0, end_card.get("vf")))
        t += end_card["seconds"]
    total = t

    # Picture: each segment cut from its clip (slowed or sped by `speed`), then joined.
    parts = []
    for k, (clip, start, length, speed, extra) in enumerate(segments):
        part = work / f"seg{k:02d}.mp4"
        src_len = length * speed
        vf = f"setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
        if end_card and k == len(segments) - 1 and not loop:
            vf += ",eq=brightness=-0.18:saturation=0.8,boxblur=6:1"
        if extra:
            vf += "," + extra.replace("{len}", f"{length:.3f}").replace("{tail}", f"{max(length - 0.5, 0):.3f}")
        run(FFMPEG, "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{src_len:.3f}", "-i", clip,
            "-vf", vf, "-t", f"{length:.3f}", "-an", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
            "-pix_fmt", "yuv420p", part)
        parts.append(part)
    concat = work / "parts.txt"
    concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    picture = work / "picture.mp4"
    run(FFMPEG, "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", concat, "-c", "copy", picture)

    ass = work / "captions.ass"
    title = spec.get("title")
    if isinstance(title, str):
        title = {"text": title, "seconds": 2.5}
    ass.write_text(captions(groups, title, end_card, total, loop, spec.get("captionY", 0.76)), encoding="utf-8")

    # Sound: voice lines placed at their times; the music looped under them, ducked while the voice speaks.
    inputs = ["-i", picture]
    for mp3, _ in voice_parts:
        inputs += ["-i", mp3]
    music = spec.get("music")
    if music:
        inputs += ["-stream_loop", "-1", "-i", HERE / music]
    blend = 1.5  # looping: seconds of music past the end, laid over the start so the seam has no jump
    stings = spec.get("stings", [])
    for sting in stings:
        inputs += ["-i", HERE / sting["file"]]
    n = len(voice_parts)
    chains = [f"[{k + 1}:a]adelay={int(at * 1000)}|{int(at * 1000)},aresample=48000[v{k}]" for k, (_, at) in enumerate(voice_parts)]
    chains.append("".join(f"[v{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0,volume=1.6,apad[voice]")
    if music:
        vol = spec.get("musicVolume", 0.35)
        chains.append("[voice]asplit[voiceout][key]")
        if loop:
            chains.append(f"[{n + 1}:a]aresample=48000,volume={vol},atrim=0:{total + blend:.3f},asplit[mbody][mtail]")
            chains.append(f"[mbody]atrim=0:{total:.3f},afade=t=in:d={blend}[mhead]")
            chains.append(f"[mtail]atrim={total:.3f}:{total + blend:.3f},asetpts=PTS-STARTPTS,afade=t=out:d={blend}[mover]")
            chains.append("[mhead][mover]amix=inputs=2:normalize=0[mus]")
        else:
            chains.append(f"[{n + 1}:a]aresample=48000,volume={vol}[mus]")
        if stings:
            first = n + 2
            for j, sting in enumerate(stings):
                at = int(starts[sting["line"]] * 1000)
                chains.append(f"[{first + j}:a]aresample=48000,volume={sting.get('volume', 0.6)},adelay={at}|{at},apad[st{j}]")
            chains.append("[mus]" + "".join(f"[st{j}]" for j in range(len(stings)))
                          + f"amix=inputs={len(stings) + 1}:normalize=0:duration=first[musall]")
            chains.append("[musall][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck]")
        else:
            chains.append("[mus][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck]")
        fade = "" if loop else f",afade=t=out:st={max(total - 1.0, 0):.3f}:d=1"
        chains.append(f"[voiceout][duck]amix=inputs=2:normalize=0,atrim=0:{total:.3f}{fade},alimiter=limit=0.89:level=disabled[aout]")
    else:
        chains.append(f"[voice]atrim=0:{total:.3f}[aout]")
    ass_arg = ass.as_posix().replace(":", r"\:")
    chains.append(f"[0:v]subtitles='{ass_arg}'[vout]")
    run(FFMPEG, "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(chains),
        "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
        "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final)
    print(f"{final}  ({total:.1f} s)")


if __name__ == "__main__":
    main(sys.argv[1])
