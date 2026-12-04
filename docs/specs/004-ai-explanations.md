# Spec 4: Optional AI explanations

## Problem
0.0.9 used AI for the wrong job (guessing severity), one call per finding, on a
hard-coded `gpt-4`, with the pre-1.0 API and a disk cache. The useful part is a
plain-English "why this matters and how to fix it" for the few findings someone
will actually act on.

## Decision
- `pip install ai-sec[ai]` adds `openai>=1`. The `explain.py` module is the only
  place that imports it.
- It runs only when `OPENAI_API_KEY` and `AI_SEC_MODEL` are both set.
  `OPENAI_BASE_URL` is honoured, as the SDK does natively, so any
  OpenAI-compatible endpoint works (Ollama, LM Studio, Azure-style proxies).
  There is no default model, so there's nothing hard-coded to go stale. With a
  key but no model, print one line: `set AI_SEC_MODEL to enable explanations`.
- Make one batched call for the top N findings (`--explain N`, default 5,
  `--explain 0` turns it off). For each finding, send the rule, title, severity,
  `file:line`, and up to 20 lines of source around the line. The README says
  that code snippets are sent.
- Ask for a JSON object mapping finding index to explanation (at most 3
  sentences: the risk, then the fix). Attach each explanation to its finding in
  JSON and HTML, and show the top 3 in the terminal.
- Any failure (missing extra, auth, timeout of 60 s, unparseable reply) means no
  explanations and one warning line. The report is still written and the exit
  code is unchanged.
- Explanations never change severity, order or counts.

## Cut / out of scope
Response caching, retries beyond the SDK default, streaming, per-provider SDKs,
and prompt configuration.

## Bad output
- AI touching severity or ranking.
- A provider abstraction layer.
- Any import of openai on the no-key path.
- More than about 80 lines for the module.

## Stop condition (real run)
1. In a venv without the `ai` extra and with no key: the full report is
   produced, with no explanations and no warnings.
2. With a real endpoint (OpenAI or a local Ollama `/v1`): exactly N findings have
   explanations, and they are the top N. Severity and order are identical to the
   no-key run of the same folder (compare the JSON with explanations removed).
3. With `OPENAI_BASE_URL` pointing at a closed port: one warning, the report is
   written, and the exit code is the same as with no key.
4. Read the 5 explanations for the Terraform fixture. Each must name the actual
   resource and give a concrete fix. If any is generic filler, tighten the prompt
   and repeat.

Dropped: sending Trivy's own fix text with each finding. The explanations met stop condition 4 with
gpt-5.4-mini using only the rule, title and source snippet.
