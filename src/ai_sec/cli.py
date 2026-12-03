"""The ai_sec command line."""

import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import click

from ai_sec import scanners
from ai_sec.report import UNRATED, write_html

TOP = 10


@click.group()
@click.version_option(package_name="ai_sec")
def cli():
    """Run the IaC scanners you have and merge their findings into one ranked list."""


@cli.command()
@click.argument("path", default=".", type=click.Path(exists=True, file_okay=False))
@click.option("--out", default="ai_sec_report", show_default=True, type=click.Path(file_okay=False),
              help="Directory for report.json and report.html. It is never scanned.")
def run(path, out):
    """Scan PATH with checkov, trivy and tflint, whichever are on PATH."""
    root, out_dir = Path(path).resolve(), Path(out).resolve()
    click.echo(f"ai_sec {version('ai_sec')} scanning {shown(path)}")
    results = [scanners.run(scanner, str(root), str(out_dir)) for scanner in scanners.SCANNERS]
    for scanner, result in zip(scanners.SCANNERS, results):
        click.echo(scanner_line(result, scanner.url))
    if all(r.status == "skipped" for r in results):
        click.echo("No scanner found on PATH. Install one of the above; Trivy gives severities.", err=True)
        sys.exit(2)

    findings, unrated = scanners.rank([f for r in results for f in r.findings])
    print_summary(findings, unrated)

    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "version": version("ai_sec"),
        "root": shown(path),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scanners": [
            {"name": r.name, "version": r.version, "status": r.status, "message": r.message,
             "count": len(r.findings), "passed": r.passed}
            for r in results
        ],
        "findings": [asdict(f) for f in findings],
        "unrated": [asdict(f) for f in unrated],
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    write_html(report, out_dir / "report.html")
    click.echo(f"\nReport: {Path(out) / 'report.html'} (data: report.json)")


def shown(path):
    """The scan path as typed, or only its folder name when it is absolute or '.'."""
    p = Path(path)
    return p.resolve().name if p.is_absolute() or p == Path(".") else str(p)


def scanner_line(result, url):
    if result.status == "skipped":
        return f"  {result.name:<8} skipped: {result.message} (install: {url})"
    if result.status == "failed":
        return f"  {result.name:<8} {result.version:<8} failed: {result.message}"
    return f"  {result.name:<8} {result.version:<8} ok: {len(result.findings)} findings, {result.passed} passed"


def print_summary(findings, unrated):
    counts = [f"{sev} {sum(f.severity == sev for f in findings)}" for sev in scanners.SEVERITIES]
    click.echo("\n" + "  ".join(counts + [f"Unrated {len(unrated)}"]))
    if findings:
        click.echo(f"\nTop {min(TOP, len(findings))} of {len(findings)} rated findings:")
        for f in findings[:TOP]:
            click.echo(f"  {f.severity:<8}  {f.file}:{f.line}  {f.rule_id}  {f.title}")
    if unrated:
        click.echo(f"\n{UNRATED}, first {min(TOP, len(unrated))} of {len(unrated)}:")
        for f in unrated[:TOP]:
            click.echo(f"  {f.file}:{f.line}  {f.rule_id}  {f.title}")
        click.echo("Hint: Trivy gives every finding a severity (https://trivy.dev).")
