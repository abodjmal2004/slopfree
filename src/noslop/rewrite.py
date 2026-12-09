"""The deterministic rewriting pass.

Three levels, each a superset of the one before:

1. vocabulary  - swap the words models over-use for plainer ones
2. plumbing    - contractions, filler removal, wordy connectors, sentence splitting
3. rhythm      - dashes and semicolons broken up, weaker intensifiers dropped,
                 long sentences split harder

Nothing here invents content. It changes how the same sentences are built, which is
exactly the part a detector's surface statistics can see.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import metrics
from .rules import CONTRACTIONS, OPENERS, TONES, VOCABULARY, WEAK_INTENSIFIERS, WORDY, Rule
from .segment import mask
from .text import word_count

MAX_LEVEL = 3
LEVEL_NAMES = {1: "vocabulary", 2: "plumbing", 3: "rhythm"}

# Connectives that models put in front of a sentence and that add nothing to it.
# They are deleted rather than swapped: "And, teams that..." is worse than no connective.
_CONNECTIVES = (
    "Furthermore",
    "Moreover",
    "Additionally",
    "Consequently",
    "Thus",
    "Hence",
    "In addition",
)
SENTENCE_CONNECTIVES = re.compile(
    r"(^|(?<=[.!?])\s+)(?:" + "|".join(_CONNECTIVES) + r"),?\s+",
    re.IGNORECASE,
)


@dataclass
class RewriteResult:
    text: str
    level: int
    tone: str = "neutral"
    changes: list[str] = field(default_factory=list)
    before: metrics.Report | None = None
    after: metrics.Report | None = None

    @property
    def change_count(self) -> int:
        return len(self.changes)


def _match_case(source: str, replacement: str) -> str:
    if not replacement or not source:
        return replacement
    if source[0].isupper() and replacement[0].islower():
        return replacement[0].upper() + replacement[1:]
    if source.isupper() and len(source) > 1:
        return replacement.upper()
    return replacement


def _apply(text: str, rule: Rule, changes: list[str]) -> str:
    def substitute(match: re.Match[str]) -> str:
        replacement = _match_case(match.group(0), rule.replacement)
        if replacement != match.group(0):
            changes.append(f"{rule.label}: {match.group(0)!r} -> {replacement!r}")
        return replacement

    return rule.regex.sub(substitute, text)


def _capitalize_sentences(text: str) -> str:
    def upper(match: re.Match[str]) -> str:
        return match.group(1) + match.group(2).upper()

    return re.sub(r"(^|[.!?]\s+)([a-z])", upper, text)


def _tidy(text: str) -> str:
    text = text.strip()
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\.\s*\.", ".", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    text = re.sub(r"\.\s*([a-z])", lambda m: ". " + m.group(1).upper(), text)
    text = re.sub(r"^\s*([a-z])", lambda m: m.group(1).upper(), text)
    text = re.sub(r"^([A-Za-z])", lambda m: m.group(1).upper(), text)
    return text


def _split_long_sentence(sentence: str, max_words: int, changes: list[str]) -> list[str]:
    """Break a long sentence at a coordinating conjunction, never inside a placeholder."""
    if word_count(sentence) <= max_words:
        return [sentence]
    markers = ("; ", ", and ", ", but ", ", so ", " because ", ", while ")
    best: tuple[int, str] | None = None
    for marker in markers:
        start = 0
        while True:
            index = sentence.find(marker, start)
            if index == -1:
                break
            before = word_count(sentence[:index])
            in_window = 6 <= before <= max_words + 6
            closer = best is None or abs(before - max_words / 2) < abs(best[0] - max_words / 2)
            if in_window and closer:
                best = (before, marker)
                break
            start = index + 1
    if best is None:
        return [sentence]
    _, marker = best
    index = sentence.find(marker)
    head = sentence[:index].rstrip()
    tail = sentence[index + len(marker):].lstrip()
    if not head or not tail:
        return [sentence]
    head = head if head[-1] in ".!?" else head + "."
    tail = tail[0].upper() + tail[1:]
    changes.append(f"rhythm: split long sentence ({word_count(sentence)} words)")
    parts = [head] + _split_long_sentence(tail, max_words, changes)
    return parts


def _rewrite_block(block: str, level: int, tone: str, changes: list[str]) -> str:
    cfg = TONES[tone]
    for rule in VOCABULARY:
        block = _apply(block, rule, changes)

    if level >= 2 and cfg["connectives"]:
        block = SENTENCE_CONNECTIVES.sub("", block)
    if level >= 2:
        for rule in WORDY:
            block = _apply(block, rule, changes)
        for long_form, short_form in (CONTRACTIONS if cfg["contract"] else ()):
            pattern = re.compile(rf"\b{re.escape(long_form)}\b", re.IGNORECASE)
            block = pattern.sub(
                lambda m, s=short_form: _match_case(m.group(0), s), block
            )
        for opener in OPENERS:
            block = re.sub(rf"(^|(?<=[.!?])\s+){opener},\s+", "", block)
        block = _capitalize_sentences(block)

    if level >= 3:
        block = block.replace(" — ", ", ").replace("—", ", ").replace("–", "-")
        block = re.sub(r";\s+", ". ", block)
        block = _capitalize_sentences(block)
        if cfg["intensifiers"]:
            block = WEAK_INTENSIFIERS.sub("", block)

    if level >= 2:
        limit = int(cfg["split"]) if level == 2 else min(int(cfg["split"]), 22)
        sentences = re.split(r"(?<=[.!?])\s+", block)
        rebuilt: list[str] = []
        for sentence in sentences:
            rebuilt.extend(_split_long_sentence(sentence, limit, changes))
        block = " ".join(rebuilt)

    return _tidy(block)


def rewrite(
    text: str,
    level: int = 2,
    tone: str = "neutral",
    audit: bool = False,
    measure: bool = True,
) -> RewriteResult:
    """Rewrite prose while leaving code, links and tables untouched.

    tone picks how much mess to add (see rules.TONES). audit re-measures the result and
    runs another pass while the score is still above 55, at most three times.
    """
    if not 1 <= level <= MAX_LEVEL:
        raise ValueError(f"level must be between 1 and {MAX_LEVEL}")
    if tone not in TONES:
        raise ValueError(f"unknown tone: {tone}")

    masked = mask(text)
    changes: list[str] = []
    output: list[str] = []
    for block in re.split(r"(\n{2,})", masked.text):
        if not block.strip() or block.startswith("\n"):
            output.append(block)
            continue
        if block.lstrip().startswith(("#", "|", "\x00")):
            output.append(block)
            continue
        stripped = block.lstrip()
        prefix = block[: len(block) - len(stripped)]
        quote = ""
        if stripped.startswith(">"):
            quote = "> "
            stripped = stripped.lstrip(">").lstrip()
        rewritten = _rewrite_block(stripped, level, tone, changes)
        output.append(f"{prefix}{quote}{rewritten}")

    final = masked.restore("".join(output))

    if audit:
        for _ in range(2):
            report = metrics.analyze(final)
            if report.score < 55:
                break
            again = rewrite(final, level=level, tone=tone, audit=False, measure=False)
            if again.text == final:
                break
            changes.extend(again.changes)
            final = again.text

    result = RewriteResult(text=final, level=level, tone=tone, changes=changes)
    if measure:
        result.before = metrics.analyze(text)
        result.after = metrics.analyze(final)
    return result


def diff_lines(before: str, after: str) -> list[str]:
    """A compact unified diff, so a rewrite can be reviewed before it is kept."""
    import difflib

    return list(
        difflib.unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile="before",
            tofile="after",
            lineterm="",
            n=1,
        )
    )
