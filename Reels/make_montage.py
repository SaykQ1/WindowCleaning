"""
Cuts a vertical montage with no voice: clips changing on the beat with a short crossfade, a yellow sticker (a small
tag, like the hour) and a big joke caption on each, fading in tilted one way then the other, and a call-to-action
card at the end that crossfades back into the reel's first frame (the cut lengths add up to whole bars, so a looping
track loops with it). The whole reel is one filter graph, so no frame of one cut leaks into the next. The captions
use Luckiest Guy (fonts/, Apache 2.0).

    python make_montage.py reels/04_jam_timeline.json

Spec (paths relative to this folder):
{
  "name": "04_jam_timeline",
  "versions": [                                # one video each: out/final/<name><suffix>.mp4
    {"suffix": "_music", "bpm": 100, "music": "music/theme.wav", "volume": 0.8},
    {"suffix": "_silent", "bpm": 120}          # no sound: add a trending track in the Instagram app
  ],
  "cuts": [ {"clip": "out/a.mp4", "from": 0.0, "beats": 2, "tag": "hour 2", "text": "made a blob. he's perfect"},
            {"black": true, "beats": 2, "tag": "hour 0", "text": "..."},
            {"clip": "out/b.mp4", "from": 1.0, "beats": 2, "speed": 0.5, "text": "slow motion"} ],
  "endCard": {"clip": "out/a.mp4", "from": 0.0, "beats": 8, "title": "GooGoo", "lines": ["...", "leoinix.itch.io/googoo"]},
  "headline": "one line at the top for the whole reel (no fades, so the loop has no seam)",
  "font": "Creepster", "tagColour": "&H00008CFF", "grade": "optional ffmpeg filters over the whole picture"
}
"""
import json
import sys
from pathlib import Path

from make_reel import FFMPEG, FPS, HERE, H, W, ass_escape, ass_time, run

FONT = "Luckiest Guy"
FONTS = HERE / "fonts"
FADE = 0.3  # seconds each crossfade takes; it starts on the beat
YELLOW, BLACK, WHITE, GOLD = "&H0000D7FF", "&H00000000", "&H00FFFFFF", "&H0000C8FF"


def eerie_captions(cuts, end_card, beat, total, style):
    """
    The "eerie" text style: no stickers, a few pale words that drift in out of a blur, letters slowly spreading, with
    a coloured glow under them (a blurred copy) and a candle-like flicker now and then.
    """
    font = style.get("font", FONT)
    glow = style.get("glowColour", "&H00C00080")   # purple
    title_glow = style.get("titleGlow", "&H00008CFF")  # orange
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Eerie,{font},104,&H00F0E8F4,{WHITE},{BLACK},{BLACK},0,0,0,0,100,100,2,0,1,2,0,5,90,90,0,1
Style: EerieTitle,{font},190,&H00D0F0FF,{WHITE},{BLACK},{BLACK},0,0,0,0,100,100,6,0,1,3,0,5,40,40,0,1
Style: EerieSmall,{font},64,&H00F0E8F4,{WHITE},{BLACK},{BLACK},0,0,0,0,100,100,2,0,1,2,0,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def words(start, end, style_name, text, y, colour, size_spread=4):
        """A glowing pair of lines: the blurred colour underneath, the pale text on top, both flickering."""
        length = int((end - start) * 1000)
        flicker = (rf"\t({int(length * 0.55)},{int(length * 0.55) + 50},\alpha&H90&)"
                   rf"\t({int(length * 0.55) + 50},{int(length * 0.55) + 110},\alpha&H00&)")
        drift = rf"\pos({W // 2},{int(H * y)})\fad(600,{int(FADE * 1000)})\fsp0\t(0,{length},\fsp{size_spread})"
        text = ass_escape(text)
        return [
            f"Dialogue: 1,{ass_time(start)},{ass_time(end)},{style_name},,0,0,0,,"
            rf"{{{drift}\1a&HFF&\bord14\3c{colour}\blur16{flicker}}}{text}",
            f"Dialogue: 2,{ass_time(start)},{ass_time(end)},{style_name},,0,0,0,,"
            rf"{{{drift}\blur9\t(0,700,\blur1){flicker}}}{text}",
        ]

    lines, t = [], 0.0
    for cut in cuts:
        end = t + cut["beats"] * beat
        if cut.get("text"):
            lines += words(t + 0.15, end, "Eerie", cut["text"].upper(), 0.2, glow)
        t = end
    if end_card:
        lines += words(t, total, "EerieTitle", end_card["title"], 0.16, title_glow, 10)
        subs = end_card.get("lines", [])
        for k, sub in enumerate(subs):
            link = k == len(subs) - 1 and "." in sub
            lines += words(t + beat * (k + 1), total, "EerieSmall", sub if link else sub.upper(),
                           0.25 + 0.05 * k, title_glow if link else glow, 2)
    return head + "\n".join(lines) + "\n"


