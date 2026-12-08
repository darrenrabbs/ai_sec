"""Write report.html from the data in report.json: one file, inline CSS, no external assets."""

from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

from ai_sec.scanners import SEVERITIES

UNRATED = "Unrated (Checkov has no open-source severities)"  # the terminal's heading; cli.py imports it

PAGE = Template("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ai_sec report · $name</title>
<style>
:root{--page:#f4f5f7;--card:#fff;--ink:#1b1d21;--mute:#6b717b;--faint:#9aa0a8;--line:#e7e9ec;--soft:#f6f7f9;
--critical:#b42318;--high:#c4320a;--medium:#b54708;--low:#2e5fa8;--info:#6b717b;--unrated:#6b717b;
--critical-bg:#fef3f2;--high-bg:#fff4ed;--medium-bg:#fffaeb;--low-bg:#eff4fb;--info-bg:#f2f4f7;--unrated-bg:#f2f4f7;
--ok:#12b76a;--mono:ui-monospace,SFMono-Regular,Menlo,monospace;--sans:system-ui,-apple-system,"Segoe UI",sans-serif}
:root{color-scheme:light dark}:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark;$dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){$dark}}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--page);color:var(--ink);font:14px/1.5 var(--sans)}
main{max-width:1060px;margin:32px auto;padding:0 20px}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;margin-bottom:16px}
header>div:first-child{flex:0 0 auto;max-width:100%}
h1{font-size:20px;margin:0;letter-spacing:-.01em}
.titlebar{display:flex;align-items:center;gap:12px}
.meta{color:var(--mute);margin-top:2px}
.scanners{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}
.scanner{font-size:12px;color:var(--mute);background:var(--card);border:1px solid var(--line);border-radius:6px;padding:3px 8px;white-space:nowrap}
.scanner b{color:var(--ink);font-weight:600}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--ok);margin-right:5px;vertical-align:1px}
.dot.skipped{background:var(--faint)}.dot.failed{background:var(--critical)}
.banner{background:var(--critical-bg);border:1px solid var(--critical);border-radius:10px;padding:8px 12px;margin:0 0 16px}
.banner b{color:var(--critical)}
.tiles{display:grid;grid-template-columns:repeat(7,1fr);gap:10px;margin-bottom:8px}
.tile{all:unset;cursor:pointer;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.tile:hover{border-color:var(--faint)}
.tile .n{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums;line-height:1.1}
.tile .l{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin-top:2px}
.tile.zero .n{color:var(--faint)}
.tile[aria-pressed=true]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.tile:focus-visible{outline:2px solid var(--low);outline-offset:2px}
.c-critical .n{color:var(--critical)}.c-high .n{color:var(--high)}.c-medium .n{color:var(--medium)}.c-low .n{color:var(--low)}
.showing{color:var(--mute);font-size:12px;margin:0 0 12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;margin-bottom:20px}
.bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;padding:10px 14px}
.bar h2{font-size:14px;margin:0}
.bar .note{color:var(--mute);font-size:12px;font-weight:400}
.seg{display:flex;border:1px solid var(--line);border-radius:8px;overflow:hidden}
.seg button{all:unset;cursor:pointer;font-size:12px;padding:4px 10px;color:var(--mute);border-left:1px solid var(--line)}
.seg button:first-child{border-left:0}
.seg button:hover{color:var(--ink);background:var(--soft)}
.seg button:focus-visible{outline:2px solid var(--low);outline-offset:-2px}
.seg button[aria-pressed=true]{background:var(--soft);color:var(--ink);font-weight:600}
.row{display:grid;grid-template-columns:84px 1fr;gap:14px;padding:12px 14px;border-top:1px solid var(--line)}
.pill{justify-self:start;align-self:start;margin-top:2px;font-size:11px;font-weight:700;letter-spacing:.04em;padding:2px 8px;border-radius:999px}
.p-critical{color:var(--critical);background:var(--critical-bg)}.p-high{color:var(--high);background:var(--high-bg)}
.p-medium{color:var(--medium);background:var(--medium-bg)}.p-low{color:var(--low);background:var(--low-bg)}
.p-info{color:var(--info);background:var(--info-bg)}.p-unrated{color:var(--unrated);background:var(--unrated-bg)}
.title{font-weight:550;overflow-wrap:anywhere}
.where{margin-top:3px;font-family:var(--mono);font-size:12px;color:var(--mute);overflow-wrap:anywhere}
.where b{color:var(--ink);font-weight:600}
.tags{margin-top:6px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:12px}
.tag{font-family:var(--mono);color:var(--mute);border:1px solid var(--line);border-radius:5px;padding:0 6px}
.tags a,.rule{font-family:var(--mono);color:var(--mute);overflow-wrap:anywhere}
.why{margin:8px 0 0;padding:6px 10px;background:var(--soft);border-left:3px solid var(--line);border-radius:4px}
.empty{padding:14px;color:var(--mute);font-size:13px;margin:0;border-top:1px solid var(--line)}
footer{color:var(--faint);font-size:12px;text-align:center;margin:8px 0 32px}
@media (max-width:700px){header{flex-direction:column;align-items:flex-start}.scanners{justify-content:flex-start}
.tiles{grid-template-columns:repeat(4,1fr)}.row{grid-template-columns:1fr;gap:6px}}
</style>
</head>
<body>
<main>
<header>
<div><div class="titlebar"><h1>ai_sec report</h1>$theme</div><div class="meta"><code>$root</code> · $time · $totals</div></div>
<div class="scanners">$scanners</div>
</header>
$banner$tiles$body<footer>ai_sec $version · severities come from the scanners; nothing here was rated by AI</footer>
</main>
<script>
// Filters: one severity (tiles) and one scanner (segments), across both sections; "" means all.
const state = {sev: "", scanner: ""}, rows = [...document.querySelectorAll(".row")];
const buttons = document.querySelectorAll("button[data-key]");
function apply() {
  for (const row of rows) {
    row.hidden = Boolean((state.sev && row.dataset.sev !== state.sev) || (state.scanner && row.dataset.scanner !== state.scanner));
  }
  document.querySelectorAll(".none").forEach(note =>
    note.hidden = [...note.parentNode.querySelectorAll(".row")].some(row => !row.hidden));
  buttons.forEach(button => button.setAttribute("aria-pressed", String(state[button.dataset.key] === button.dataset.value)));
  document.getElementById("showing").textContent = `Showing $${rows.filter(row => !row.hidden).length} of $${rows.length} findings`;
}
buttons.forEach(button => button.onclick = () => {
  const key = button.dataset.key;
  state[key] = state[key] === button.dataset.value ? "" : button.dataset.value;
  apply();
});
document.querySelectorAll(".tiles, .seg, #showing").forEach(el => el.hidden = false);
if (rows.length) apply();
// Theme: Auto follows the system; Light and Dark set data-theme on <html> and are remembered when storage works.
const themes = document.querySelectorAll("[data-theme-choice]");
function setTheme(choice, save) {
  if (choice === "auto") document.documentElement.removeAttribute("data-theme");
  else document.documentElement.dataset.theme = choice;
  themes.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.themeChoice === choice)));
  if (save) try { localStorage.setItem("ai_sec-theme", choice); } catch {}
}
let saved = "auto";
try { saved = localStorage.getItem("ai_sec-theme") || "auto"; } catch {}
setTheme(["light", "dark"].includes(saved) ? saved : "auto");
themes.forEach(button => button.onclick = () => setTheme(button.dataset.themeChoice, true));
document.querySelector(".theme").hidden = false;
</script>
</body>
</html>
""")

DARK = """--page:#111316;--card:#191c20;--ink:#e8eaed;--mute:#9aa0a8;--faint:#6b717b;--line:#2a2e34;--soft:#20242a;
--critical:#f97066;--high:#fb8a5a;--medium:#fdb022;--low:#84adff;--info:#9aa0a8;--unrated:#9aa0a8;
--critical-bg:#3a1714;--high-bg:#3a1f12;--medium-bg:#33280e;--low-bg:#172238;--info-bg:#22262c;--unrated-bg:#22262c"""

