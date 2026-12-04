# Spec 1: It installs and runs (0.1.0)

## Problem
`pip install ai-sec` followed by any `ai_sec` command crashes, because `openai`
is imported at startup but never declared. Installing the current openai crashes
too (`openai.error` went away in 1.0). The sdist reports version `0.0.0`.
Runtime dependencies include a test plugin (`pytest-flask`) and two modules that
are never imported (`ijson`, `aiofiles`).

## Decision
Fix packaging and imports only. No redesign: same CLI, same dashboard, same
report format.

- Import `openai` only on the AI path, and only when `OPENAI_API_KEY` is set.
  Without a key, nothing imports openai.
- Port the API calls in `ai_assist/issue_handler.py` to the `openai>=1` client.
  Keep the behaviour as it is (it gets deleted in spec 4).
- Add an `ai` extra with `openai>=1`. Declare `pydantic>=2`, which is imported
  but undeclared.
- Remove `pytest-flask`, `ijson` and `aiofiles` from the runtime dependencies.
- Change every caret range to a lower bound only.
- Fix the sdist version so `pip install` from the sdist reports 0.1.0.
- Set the version to 0.1.0, with a CHANGELOG entry.

## Cut / out of scope
Everything in the delete list except the three dependencies above. tfsec stays
for now. The dashboard stays.

## Bad output
- Pinning `openai<1`.
- Any change in CLI behaviour or report format.
- Touching the dashboard.

## Stop condition (real run)
In a fresh venv on Python 3.10 and on the newest Python, with checkov installed:
1. `pip install dist/ai_sec-0.1.0-py3-none-any.whl`, then `ai_sec --help`, exits 0.
2. `ai_sec run tests/terraform --no-dash` with no key exits 0, and
   `report.json` has the same number of failed Checkov checks as running
   `checkov -d` on that folder.
3. `pip install "ai_sec-0.1.0-py3-none-any.whl[ai]"` gets the latest openai, and
   step 2 still passes.
4. With a key or an OpenAI-compatible endpoint, at least one finding gets
   context text. If no key is available, record "not verified" rather than
   faking it.
5. `pip install dist/ai_sec-0.1.0.tar.gz` in a fresh venv installs version 0.1.0.
