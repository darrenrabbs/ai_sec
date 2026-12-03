# Changelog

## [0.0.1] - 2024-10-25

Initial commit with changes

## [0.0.2] - 2024-10-26

styling updates

## [0.0.3] - 2024-12-24

Docker and api support

## [0.0.4] - 2024-12-26

Support for github actions

## [0.0.6] - 2024-12-26

Support for summary report

## [0.0.7] - 2024-12-28

Support for html reports using github actions

## [0.0.8] - 2024-12-29

Version 0.0.8: Fixed OpenAI rate-limit handling

## [0.0.9] - 2025-01-05

Version 0.0.9:
• Added JavaScript-based instant filtering by linter in the static HTML report.
Bug Fixes:
• Fixed ordering of issues by severity, ensuring critical issues appear first in the table.
• Addressed display inconsistencies for UNKNOWN and N/A severity rows.

## [0.1.0] - 2026-12-03

Installs and runs again.

- `openai` is imported only when `OPENAI_API_KEY` is set, so `ai_sec` no longer crashes at startup without it.
- Ported to the `openai>=1` client. Install it with the new `ai` extra: `pip install "ai-sec[ai]"`.
- Declared `pydantic>=2`, which was imported but undeclared.
- Removed `pytest-flask`, `ijson` and `aiofiles` from the runtime dependencies.
- Dependencies use lower bounds only.
- Added a build backend, so the sdist reports its real version.
