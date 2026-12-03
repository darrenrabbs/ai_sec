"""Optional plain-English explanations for the top findings, from one call to an OpenAI-compatible API.

Runs only when OPENAI_API_KEY and AI_SEC_MODEL are set. OPENAI_BASE_URL is honoured by the SDK,
so local endpoints such as Ollama work too. This is the only module that imports openai.
"""

import json
import os
from pathlib import Path

PROMPT = """You are a cloud security engineer. Below are findings from infrastructure-as-code scanners,
each with an index, the rule, its severity, its location and the numbered source code around it.
For each finding, write exactly two parts, in at most 3 sentences in total:
Risk: what an attacker or failure could do here, naming the resource from the code (e.g. aws_db_instance.main).
Fix: the exact change, with the attribute names and values in `backticks`. Use current provider syntax;
if the fix needs a separate resource, name its type. Keep each explanation on one line, no code blocks.
Be specific to this code. Never suggest removing a security control.
Reply with only a JSON object mapping each index to its text, like {"0": "Risk: ... Fix: ...", "1": "..."}."""


def explain(findings, root, count):
    """Return ({index: explanation}, warning). Never raises; any failure gives no explanations."""
    if count == 0 or not findings or not os.environ.get("OPENAI_API_KEY"):
        return {}, None
    model = os.environ.get("AI_SEC_MODEL")
    if not model:
        return {}, "set AI_SEC_MODEL to enable explanations"
    top = findings[:count]
    try:
        from openai import OpenAI

        client = OpenAI(timeout=60, max_retries=0)
        reply = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": PROMPT},
                      {"role": "user", "content": "\n\n".join(describe(i, f, root) for i, f in enumerate(top))}],
            response_format={"type": "json_object"},
        )
        text = reply.choices[0].message.content
        answers = json.loads(text[text.find("{"):text.rfind("}") + 1])  # some local models wrap it in ``` fences
        explanations = {i: answers[str(i)].strip() for i in range(len(top)) if str(answers.get(str(i), "")).strip()}
    except Exception as error:  # noqa: BLE001 - missing extra, auth, timeout or a bad reply all mean "no explanations"
        # API errors can quote the request (OpenAI masks the key but shows its end), so give only the status.
        status = getattr(error, "status_code", None)
        detail = f"HTTP {status}" if status else str(error).splitlines()[0] if str(error) else ""
        return {}, f"explanations skipped: {type(error).__name__}: {detail}"
    if len(explanations) != len(top):
        return {}, f"explanations skipped: the model answered {len(explanations)} of {len(top)} findings"
    return explanations, None


def describe(index, finding, root):
    severity = finding["severity"] or "unrated"
    return (f"[{index}] {finding['rule_id']} ({severity}) {finding['file']}:{finding['line']}\n"
            f"{finding['title']}\n```\n{snippet(Path(root) / finding['file'], finding['line'])}\n```")


def snippet(path, line, size=20):
    """Up to `size` numbered source lines starting a few lines above `line`."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "(source not readable)"
    start = max(1, line - 5)
    return "\n".join(f"{n:>4}  {text}" for n, text in enumerate(lines[start - 1:start - 1 + size], start))
