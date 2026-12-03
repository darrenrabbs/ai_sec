"""End-to-end tests of report.html: run the installed CLI, then parse the page it wrote."""

import shutil
from html.parser import HTMLParser

import pytest
from test_cli import FIXTURES, SCANNERS, SEVERITIES, ai_sec, needs, path_with


class Page(HTMLParser):
    """Collects table rows (by table id), elements that load assets, script tags and visible text."""

    def __init__(self, html):
        super().__init__()
        self.rows, self.assets, self.scripts, self.text, self.table, self.classes = {}, [], 0, [], None, []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.classes.append(attrs.get("class", ""))
        if tag == "table":
            self.table = attrs.get("id")
            self.rows[self.table] = []
        elif tag == "tr" and attrs.get("data-sev"):
            self.rows[self.table].append(attrs["data-sev"])
        elif tag == "script":
            self.scripts += 1
            if "src" in attrs:
                self.assets.append(attrs["src"])
        elif tag in ("link", "img", "iframe") or (tag != "a" and "src" in attrs):
            self.assets.append(tag)

    def handle_data(self, data):
        self.text.append(data)


def scan(tmp_path, fixture, path=None):
    out = tmp_path / "out"
    run, report = ai_sec(FIXTURES / fixture, out, path)
    assert run.returncode == 0
    return report, Page((out / "report.html").read_text(encoding="utf-8"))


@needs("trivy", "checkov")
@pytest.mark.parametrize("fixture", ["terraform", "mixed"])
def test_table_rows_match_report_json(fixture, tmp_path):
    report, page = scan(tmp_path, fixture)
    assert len(page.rows["ranked"]) == len(report["findings"]) > 0
    assert len(page.rows["unrated"]) == len(report["unrated"]) > 0


@needs("trivy")
def test_first_row_is_highest_severity_and_ranked_has_no_unrated(tmp_path):
    report, page = scan(tmp_path, "mixed")
    ranked = page.rows["ranked"]
    assert ranked[0] == min({f["severity"] for f in report["findings"]}, key=SEVERITIES.index)
    assert "UNRATED" not in ranked
    assert set(page.rows.get("unrated", [])) <= {"UNRATED"}


@needs("checkov")
def test_finding_text_is_escaped(tmp_path):
    report, page = scan(tmp_path, "escape")
    assert any("<script>" in f["title"] for f in report["findings"] + report["unrated"])
    assert page.scripts == 1  # only the page's own filter/sort script
    assert any("<script>alert(1)</script>" in text for text in page.text)


@needs("trivy", "checkov")
def test_skipped_scanner_has_a_banner(tmp_path):
    others = [n for n in SCANNERS if n != "trivy" and shutil.which(n)]
    _, page = scan(tmp_path, "mixed", path_with(tmp_path, others))
    assert "banner" in page.classes
    assert any("trivy not found on PATH" in text for text in page.text)


@needs("checkov")
def test_page_loads_no_external_assets(tmp_path):
    _, page = scan(tmp_path, "mixed")
    assert page.assets == []


@needs("tflint")
def test_empty_state_names_the_scanners_that_ran(tmp_path):
    out = tmp_path / "out"
    empty = tmp_path / "empty"
    empty.mkdir()
    run, report = ai_sec(empty, out, path_with(tmp_path, ["tflint"]))
    assert run.returncode == 0 and report["findings"] == report["unrated"] == []
    page = Page((out / "report.html").read_text(encoding="utf-8"))
    assert any(text.startswith("No findings from: tflint ") for text in page.text)
