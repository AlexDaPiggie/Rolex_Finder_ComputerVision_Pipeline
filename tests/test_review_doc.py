import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "docs" / "codebase_review.md"
SECTIONS = ("## Bugs", "## Structure problems", "## Proposed structure", "## Agent-friendly changes")
TOKEN = re.compile(r"`([^`\s]*/[^`\s]*\.\w+)`")


def _text() -> str:
    return REVIEW.read_text(encoding="utf-8")


def _split_removed(text: str) -> tuple[str, str]:
    head, _, tail = text.partition("## Items removed on purpose")
    return head, tail


def test_sections_present():
    text = _text()
    for section in SECTIONS:
        assert section in text


def test_review_paths_exist():
    head, _ = _split_removed(_text())
    missing = []
    for token in TOKEN.findall(head):
        if "*" in token or "<" in token or token.startswith(("http", "~")):
            continue
        if not (ROOT / token).exists():
            missing.append(token)
    assert not missing, missing


def test_every_item_has_status():
    head, _ = _split_removed(_text())
    bad = [
        line for line in head.splitlines()
        if re.match(r"\d+\. ", line) and not re.search(r"Status: (open|fixed in plan \d)\s*$", line)
    ]
    assert not bad, bad
