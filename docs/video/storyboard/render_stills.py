"""Render the stills to stills/*.png and make one overview sheet. Usage: python render_stills.py [SceneName ...]"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
ALL = re.findall(r"^class (S\w+)\(", (HERE / "stills.py").read_text(encoding="utf-8"), re.M)


def render(job):
    worker, names = job
    run = subprocess.run([sys.executable, "-m", "manim", "-s", "-r", "1920,1080", "--disable_caching", "--media_dir", f"media/{worker}", "stills.py", *names],
                         cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "" if run.returncode == 0 else run.stdout[-1500:] + run.stderr[-1500:]


if __name__ == "__main__":
    todo = sys.argv[1:] or ALL
    with ThreadPoolExecutor(3) as pool:
        print(*filter(None, pool.map(render, [(i, todo[i::3]) for i in range(3) if todo[i::3]])))
    for name in todo:
        for f in HERE.glob(f"media/*/images/stills/{name}_*.png"):
            f.replace(HERE / "stills" / f"{name}.png")
    files = [HERE / "stills" / f"{n}.png" for n in ALL if (HERE / "stills" / f"{n}.png").exists()]
    sheet = Image.new("RGB", (3 * 660, -(-len(files) // 3) * 375), "#333")
    for i, f in enumerate(files):
        sheet.paste(Image.open(f).convert("RGB").resize((650, 366)), (i % 3 * 660 + 5, i // 3 * 375 + 5))
    sheet.save(HERE / "stills" / "overview.png")
