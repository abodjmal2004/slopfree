"""Command line interface: `slopfree check`, `slopfree rewrite`, `slopfree score`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .metrics import Report, analyze, sentence_flags
from .rewrite import LEVEL_NAMES, MAX_LEVEL, diff_lines, rewrite
from .rules import TONES

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2

_BAR = "█"


def _read(paths: list[str]) -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = []
    for raw in paths:
        path = Path(raw)
        if not path.exists():
            raise SystemExit(f"slopfree: no such file: {path}")
        if path.is_dir():
            for child in sorted(path.rglob("*.md")):
                files.append((child, child.read_text(encoding="utf-8")))
        else:
            files.append((path, path.read_text(encoding="utf-8")))
    if not files:
        raise SystemExit("slopfree: no files matched")
    return files


def _bar(score: int, width: int = 20) -> str:
    filled = round(width * score / 100)
    return _BAR * filled + "·" * (width - filled)


def _print_report(name: str, report: Report) -> None:
    print(f"{name}  {report.score:>3}/100  [{_bar(report.score)}]  {report.grade}")
    print(
        f"  {report.words} words · {report.sentences} sentences · "
        f"burstiness {report.burstiness} · contractions {report.contraction_rate:.1%} · "
        f"phrases {report.phrase_hits_per_100}/100w"
    )
    if report.signals:
        print(f"  signals: {', '.join(report.signals)}")
    if report.top_phrases:
        print(f"  phrases: {', '.join(report.top_phrases)}")


def _print_flags(text: str) -> None:
    flags = sentence_flags(text)
    if not flags:
        print("  no flagged sentences")
        return
    for sentence, reasons in flags[:12]:
        excerpt = sentence if len(sentence) <= 88 else sentence[:85] + "..."
        print(f"  · {excerpt}\n      {', '.join(reasons)}")


def cmd_check(args: argparse.Namespace) -> int:
    files = _read(args.paths)
    worst = 0
    payload = []
    for path, text in files:
        report = analyze(text)
        worst = max(worst, report.score)
        payload.append({"file": str(path), **report.to_dict()})
        if args.json:
            continue
        _print_report(str(path), report)
        if args.explain:
            _print_flags(text)
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    threshold = args.max_score
    if threshold is not None and worst > threshold:
        if not args.json:
            print(f"\n{worst} is above the limit of {threshold}", file=sys.stderr)
        return EXIT_FINDINGS
    return EXIT_OK


def cmd_score(args: argparse.Namespace) -> int:
    text = sys.stdin.read() if args.stdin else " ".join(args.text)
    report = analyze(text)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        _print_report("stdin" if args.stdin else "text", report)
        if args.explain:
            _print_flags(text)
    return EXIT_OK


def cmd_rewrite(args: argparse.Namespace) -> int:
    if args.in_place and args.output:
        raise SystemExit("slopfree: --in-place and --output are mutually exclusive")
    files = _read(args.paths)
    for path, text in files:
        if args.roundtrip:
            from .llm import roundtrip

            languages = tuple(part.strip() for part in args.roundtrip.split(",") if part.strip())
            text = roundtrip(text, languages=languages)
        result = rewrite(
            text, level=args.level, tone=args.tone, audit=args.audit, measure=not args.no_score
        )
        if args.diff:
            print("\n".join(diff_lines(text, result.text)))
        elif not args.in_place and not args.output:
            print(result.text)
        if not args.quiet and result.before and result.after:
            print(
                f"\n{path}: {result.before.score} -> {result.after.score} "
                f"({result.change_count} changes, level {result.level} "
                f"{LEVEL_NAMES[result.level]})",
                file=sys.stderr,
            )
        if args.output:
            Path(args.output).write_text(result.text, encoding="utf-8")
        elif args.in_place:
            path.write_text(result.text, encoding="utf-8")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="slopfree",
        description="Score prose for AI-sounding patterns and rewrite it into plainer English.",
    )
    parser.add_argument("--version", action="version", version=f"slopfree {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="score files and list the signals")
    check.add_argument("paths", nargs="+", help="markdown or text files, or directories")
    check.add_argument("--json", action="store_true", help="machine readable output")
    check.add_argument("--explain", action="store_true", help="list the flagged sentences")
    check.add_argument(
        "--max-score",
        type=int,
        default=None,
        metavar="N",
        help="exit 1 when any file scores above N",
    )
    check.set_defaults(func=cmd_check)

    score = sub.add_parser("score", help="score text passed on the command line or stdin")
    score.add_argument("text", nargs="*", help="text to score")
    score.add_argument("--stdin", action="store_true", help="read the text from stdin")
    score.add_argument("--json", action="store_true")
    score.add_argument("--explain", action="store_true")
    score.set_defaults(func=cmd_score)

    rw = sub.add_parser("rewrite", help="rewrite prose and report the score change")
    rw.add_argument("paths", nargs="+")
    rw.add_argument(
        "--level",
        type=int,
        default=2,
        choices=range(1, MAX_LEVEL + 1),
        metavar="{1,2,3}",
        help="1 vocabulary, 2 plumbing, 3 rhythm",
    )
    rw.add_argument("--in-place", action="store_true", help="overwrite the input files")
    rw.add_argument("-o", "--output", help="write the result to a single file")
    rw.add_argument("--diff", action="store_true", help="print a unified diff instead")
    rw.add_argument(
        "--tone",
        choices=sorted(TONES),
        default="neutral",
        help="how much mess to add: casual, technical, professional, academic, marketing",
    )
    rw.add_argument(
        "--audit",
        action="store_true",
        help="re-measure and run another pass while the score is still above 55",
    )
    rw.add_argument("--no-score", action="store_true", help="skip the before/after measurement")
    rw.add_argument("-q", "--quiet", action="store_true")
    rw.add_argument(
        "--roundtrip",
        metavar="L1,L2,...",
        help="translate the text out through these languages and back first "
        "(needs 'pip install slopfree[llm]'; costs one API call per hop)",
    )
    rw.set_defaults(func=cmd_rewrite)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
