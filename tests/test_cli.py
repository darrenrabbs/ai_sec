"""End-to-end tests: run the installed `ai_sec` CLI against tests/fixtures with the real scanners.

Tests for a scanner that isn't on PATH are skipped.
"""

import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
SCANNERS = ["trivy", "checkov", "tflint"]
AI_SEC = shutil.which("ai_sec")
AI_VARS = ("OPENAI_API_KEY", "AI_SEC_MODEL", "OPENAI_BASE_URL")
TFLINT_SEVERITY = {"error": "MEDIUM", "warning": "LOW", "notice": "INFO"}


def clean_env(**extra):
    """The test environment without the AI variables, so no test here calls a model."""
    return {k: v for k, v in os.environ.items() if k not in AI_VARS} | extra


def needs(*names):
    missing = [n for n in names if not shutil.which(n)]
    return pytest.mark.skipif(bool(missing), reason=f"not on PATH: {', '.join(missing)}")


def path_with(tmp_path, names):
    """A PATH holding ai_sec and only the named scanners."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name in names:
        (bin_dir / name).symlink_to(shutil.which(name))
    return f"{Path(AI_SEC).parent}:{bin_dir}:/usr/bin:/bin"


def ai_sec(root, out, path=None, cwd=None, args=(), **env):
    env = clean_env(**({"PATH": path} if path else {}), **env)
    run = subprocess.run([AI_SEC, "run", str(root), "--out", str(out), *args], capture_output=True, text=True,
                         env=env, cwd=cwd, check=False)
    report = out / "report.json"
    return run, json.loads(report.read_text()) if report.exists() else None


def direct_count(name, root, out):
    """Count findings from the scanner run directly, with the flags ai_sec uses."""
    commands = {
        "checkov": ["checkov", "-d", root, "-o", "json", "--quiet", "--skip-path", re.escape(out) + "(/|$)"],
        "trivy": ["trivy", "config", "--format", "json", "--skip-dirs", out, root],
        "tflint": ["tflint", "--recursive", "--format", "json"],
    }
    data = json.loads(subprocess.run(commands[name], cwd=root, capture_output=True, text=True, check=False).stdout)
    if name == "checkov":
        reports = data if isinstance(data, list) else [data]
        return sum(len(r.get("results", {}).get("failed_checks", [])) for r in reports)
    if name == "trivy":
        return sum(len(r.get("Misconfigurations") or []) for r in data.get("Results") or [])
    return len(data["issues"])


def all_findings(report):
    return report["findings"] + report["unrated"]


@pytest.fixture(params=["terraform", "mixed"])
def fixture_root(request):
    return FIXTURES / request.param


@pytest.mark.parametrize("name", SCANNERS)
def test_count_matches_direct_scanner_run(name, fixture_root, tmp_path):
    if not shutil.which(name):
        pytest.skip(f"{name} not on PATH")
    out = tmp_path / "out"
    _, report = ai_sec(fixture_root, out)
    scanner = next(s for s in report["scanners"] if s["name"] == name)
    assert scanner["status"] == "ok"
    assert scanner["count"] == direct_count(name, str(fixture_root), str(out)) > 0
    assert sum(f["scanner"] == name for f in all_findings(report)) == scanner["count"]


@needs("checkov")
def test_every_finding_has_an_existing_file_and_a_line(fixture_root, tmp_path):
    run, report = ai_sec(fixture_root, tmp_path / "out")
    assert run.returncode == 0
    for finding in all_findings(report):
        assert finding["file"] and not finding["file"].startswith("/")
        assert (fixture_root / finding["file"]).is_file()
        assert finding["line"] >= 1


@needs("checkov")
def test_mixed_has_terraform_and_cloudformation_findings(tmp_path):
    _, report = ai_sec(FIXTURES / "mixed", tmp_path / "out")
    suffixes = {Path(f["file"]).suffix for f in all_findings(report)}
    assert {".tf", ".yaml"} <= suffixes


@needs("checkov")
def test_checkov_alone_puts_everything_in_unrated(tmp_path):
    _, report = ai_sec(FIXTURES / "mixed", tmp_path / "out", path_with(tmp_path, ["checkov"]))
    assert report["findings"] == []
    assert report["unrated"]
    keys = [(f["file"], f["line"]) for f in report["unrated"]]
    assert keys == sorted(keys)


@needs("trivy")
def test_trivy_findings_are_ranked_by_severity(tmp_path):
    _, report = ai_sec(FIXTURES / "mixed", tmp_path / "out")
    ranks = [SEVERITIES.index(f["severity"]) for f in report["findings"]]
    assert ranks and ranks == sorted(ranks)
    assert all(f["severity"] is None for f in report["unrated"])


@needs("trivy", "checkov")
def test_missing_trivy_is_skipped_and_others_unchanged(tmp_path):
    others = [n for n in SCANNERS if n != "trivy" and shutil.which(n)]
    _, full = ai_sec(FIXTURES / "mixed", tmp_path / "full")
    run, report = ai_sec(FIXTURES / "mixed", tmp_path / "out", path_with(tmp_path, others))
    assert run.returncode == 0
    assert "skipped: trivy not found on PATH" in run.stdout
    by_name = {s["name"]: s for s in report["scanners"]}
    assert by_name["trivy"]["status"] == "skipped"
    for name in others:
        assert by_name[name]["count"] == next(s["count"] for s in full["scanners"] if s["name"] == name)


def test_no_scanners_exits_2_and_writes_no_report(tmp_path):
    out = tmp_path / "out"
    run, report = ai_sec(FIXTURES / "terraform", out, path_with(tmp_path, []))
    assert run.returncode == 2
    for name in SCANNERS:
        assert f"{name} not found on PATH" in run.stdout
    assert report is None and not out.exists()
    assert "Report:" not in run.stdout + run.stderr


@needs("checkov")
def test_second_run_does_not_scan_the_report(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(FIXTURES / "mixed", root)
    counts = []
    for _ in range(2):
        run = subprocess.run([AI_SEC, "run", "."], cwd=root, capture_output=True, text=True, env=clean_env(), check=False)
        assert run.returncode == 0
        report = json.loads((root / "ai_sec_report" / "report.json").read_text())
        counts.append([(s["name"], s["count"], s["passed"]) for s in report["scanners"]])
    assert counts[0] == counts[1]


def test_nothing_in_the_out_folder_is_scanned_but_a_folder_sharing_its_prefix_is(tmp_path):
    # Code inside the out folder must be ignored by every scanner; code in infra_prod must not be.
    installed = [n for n in SCANNERS if shutil.which(n)]
    if not installed:
        pytest.skip("no scanner on PATH")
    for folder in ("infra", "infra_prod"):
        shutil.copytree(FIXTURES / "terraform", tmp_path / "repo" / folder)
    _, report = ai_sec(tmp_path / "repo", tmp_path / "repo" / "infra")
    for name in installed:
        files = {f["file"] for f in all_findings(report) if f["scanner"] == name}
        assert files == {"infra_prod/main.tf"}, name


def test_out_folder_cannot_be_the_scan_folder(tmp_path):
    shutil.copytree(FIXTURES / "terraform", tmp_path / "repo")
    run = subprocess.run([AI_SEC, "run", ".", "--out", "."], cwd=tmp_path / "repo", capture_output=True, text=True,
                         env=clean_env(), check=False)
    assert run.returncode == 2 and "--out" in run.stderr
    assert not (tmp_path / "repo" / "report.json").exists()


def test_a_file_a_scanner_cannot_parse_marks_it_failed(tmp_path):
    installed = [n for n in SCANNERS if shutil.which(n)]
    if not installed:
        pytest.skip("no scanner on PATH")
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.tf").write_text('resource "aws_s3_bucket" "x" {\n  bucket =\n')
    run, report = ai_sec(root, tmp_path / "out")
    assert run.returncode == 0
    for name in installed:
        scanner = next(s for s in report["scanners"] if s["name"] == name)
        assert scanner["status"] == "failed" and scanner["message"], name
    html = (tmp_path / "out" / "report.html").read_text()
    assert html.count('class="banner"') == len(installed)


@needs("tflint")
def test_tflint_paths_are_relative_when_the_working_folder_is_a_symlink(tmp_path):
    # Like `cd /tmp` on macOS: the working folder is a symlink to a folder at a different depth.
    shutil.copytree(FIXTURES / "terraform", tmp_path / "repo")
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "link").symlink_to(tmp_path / "a" / "b")
    _, report = ai_sec(tmp_path / "repo", tmp_path / "out", path_with(tmp_path, ["tflint"]), cwd=tmp_path / "link",
                       PWD=str(tmp_path / "link"))
    assert {f["file"] for f in all_findings(report)} == {"main.tf"}


@needs("tflint")
def test_tflint_severities_follow_the_fixed_table(tmp_path):
    root = FIXTURES / "terraform"
    _, report = ai_sec(root, tmp_path / "out", path_with(tmp_path, ["tflint"]))
    direct = json.loads(subprocess.run(["tflint", "--recursive", "--format", "json"], cwd=root,
                                       capture_output=True, text=True, check=False).stdout)
    expected = sorted((i["rule"]["name"], TFLINT_SEVERITY[i["rule"]["severity"]]) for i in direct["issues"])
    assert sorted((f["rule_id"], f["severity"]) for f in all_findings(report)) == expected


@needs("trivy", "checkov")
def test_trivy_hint_only_when_trivy_did_not_run(tmp_path):
    with_trivy, _ = ai_sec(FIXTURES / "mixed", tmp_path / "a")
    without, _ = ai_sec(FIXTURES / "mixed", tmp_path / "b", path_with(tmp_path, ["checkov"]))
    assert "Hint:" not in with_trivy.stdout and "Hint:" in without.stdout


@needs("trivy")
def test_failed_scanner_is_reported_and_others_still_run(tmp_path):
    # An invalid severity makes trivy exit with an error and no JSON.
    env = clean_env(PATH=path_with(tmp_path, [n for n in SCANNERS if shutil.which(n)]), TRIVY_SEVERITY="BOGUS")
    run = subprocess.run([AI_SEC, "run", str(FIXTURES / "terraform"), "--out", str(tmp_path / "out")],
                         capture_output=True, text=True, env=env, check=False)
    assert run.returncode == 0
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    trivy = next(s for s in report["scanners"] if s["name"] == "trivy")
    assert trivy["status"] == "failed" and trivy["message"]
    assert "failed:" in run.stdout
    assert all(s["status"] == "ok" for s in report["scanners"] if s["name"] != "trivy")


@needs("checkov")
@pytest.mark.parametrize("typed", ["absolute", "relative"])
def test_scan_path_is_shown_as_typed_never_as_home_path(typed, tmp_path):
    shutil.copytree(FIXTURES / "terraform", tmp_path / "infra" / "terraform")
    arg = str(tmp_path / "infra" / "terraform") if typed == "absolute" else "infra/terraform"
    run = subprocess.run([AI_SEC, "run", arg], cwd=tmp_path, capture_output=True, text=True, env=clean_env(), check=False)
    out = tmp_path / "ai_sec_report"
    report = json.loads((out / "report.json").read_text())
    assert report["root"] == ("terraform" if typed == "absolute" else "infra/terraform")
    for text in (run.stdout, (out / "report.json").read_text(), (out / "report.html").read_text()):
        assert str(tmp_path) not in text and str(Path.home()) not in text


@needs("trivy", "checkov", "tflint")
def test_scanners_left_out_appear_nowhere(tmp_path):
    root = FIXTURES / "terraform"
    _, full = ai_sec(root, tmp_path / "full")
    run, report = ai_sec(root, tmp_path / "out", args=["--scanners", "trivy"])
    assert run.returncode == 0
    lines = [line.split()[0] for line in run.stdout.splitlines() if line.startswith("  ") and line.split()[0] in SCANNERS]
    assert lines == ["trivy"]
    assert [s["name"] for s in report["scanners"]] == ["trivy"]
    assert {f["scanner"] for f in all_findings(report)} == {"trivy"}
    full_trivy = next(s for s in full["scanners"] if s["name"] == "trivy")
    assert report["scanners"][0]["count"] == full_trivy["count"] > 0
    html = (tmp_path / "out" / "report.html").read_text()
    assert "<b>trivy</b>" in html and "checkov" not in html.lower() and "tflint" not in html.lower()


def test_unknown_scanner_exits_2_and_lists_the_valid_names(tmp_path):
    run, report = ai_sec(FIXTURES / "terraform", tmp_path / "out", args=["--scanners", "trivy,nope"])
    assert run.returncode == 2 and report is None
    assert "nope" in run.stderr and "trivy, checkov, tflint" in run.stderr


@needs("checkov")
def test_a_chosen_scanner_that_is_missing_shows_skipped_with_an_install_hint(tmp_path):
    run, report = ai_sec(FIXTURES / "terraform", tmp_path / "out", path_with(tmp_path, ["checkov"]),
                         args=["--scanners", "trivy,checkov"])
    assert run.returncode == 0
    hint = "brew install trivy" if platform.system() == "Darwin" else "https://trivy.dev/docs/latest/getting-started/installation/"
    trivy_line = next(line for line in run.stdout.splitlines() if line.strip().startswith("trivy"))
    assert trivy_line.endswith(f"skipped: trivy not found on PATH (install: {hint})")
    assert [s["name"] for s in report["scanners"]] == ["trivy", "checkov"]
    assert report["scanners"][1]["status"] == "ok" and report["unrated"]
    assert hint in (tmp_path / "out" / "report.html").read_text()


def test_long_cdk_file_names_can_wrap_in_the_location_cell(tmp_path):
    # CDK template names have no slashes; the location needs break points after "." and before ":line".
    if not (shutil.which("trivy") or shutil.which("checkov")):
        pytest.skip("needs trivy or checkov, which scan CloudFormation")
    _, report = ai_sec(FIXTURES / "cdk", tmp_path / "out")
    findings = [f for f in all_findings(report) if f["file"] == "OffloadAppleStack.template.json"]
    assert findings
    cells = re.findall(r'<div class="where"><b>(.*?)</b>', (tmp_path / "out" / "report.html").read_text())
    assert len(cells) == len(all_findings(report))
    for f in findings:
        cell = f"OffloadAppleStack.<wbr>template.<wbr>json<wbr>:{f['line']}"
        assert cell in cells
