"""linecount: lexical code, comment and blank line counts."""

from .counter import Counts, UsageError, classify_line, count_file, count_paths, summarize

__all__ = [
    "Counts",
    "UsageError",
    "classify_line",
    "count_file",
    "count_paths",
    "summarize",
]
__version__ = "0.1.0"
