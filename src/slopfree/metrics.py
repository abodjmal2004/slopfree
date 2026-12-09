"""Surface statistics that correlate with generated prose, and a single slop score.

AI detectors do not "know" who wrote something. The published ones score text with a
language model's own probability of producing it, then look at how much that probability
varies from sentence to sentence: generated text tends to sit on the model's most likely
path, so it is *uniform* — steady sentence lengths, repeated connectives, the same
register throughout. Human writing is uneven: a three-word sentence next to a forty-word
one, a contraction in the middle of a formal paragraph, an abrupt aside.

This module measures the part of that which can be measured without a model: length
variance ("burstiness"), type-token ratio, contraction rate, punctuation habits, opener
repetition, hedge density and a curated list of phrases models over-use. The score is a
weighted sum of those signals, 0 (reads like a person) to 100 (reads like a default
completion).
"""

from __future__ import annotations

import re
import statistics
from dataclasses import asdict, dataclass, field

from .rules import HEDGES, OPENERS, phrase_density
from .text import sentences_of, words


@dataclass
class Report:
    words: int
    sentences: int
    mean_sentence_length: float
    sentence_length_stdev: float
    burstiness: float
    type_token_ratio: float
    contraction_rate: float
    em_dash_per_1000: float
    semicolon_per_1000: float
    phrase_hits_per_100: float
    hedge_per_1000: float
    opener_repetition: float
    uniform_sentence_share: float
    score: int
    grade: str
    signals: list[str] = field(default_factory=list)
    top_phrases: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def analyze(text: str) -> Report:
    """Score a block of prose. Markdown code, links and URLs are ignored."""
    sents = sentences_of(text)
    # Statistics run on prose only: code fences, inline code and URLs are not sentences.
    prose = " ".join(sents)
    tokens = words(prose)
    n_words = len(tokens)
    lengths = [len(words(s)) for s in sents if words(s)]
    lengths = [length for length in lengths if length > 0]

    if not lengths or n_words < 20:
        return Report(
            words=n_words,
            sentences=len(lengths),
            mean_sentence_length=float(lengths[0]) if lengths else 0.0,
            sentence_length_stdev=0.0,
            burstiness=0.0,
            type_token_ratio=round(len(set(tokens)) / max(n_words, 1), 3),
            contraction_rate=0.0,
            em_dash_per_1000=0.0,
            semicolon_per_1000=0.0,
            phrase_hits_per_100=0.0,
            hedge_per_1000=0.0,
            opener_repetition=0.0,
            uniform_sentence_share=0.0,
            score=0,
            grade="too short",
            signals=["text is shorter than 20 words; statistics are meaningless"],
        )

    mean_len = statistics.fmean(lengths)
    stdev = statistics.pstdev(lengths) if len(lengths) > 1 else 0.0
    burstiness = stdev / mean_len if mean_len else 0.0
    ttr = len(set(tokens)) / n_words
    contraction_rate = _contraction_rate(prose, n_words)
    dashes = prose.count("—") + prose.count("–")
    em_dash_per_1000 = dashes * 1000 / n_words
    semicolon_per_1000 = prose.count(";") * 1000 / n_words
    phrase_rate, hits = phrase_density(prose)
    hedges = len(HEDGES.findall(prose)) * 1000 / n_words
    opener_share = _opener_repetition(sents)
    uniform_share = sum(1 for length in lengths if 15 <= length <= 25) / len(lengths)

    components = {
        "phrase density": (_clamp(phrase_rate / 3.0), 0.28),
        "low burstiness": (_clamp((0.55 - burstiness) / 0.35), 0.20),
        "few contractions": (_clamp((1.5 - contraction_rate * 100) / 1.5), 0.14),
        "uniform sentence lengths": (_clamp((uniform_share - 0.35) / 0.5), 0.12),
        "hedging": (_clamp(hedges / 8.0), 0.10),
        "dash and semicolon habits": (_clamp((em_dash_per_1000 + semicolon_per_1000) / 6.0), 0.08),
        "repeated openers": (_clamp((opener_share - 0.18) / 0.3), 0.08),
    }
    score = round(100 * sum(value * weight for value, weight in components.values()))
    signals = [
        f"{name}: {value:.2f}"
        for name, (value, _weight) in sorted(
            components.items(), key=lambda kv: -kv[1][0] * kv[1][1]
        )
        if value >= 0.45
    ]
    counts: dict[str, int] = {}
    for _pattern, matched in hits:
        counts[matched.lower()] = counts.get(matched.lower(), 0) + 1
    top_phrases = [phrase for phrase, _n in sorted(counts.items(), key=lambda kv: -kv[1])][:8]

    return Report(
        words=n_words,
        sentences=len(lengths),
        mean_sentence_length=round(mean_len, 1),
        sentence_length_stdev=round(stdev, 1),
        burstiness=round(burstiness, 3),
        type_token_ratio=round(ttr, 3),
        contraction_rate=round(contraction_rate, 3),
        em_dash_per_1000=round(em_dash_per_1000, 1),
        semicolon_per_1000=round(semicolon_per_1000, 1),
        phrase_hits_per_100=round(phrase_rate, 2),
        hedge_per_1000=round(hedges, 1),
        opener_repetition=round(opener_share, 3),
        uniform_sentence_share=round(uniform_share, 3),
        score=score,
        grade=grade_for(score),
        signals=signals,
        top_phrases=top_phrases,
    )


def _contraction_rate(text: str, n_words: int) -> float:
    contractions = re.findall(r"\b[A-Za-z]+['’](?:t|s|re|ve|ll|d|m)\b", text)
    return len(contractions) / max(n_words, 1)


def _opener_repetition(sents: list[str]) -> float:
    openers = []
    for sentence in sents:
        first = words(sentence)
        if first:
            openers.append(first[0])
    if len(openers) < 4:
        return 0.0
    most_common = max(set(openers), key=openers.count)
    return openers.count(most_common) / len(openers)


def grade_for(score: int) -> str:
    if score >= 75:
        return "generated"
    if score >= 55:
        return "suspect"
    if score >= 35:
        return "mixed"
    return "human"


def is_connective_opener(sentence: str) -> bool:
    return sentence.strip().split(" ", 1)[0].rstrip(",") in OPENERS


def sentence_flags(text: str) -> list[tuple[str, list[str]]]:
    """Per-sentence reasons, so `--explain` can point at the line that triggered a signal."""
    from .rules import phrase_density

    flagged: list[tuple[str, list[str]]] = []
    for sentence in sentences_of(text):
        reasons: list[str] = []
        length = len(words(sentence))
        if length > 28:
            reasons.append(f"long ({length} words)")
        if "—" in sentence:
            reasons.append("em dash")
        if ";" in sentence:
            reasons.append("semicolon")
        _rate, hits = phrase_density(sentence)
        for _pattern, matched in hits[:2]:
            reasons.append(f"phrase: {matched}")
        if HEDGES.search(sentence):
            reasons.append("hedge")
        if reasons:
            flagged.append((sentence, reasons))
    return flagged
