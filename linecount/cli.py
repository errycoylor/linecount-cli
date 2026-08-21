"""Argument parsing and reporting for the linecount command."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .counter import Counts, UsageError, count_paths, normalize_extensions, summarize

SORT_KEYS = ("path", "code", "comment", "blank", "total")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="linecount",
        description="Count code, comment and blank lines for selected extensions.",
    )
    parser.add_argument("paths", nargs="+", metavar="PATH", help="file or directory to scan")
    parser.add_argument("--ext", required=True, help="comma separated extensions, for example py,sh")
    parser.add_argument("--sort", choices=SORT_KEYS, default="path", help="row order for table output")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    parser.add_argument("--quiet", action="store_true", help="print the total row only")
    return parser


def sort_rows(rows: list[tuple[str, Counts]], key: str) -> list[tuple[str, Counts]]:
    """Order rows for display; numeric keys sort largest first."""
    if key == "path":
        return sorted(rows, key=lambda row: row[0])
    if key == "total":
        return sorted(rows, key=lambda row: row[1].total, reverse=True)
    return sorted(rows, key=lambda row: getattr(row[1], key), reverse=True)


def format_table(
    rows: list[tuple[str, Counts]],
    total: Counts,
    show_rows: bool = True,
) -> str:
    lines = [f"{'path':<34}{'code':>7}{'comment':>9}{'blank':>7}{'total':>7}"]
    if show_rows:
        for path, counts in rows:
            label = path if len(path) <= 34 else "..." + path[-31:]
            lines.append(
                f"{label:<34}{counts.code:>7}{counts.comment:>9}"
                f"{counts.blank:>7}{counts.total:>7}"
            )
    lines.append(
        f"{'total':<34}{total.code:>7}{total.comment:>9}{total.blank:>7}{total.total:>7}"
    )
    return "\n".join(lines)


def format_json(rows: list[tuple[str, Counts]], total: Counts) -> str:
    payload = {
        "files": {path: counts.as_dict() for path, counts in rows},
        "total": total.as_dict(),
    }
    return json.dumps(payload, indent=2, sort_keys=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        extensions = normalize_extensions(args.ext)
    except UsageError as exc:
        parser.error(str(exc))
    try:
        results = count_paths(args.paths, extensions)
    except FileNotFoundError as exc:
        print(f"linecount: no such path: {exc}", file=sys.stderr)
        return 2
    rows = sort_rows(list(results.items()), args.sort)
    total = summarize(results)
    if args.json:
        print(format_json(rows, total))
    else:
        print(format_table(rows, total, show_rows=not args.quiet))
    return 0
