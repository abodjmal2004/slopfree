# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-09

### Added
- `slopfree check`: slop score 0-100 from seven measured signals, `--json`, `--max-score`
  for CI, directory scanning.
- `slopfree rewrite`: three deterministic levels (vocabulary, plumbing, rhythm), `--diff`,
  `--in-place`, `--output`.
- Markdown-aware masking: code fences, inline code, URLs, link targets, HTML, front matter
  and tables are never rewritten.
- Optional `slopfree[llm]` extra: `rewrite_with_llm()` and the `--roundtrip` translation chain.
- 29 tests, ruff clean, Python 3.9 to 3.13.
