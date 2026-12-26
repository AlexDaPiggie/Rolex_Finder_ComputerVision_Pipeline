"""Word times of voice recordings: python listen.py 0 1 3  ->  ../voice/timing/sceneN.json"""
import json
import subprocess
import sys
from pathlib import Path

import whisper

V = Path(__file__).resolve().parent.parent / "voice"
m = whisper.load_model("small.en")
hint = "Rolex Finder, Grounding DINO, EfficientNet, CLIP, SigLIP2, Submariner, Daytona, Panda dial, 126500LN, GPU."
lengths = json.loads((V / "timing/lengths.json").read_text())
for n in map(int, sys.argv[1:]):
    f = V / f"scene{n}.m4a"
    r = m.transcribe(str(f), word_timestamps=True, initial_prompt=hint, fp16=False, condition_on_previous_text=False)
    w = [[x["word"].strip(), round(float(x["start"]), 2), round(float(x["end"]), 2)] for s in r["segments"] for x in s["words"]]
    (V / f"timing/scene{n}.json").write_text(json.dumps(w))
    lengths[n] = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))
    print(n, lengths[n], " ".join(f"{t}[{a}]" for t, a, b in w), flush=True)
(V / "timing/lengths.json").write_text(json.dumps(lengths))