def captions(cuts, end_card, beat, total, style):
    """style: the spec's optional "font", "tagColour" (the sticker), "jokeColour" and "titleColour" (ASS &HBBGGRR);
    "textStyle": "eerie" for eerie_captions instead."""
    if style.get("textStyle") == "eerie":
        return eerie_captions(cuts, end_card, beat, total, style)
    font = style.get("font", FONT)
    tag, joke, title = style.get("tagColour", YELLOW), style.get("jokeColour", WHITE), style.get("titleColour", GOLD)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Tag,{font},64,{BLACK},{WHITE},{tag},{BLACK},0,0,0,0,100,100,2,0,3,16,0,5,40,40,0,1
Style: Joke,{font},96,{joke},{WHITE},{BLACK},&H80000000,0,0,0,0,100,100,1,0,1,8,6,5,80,80,0,1
Style: Big,{font},200,{title},{WHITE},{BLACK},&H80000000,0,0,0,0,100,100,4,0,1,10,8,5,40,40,0,1
Style: Head,{font},78,{joke},{WHITE},{BLACK},&H80000000,0,0,0,0,100,100,1,0,1,7,5,8,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def pop(tilt, delay=0, out=150):
        # Fades in a little small and grows to size, tilted; fades out before the next cut.
        return rf"\frz{tilt}\fscx90\fscy90\fad({180 + delay},{out})\t({delay},{delay + 250},\fscx100\fscy100)"

    lines, t = [], 0.0
    if style.get("headline"):
        # One line across the whole reel, never fading, so the loop has no seam in it.
        lines.append(f"Dialogue: 4,{ass_time(0)},{ass_time(total)},Head,,0,0,{int(H * 0.09)},,"
                     f"{ass_escape(style['headline'])}")
    for k, cut in enumerate(cuts):
        end = t + cut["beats"] * beat
        tilt = 5 if k % 2 == 0 else -5
        if cut.get("tag"):
            lines.append(f"Dialogue: 2,{ass_time(t)},{ass_time(end)},Tag,,0,0,0,,"
                         rf"{{\pos({W // 2},{int(H * 0.11)}){pop(-tilt / 2)}}}{ass_escape(cut['tag']).upper()}")
        if cut.get("text"):
            lines.append(f"Dialogue: 1,{ass_time(t)},{ass_time(end)},Joke,,0,0,0,,"
                         rf"{{\pos({W // 2},{int(H * 0.2)}){pop(tilt, 40)}}}{ass_escape(cut['text']).upper()}")
        t = end
    if end_card:
        lines.append(f"Dialogue: 3,{ass_time(t)},{ass_time(total)},Big,,0,0,0,,"
                     rf"{{\pos({W // 2},{int(H * end_card.get('titleY', 0.14))})\fs{end_card.get('titleSize', 200)}"
                     rf"{pop(-4, out=int(FADE * 1000))}}}{ass_escape(end_card['title'])}")
        subs = end_card.get("lines", [])
        for k, sub in enumerate(subs):
            link = k == len(subs) - 1 and "." in sub
            text = ass_escape(sub) if link else ass_escape(sub).upper()
            # Each line lands on the next beat, as a sticker tilted the other way from the last.
            lines.append(f"Dialogue: 3,{ass_time(t + beat * (k + 1))},{ass_time(total)},Tag,,0,0,0,,"
                         rf"{{\pos({W // 2},{int(H * (0.25 + 0.065 * k))}){pop(3 if k % 2 else -3, out=int(FADE * 1000))}}}{text}")
    return head + "\n".join(lines) + "\n"


