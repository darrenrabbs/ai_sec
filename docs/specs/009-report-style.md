# Spec 9: Report restyle (0.2.2)

## Problem
The report reads like a raw table. The severity counts are small chips, the
Scanner column takes space to repeat what a tag could say, and click-to-sort
fights the ranking. When a filter hides every row in a section, the section
shows only its header, which looks like a bug. The page calls itself
"ai-sec report", but the tool is ai_sec.

## Decision
All changes are in `report.py`. The page is still generated from the data in
`report.json`.
- **Visual target**: [report-mockup-v2.html](report-mockup-v2.html). Match its
  layout, styles, light and dark themes, and wording.
- **Header**: "ai_sec report", the scan root, the time and the total number of
  findings. Each scanner gets a badge with a status dot: green when it ran,
  grey when it was skipped, red when it failed. The banner for a scanner that
  didn't run stays.
- **Count tiles** replace the severity chips: All, one per severity, and
  Unrated. A tile is a toggle, as the chips were.
  - The severity filter now applies to both sections. With an Unrated tile,
    every finding has a severity value, so HIGH hides the unrated rows and
    Unrated hides the ranked ones.
- **Scanner filter**: a segmented control in the "Ranked findings" header,
  with "All scanners" and one segment per scanner that ran. It still applies
  to both sections.
- **"Showing N of M findings"** stays, on a line under the tiles.
- **Findings are cards, not table rows**:
  - a severity pill;
  - the title;
  - `file:line`, then the folder;
  - a scanner tag and the rule ID, which links to its docs.
- **Explanations**, when present, stay under their finding.
- **Empty-section fix**: when the filters hide every row in a section, the
  section says "No findings match this filter".
- **Removed**: the Scanner column, and click-to-sort.
- **Unchanged from spec 8**:
  - keyboard use;
  - a hover state and a focus ring;
  - `aria-pressed`;
  - with JS off, every row shows and the filters are hidden.
- **Size limits**:
  - the plain JS stays under about 40 lines;
  - the template plus CSS stay under 150 lines;
  - no libraries.

## Cut / out of scope
- A resource column: the mockup shows Checkov's resource address, but
  `report.json` has no such field, and Checkov already puts it in the title.
- Search, saved state, sorting, and any change to ranking or counts.

## Bad output
- External assets, or a CSS framework.
- Finding text that isn't escaped.
- Changes outside `report.py`, its tests, this spec, the README and the
  CHANGELOG. The version bump is the only exception. The tests include the
  location test in `test_cli.py`, which reads the HTML.

## Stop condition
1. The end-to-end HTML test checks that:
   - there are tiles for All, each severity and Unrated;
   - there is a segment for each scanner that ran;
   - every finding has `data-sev` and `data-scanner`;
   - finding text is still escaped.
2. Browser screenshots, in light and dark, on `tests/fixtures/mixed` with all
   three scanners:
   1. the default view;
   2. HIGH selected;
   3. checkov selected, including the unrated section;
   4. tflint selected, showing the empty-section message for Unrated;
   5. JS off.
3. One screenshot sits next to the mockup, with the differences listed.
4. CI and Container are green. The version is 0.2.2, and the CHANGELOG has an
   entry.
