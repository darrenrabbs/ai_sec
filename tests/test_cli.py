"""End-to-end tests: run the installed `ai_sec` CLI as a subprocess."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TERRAFORM = Path(__file__).parent / "terraform"
needs_checkov = pytest.mark.skipif(not shutil.which("checkov"), reason="checkov not on PATH")


def no_key_env():
    return {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}


def test_help_exits_zero():
    assert subprocess.run(["ai_sec", "--help"], capture_output=True, env=no_key_env()).returncode == 0


def test_openai_not_imported_without_key():
    code = "import sys, ai_sec.linter_runner; print('openai' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=no_key_env())
    assert out.stdout.strip() == "False"


@needs_checkov
def test_run_reports_every_failed_checkov_check(tmp_path):
    run = subprocess.run(["ai_sec", "run", str(TERRAFORM), "--no-dash"], cwd=tmp_path, env=no_key_env())
    assert run.returncode == 0

    report = json.loads((tmp_path / "reports" / "report.json").read_text())
    reported = [f for f in report["linters"]["checkov"] if f["Severity"] != "N/A"]

    direct = subprocess.run(["checkov", "-d", str(TERRAFORM), "-o", "json", "--quiet"], capture_output=True, text=True)
    results = json.loads(direct.stdout)
    results = results if isinstance(results, list) else [results]
    assert len(reported) == sum(r["summary"]["failed"] for r in results)
