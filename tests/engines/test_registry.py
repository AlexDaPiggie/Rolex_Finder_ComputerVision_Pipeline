import subprocess
from pathlib import Path

from src.engines.registry import ARTIFACT_SOURCES, ENGINES, EngineInfo

ROOT = Path(__file__).resolve().parents[2]


def tracked(path: Path) -> bool:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(["git", "ls-files", "--error-unmatch", relative], cwd=ROOT, capture_output=True)
    return result.returncode == 0


def test_engines_have_known_status():
    assert {engine.status for engine in ENGINES.values()} <= {"production", "experimental"}
    assert all(isinstance(engine, EngineInfo) and engine.name == key for key, engine in ENGINES.items())


def test_registry_artifacts_exist_or_are_generated():
    missing = []
    for engine in ENGINES.values():
        if engine.status != "production":
            continue
        for artifact in engine.artifacts:
            if not tracked(artifact) and not ARTIFACT_SOURCES.get(artifact):
                missing.append(artifact.relative_to(ROOT).as_posix())
    assert missing == []


def test_every_deploy_file_in_registry():
    registered = {Path(name).name for engine in ENGINES.values() for name in (engine.deploy, *engine.also_deploys) if name}
    on_disk = {path.name for path in (ROOT / "deploy").iterdir() if path.is_file() and path.suffix != ".pyc"} - {"__init__.py"}
    assert on_disk <= registered


def test_registry_paths_exist():
    for engine in ENGINES.values():
        assert (ROOT / engine.app).is_file(), engine.app
        for name in (engine.deploy, *engine.also_deploys):
            if name:
                assert (ROOT / name).is_file(), name


def test_experimental_models_are_separated():
    assert not (ROOT / "models/candidate.pt").exists()
    assert not list((ROOT / "models").glob("watch_search_demo*"))