THEME = ('<div class="seg theme" role="group" aria-label="Theme" hidden>' + "".join(
    f'<button type="button" data-theme-choice="{c.lower()}" aria-pressed="false">{c}</button>' for c in ("Auto", "Light", "Dark"))
    + "</div>")  # hidden until the script runs: with JS off the page follows the system theme

UNRATED_NOTE = "Checkov has no open-source severities · run Trivy to rate them"
NONE = '<p class="empty none" hidden>No findings match this filter</p>\n'


def write_html(report, path):
    Path(path).write_text(render(report), encoding="utf-8")


def render(report):
    findings, unrated, scanners = report["findings"], report["unrated"], report["scanners"]
    problems = [s for s in scanners if s["status"] != "ok"]
    banner = "".join(f'<p class="banner"><b>{escape(s["name"])} {escape(s["status"])}:</b> {escape(s["message"])}. '
                     "Its findings are missing or incomplete in this report.</p>\n" for s in problems)
    total = len(findings) + len(unrated)
    return PAGE.substitute(
        name=escape(Path(report["root"]).name),
        root=escape(report["root"]),
        time=escape(local_time(report["timestamp"])),
        totals=f"{total} finding{'' if total == 1 else 's'}",
        scanners="".join(badge(s) for s in scanners),
        banner=banner,
        tiles=tiles(findings, unrated) if total else "",
        body=sections(findings, unrated, scanners),
        version=escape(report["version"]),
        dark=DARK,
        theme=THEME,
    )


