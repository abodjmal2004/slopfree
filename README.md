<p align="center"><img src="assets/banner.png" alt="slopfree" width="100%"></p>

# slopfree

Measure AI-sounding prose and rewrite it into something a person would write.

[![CI](https://github.com/abodjmal2004/slopfree/actions/workflows/ci.yml/badge.svg)](https://github.com/abodjmal2004/slopfree/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/slopfree.svg)](https://pypi.org/project/slopfree/)
[![Python](https://img.shields.io/pypi/pyversions/slopfree.svg)](https://pypi.org/project/slopfree/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

```
$ slopfree check post.md
post.md   78/100  [███████████████·····]  generated
  211 words · 9 sentences · burstiness 0.21 · contractions 0.0% · phrases 3.8/100w
  signals: phrase density: 1.00, low burstiness: 0.97, few contractions: 1.00
  phrases: furthermore, leverage, myriad, in order to, it is important to note that

$ slopfree rewrite post.md --diff
post.md: 78 -> 34 (17 changes, level 2 plumbing)
```

## Why

Every "AI detector" you have seen is doing one of two things: scoring text with a language
model and looking at how *surprised* it is, or measuring surface statistics — sentence length
variance, connective repetition, vocabulary distribution — and comparing them to corpora of
human and generated text. None of them know who wrote anything. They notice a shape.

That shape is real, and it is mostly a style problem: generated prose sits on the model's
most likely path, so it is uniform. Steady 20-word sentences. `Furthermore` and `Moreover` as
load-bearing joints. Three-item lists. "It is important to note that" before every claim.
Em dashes everywhere. No contractions, no asides, no five-word sentence after a forty-word one.

`slopfree` measures that shape and then edits against it. It is a linter and a formatter for
prose, in the same spirit as a code formatter: deterministic, offline, no model calls, and
reviewable as a diff.

## Install

```bash
pip install slopfree
```

No dependencies. Python 3.9 to 3.13.

## The slop score

`slopfree check` prints a number from 0 to 100. Higher means more generated-looking.

| Score | Grade | What it usually means |
| --- | --- | --- |
| 0–34 | `human` | uneven rhythm, contractions, ordinary vocabulary |
| 35–54 | `mixed` | edited but flat, or a person writing in a formal register |
| 55–74 | `suspect` | uniform sentences, stock connectives, hedging |
| 75–100 | `generated` | the default-completion shape |

The score is a weighted sum of seven measured signals:

| Signal | What is measured | Why |
| --- | --- | --- |
| phrase density | hits from a curated list of over-used phrases per 100 words | `delve`, `leverage`, `myriad`, `in order to`, `it is important to note` |
| burstiness | standard deviation of sentence length ÷ mean | generated text is uniform; people are not |
| contractions | `don't`, `it's`, `we're` per word | models write the expanded form by default |
| sentence uniformity | share of sentences between 15 and 25 words | the tell-tale middle band |
| hedging | `it is worth noting`, `arguably`, `essentially` | padding that adds no claim |
| punctuation habits | em dashes and semicolons per 1000 words | a stylistic fingerprint, not a crime |
| opener repetition | how often the same first word starts a sentence | `The … The … The …` |

`--json` returns every number, so you can plot it, gate CI on it, or diff two drafts.
`--explain` prints the sentences that carried each signal, so you know where to start:

```
$ slopfree check post.md --explain
  · Furthermore, teams that leverage comprehensive telemetry are able to delve into the root...
      phrase: delve into, phrase: delve
```

## The rewrite

Three levels, each a superset of the one before:

```bash
slopfree rewrite post.md --level 1    # vocabulary only
slopfree rewrite post.md --level 2    # + contractions, filler, wordy connectors, splitting
slopfree rewrite post.md --level 3    # + dashes and semicolons broken up, intensifiers dropped
```

```bash
slopfree rewrite post.md --tone academic   # keep the expanded, formal register
slopfree rewrite post.md --audit           # measure, rewrite again while still above 55
slopfree rewrite post.md --diff       # review before you keep it
slopfree rewrite post.md --in-place   # write it back
slopfree rewrite docs/ --output clean.md
```

What it does, in order:

1. **Vocabulary** — `delve into` → `get into`, `leverage` → `use`, `myriad` → `many`,
   `robust` → `solid`, `comprehensive` → `full`, `in today's fast-paced world` → `right now`.
2. **Plumbing** — `it is` → `it's`, `do not` → `don't`; `in order to` → `to`,
   `due to the fact that` → `because`, `a number of` → `several`; leading `Furthermore,`
   and `Moreover,` are deleted, not replaced; long sentences are split at a coordinating
   conjunction.
3. **Rhythm** — spaced em dashes become commas, semicolons become full stops, weak
   intensifiers (`very`, `really`, `basically`) are dropped, sentences over 22 words are
   split again.

Five tone presets change how much mess gets added: `casual` and `marketing` contract hard and
split at 18–20 words, `technical` sits in the middle, `professional` leaves intensifiers alone,
`academic` keeps the expanded forms (`it is`, `do not`) and splits only past 32 words.

`--audit` closes the loop: it measures the output and runs another pass while the score is
still above 55, at most twice. That is the "self-audit" idea from the humanizer projects —
the difference is that here it is a number you can inspect, not a claim.

It never invents a claim, never reorders an argument, and never touches code.

### What it will not touch

Markdown is parsed before anything is rewritten. Fenced code, inline code, URLs, link
destinations, HTML tags, YAML front matter and tables are masked, rewritten around, and
restored byte for byte:

````markdown
```python
client = OpenAI(api_key="sk-...")  # not a sentence, not rewritten
```
````

That guarantee is covered by tests, because a rewriter that edits inside a code block is a
rewriter that breaks documentation.

## Optional: let a model do the rewriting

The rule pass has a ceiling — it can fix how a sentence is built, not how an argument is
structured. If you want the stronger pass:

```bash
pip install "slopfree[llm]"
export OPENAI_API_KEY=...
```

```python
from slopfree.llm import rewrite_with_llm

clean = rewrite_with_llm(paragraph, model="gpt-4o-mini")
```

The prompt is strict: keep every fact and code snippet, vary sentence length, no new claims,
no added summary. Any OpenAI-compatible endpoint works through `OPENAI_API_BASE`.

## Library

```python
from slopfree import analyze, rewrite

report = analyze(text)
print(report.score, report.grade, report.signals)

result = rewrite(text, level=2)
print(result.text)
print(result.before.score, "->", result.after.score, f"({result.change_count} changes)")
```

## Exit codes

`slopfree check` returns `0` when everything is under the limit, `1` when a file scores above
`--max-score`, and `2` on bad usage. That makes it usable as a pre-commit hook:

```yaml
# .pre-commit-config.yaml
- repo: local
  hooks:
    - id: slopfree
      name: no AI-sounding prose in docs
      entry: slopfree check --max-score 55
      language: system
      files: \.md$
```

```bash
# or directly
slopfree check README.md --max-score 55 || echo "rewrite this draft first"
```

## Honest limits

This is the part most tools in this space skip.

- **No detector is a ground truth.** Detectors disagree with each other and with reality;
  they flag human writing (non-native English, formal academic prose, translated text) and
  pass generated text every day. A score here is a style measurement, not a verdict about
  authorship, and nothing in this package can promise that a specific detector will return a
  specific answer.
- **The rule pass is shallow by design.** It changes surface features, which is exactly what
  surface classifiers look at, but a model-based detector also scores meaning-level
  predictability. Paraphrasing with `rewrite_with_llm` moves that number more; it still does
  not guarantee anything.
- **Round-trip translation is not a shortcut.** Translating out to another language and back
  ("laundering") does add entropy, and it mangles facts, names and numbers on the way. It is
  also the first thing multilingual detectors were trained on. It is offered below only
  because people ask, and because it is honest to show what it costs.
- **Do not use this to pass off generated work as your own where that is prohibited.** Course
  rules, journal policies and employer contracts are about disclosure, not about style
  detection. This tool makes text read more like a person wrote it; it does not make
  undisclosed use acceptable.

## What this borrows, and from where

This is not a wrapper around another tool. The design merges what works in the open-source
humanizer projects and drops what does not:

- **Perplexity and burstiness as the target**, not a phrase blocklist (the framing used by
  Humanizer Pro and most commercial humanizers). Here burstiness is measured directly and
  reported, instead of being claimed.
- **Tone presets** for academic, technical, marketing and casual registers, the one feature
  every humanizer has and every linter lacks.
- **A self-audit pass** — measure, rewrite, measure again — instead of a single blind rewrite.
- **Forensic per-sentence flags** (`--explain`), borrowed from the detector side of the field,
  so a rewrite starts from evidence instead of a vibe.
- **What is deliberately dropped**: round-trip translation as a default (see below), random
  synonym substitution (it produces text that reads like a thesaurus), and any claim of a
  guaranteed detector result.

## Roadmap

- [ ] sentence-level paraphrase pass with a local model, no API key
- [ ] `--check-links` mode: compare two drafts sentence by sentence
- [ ] more phrase tables: Arabic, Spanish, German
- [ ] VS Code extension: score on save, quick fix per signal

## Contributing

Issues and pull requests are welcome. The useful contributions are phrase-table entries with
a real before/after, new signals with a citation, and tests that fail on a real document. See
[CONTRIBUTING.md](./CONTRIBUTING.md).

## License

MIT. See [LICENSE](./LICENSE).
