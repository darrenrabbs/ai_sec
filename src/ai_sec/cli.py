"""The ai_sec command line."""

import json
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import click

from ai_sec import scanners
from ai_sec.explain import explain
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
@click.option("--explain", "explain_count", default=5, show_default=True, type=click.IntRange(min=0),
              help="Explain the top N findings with AI (needs the ai extra, OPENAI_API_KEY and AI_SEC_MODEL). 0 turns it off.")
@click.option("--scanners", "chosen", default=",".join(s.name for s in scanners.SCANNERS), show_default=True,
              callback=lambda ctx, param, value: choose(value), help="Comma-separated scanners to run.")
def run(path, out, explain_count, chosen):
    """Scan PATH with the chosen scanners that are on PATH."""
    root, out_dir = Path(path).resolve(), Path(out).resolve()
    if out_dir == root or out_dir in root.parents:
        raise click.UsageError("--out must be a folder inside or beside PATH, not PATH itself or a parent of it.")
    click.echo(f"ai_sec {version('ai_sec')} scanning {shown(path)}")
    results = [scanners.run(scanner, str(root), str(out_dir)) for scanner in chosen]
    for result in results:
        click.echo(scanner_line(result))
    if all(r.status == "skipped" for r in results):
        click.echo("No scanner found on PATH. Install one of the above; Trivy gives severities.", err=True)
        sys.exit(2)

    findings, unrated = scanners.rank([f for r in results for f in r.findings])
    print_summary(findings, unrated, trivy_ran=any(r.name == "trivy" and r.status == "ok" for r in results))

    ranked = [asdict(f) for f in findings + unrated]
    explanations, warning = explain(ranked, root, explain_count)
    for index, text in explanations.items():
        ranked[index]["explanation"] = text
    if warning:
        click.echo(f"warning: {warning}", err=True)
    print_explanations(ranked)

    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "version": version("ai_sec"),
        "root": shown(path),
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "scanners": [
            {"name": r.name, "version": r.version, "status": r.status, "message": r.message,
             "count": len(r.findings), "passed": r.passed}
            for r in results
        ],
        "findings": ranked[:len(findings)],
        "unrated": ranked[len(findings):],
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    write_html(report, out_dir / "report.html")
    click.echo(f"\nReport: {Path(out) / 'report.html'} (data: report.json)")


def choose(value):
    """The scanners named in --scanners, in the usual order."""
    names = {n.strip().lower() for n in value.split(",") if n.strip()}
    valid = [s.name for s in scanners.SCANNERS]
    if not names or names - set(valid):
        unknown = ", ".join(sorted(names - set(valid))) or "none given"
        raise click.BadParameter(f"{unknown}. Valid names: {', '.join(valid)}.")
    return [s for s in scanners.SCANNERS if s.name in names]


def shown(path):
    """The scan path as typed, or only its folder name when it is absolute or '.'."""
    p = Path(path)
    return p.resolve().name if p.is_absolute() or p == Path(".") else str(p)


def scanner_line(result):
    if result.status == "skipped":
        return f"  {result.name:<8} skipped: {result.message}"
    if result.status == "failed":
        return f"  {result.name:<8} {result.version:<8} failed: {result.message}"
    return f"  {result.name:<8} {result.version:<8} ok: {len(result.findings)} findings, {result.passed} passed"


def print_summary(findings, unrated, trivy_ran):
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
        if not trivy_ran:
            click.echo("Hint: Trivy gives every finding a severity (https://trivy.dev).")


def print_explanations(ranked, shown_count=3):
    explained = [f for f in ranked if "explanation" in f][:shown_count]
    if explained:
        click.echo(f"\nExplanations (top {len(explained)}, all of them in the report):")
    for f in explained:
        click.echo(f"  {f['severity'] or 'UNRATED'}  {f['file']}:{f['line']}  {f['rule_id']}\n    {f['explanation']}")
