"""Run the IaC scanners found on PATH and turn their JSON into one list of findings."""

import json
import os
import platform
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
    brew = "checkov"
    url = "https://www.checkov.io/2.Basics/Installing%20Checkov.html"

    def command(self, root, exclude):
        # --skip-path is a regex: match exactly that folder, not others that share its prefix.
        return ["checkov", "-d", root, "-o", "json", "--quiet", "--skip-path", re.escape(exclude) + "(/|$)"]

    def errors(self, data, stderr):
        reports = data if isinstance(data, list) else [data]
        count = sum(r.get("summary", {}).get("parsing_errors", 0) for r in reports)
        return f"{count} file(s) could not be parsed" if count else ""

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
    brew = "trivy"
    url = "https://trivy.dev/docs/latest/getting-started/installation/"

    def command(self, root, exclude):
        return ["trivy", "config", "--format", "json", "--skip-dirs", exclude, root]

    def errors(self, data, stderr):
        # Trivy skips a file it can't parse and only logs it, e.g. `ERROR [terraform parser] ... err="..."`.
        for line in stderr.splitlines():
            if "\tERROR\t" in line:
                match = re.search(r'file_path="([^"]*)".*err="([^"]*)', line)
                return f"could not parse {match[1]}: {match[2]}" if match else line.split("\tERROR\t", 1)[1]
        return ""

    def parse(self, data, root):
        findings, passed = [], 0
        for result in data.get("Results") or []:
            passed += result.get("MisconfSummary", {}).get("Successes", 0)
            for m in result.get("Misconfigurations") or []:
                findings.append(Finding(
                    self.name, m["ID"], m["Severity"] if m["Severity"] in SEVERITIES else None,
                    os.path.normpath(result["Target"]),
                    first_line(m.get("CauseMetadata", {}).get("StartLine")), m["Title"], m.get("PrimaryURL", ""),
                ))
        return findings, passed


class TFLint:
    name = "tflint"
    brew = "--cask terraform-linters/tap/tflint"
    url = "https://github.com/terraform-linters/tflint#installation"

    def command(self, root, exclude):
        # Run inside root (see run()), so file names come back relative to it. tflint has no exclude
        # option; findings in the report folder are dropped in run().
        return ["tflint", "--recursive", "--format", "json"]

    def errors(self, data, stderr):
        lines = [line for e in data.get("errors") or [] for line in e["message"].splitlines() if line.strip()]
        return next((line for line in lines if ".tf:" in line), lines[0]) if lines else ""

    def parse(self, data, root):
        findings = [
            Finding(
                self.name, i["rule"]["name"], TFLINT_SEVERITY.get(i["rule"]["severity"]),
                os.path.normpath(i["range"]["filename"]), first_line(i["range"]["start"]["line"]),
                i["message"], i["rule"].get("link", ""),
            )
            for i in data.get("issues") or []
        ]
        return findings, 0


SCANNERS = (Trivy(), Checkov(), TFLint())


def install_hint(scanner):
    return f"brew install {scanner.brew}" if platform.system() == "Darwin" else scanner.url


def version(executable):
    out = subprocess.run([executable, "--version"], capture_output=True, text=True, check=False).stdout
    match = re.search(r"\d+\.\d+\.\d+", out)
    return match.group(0) if match else "unknown"


TIMEOUT = 900  # seconds per scanner


def run(scanner, root, exclude):
    """Run one scanner. A missing scanner is skipped. It has failed when its output isn't valid JSON or
    when it reports files it could not parse; findings from the files it did read are kept."""
    result = Result(scanner.name)
    if not shutil.which(scanner.name):
        result.status, result.message = "skipped", f"{scanner.name} not found on PATH (install: {install_hint(scanner)})"
        return result
    result.version = version(scanner.name)
    try:
        proc = subprocess.run(scanner.command(root, exclude), cwd=root, capture_output=True, text=True,
                              timeout=TIMEOUT, check=False)
        data = json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        result.status, result.message = "failed", f"timed out after {TIMEOUT} seconds"
        return result
    except ValueError:
        stderr = proc.stderr.strip().splitlines()
        result.status, result.message = "failed", stderr[-1] if stderr else "no JSON output"
        return result
    try:
        findings, result.passed = scanner.parse(data, root)
        result.message = scanner.errors(data, proc.stderr)
    except (KeyError, TypeError, AttributeError, IndexError) as error:
        result.status, result.message = "failed", f"unexpected JSON ({error!r})"
        return result
    out = os.path.relpath(exclude, root)
    result.findings = [f for f in findings if f.file != out and not f.file.startswith(out + os.sep)]
    if result.message:
        result.status = "failed"
    return result


def rank(findings):
    """Split findings into rated (by severity, file, line) and unrated (by file, line)."""
    rated = sorted(
        (f for f in findings if f.severity),
        key=lambda f: (SEVERITIES.index(f.severity), f.file, f.line, f.scanner, f.rule_id),
    )
    unrated = sorted((f for f in findings if not f.severity), key=lambda f: (f.file, f.line, f.scanner, f.rule_id))
    return rated, unrated
