"""Phrase tables: the vocabulary models over-use, and plainer replacements.

The lists are deliberately small and opinionated. Every entry is a pattern that shows up
disproportionately often in generated prose and rarely in writing a person does in a hurry.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    pattern: str
    replacement: str
    label: str

    @property
    def regex(self) -> re.Pattern[str]:
        return re.compile(self.pattern, re.IGNORECASE)


# ---------------------------------------------------------------------------
# Level 1: vocabulary. Swaps only, no structural changes.
# ---------------------------------------------------------------------------

VOCABULARY: tuple[Rule, ...] = (
    Rule(r"\bdelve into\b", "get into", "vocab"),
    Rule(r"\bdelve\b", "dig", "vocab"),
    Rule(r"\bleverage\b", "use", "vocab"),
    Rule(r"\butilize\b", "use", "vocab"),
    Rule(r"\butilise\b", "use", "vocab"),
    Rule(r"\bfacilitate\b", "help", "vocab"),
    Rule(r"\bcommence\b", "start", "vocab"),
    Rule(r"\bendeavor to\b", "try to", "vocab"),
    Rule(r"\bendeavour to\b", "try to", "vocab"),
    Rule(r"\bembark on\b", "start", "vocab"),
    Rule(r"\ba myriad of\b", "many", "vocab"),
    Rule(r"\bmyriad\b", "many", "vocab"),
    Rule(r"\ba plethora of\b", "plenty of", "vocab"),
    Rule(r"\bplethora\b", "plenty", "vocab"),
    Rule(r"\bmyriad of\b", "many", "vocab"),
    Rule(r"\bseamless(ly)?\b", "smooth", "vocab"),
    Rule(r"\brobust\b", "solid", "vocab"),
    Rule(r"\bcrucial\b", "key", "vocab"),
    Rule(r"\bpivotal\b", "central", "vocab"),
    Rule(r"\bparamount\b", "most important", "vocab"),
    Rule(r"\bholistic\b", "complete", "vocab"),
    Rule(r"\bsynergy\b", "overlap", "vocab"),
    Rule(r"\bparadigm\b", "model", "vocab"),
    Rule(r"\blandscape\b", "field", "vocab"),
    Rule(r"\brealm\b", "area", "vocab"),
    Rule(r"\btapestry\b", "mix", "vocab"),
    Rule(r"\bnavigate the complexities of\b", "deal with", "vocab"),
    Rule(r"\bunlock(ing)? the potential of\b", "getting more out of", "vocab"),
    Rule(r"\belevate\b", "improve", "vocab"),
    Rule(r"\bgame-?changer\b", "big shift", "vocab"),
    Rule(r"\bcutting-edge\b", "new", "vocab"),
    Rule(r"\bstate-of-the-art\b", "current best", "vocab"),
    Rule(r"\brevolutionize\b", "change", "vocab"),
    Rule(r"\brevolutioniz(e|ing)\b", "changing", "vocab"),
    Rule(r"\bdive into\b", "get into", "vocab"),
    Rule(r"\bdeep dive\b", "closer look", "vocab"),
    Rule(r"\bin today's fast-paced world\b", "right now", "vocab"),
    Rule(r"\bin the ever-evolving (world|landscape) of\b", "in", "vocab"),
    Rule(r"\bever-evolving\b", "changing", "vocab"),
    Rule(r"\bever-changing\b", "changing", "vocab"),
    Rule(r"\bcomprehensive\b", "full", "vocab"),
    Rule(r"\bmultifaceted\b", "many-sided", "vocab"),
    Rule(r"\bintricate\b", "complicated", "vocab"),
    Rule(r"\bmeticulous(ly)?\b", "careful", "vocab"),
    Rule(r"\bunparalleled\b", "unmatched", "vocab"),
    Rule(r"\bspearhead(ed|ing)?\b", "led", "vocab"),
    Rule(r"\bharness\b", "use", "vocab"),
    Rule(r"\bfoster(ing)?\b", "build", "vocab"),
    Rule(r"\bcultivate\b", "build", "vocab"),
    Rule(r"\bempower(s|ing)?\b", "let", "vocab"),
    Rule(r"\bstreamline(s|d)?\b", "simplify", "vocab"),
)

# ---------------------------------------------------------------------------
# Level 2: sentence plumbing. Contractions, filler, wordy connectors.
# ---------------------------------------------------------------------------

CONTRACTIONS: tuple[tuple[str, str], ...] = (
    ("it is", "it's"),
    ("that is", "that's"),
    ("there is", "there's"),
    ("there are", "there are"),  # no contraction, kept for symmetry of intent
    ("do not", "don't"),
    ("does not", "doesn't"),
    ("did not", "didn't"),
    ("is not", "isn't"),
    ("are not", "aren't"),
    ("was not", "wasn't"),
    ("were not", "weren't"),
    ("cannot", "can't"),
    ("can not", "can't"),
    ("could not", "couldn't"),
    ("will not", "won't"),
    ("would not", "wouldn't"),
    ("should not", "shouldn't"),
    ("have not", "haven't"),
    ("has not", "hasn't"),
    ("had not", "hadn't"),
    ("you are", "you're"),
    ("we are", "we're"),
    ("they are", "they're"),
    ("I am", "I'm"),
    ("we will", "we'll"),
    ("you will", "you'll"),
    ("it will", "it'll"),
    ("we have", "we've"),
    ("you have", "you've"),
    ("they have", "they've"),
    ("let us", "let's"),
)

WORDY: tuple[Rule, ...] = (
    Rule(r"\bin order to\b", "to", "wordy"),
    Rule(r"\bdue to the fact that\b", "because", "wordy"),
    Rule(r"\bat this point in time\b", "now", "wordy"),
    Rule(r"\bin the event that\b", "if", "wordy"),
    Rule(r"\ba large number of\b", "many", "wordy"),
    Rule(r"\ba number of\b", "several", "wordy"),
    Rule(r"\bthe vast majority of\b", "most", "wordy"),
    Rule(r"\bwith regard to\b", "about", "wordy"),
    Rule(r"\bwith respect to\b", "about", "wordy"),
    Rule(r"\bin terms of\b", "for", "wordy"),
    Rule(r"\bprior to\b", "before", "wordy"),
    Rule(r"\bsubsequent to\b", "after", "wordy"),
    Rule(r"\bhas the ability to\b", "can", "wordy"),
    Rule(r"\bis able to\b", "can", "wordy"),
    Rule(r"\bmake use of\b", "use", "wordy"),
    Rule(r"\btake into consideration\b", "consider", "wordy"),
    Rule(r"\bit should be noted that\b", "", "wordy"),
    Rule(r"\bit is worth noting that\b", "", "wordy"),
    Rule(r"\bit is important to note that\b", "", "wordy"),
    Rule(r"\bit's important to note that\b", "", "wordy"),
    Rule(r"\bin conclusion\b", "so", "wordy"),
    Rule(r"\bfirst and foremost\b", "first", "wordy"),
    Rule(r"\bfurthermore\b", "and", "wordy"),
    Rule(r"\bmoreover\b", "also", "wordy"),
    Rule(r"\badditionally\b", "also", "wordy"),
    Rule(r"\bnevertheless\b", "still", "wordy"),
    Rule(r"\bnonetheless\b", "still", "wordy"),
    Rule(r"\bconsequently\b", "so", "wordy"),
    Rule(r"\btherefore\b", "so", "wordy"),
    Rule(r"\bthus\b", "so", "wordy"),
    Rule(r"\bhence\b", "so", "wordy"),
    Rule(r"\bin essence\b", "", "wordy"),
    Rule(r"\bat the end of the day\b", "in the end", "wordy"),
    Rule(r"\bwhen it comes to\b", "with", "wordy"),
    Rule(r"\bin today's world\b", "now", "wordy"),
    Rule(r"\bin this (article|post|guide|section),? (we|I) will\b", "Here is what we", "wordy"),
    Rule(r"\bwe will explore\b", "we look at", "wordy"),
    Rule(r"\blet's (take a look|dive) into\b", "here is", "wordy"),
)

OPENERS = ("However", "Moreover", "Furthermore", "Additionally", "Consequently", "Thus", "Hence")

# ---------------------------------------------------------------------------
# Level 3: rhythm. Long sentences, dashes, stacked semicolons.
# ---------------------------------------------------------------------------

WEAK_INTENSIFIERS = re.compile(
    r"\b(very|really|quite|basically|actually|literally|truly|simply|definitely|certainly)\s+",
    re.IGNORECASE,
)


def phrase_density(text: str) -> tuple[float, list[tuple[str, str]]]:
    """Hits per 100 words from the vocabulary table, plus the matched phrases."""
    from .text import word_count

    count = word_count(text) or 1
    hits: list[tuple[str, str]] = []
    for rule in VOCABULARY + WORDY:
        for match in rule.regex.finditer(text):
            hits.append((rule.pattern, match.group(0)))
    return len(hits) * 100 / count, hits


HEDGES = re.compile(
    r"\b(it is important to note|it's worth noting|needless to say|"
    r"it should be noted|arguably|essentially|in many ways|to some extent)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Tone presets. Same engine, different amount of mess.
# contract: apply contractions; split: sentence length limit;
# intensifiers: drop "very/really/basically"; connectives: delete leading "Moreover,"
# ---------------------------------------------------------------------------

TONES: dict[str, dict[str, bool | int]] = {
    "neutral": {"contract": True, "split": 28, "intensifiers": True, "connectives": True},
    "casual": {"contract": True, "split": 20, "intensifiers": True, "connectives": True},
    "technical": {"contract": True, "split": 26, "intensifiers": True, "connectives": True},
    "professional": {"contract": True, "split": 28, "intensifiers": False, "connectives": True},
    "academic": {"contract": False, "split": 32, "intensifiers": False, "connectives": True},
    "marketing": {"contract": True, "split": 18, "intensifiers": True, "connectives": True},
}
