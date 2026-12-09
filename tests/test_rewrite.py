import pytest

from slopfree import rewrite
from slopfree.rewrite import diff_lines
from slopfree.text import split_sentences

SAMPLE = (
    "# Why teams adopt observability\n\n"
    "In today's fast-paced world, it is important to note that observability has become a "
    "crucial part of modern software delivery. Furthermore, teams that leverage comprehensive "
    "telemetry are able to delve into the root causes of incidents in order to reduce downtime.\n\n"
    "```python\nclient = OpenAI(api_key='sk-test')  # do not rewrite this\n```\n\n"
    "It should be noted that this approach is robust, seamless, and holistic; teams should "
    "utilize it prior to onboarding new services.\n"
)


def test_level_one_only_swaps_vocabulary():
    result = rewrite(SAMPLE, level=1)
    assert "get into" in result.text or "dig into" in result.text
    assert "it is" in result.text  # contractions are a level 2 change


def test_level_two_adds_contractions_and_drops_connectives():
    result = rewrite(SAMPLE, level=2)
    assert "Furthermore," not in result.text
    assert "In order to" not in result.text


def test_contractions_are_applied_with_case_preserved():
    result = rewrite("It is fine. Do not worry, we are here.", level=2)
    assert "It's fine" in result.text
    assert "Don't worry" in result.text
    assert "we're here" in result.text


def test_code_is_byte_identical():
    result = rewrite(SAMPLE, level=3)
    assert "client = OpenAI(api_key='sk-test')  # do not rewrite this" in result.text
    assert result.text.count("```") == 2


def test_links_and_urls_survive():
    text = "We use [the docs](https://example.com/a_b) daily, and it is very useful."
    result = rewrite(text, level=3)
    assert "https://example.com/a_b" in result.text
    assert "the docs" in result.text


def test_score_drops_after_rewrite():
    result = rewrite(SAMPLE, level=2)
    assert result.before is not None and result.after is not None
    assert result.after.score < result.before.score


def test_changes_are_listed():
    result = rewrite(SAMPLE, level=3)
    assert result.change_count > 5
    assert any("vocab" in change for change in result.changes)


def test_level_is_validated():
    with pytest.raises(ValueError):
        rewrite("Some text.", level=4)


def test_heading_is_not_rewritten():
    result = rewrite("# A robust and comprehensive guide\n\nThis is fine.", level=3)
    assert result.text.startswith("# A robust and comprehensive guide")


def test_idempotent_second_pass_changes_little():
    once = rewrite(SAMPLE, level=2).text
    twice = rewrite(once, level=2).text
    assert len(twice) - len(once) < 40


def test_sentence_splitting_handles_abbreviations():
    sentences = split_sentences("Use e.g. this one. Then stop.")
    assert len(sentences) == 2


def test_long_sentence_is_split():
    sentence = (
        "The first part of the sentence explains one idea that runs on for a while, and the "
        "second part explains another idea that also runs on for a while longer than it should."
    )
    result = rewrite(sentence, level=2)
    assert result.text.count(".") >= 2


def test_empty_input_is_safe():
    result = rewrite("", level=2)
    assert result.text == ""


def test_diff_is_unified():
    lines = diff_lines("one two.", "one two three.")
    assert lines[0].startswith("---")
    assert any(line.startswith("+") for line in lines)


def test_academic_tone_keeps_expanded_forms():
    result = rewrite("It is clear. We do not know.", level=2, tone="academic")
    assert "It is clear" in result.text
    assert "do not" in result.text


def test_casual_tone_contracts():
    result = rewrite("It is clear. We do not know.", level=2, tone="casual")
    assert "It's clear" in result.text
    assert "don't" in result.text


def test_unknown_tone_is_rejected():
    with pytest.raises(ValueError):
        rewrite("Text.", tone="pirate")


def test_audit_runs_until_the_score_drops():
    result = rewrite(SAMPLE, level=3, audit=True)
    assert result.after is not None
    assert result.after.score <= result.before.score
    assert result.tone == "neutral"