def local_time(timestamp):
    t = datetime.fromisoformat(timestamp).astimezone()
    return f"{t.day} {t:%b %Y, %H:%M}"


def badge(s):
    """A scanner's status: a green dot if it ran, grey if it was skipped, red if it failed."""
    version = f" {escape(s['version'])}" if s["version"] else ""
    if s["status"] == "ok":
        dot, text = '<span class="dot" title="ran"></span>', f" · {s['count']} found"
        text += f" · {s['passed']} passed" if s["passed"] else ""
    else:
        dot, text = f'<span class="dot {escape(s["status"])}"></span>', f" · {escape(s['status'])}"
    title = f' title="{escape(s["message"])}"' if s["message"] else ""
    return f'<span class="scanner"{title}>{dot}<b>{escape(s["name"])}</b>{version}{text}</span>\n'


def tiles(findings, unrated):
    """Count tiles, hidden until the script reveals them, so the page works without JS."""
    counts = [("", "All", len(findings) + len(unrated), "")]
    counts += [(sev, sev.title(), sum(f["severity"] == sev for f in findings), f"c-{sev.lower()}") for sev in SEVERITIES]
    counts += [("UNRATED", "Unrated", len(unrated), "")]
    html = "".join(button("sev", value, f'<div class="n">{n}</div><div class="l">{label}</div>',
                          " ".join(c for c in ("tile", cls, "" if n or not value else "zero") if c))
                   for value, label, n, cls in counts)
    return f'<div class="tiles" hidden>{html}</div>\n<p class="showing" id="showing" hidden></p>\n'


def segments(findings, unrated, scanners):
    ran = [s["name"] for s in scanners if s["status"] != "skipped"]
    html = button("scanner", "", "All scanners") + "".join(
        button("scanner", name, escape(f'{name} {sum(f["scanner"] == name for f in findings + unrated)}')) for name in ran)
    return f'<div class="seg" hidden>{html}</div>'


def button(key, value, label, cls=""):
    cls = f' class="{cls}"' if cls else ""
    return f'<button type="button"{cls} data-key="{key}" data-value="{escape(value)}" aria-pressed="false">{label}</button>'


def sections(findings, unrated, scanners):
    if not findings and not unrated:
        ran = ", ".join(f"{s['name']} {s['version']}" for s in scanners if s["status"] == "ok")
        return f'<section class="card"><p class="empty">No findings from: {escape(ran)}</p></section>\n'
    ranked = rows(findings) + NONE if findings else '<p class="empty">No rated findings. Run Trivy to get severities.</p>\n'
    html = (f'<section class="card" id="ranked"><div class="bar"><h2>Ranked findings <span class="note">· {len(findings)}'
            f"</span></h2>{segments(findings, unrated, scanners)}</div>\n{ranked}</section>\n")
    if unrated:
        html += (f'<section class="card" id="unrated"><div class="bar"><h2>Unrated <span class="note">· {UNRATED_NOTE}'
                 f"</span></h2></div>\n{rows(unrated)}{NONE}</section>\n")
    return html


def rows(findings):
    return "".join(row(f) for f in findings)


def breakable(text):
    """Break points after each "/" and ".", so long file names (CDK templates) can wrap."""
    return escape(text).replace("/", "/<wbr>").replace(".", ".<wbr>")


def row(f):
    sev = f["severity"] or "UNRATED"
    folder, _, name = f["file"].rpartition("/")
    where = f"<b>{breakable(name)}<wbr>:{f['line']}</b>" + (f" · {breakable(folder)}/" if folder else "")
    rule = escape(f["rule_id"])
    rule = f'<a href="{escape(f["link"])}">{rule}</a>' if f["link"].startswith("http") else f'<span class="rule">{rule}</span>'
    why = f'<p class="why">{escape(f["explanation"])}</p>' if f.get("explanation") else ""
    return (f'<div class="row" data-sev="{sev}" data-scanner="{escape(f["scanner"])}"><span class="pill p-{sev.lower()}">'
            f'{sev}</span><div><div class="title">{escape(f["title"])}</div><div class="where">{where}</div>'
            f'<div class="tags"><span class="tag">{escape(f["scanner"])}</span>{rule}</div>{why}</div></div>\n')
