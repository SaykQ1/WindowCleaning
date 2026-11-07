"""
Cuts one take into a seamless short loop: the picture runs from `from` to `to`, and its last `blend` seconds fade
into the frames just before `from` again, so the last frame leads straight into the first. Over it, big popping
words timed to what happens (Luckiest Guy, fonts/), a small line under each, and a quiet footer with the itch link.

    python make_loop.py reels/07_moves.json

Find `from`/`to` by filming the shot so the player ends where it began, then picking the pair of frames that look
most alike (start early, end late). Spec (paths relative to this folder):
{
  "name": "07_moves",
  "clip": "out/r7_mech.mp4", "from": 0.25, "to": 6.3, "blend": 0.15,
  "versions": [{"suffix": "_music", "music": "music/theme.wav", "volume": 0.9},
               {"suffix": "_silent"}],
  "words": [{"at": 0.0, "until": 0.8, "text": "JUMP", "sub": "..."}],   # seconds into the loop
  "footer": ["GooGoo", "leoinix.itch.io/googoo"]
}
"""
import json
import sys

from make_reel import FFMPEG, HERE, H, W, ass_escape, ass_time, run

FONTS = HERE / "fonts"
YELLOW, BLACK, WHITE = "&H0000D7FF", "&H00000000", "&H00FFFFFF"


def captions(spec):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Luckiest Guy,190,{YELLOW},{WHITE},{BLACK},&H80000000,0,0,0,0,100,100,4,0,1,12,6,5,40,40,0,1
Style: Sub,Luckiest Guy,70,{WHITE},{WHITE},{BLACK},&H80000000,0,0,0,0,100,100,2,0,1,7,4,5,60,60,0,1
Style: Foot,Luckiest Guy,62,{WHITE},{WHITE},{BLACK},&H80000000,0,0,0,0,100,100,2,0,1,6,3,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    total = spec["to"] - spec["from"]
    lines = []
    for i, w in enumerate(spec["words"]):
        start, end = w["at"], min(w["until"], total)
        tilt = -4 if i % 2 == 0 else 4
        pop = rf"\pos({W // 2},{int(H * 0.2)})\frz{tilt}\fscx40\fscy40\t(0,110,\fscx115\fscy115)\t(110,200,\fscx100\fscy100)\fad(0,120)"
        lines.append(f"Dialogue: 2,{ass_time(start)},{ass_time(end)},Word,,0,0,0,,{{{pop}}}{ass_escape(w['text'])}")
        if w.get("sub"):
            sub = rf"\pos({W // 2},{int(H * 0.2) + 150})\fad(150,120)"
            lines.append(f"Dialogue: 2,{ass_time(start + 0.08)},{ass_time(end)},Sub,,0,0,0,,{{{sub}}}{ass_escape(w['sub'])}")
    footer = spec.get("footer", [])
    for k, text in enumerate(footer):
        y = int(H * 0.86) + k * 80
        lines.append(f"Dialogue: 1,{ass_time(0)},{ass_time(total)},Foot,,0,0,0,,{{\\pos({W // 2},{y})}}{ass_escape(text)}")
    return head + "\n".join(lines) + "\n"


def main(spec_path):
    spec = json.loads((HERE / spec_path).read_text(encoding="utf-8"))
    a, b, blend = spec["from"], spec["to"], spec.get("blend", 0.15)
    total = b - a
    work = HERE / "out" / "work" / spec["name"]
    work.mkdir(parents=True, exist_ok=True)
    clip = HERE / spec["clip"]

    # The body, then its tail cross-faded into the frames that come just before `from`.
    picture = work / "picture.mp4"
    k = blend - 1 / 60  # the last frame is all `head`, so it hands over exactly to the first
    graph = (f"[0:v]trim={a:.4f}:{b:.4f},setpts=PTS-STARTPTS[body];"
             f"[0:v]trim={b:.4f}:{b + blend:.4f},setpts=PTS-STARTPTS[tail];"
             f"[0:v]trim={a - blend:.4f}:{a:.4f},setpts=PTS-STARTPTS[head];"
             f"[tail][head]blend=all_expr='A*(1-min(T/{k:.4f},1))+B*min(T/{k:.4f},1)'[seam];"
             f"[body]trim=0:{total - blend:.4f}[early];[early][seam]concat=n=2:v=1[v]")
    run(FFMPEG, "-loglevel", "error", "-y", "-i", clip, "-filter_complex", graph, "-map", "[v]", "-an",
        "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", picture)

    ass = work / "captions.ass"
    ass.write_text(captions(spec), encoding="utf-8")
    esc = lambda p: p.as_posix().replace(":", "\\:")
    subs = f"subtitles='{esc(ass)}':fontsdir='{esc(FONTS)}'"
    for version in spec["versions"]:
        final = HERE / "out" / "final" / f"{spec['name']}{version.get('suffix', '')}.mp4"
        args = ["-i", picture]
        if version.get("music"):
            fade = 0.12
            args += ["-ss", f"{version.get('musicFrom', 0.0):.3f}", "-stream_loop", "-1", "-i", HERE / version["music"],
                     "-filter_complex", f"[0:v]{subs}[v];[1:a]volume={version.get('volume', 0.9)},atrim=0:{total:.3f},"
                                        f"afade=t=in:d={fade},afade=t=out:st={total - fade:.3f}:d={fade},"
                                        "alimiter=limit=0.89:level=disabled[a]",
                     "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        else:
            args += ["-vf", subs, "-an"]
        run(FFMPEG, "-loglevel", "error", "-y", *args, "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", "17",
            "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", final)
        print(f"{final}  ({total:.2f} s)")


if __name__ == "__main__":
    main(sys.argv[1])
