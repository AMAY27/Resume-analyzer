"""Command-line entry point.

Usage:
    python -m cli.ats --resume path/to/resume.pdf --jd path/to/jd.txt
    python -m cli.ats --resume r.pdf --jd-text "Software Engineer with 5+ years..."
    python -m cli.ats --resume r.pdf --jd jd.txt --json     # machine-readable output
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from analyzer.pipeline import analyze

console = Console()


def _color_for(score: float) -> str:
    if score >= 75:
        return "green"
    if score >= 55:
        return "yellow"
    return "red"


def _print_human(report) -> None:
    score = report.final_score
    color = _color_for(score)

    console.print()
    console.print(Panel(
        Text(f"ATS Match Score: {score}/100", style=f"bold {color}", justify="center"),
        border_style=color,
    ))

    # Component breakdown table
    cs = report.breakdown["component_scores"]
    wc = report.breakdown["weighted_contribution"]
    weights = report.breakdown["weights"]

    tbl = Table(title="Score Breakdown", show_header=True, header_style="bold")
    tbl.add_column("Component", style="cyan")
    tbl.add_column("Weight", justify="right")
    tbl.add_column("Score (0–1)", justify="right")
    tbl.add_column("Weighted (0–100)", justify="right")
    for key in ("skill_match", "tfidf", "title", "experience", "education"):
        tbl.add_row(
            key,
            f"{weights[key]:.0%}",
            f"{cs[key]:.3f}",
            f"{wc[key]:.2f}",
        )
    console.print(tbl)

    # Skills detail
    sk = report.breakdown["skill"]
    if sk["required_missing"] or sk["preferred_missing"]:
        skt = Table(title="Skills Gap", show_header=True, header_style="bold")
        skt.add_column("Bucket", style="cyan")
        skt.add_column("Matched", style="green")
        skt.add_column("Missing", style="red")
        skt.add_row("Required",
                    ", ".join(sk["required_matched"]) or "—",
                    ", ".join(sk["required_missing"]) or "—")
        skt.add_row("Preferred",
                    ", ".join(sk["preferred_matched"]) or "—",
                    ", ".join(sk["preferred_missing"]) or "—")
        console.print(skt)

    # Extracted bits
    ext = report.breakdown["extracted"]
    info = Table(title="Detected", show_header=False)
    info.add_column("Field", style="cyan")
    info.add_column("Value")
    info.add_row("Resume title", str(ext["resume_title"] or "—"))
    info.add_row("Resume years", f"{ext['resume_years']:.1f}")
    info.add_row("JD target title", str(ext["jd_target_title"] or "—"))
    info.add_row("JD years required", str(ext["jd_years_required"] or "—"))
    info.add_row("JD required skills", ", ".join(ext["jd_required_skills"]) or "—")
    info.add_row("JD preferred skills", ", ".join(ext["jd_preferred_skills"]) or "—")
    info.add_row("Sections detected", ", ".join(report.sections_detected) or "—")
    console.print(info)

    # Suggestions
    if report.suggestions:
        console.print("\n[bold]Suggestions[/bold]")
        sev_styles = {"critical": "red", "warning": "yellow", "info": "blue"}
        for s in report.suggestions:
            badge = f"[{sev_styles.get(s.severity, 'white')}]{s.severity.upper()}[/]"
            console.print(f"{badge} {s.message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ats",
        description="Score a resume against a job description with classical ATS algorithms.",
    )
    parser.add_argument("--resume", required=True, help="Path to resume (.pdf, .docx, .txt)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--jd", help="Path to a text file containing the job description")
    group.add_argument("--jd-text", help="Job description as a string")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument(
        "--enforce-knockouts",
        action="store_true",
        help="Zero the final score if any detected knockout is not satisfied by the resume.",
    )

    args = parser.parse_args(argv)

    resume_path = Path(args.resume)
    if not resume_path.exists():
        console.print(f"[red]Resume not found:[/red] {resume_path}", soft_wrap=True)
        return 2

    if args.jd:
        jd_path = Path(args.jd)
        if not jd_path.exists():
            console.print(f"[red]JD not found:[/red] {jd_path}", soft_wrap=True)
            return 2
        jd_text = jd_path.read_text(encoding="utf-8", errors="ignore")
    else:
        jd_text = args.jd_text or ""

    report = analyze(resume_path, jd_text, enforce_knockouts=args.enforce_knockouts)

    if args.json:
        print(report.to_json())
    else:
        _print_human(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
