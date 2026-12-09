from slopfree.metrics import analyze, grade_for

GENERATED = (
    "In today's fast-paced world, it is important to note that observability has become a "
    "crucial part of modern software delivery. Furthermore, teams that leverage comprehensive "
    "telemetry are able to delve into the root causes of incidents in order to reduce downtime. "
    "Moreover, it is worth noting that a myriad of organizations have already embarked on this "
    "journey. It should be noted that this approach is robust, seamless, and holistic; teams "
    "should utilize it prior to onboarding new services."
)

HUMAN = (
    "I spent a week reading incident reports, and the pattern was boring. Dashboards were fine. "
    "The gaps were in the boring places: a queue with no lag metric, a retry loop nobody had "
    "drawn. We fixed three of those in an afternoon. Two years later, one of them is still the "
    "thing that pages me least."
)


def test_generated_text_scores_higher_than_human_text():
    assert analyze(GENERATED).score > analyze(HUMAN).score
    assert analyze(GENERATED).score >= 55


def test_human_text_lands_in_the_low_band():
    assert analyze(HUMAN).score <= 45


def test_short_text_is_not_judged():
    report = analyze("Too short to say.")
    assert report.grade == "too short"
    assert report.score == 0


def test_code_and_links_are_ignored_by_statistics():
    text = "```python\nx = 1\n```\n\nSee [the docs](https://example.com/very/long/url)."
    report = analyze(text)
    assert report.words < 10


def test_phrase_hits_are_reported():
    report = analyze(GENERATED)
    assert report.phrase_hits_per_100 > 2
    assert any("leverage" in phrase for phrase in report.top_phrases)


def test_report_serializes_to_json_friendly_dict():
    data = analyze(GENERATED).to_dict()
    assert data["score"] == analyze(GENERATED).score
    assert isinstance(data["signals"], list)


def test_grades_cover_the_whole_range():
    assert grade_for(10) == "human"
    assert grade_for(45) == "mixed"
    assert grade_for(60) == "suspect"
    assert grade_for(90) == "generated"


def test_sentence_flags_point_at_reasons():
    from slopfree.metrics import sentence_flags

    flags = sentence_flags(GENERATED)
    assert flags
    reasons = " ".join(reason for _sentence, reasons in flags for reason in reasons)
    assert "phrase" in reasons


def test_clean_text_has_no_flags():
    from slopfree.metrics import sentence_flags

    assert sentence_flags("I went home. It rained.") == []
