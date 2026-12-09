"""slopfree: measure AI-sounding prose and rewrite it into something a person would write."""

from __future__ import annotations

from .metrics import Report, analyze, grade_for
from .rewrite import RewriteResult, diff_lines, rewrite

__version__ = "0.1.0"
__all__ = [
    "Report",
    "RewriteResult",
    "__version__",
    "analyze",
    "diff_lines",
    "grade_for",
    "rewrite",
]
