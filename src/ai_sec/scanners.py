"""Run the IaC scanners found on PATH and turn their JSON into one list of findings."""

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")
TFLINT_SEVERITY = {"error": "MEDIUM", "warning": "LOW", "notice": "INFO"}


@dataclass
class Finding:
    scanner: str
    rule_id: str
    severity: str | None  # one of SEVERITIES, or None when the scanner gives none
    file: str  # relative to the scan root
    line: int
    title: str
    link: str


@dataclass
class Result:
    name: str
    version: str = ""
    status: str = "ok"  # ok, skipped or failed
    message: str = ""
    passed: int = 0
    findings: list[Finding] = field(default_factory=list)


def relative(path, root):
    return os.path.relpath(os.path.abspath(path), root)


def first_line(line):
    return max(1, int(line or 1))


class Checkov:
    name = "checkov"
    url = "https://www.checkov.io/2.Basics/Installing%20Checkov.html"

    def command(self, root, exclude):
        return ["checkov", "-d", root, "-o", "json", "--quiet", "--skip-path", exclude]

    def parse(self, data, root):
        reports = data if isinstance(data, list) else [data]
        findings = []
        for report in reports:
            for check in report.get("results", {}).get("failed_checks", []):
                severity = (check.get("severity") or "").upper()
                findings.append(Finding(
                    self.name, check["check_id"], severity if severity in SEVERITIES else None,
                    relative(check["file_abs_path"], root), first_line(check["file_line_range"][0]),
                    f'{check["check_name"]} ({check["resource"]})', check.get("guideline") or "",
                ))
        return findings, sum(r.get("summary", {}).get("passed", 0) for r in reports)


class Trivy:
    name = "trivy"
    url = "https://trivy.dev/docs/latest/getting-started/installation/"

    def command(self, root, exclude):
        return ["trivy", "config", "--format", "json", "--skip-dirs", exclude, root]

    def parse(self, data, root):
        findings, passed = [], 0
        for result in data.get("Results") or []:
            passed += result.get("MisconfSummary", {}).get("Successes", 0)
            for m in result.get("Misconfigurations") or []:
                findings.append(Finding(
                    self.name, m.get("LongID") or m["ID"], m["Severity"] if m["Severity"] in SEVERITIES else None,
                    os.path.normpath(result["Target"]),
                    first_line(m.get("CauseMetadata", {}).get("StartLine")), m["Title"], m.get("PrimaryURL", ""),
                ))
        return findings, passed


class TFLint:
    name = "tflint"
    url = "https://github.com/terraform-linters/tflint#installation"

    def command(self, root, exclude):
        return ["tflint", "--recursive", "--format", "json", "--chdir", root]

    def parse(self, data, root):
        # With --chdir, tflint reports file names relative to our working directory.
        findings = [
            Finding(
                self.name, i["rule"]["name"], TFLINT_SEVERITY.get(i["rule"]["severity"]),
                relative(i["range"]["filename"], root), first_line(i["range"]["start"]["line"]),
                i["message"], i["rule"].get("link", ""),
            )
            for i in data.get("issues") or []
        ]
        return findings, 0


SCANNERS = (Trivy(), Checkov(), TFLint())


def version(executable):
    out = subprocess.run([executable, "--version"], capture_output=True, text=True, check=False).stdout
    match = re.search(r"\d+\.\d+\.\d+", out)
    return match.group(0) if match else "unknown"


def run(scanner, root, exclude):
    """Run one scanner. A missing scanner is skipped; output that isn't valid JSON is a failure."""
    result = Result(scanner.name)
    if not shutil.which(scanner.name):
        result.status, result.message = "skipped", f"{scanner.name} not found on PATH"
        return result
    result.version = version(scanner.name)
    proc = subprocess.run(scanner.command(root, exclude), capture_output=True, text=True, check=False)
    try:
        result.findings, result.passed = scanner.parse(json.loads(proc.stdout), root)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        stderr = proc.stderr.strip().splitlines()
        result.status = "failed"
        result.message = stderr[-1] if stderr else f"unreadable output ({error!r})"
    return result


def rank(findings):
    """Split findings into rated (by severity, file, line) and unrated (by file, line)."""
    rated = sorted(
        (f for f in findings if f.severity),
        key=lambda f: (SEVERITIES.index(f.severity), f.file, f.line, f.scanner, f.rule_id),
    )
    unrated = sorted((f for f in findings if not f.severity), key=lambda f: (f.file, f.line, f.scanner, f.rule_id))
    return rated, unrated
