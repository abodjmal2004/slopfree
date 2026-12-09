"""Optional second pass: let a model do the rewriting instead of the rule tables.

The rule pass is deterministic and offline; it also has a ceiling, because it cannot
restructure an argument. This module hands a paragraph to a chat model with strict
instructions and returns the rewrite. It is opt-in (`pip install slopfree[llm]`) and never
runs unless you ask for it.
"""

from __future__ import annotations

import os

SYSTEM_PROMPT = (
    "You are a line editor for prose. Rewrite the passage so it reads like a person wrote "
    "it in one sitting: vary sentence length, use contractions, keep one idea per sentence, "
    "drop stock phrases and throat-clearing. Keep every fact, number, name and code snippet "
    "exactly as given. Do not add new claims. Do not add a summary or a conclusion. "
    "Return only the rewritten passage."
)


class LLMUnavailable(RuntimeError):
    """Raised when the optional OpenAI dependency or credentials are missing."""


def available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def rewrite_with_llm(
    text: str,
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
    base_url: str | None = None,
    temperature: float = 0.7,
) -> str:
    """Rewrite a passage with a chat model. Requires `pip install slopfree[llm]`."""
    try:
        from openai import OpenAI
    except ImportError as error:  # pragma: no cover - depends on the environment
        raise LLMUnavailable("install the extra first: pip install 'slopfree[llm]'") from error

    key = api_key or os.environ.get("OPENAI_API_KEY")
    if not key:
        raise LLMUnavailable("set OPENAI_API_KEY or pass api_key=")

    client = OpenAI(api_key=key, base_url=base_url or os.environ.get("OPENAI_API_BASE") or None)
    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise LLMUnavailable("the model returned an empty completion")
    return content.strip()


TRANSLATE_PROMPT = (
    "Translate the passage into {target}. Keep names, numbers, units and code exactly as "
    "they are. Return only the translation, with no commentary."
)


def _translate(text: str, target: str, client: object, model: str, temperature: float) -> str:
    response = client.chat.completions.create(  # type: ignore[attr-defined]
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": TRANSLATE_PROMPT.format(target=target)},
            {"role": "user", "content": text},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise LLMUnavailable(f"empty translation from {target}")
    return content.strip()


def roundtrip(
    text: str,
    languages: tuple[str, ...] = ("Hindi", "Arabic", "English"),
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
    base_url: str | None = None,
    temperature: float = 0.8,
) -> str:
    """Translate out through each language in turn and back.

    Every hop is lossy, and that loss is the point: the syntax stops being the model's
    default English. It also costs one API call per hop and can bend names and numbers, so
    read the output before you use it. This is the "translation laundering" trick that people
    ask about; it is included because it is honest to show what it does and what it costs.
    """
    try:
        from openai import OpenAI
    except ImportError as error:  # pragma: no cover - depends on the environment
        raise LLMUnavailable("install the extra first: pip install 'slopfree[llm]'") from error

    key = api_key or os.environ.get("OPENAI_API_KEY")
    if not key:
        raise LLMUnavailable("set OPENAI_API_KEY or pass api_key=")
    client = OpenAI(api_key=key, base_url=base_url or os.environ.get("OPENAI_API_BASE") or None)

    current = text
    for language in languages:
        current = _translate(current, language, client, model, temperature)
    return current
