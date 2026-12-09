import json

from slopfree.cli import main

GENERATED = (
    "In today's fast-paced world, it is important to note that observability has become a "
    "crucial part of modern software delivery. Furthermore, teams that leverage comprehensive "
    "telemetry are able to delve into the root causes of incidents in order to reduce downtime."
)


def test_check_prints_score(tmp_path, capsys):
    path = tmp_path / "post.md"
    path.write_text(GENERATED, encoding="utf-8")
    assert main(["check", str(path)]) == 0
    assert "/100" in capsys.readouterr().out


def test_check_json_output(tmp_path, capsys):
    path = tmp_path / "post.md"
    path.write_text(GENERATED, encoding="utf-8")
    main(["check", str(path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["file"].endswith("post.md")
    assert payload[0]["score"] >= 50


def test_max_score_fails_the_run(tmp_path, capsys):
    path = tmp_path / "post.md"
    path.write_text(GENERATED, encoding="utf-8")
    assert main(["check", str(path), "--max-score", "5"]) == 1


def test_directory_is_scanned(tmp_path, capsys):
    (tmp_path / "a.md").write_text(GENERATED, encoding="utf-8")
    (tmp_path / "b.md").write_text(GENERATED, encoding="utf-8")
    main(["check", str(tmp_path)])
    out = capsys.readouterr().out
    assert "a.md" in out and "b.md" in out


def test_rewrite_in_place(tmp_path, capsys):
    path = tmp_path / "post.md"
    path.write_text(GENERATED, encoding="utf-8")
    assert main(["rewrite", str(path), "--in-place", "--quiet"]) == 0
    rewritten = path.read_text(encoding="utf-8")
    assert "Furthermore" not in rewritten
    assert "leverage" not in rewritten


def test_rewrite_output_file(tmp_path, capsys):
    path = tmp_path / "post.md"
    path.write_text(GENERATED, encoding="utf-8")
    out = tmp_path / "clean.md"
    main(["rewrite", str(path), "-o", str(out), "--quiet"])
    assert out.exists()
    assert "leverage" not in out.read_text(encoding="utf-8")


def test_score_reads_stdin(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(GENERATED))
    main(["score", "--stdin"])
    assert "/100" in capsys.readouterr().out


def test_missing_file_exits_with_message(tmp_path):
    try:
        main(["check", str(tmp_path / "nope.md")])
    except SystemExit as error:
        assert "no such file" in str(error)
    else:  # pragma: no cover
        raise AssertionError("expected SystemExit")
