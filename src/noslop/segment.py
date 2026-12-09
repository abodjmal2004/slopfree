"""Markdown-aware masking: prose is rewritten, code and links are not touched.

Anything that must survive verbatim (fenced code, inline code, URLs, link targets, HTML
tags, front matter, tables) is swapped for an opaque placeholder before rewriting and put
back afterwards. A rewriter that edits inside a code block is a rewriter that breaks
documentation, so this step is not optional.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PLACEHOLDER = "\x00{}\x00"
_PLACEHOLDER_RE = re.compile(r"\x00(\d+)\x00")

_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\A---\n.*?\n---\n", re.S),  # YAML front matter
    re.compile(r"^(?:```|~~~).*?^(?:```|~~~)[^\n]*$", re.S | re.M),  # fenced code
    re.compile(r"`[^`\n]+`"),  # inline code
    re.compile(r"!\[[^\]]*\]\([^)]*\)"),  # images
    re.compile(r"\[([^\]]*)\]\(([^)]*)\)"),  # links: keep text, mask target
    re.compile(r"<(?:https?://|mailto:)[^>]+>"),  # autolinks
    re.compile(r"https?://[^\s)\]]+"),  # bare URLs
    re.compile(r"</?[A-Za-z][^>]*>"),  # inline HTML
    re.compile(r"^\|.*\|$", re.M),  # table rows
)


@dataclass
class Masked:
    text: str
    values: list[str]

    def restore(self, text: str) -> str:
        def put_back(match: re.Match[str]) -> str:
            index = int(match.group(1))
            return self.values[index] if index < len(self.values) else match.group(0)

        previous = None
        while previous != text:
            previous = text
            text = _PLACEHOLDER_RE.sub(put_back, text)
        return text


def mask(text: str) -> Masked:
    values: list[str] = []

    def swap(value: str) -> str:
        values.append(value)
        return PLACEHOLDER.format(len(values) - 1)

    for pattern in _PATTERNS:
        if pattern.groups >= 2 and pattern.pattern.startswith(r"\["):
            # Links: keep the visible text, mask only the destination.
            def keep_text(match: re.Match[str]) -> str:
                return f"[{match.group(1)}]({swap(match.group(2))})"

            text = pattern.sub(keep_text, text)
        else:
            text = pattern.sub(lambda match: swap(match.group(0)), text)
    return Masked(text=text, values=values)
