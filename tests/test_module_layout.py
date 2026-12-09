import ast
from importlib.util import resolve_name
from pathlib import Path

from src.engines.registry import ENGINES


ENGINE_ROOT = Path(__file__).resolve().parents[1] / "src/engines"
HEAVY = {"torch", "torchvision", "transformers"}


def imported_modules(engine: str) -> set[str]:
    folder = ENGINE_ROOT / engine
    assert folder.is_dir(), f"missing engine package: {engine}"
    found = set()
    for path in folder.rglob("*.py"):
        package = ".".join(("src", "engines", *path.parent.relative_to(ENGINE_ROOT).parts))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = resolve_name("." * node.level + (node.module or ""), package)
                found.add(module)
                found.update(f"{module}.{alias.name}" for alias in node.names)
    return found


def test_engines_do_not_cross_import():
    for engine in ENGINES:
        imports = imported_modules(engine)
        siblings = ENGINES.keys() - {engine}
        cross_imports = {
            module for module in imports
            if module.startswith("src.engines.") and module.split(".")[2] in siblings
        }
        assert not cross_imports, f"{engine} imports other engines: {sorted(cross_imports)}"
        if engine == "fast":
            heavy_imports = {module.split(".")[0] for module in imports} & HEAVY
            assert not heavy_imports, f"fast imports heavy dependencies: {sorted(heavy_imports)}"



def test_old_packages_are_gone():
    root = ENGINE_ROOT.parent
    assert not (root / "inference").exists() and not (root / "identify").exists()
