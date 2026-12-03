"""End-to-end tests of --explain: run the installed CLI with and without an API key.

The success path runs against a small local server that speaks the OpenAI chat API (needs the ai
extra). The test against a real endpoint runs only when OPENAI_API_KEY and AI_SEC_MODEL are set.
"""

import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_cli import AI_SEC, AI_VARS, FIXTURES, needs

HAS_OPENAI = importlib.util.find_spec("openai") is not None


def run(tmp_path, name, *args, **ai_env):
    env = {k: v for k, v in os.environ.items() if k not in AI_VARS} | ai_env
    out = tmp_path / name
    proc = subprocess.run([AI_SEC, "run", str(FIXTURES / "terraform"), "--out", str(out), *args],
                          capture_output=True, text=True, env=env, check=False)
    return proc, json.loads((out / "report.json").read_text())


def ranked(report):
    return report["findings"] + report["unrated"]


def without_explanations(report):
    return [{k: v for k, v in f.items() if k != "explanation"} for f in ranked(report)]


@needs("trivy")
def test_no_key_gives_full_report_without_explanations_or_warnings(tmp_path):
    proc, report = run(tmp_path, "nokey")
    assert proc.returncode == 0 and proc.stderr == ""
    assert report["findings"] and not any("explanation" in f for f in ranked(report))


@needs("trivy")
def test_no_key_never_imports_openai(tmp_path):
    code = ("import sys; from ai_sec.cli import cli\n"
            f"try: cli(['run', {str(FIXTURES / 'terraform')!r}, '--out', {str(tmp_path / 'out')!r}], standalone_mode=False)\n"
            "except SystemExit: pass\n"
            "print('openai' in sys.modules)")
    env = {k: v for k, v in os.environ.items() if k not in AI_VARS}
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=False)
    assert proc.stdout.strip().splitlines()[-1] == "False"


@needs("trivy")
def test_key_without_model_prints_one_line(tmp_path):
    proc, _ = run(tmp_path, "nomodel", OPENAI_API_KEY="unused")
    assert proc.returncode == 0
    assert proc.stderr.strip() == "warning: set AI_SEC_MODEL to enable explanations"


@needs("trivy")
def test_unreachable_endpoint_warns_once_and_keeps_the_report(tmp_path):
    _, plain = run(tmp_path, "plain")
    proc, report = run(tmp_path, "closed", OPENAI_API_KEY="unused", AI_SEC_MODEL="any",
                       OPENAI_BASE_URL="http://127.0.0.1:9/v1")
    assert proc.returncode == 0
    assert len(proc.stderr.strip().splitlines()) == 1 and "explanations skipped" in proc.stderr
    assert without_explanations(report) == without_explanations(plain)
    assert (tmp_path / "closed" / "report.html").exists()


@pytest.fixture
def fake_endpoint():
    """A local OpenAI-compatible endpoint that answers every finding it is sent, and records the request."""
    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            prompt = body["messages"][-1]["content"]
            seen["prompt"] = prompt
            answers = {i: f"Risk: finding {i}. Fix: `fixed = true`." for i in re.findall(r"^\[(\d+)\]", prompt, re.MULTILINE)}
            content = json.dumps(answers)
            if seen.get("fenced"):
                content = f"```json\n{content}\n```"
            reply = {"id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
                     "choices": [{"index": 0, "finish_reason": "stop",
                                  "message": {"role": "assistant", "content": content}}]}
            data = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/v1", seen
    server.shutdown()


@needs("trivy")
@pytest.mark.skipif(not HAS_OPENAI, reason="needs the ai extra")
@pytest.mark.parametrize("fenced", [False, True])
def test_explanations_are_attached_to_exactly_the_top_n(fenced, fake_endpoint, tmp_path):
    url, seen = fake_endpoint
    seen["fenced"] = fenced
    _, plain = run(tmp_path, "plain")
    proc, report = run(tmp_path, "ai", "--explain", "3", OPENAI_API_KEY="unused", AI_SEC_MODEL="fake",
                       OPENAI_BASE_URL=url)
    assert proc.returncode == 0 and proc.stderr == ""
    findings = ranked(report)
    assert [i for i, f in enumerate(findings) if f.get("explanation")] == [0, 1, 2]
    assert without_explanations(report) == without_explanations(plain)
    # Only the top 3 are sent, each with its source.
    assert re.findall(r"^\[\d+\] (\S+)", seen["prompt"], re.MULTILINE) == [f["rule_id"] for f in findings[:3]]
    assert 'resource "aws_s3_bucket"' in seen["prompt"]
    assert "Explanations (top 3" in proc.stdout
    assert (tmp_path / "ai" / "report.html").read_text().count('class="why"') == 3


@needs("trivy")
@pytest.mark.skipif(HAS_OPENAI, reason="the ai extra is installed")
def test_missing_ai_extra_warns_once(tmp_path):
    proc, report = run(tmp_path, "noextra", OPENAI_API_KEY="unused", AI_SEC_MODEL="any")
    assert proc.returncode == 0
    assert proc.stderr.strip().splitlines() == ["warning: explanations skipped: ModuleNotFoundError: No module named 'openai'"]
    assert report["findings"]


@needs("trivy")
@pytest.mark.skipif(not (os.environ.get("OPENAI_API_KEY") and os.environ.get("AI_SEC_MODEL")),
                    reason="needs OPENAI_API_KEY and AI_SEC_MODEL")
@pytest.mark.parametrize("count", [5, 2])
def test_real_endpoint_explains_exactly_the_top_n(count, tmp_path):
    _, plain = run(tmp_path, "plain")
    ai_env = {k: os.environ[k] for k in AI_VARS if k in os.environ}
    proc, report = run(tmp_path, "ai", "--explain", str(count), **ai_env)
    assert proc.returncode == 0 and proc.stderr == ""
    explained = [i for i, f in enumerate(ranked(report)) if f.get("explanation")]
    assert explained == list(range(count))
    assert without_explanations(report) == without_explanations(plain)
    assert [s["count"] for s in report["scanners"]] == [s["count"] for s in plain["scanners"]]
    html = (tmp_path / "ai" / "report.html").read_text()
    assert html.count('class="why"') == count
