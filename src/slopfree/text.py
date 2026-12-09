"""Sentence and word level helpers shared by the analyzer and the rewriter."""

from __future__ import annotations

import re

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
# A sentence ends at . ! ? followed by whitespace, but not after a known abbreviation
# and not inside a number such as 3.14.
_SENTENCE_END = re.compile(r"(?<=[.!?])[\"'”’)]*\s+")
_ABBREVIATIONS = {
    "e.g.",
    "i.e.",
    "etc.",
    "vs.",
    "mr.",
    "mrs.",
    "ms.",
    "dr.",
    "prof.",
    "fig.",
    "no.",
    "approx.",
    "inc.",
    "ltd.",
    "st.",
}


def words(text: str) -> list[str]:
    """Lowercased word tokens, punctuation dropped."""
    return [w.lower() for w in WORD_RE.findall(text)]


def split_sentences(text: str) -> list[str]:
    """Split prose into sentences without breaking abbreviations or decimals."""
    text = text.strip()
    if not text:
        return []
    parts = _SENTENCE_END.split(text)
    sentences: list[str] = []
    buffer = ""
    for part in parts:
        candidate = f"{buffer} {part}".strip() if buffer else part.strip()
        if not candidate:
            continue
        if _ends_with_abbreviation(candidate) or _ends_with_initial(candidate):
            buffer = candidate
            continue
        sentences.append(candidate)
        buffer = ""
    if buffer:
        sentences.append(buffer)
    return [s for s in sentences if s]


def _ends_with_abbreviation(sentence: str) -> bool:
    last = sentence.rsplit(" ", 1)[-1].lower()
    return last in _ABBREVIATIONS


def _ends_with_initial(sentence: str) -> bool:
    # "J. Smith" and "A. M. Example" should not split.
    return bool(re.search(r"(?:^|\s)[A-Z]\.$", sentence))


def sentences_of(text: str) -> list[str]:
    """Sentences with markdown noise stripped, for statistics only."""
    cleaned = re.sub(r"```.*?```", " ", text, flags=re.S)
    cleaned = re.sub(r"`[^`]*`", " ", cleaned)
    cleaned = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", cleaned)
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    cleaned = re.sub(r"^[#>\-\*\s]+", "", cleaned, flags=re.M)
    return split_sentences(cleaned)


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text))
