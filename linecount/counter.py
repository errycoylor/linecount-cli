"""Line classification and tree walking for the linecount CLI.

The counter is deliberately lexical. Every line is either blank, a
comment, or code, decided from the first non-space characters and a
per-language marker table. Block comments and multi-line strings count
as code, which keeps the result stable without a real parser.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Sequence

LANGUAGES: dict[str, tuple[str, tuple[str, ...]]] = {
    ".py": ("python", ("#",)),
    ".sh": ("shell", ("#",)),
    ".bash": ("shell", ("#",)),
    ".zsh": ("shell", ("#",)),
    ".rb": ("ruby", ("#",)),
    ".pl": ("perl", ("#",)),
    ".go": ("go", ("//",)),
    ".rs": ("rust", ("//",)),
    ".ts": ("typescript", ("//",)),
    ".js": ("javascript", ("//",)),
    ".c": ("c", ("//",)),
    ".h": ("c", ("//",)),
}

SKIP_DIRS = frozenset(
    {".git", ".hg", ".venv", "venv", "__pycache__", "node_modules", "target", "dist", "build"}
)


class UsageError(ValueError):
    """Raised when the extension filter cannot be interpreted."""


@dataclass(frozen=True)
class Counts:
    """Immutable tally for one file or for a whole scan."""

    code: int = 0
    comment: int = 0
    blank: int = 0

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(
            self.code + other.code,
            self.comment + other.comment,
            self.blank + other.blank,
        )

    @property
    def total(self) -> int:
        return self.code + self.comment + self.blank

    def as_dict(self) -> dict[str, int]:
        return {
            "code": self.code,
            "comment": self.comment,
            "blank": self.blank,
            "total": self.total,
        }


def normalize_extensions(raw: str) -> tuple[str, ...]:
    """Turn ``py, .sh;go`` into a validated tuple of dotted extensions."""
    selected: list[str] = []
    for chunk in raw.replace(";", ",").split(","):
        item = chunk.strip().lower()
        if not item:
            continue
        if not item.startswith("."):
            item = "." + item
        if len(item) < 2 or not item[1:].isalnum():
            raise UsageError(f"unsupported extension: {item}")
        if item not in LANGUAGES:
            raise UsageError(f"no comment markers registered for {item}")
        if item not in selected:
            selected.append(item)
    if not selected:
        raise UsageError("no extensions given")
    return tuple(selected)


def markers_for(extension: str) -> tuple[str, ...]:
    """Return the comment markers registered for a dotted extension."""
    return LANGUAGES[extension][1]


def classify_line(line: str, markers: Sequence[str]) -> str:
    """Return ``blank``, ``comment`` or ``code`` for a single line."""
    stripped = line.strip()
    if not stripped:
        return "blank"
    if any(stripped.startswith(marker) for marker in markers):
        return "comment"
    return "code"


def count_file(path: Path, markers: Sequence[str]) -> Counts:
    """Tally one file, tolerating bytes that are not valid UTF-8."""
    code = comment = blank = 0
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            kind = classify_line(line, markers)
            if kind == "code":
                code += 1
            elif kind == "comment":
                comment += 1
            else:
                blank += 1
    return Counts(code=code, comment=comment, blank=blank)


def iter_files(
    root: Path,
    extensions: Sequence[str],
    skip_dirs: frozenset[str] = SKIP_DIRS,
) -> Iterator[Path]:
    """Yield matching files below ``root`` in stable sorted order."""
    if root.is_file():
        if root.suffix.lower() in extensions:
            yield root
        return
    for candidate in sorted(root.rglob("*")):
        if not candidate.is_file():
            continue
        if candidate.suffix.lower() not in extensions:
            continue
        if any(part in skip_dirs for part in candidate.relative_to(root).parts[:-1]):
            continue
        yield candidate


def count_paths(paths: Sequence[str], extensions: Sequence[str]) -> dict[str, Counts]:
    """Map every matching file under ``paths`` to its line counts."""
    results: dict[str, Counts] = {}
    for raw in paths:
        root = Path(raw)
        if not root.exists():
            raise FileNotFoundError(raw)
        for file in iter_files(root, extensions):
            results[str(file)] = count_file(file, markers_for(file.suffix.lower()))
    return results


def summarize(results: dict[str, Counts]) -> Counts:
    """Fold per-file counts into a single total."""
    total = Counts()
    for counts in results.values():
        total = total + counts
    return total
