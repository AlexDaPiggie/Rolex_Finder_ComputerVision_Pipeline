"""Copy shared data and gallery photos from assets/ into the front end (generated, gitignored)."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
PUBLIC = ROOT / "front_end/public"
DATA = ROOT / "front_end/src/data"
FRONT_END_JSON = ("variantPhotos.json", "referencePhotoMatches.json")


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    for name in FRONT_END_JSON:
        shutil.copy2(ASSETS / name, DATA / name)
    for folder in sorted(path for path in (ASSETS / "gallery").iterdir() if path.is_dir()):
        shutil.copytree(folder, PUBLIC / folder.name, dirs_exist_ok=True)


if __name__ == "__main__":
    main()
