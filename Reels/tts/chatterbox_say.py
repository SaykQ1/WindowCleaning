"""
Voices lines with Chatterbox (runs in its own venv, see make_reel.py). One model load for the whole batch.

    python chatterbox_say.py jobs.json

jobs.json: {"ref": null | "voice.wav", "items": [{"text": "...", "out": "a.wav", "exaggeration": 0.5, "cfg": 0.5, "seed": 0}]}
"""
import json
import sys

import torch
import torchaudio
from chatterbox.tts import ChatterboxTTS

jobs = json.load(open(sys.argv[1], encoding="utf-8"))
model = ChatterboxTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
for item in jobs["items"]:
    torch.manual_seed(item.get("seed", 0))
    wav = model.generate(item["text"], audio_prompt_path=jobs.get("ref"),
                         exaggeration=item.get("exaggeration", 0.5), cfg_weight=item.get("cfg", 0.5))
    torchaudio.save(item["out"], wav, model.sr)
    print("wrote", item["out"], flush=True)