def cut_part(cut, length, part, start=None):
    """One cut: its clip (sped or slowed by speed) from start (default its from), or black."""
    if cut.get("black"):
        run(FFMPEG, "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}:d={length:.3f}",
            "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", part)
        return
    speed = cut.get("speed", 1.0)
    vf = f"setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
    if cut.get("vf"):
        vf += "," + cut["vf"]
    start = cut.get("from", 0.0) if start is None else start
    run(FFMPEG, "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{length * speed:.3f}",
        "-i", HERE / cut["clip"], "-vf", vf, "-t", f"{length:.3f}", "-an", "-c:v", "libx264", "-crf", "14",
        "-preset", "fast", "-pix_fmt", "yuv420p", part)


def make(spec, version):
    name = spec["name"] + version.get("suffix", "")
    work = HERE / "out" / "work" / name
    work.mkdir(parents=True, exist_ok=True)
    final = HERE / "out" / "final" / f"{name}.mp4"
    beat = 60.0 / version["bpm"]
    cuts = list(spec["cuts"])
    end_card = spec.get("endCard")
    if end_card:
        cuts.append(end_card)
    beats = sum(c["beats"] for c in cuts)
    if beats % 4:
        print(f"warning: {beats} beats is not whole bars; the loop will drift against the music")
    total = beats * beat

    # Every cut but the card runs FADE longer, under the crossfade into the next one. The card crossfades into the
    # first FADE seconds of the first cut, and the reel itself opens where that ends, so its last frame is its first.
    lengths = [c["beats"] * beat for c in cuts]
    parts = []
    for k, cut in enumerate(cuts):
        part = work / f"cut{k:02d}.mp4"
        last = k == len(cuts) - 1
        start = cut.get("from", 0.0) + (FADE * cut.get("speed", 1.0) if k == 0 else 0.0)
        cut_part(cut, lengths[k] + (0.0 if last else FADE), part, start)
        parts.append(part)
    wrap = work / "wrap.mp4"
    cut_part(cuts[0], FADE, wrap)
    parts.append(wrap)

    chain, label, at = [], "[0:v]", 0.0
    for k in range(1, len(parts)):
        at += lengths[k - 1] - (FADE if k == len(parts) - 1 else 0.0)
        chain.append(f"{label}[{k}:v]xfade=transition=fade:duration={FADE}:offset={at:.3f}[x{k}]")
        label = f"[x{k}]"
    picture = work / "picture.mp4"
    inputs = [a for p in parts for a in ("-i", p)]
    run(FFMPEG, "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(chain), "-map", label,
        "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", picture)

    ass = work / "captions.ass"
    ass.write_text(captions(spec["cuts"], end_card, beat, total, spec), encoding="utf-8")
    subs = f"subtitles='{ass.as_posix().replace(':', chr(92) + ':')}':fontsdir='{FONTS.as_posix().replace(':', chr(92) + ':')}'"
    # An optional colour grade over the whole picture (under the captions), e.g. a holiday look.
    if spec.get("grade"):
        subs = spec["grade"] + "," + subs
    args = ["-i", picture]
    if version.get("music"):
        args += ["-ss", f"{version.get('musicFrom', 0.0):.3f}", "-stream_loop", "-1", "-i", HERE / version["music"],
                 "-filter_complex", f"[0:v]{subs}[v];[1:a]volume={version.get('volume', 0.8)},"
                                    f"atrim=0:{total:.3f},alimiter=limit=0.89:level=disabled[a]",
                 "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        args += ["-vf", subs, "-an"]
    run(FFMPEG, "-loglevel", "error", "-y", *args, "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", "17",
        "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", final)
    print(f"{final}  ({total:.1f} s, {beats} beats at {version['bpm']} bpm)")


def main(spec_path):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    for version in spec.get("versions", [{"bpm": 120}]):
        make(spec, version)


if __name__ == "__main__":
    main(sys.argv[1])
