"""Write report.html from the data in report.json: one file, inline CSS, no external assets."""

from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

from ai_sec.scanners import SEVERITIES

UNRATED = "Unrated (Checkov has no open-source severities)"

PAGE = Template("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ai-sec report · $name</title>
<style>
:root{--bg:#fff;--fg:#1d1f23;--mute:#6a707a;--line:#e6e8eb;--soft:#f6f7f9;--warn:#fef3f2;
--critical:#b42318;--high:#c4320a;--medium:#b54708;--low:#3b6fb6;--info:#6a707a}
@media (prefers-color-scheme:dark){:root{--bg:#16181c;--fg:#e8eaed;--mute:#9aa0a8;--line:#2b2f36;--soft:#1e2126;
--warn:#3a1d1a;--critical:#f97066;--high:#fb8a5a;--medium:#fdb022;--low:#84adff;--info:#9aa0a8}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1100px;padding:32px 24px;font:14px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;
background:var(--bg);color:var(--fg)}
h1{font-size:20px;margin:0}h2{font-size:15px;margin:32px 0 4px}
.meta,.note,.sc,th{color:var(--mute)}.meta{margin:4px 0 16px}.note{margin:0 0 8px}
.banner{background:var(--warn);border:1px solid var(--critical);border-radius:6px;padding:8px 12px;margin:0 0 16px}
.banner b{color:var(--critical)}
ul.scanners{list-style:none;padding:0;margin:0 0 20px;display:flex;flex-wrap:wrap;gap:8px}
ul.scanners li{background:var(--soft);border:1px solid var(--line);border-radius:6px;padding:4px 10px;color:var(--mute)}
ul.scanners li.problem{border-color:var(--critical);color:var(--critical)}ul.scanners b{color:var(--fg)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.chip{font:inherit;cursor:pointer;background:var(--bg);border:1px solid var(--line);border-radius:999px;padding:3px 12px}
.chip.off{opacity:.35}
table{width:100%;border-collapse:collapse;table-layout:fixed}
th:nth-child(1){width:96px}th:nth-child(2){width:190px}th:nth-child(4){width:84px}
th{text-align:left;font-weight:600;border-bottom:1px solid var(--line);padding:8px;cursor:pointer;user-select:none}
td{border-bottom:1px solid var(--line);padding:8px;vertical-align:top;overflow-wrap:anywhere}
td a,.rule{color:var(--mute);font:12px ui-monospace,SFMono-Regular,Menlo,monospace;text-underline-offset:3px}
.loc{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:anywhere}
.sev{font-weight:600;font-size:12px;letter-spacing:.02em}
.critical{color:var(--critical)}.high{color:var(--high)}.medium{color:var(--medium)}.low{color:var(--low)}
.info,.unrated{color:var(--info)}
.why{margin:6px 0 0;padding:6px 10px;background:var(--soft);border-left:3px solid var(--line);border-radius:4px}
</style>
</head>
<body>
<h1>ai-sec report</h1>
<p class="meta"><code>$root</code> · $time · $totals</p>
$banner<ul class="scanners">$scanners</ul>
$body
<script>
const off = new Set(), order = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO", "UNRATED"];
document.querySelectorAll(".chip").forEach(chip => chip.onclick = () => {
  off.has(chip.dataset.f) ? off.delete(chip.dataset.f) : off.add(chip.dataset.f);
  chip.classList.toggle("off");
  document.querySelectorAll("#ranked tbody tr").forEach(row => row.hidden = off.has(row.dataset.sev));
});
document.querySelectorAll("th").forEach((th, i) => th.onclick = () => {
  const body = th.closest("table").tBodies[0], dir = th.dataset.dir = th.dataset.dir === "1" ? "-1" : "1";
  const key = row => i === 0 ? order.indexOf(row.dataset.sev) : row.cells[i].textContent;
  [...body.rows].sort((a, b) => String(key(a)).localeCompare(String(key(b)), undefined, {numeric: true}) * dir)
    .forEach(row => body.append(row));
});
</script>
</body>
</html>
""")

HEAD = "<thead><tr><th>Severity</th><th>Location</th><th>Finding</th><th>Scanner</th></tr></thead>"


def write_html(report, path):
    Path(path).write_text(render(report), encoding="utf-8")


def render(report):
    findings, unrated, scanners = report["findings"], report["unrated"], report["scanners"]
    problems = [s for s in scanners if s["status"] != "ok"]
    banner = "".join(f'<p class="banner"><b>{escape(s["name"])} {escape(s["status"])}:</b> {escape(s["message"])}. '
                     "Its findings are missing or incomplete in this report.</p>\n" for s in problems)
    return PAGE.substitute(
        name=escape(Path(report["root"]).name),
        root=escape(report["root"]),
        time=escape(local_time(report["timestamp"])),
        totals=f"{len(findings)} ranked findings, {len(unrated)} unrated",
        banner=banner,
        scanners="".join(scanner_item(s, unrated) for s in scanners),
        body=sections(findings, unrated, scanners),
    )


def local_time(timestamp):
    t = datetime.fromisoformat(timestamp).astimezone()
    return f"{t.day} {t:%b %Y, %H:%M}"


def scanner_item(s, unrated):
    name = f"<b>{escape(s['name'])}</b>"
    if s["status"] != "ok":
        return f'<li class="problem">{name} · {escape(s["status"])}: {escape(s["message"])}</li>'
    count = f"{s['count']} findings"
    if s["count"] and sum(f["scanner"] == s["name"] for f in unrated) == s["count"]:
        count += " (unrated)"
    passed = f", {s['passed']} passed" if s["passed"] else ""
    return f"<li>{name} {escape(s['version'])} · ran · {count}{passed}</li>"


def sections(findings, unrated, scanners):
    if not findings and not unrated:
        ran = ", ".join(f"{s['name']} {s['version']}" for s in scanners if s["status"] == "ok")
        return f'<p class="note">No findings from: {escape(ran)}</p>'
    html = ""
    if findings:
        chips = " ".join(
            f'<button class="chip sev {sev.lower()}" data-f="{sev}">{sev} {sum(f["severity"] == sev for f in findings)}</button>'
            for sev in SEVERITIES)
        html += f'<div class="chips">{chips}</div>\n<table id="ranked">{HEAD}<tbody>\n{rows(findings)}</tbody></table>\n'
    else:
        html += '<p class="note">No rated findings. Run Trivy to get severities.</p>\n'
    if unrated:
        html += (f"<h2>{UNRATED}</h2>\n<p class=\"note\">{len(unrated)} findings, sorted by file and line. "
                 f'Run Trivy alongside Checkov to get severities.</p>\n<table id="unrated">{HEAD}<tbody>\n{rows(unrated)}</tbody></table>\n')
    return html


def rows(findings):
    return "".join(row(f) for f in findings)


def location(f):
    """file:line with break points after each "/" and "." and before ":line", so long names wrap in the cell."""
    return escape(f["file"]).replace("/", "/<wbr>").replace(".", ".<wbr>") + f"<wbr>:{f['line']}"


def row(f):
    sev = f["severity"] or "UNRATED"
    why = f'<p class="why">{escape(f["explanation"])}</p>' if f.get("explanation") else ""
    rule = escape(f["rule_id"])
    rule = f'<a href="{escape(f["link"])}">{rule}</a>' if f["link"].startswith("http") else f'<span class="rule">{rule}</span>'
    return (f'<tr data-sev="{sev}"><td><span class="sev {sev.lower()}">{sev}</span></td>'
            f'<td class="loc">{location(f)}</td><td>{escape(f["title"])}<br>{rule}{why}</td>'
            f'<td class="sc">{escape(f["scanner"])}</td></tr>\n')
