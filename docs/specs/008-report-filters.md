# Spec 8: Report filters you can see (0.2.1)

## Problem
The severity chips are buttons, but they look like labels, and they work
backwards: clicking LOW hides LOW. There's no way to filter by scanner, and the
unrated table can't be filtered at all.

## Decision
All changes are in `report.py`.
- **Severity chips**: an "All" chip, plus one chip per severity.
  - Clicking a chip shows only that severity.
  - Clicking the active chip, or "All", shows everything again.
  - The active chip is visibly selected: a filled background and
    `aria-pressed="true"`.
- **Scanner chips**, on a second row: "All scanners", plus one chip per scanner
  that ran.
  - They combine with the severity filter.
  - They apply to both the ranked and the unrated tables. The severity filter
    applies only to the ranked table.
- A line under the chips, "Showing N of M findings", updates on every click.
- **Chips**: they're `<button>`s, so they work from the keyboard. They get a
  pointer cursor, a hover state and a visible focus ring.
- **Without JavaScript**: every row shows and the chips are hidden. The chip
  rows and the "Showing" line are rendered with `hidden`, and the script
  reveals them.
- **Size limits**:
  - the plain JS stays under about 40 lines;
  - the template plus CSS stay under 150 lines;
  - no libraries.

## Cut / out of scope
Search boxes, file filters, saved state, external assets, and any change to
ranking or counts.

## Bad output
- Changes outside `report.py`, its test and this spec. The version bump and the
  CHANGELOG entry are the only exceptions.
- A filter that hides rows when JavaScript is off.

## Stop condition
1. An end-to-end test on the generated HTML, without a browser, checks that:
   - every ranked row has `data-sev` and `data-scanner`;
   - the chips are "All", one per severity, and one per scanner that ran;
   - the chip rows have the `hidden` attribute.
2. A real check in a browser, on `tests/fixtures/mixed` with all three scanners,
   with a screenshot of each view:
   1. the default view;
   2. after clicking HIGH: only HIGH rows in the ranked table, and the
      "Showing N of M" line;
   3. after clicking checkov: only Checkov rows, including in the unrated table;
   4. after clicking "All" and "All scanners": everything is back.
3. CI and Container are green. The CHANGELOG has a 0.2.1 entry, and the version
   is 0.2.1.
