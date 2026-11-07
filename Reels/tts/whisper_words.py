"""
Word timings for voiced lines (runs in its own venv, see make_reel.py).

    python whisper_words.py out.json a.wav b.wav ...

out.json: {"a.wav": [[start, end, "word"], ...], ...}
"""
import json
import sys

from faster_whisper import WhisperModel

model = WhisperModel("small.en", device="cpu", compute_type="int8")
result = {}
for path in sys.argv[2:]:
    segments, _ = model.transcribe(path, word_timestamps=True, language="en", beam_size=5)
    result[path] = [[w.start, w.end, w.word.strip()] for s in segments for w in s.words]
json.dump(result, open(sys.argv[1], "w", encoding="utf-8"), indent=1)
