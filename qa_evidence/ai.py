"""Opt-in advice. Only freshly validated counters cross this boundary."""
import json
import os
import urllib.request

from .core import CATEGORIES, STATUSES


def aggregates(summary):
    total = summary["total"]
    if type(total) is not int or total < 0:
        raise ValueError("Invalid total")
    result = {"total": total}
    for field, allowed in [("statuses", STATUSES), ("categories", CATEGORIES)]:
        counts = summary[field]
        if (type(counts) is not dict or not counts.keys() <= allowed
                or any(type(v) is not int or v < 0 for v in counts.values())
                or sum(counts.values()) != total):
            raise ValueError("Invalid counts")
        result[field] = dict(counts)
    return result


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("AI redirects are disabled")


def advise(summary):
    key = os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("OPENAI_MODEL")
    if not key or not model:
        raise ValueError("Missing AI configuration")
    prompt = ("Suggest up to five QA investigation steps based only on aggregate "
              "counts. Do not infer root causes or claim bugs are confirmed.")
    body = {"model": model, "max_completion_tokens": 500, "messages": [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(aggregates(summary))},
    ]}
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=30) as response:
        raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("AI response too large")
        data = json.loads(raw)
    content = data["choices"][0]["message"]["content"]
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Unexpected AI response")
    advice = content[:4000]
    # JSON allows escaped lone surrogates that would break UTF-8 HTML output.
    advice.encode("utf-8")
    return advice
