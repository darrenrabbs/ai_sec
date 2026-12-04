# Spec 3: Static HTML report

## Problem
The Dash dashboard needs a running server, pandas, plotly and about 640 lines of
custom CSS, and the front end is poor. A report should be a single file you can
open, attach to a PR, or email.

## Decision
Write `report.html` next to `report.json`, generated from the same data.

- One self-contained file: inline CSS, no CDN, no framework. It must work
  offline and as an attachment.
- Built with `string.Template` plus `html.escape` on every value.
- The page has:
  - a header with the scan root, the time, and each scanner's version and
    status, with skipped or failed scanners clearly flagged;
  - one line of counts by severity;
  - a ranked table: severity badge, `file:line`, rule ID (linking to the rule's
    docs when there is a link), title, and scanner;
  - below it, a separate table headed "Unrated (Checkov has no open-source
    severities)", sorted by file and line, with a one-line note that Trivy
    gives severities;
  - explanations, when present (spec 4), shown under their finding;
  - an empty state saying "No findings from: checkov 3.x, trivy 0.x".
- No JavaScript is needed to read the report. If a severity filter is added, it
  is no more than 20 lines of plain JS, and the page still works without it.
- Template and CSS together stay under 120 lines.

## Cut / out of scope
Charts, dark mode toggles, search, pagination, and per-file grouping views.

## Bad output
- Re-creating the dashboard as static HTML.
- External assets.
- Unescaped finding text, since scanner messages can contain `<`.
- A styling system.

## Stop condition (real run)
Scan both fixtures, then open each `report.html` in a real browser:
1. The ranked table's row count equals `len(findings)`, and the unrated table's
   row count equals `len(unrated)`, both from `report.json`.
2. The first row is the highest severity present. No unrated row appears in the
   ranked table.
3. A rule link opens that rule's documentation page.
4. With trivy removed from PATH, the skipped banner is visible without
   scrolling.
5. A finding title containing `<script>` (injected in a test fixture) renders as
   text.
6. A screenshot of the Trivy + Checkov run on `mixed` is taken and looked at. Ask: would someone know what to fix
   first? If not, the spec isn't done.
