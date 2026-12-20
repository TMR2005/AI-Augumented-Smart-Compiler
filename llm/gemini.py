"""Shared REST client. No credentials or TAC are written to the metrics log."""
import json
import time
from urllib.request import Request, urlopen


# Standard paid text rates in USD per million tokens, input / cached / output.
# https://ai.google.dev/gemini-api/docs/pricing
RATES = {"gemini-3.5-flash-lite": (0.30, 0.03, 2.50)}


def usage_metrics(model, usage):
    inputs = usage.get("promptTokenCount")
    cached = usage.get("cachedContentTokenCount", 0)
    outputs = usage.get("candidatesTokenCount")
    thoughts = usage.get("thoughtsTokenCount", 0)
    cost = None
    if model in RATES and inputs is not None and outputs is not None:
        i, c, o = RATES[model]
        cost = ((inputs - cached)*i + cached*c + (outputs + thoughts)*o) / 1_000_000
    return dict(input_tokens=inputs, cached_tokens=cached, output_tokens=outputs,
                thinking_tokens=thoughts, estimated_usd=cost)


def request_candidate(tac, registers=8):
    req = Request("http://127.0.0.1:5000/optimize", json.dumps({"tac": tac, "registers": registers}).encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=180) as response:
        data = json.load(response)
    return data.get("optimized_tac") if data.get("verified") is True else None


def gemini_candidate(tac, retries=1, *, metadata=None, registers=8, strategy="budget-aware", feedback=None):
    from .gemini_config import get_api_key
    from .gemini_prompt import build_prompt
    from urllib.error import HTTPError

    key = get_api_key()
    if not key:
        raise RuntimeError("missing GEMINI_API_KEY")
    system, message = build_prompt(tac, registers, strategy, feedback)
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"parts": [{"text": message}]}],
        "generationConfig": {"temperature": 0, "topP": 1, "topK": 1, "maxOutputTokens": 8192},
    }
    req = Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
                  json.dumps(payload).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urlopen(req, timeout=45) as response:
            data = json.load(response)
    except HTTPError as error:
        if metadata is not None:
            metadata.setdefault("http_errors", []).append(error.code)
        if error.code in (429, 500, 502, 503, 504) and retries:
            time.sleep(10 * (3 - retries))
            return gemini_candidate(tac, retries - 1, metadata=metadata, registers=registers,
                                    strategy=strategy, feedback=feedback)
        if error.code == 429 or error.code >= 500:
            raise ConnectionError from None
        raise RuntimeError(f"Gemini HTTP {error.code}") from None
    candidate = next(iter(data.get("candidates", [])), {})
    if metadata is not None:
        metadata.update(usage_metrics(data.get("modelVersion"), data.get("usageMetadata", {})))
        metadata.update(model=data.get("modelVersion"), response_id=data.get("responseId"),
                        finish=candidate.get("finishReason"))
    if candidate.get("finishReason") != "STOP":
        return None
    text = "".join(part.get("text", "") for part in candidate["content"]["parts"] if not part.get("thought"))
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


