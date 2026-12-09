# Contributing

Thanks for taking a look. The project is small on purpose, so the useful contributions are
specific ones:

1. **A phrase-table entry** with a real before/after. Open an issue with the sentence you saw
   and the sentence you would write instead. If it is a pattern and not a one-off, it belongs
   in `src/slopfree/rules.py`.
2. **A new signal** with a source. Anything that goes into the score needs a reason to be
   there and a rough idea of its weight.
3. **A test that fails on a real document.** Paste the paragraph, add the assertion.

## Development

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/ruff check .
.venv/bin/python -m pytest
```

Keep the rewrite deterministic and offline. Anything that needs a model belongs behind the
optional `llm` extra, never in the default path.

## Pull requests

- One change per PR, with a test.
- Keep `slopfree rewrite` idempotent-ish: a second pass over the output should change little.
- Do not let the rewriter touch code blocks. That invariant is tested; keep it tested.
