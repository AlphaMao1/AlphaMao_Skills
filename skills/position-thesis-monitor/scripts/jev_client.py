"""Small, dependency-free TypeSafe client for the PTM integration."""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

API_URL = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-1.13.0"
KEY_FILE = Path(os.environ.get("PTM_WORKSPACE", str(Path.cwd()))) / ".secrets" / "typesafe.env"


class JevError(Exception):
    """Safe, local error message; never include raw server bodies or credentials."""


def load_key(path: Path = KEY_FILE) -> str:
    # Host-injected secrets take precedence over the local development file.
    value = os.environ.get("TYPESAFE_API_KEY", "").strip()
    if not value and path.is_file():
        values = []
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            name, sep, candidate = stripped.partition("=")
            if sep and name.strip() == "TYPESAFE_API_KEY":
                values.append(candidate.strip())
        if len(values) > 1:
            raise JevError("Key file contains more than one TYPESAFE_API_KEY assignment.")
        value = values[0] if values else ""
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
    if not value or value in {"YOUR_API_KEY", "PASTE_KEY_HERE", "your-key"}:
        raise JevError("API key is not configured. Fill TYPESAFE_API_KEY in the local key file.")
    if any(ord(c) < 33 or ord(c) > 126 for c in value):
        raise JevError("API key contains whitespace or non-ASCII characters; check the saved value.")
    return value


def probability(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1


def validate_request(payload: dict) -> None:
    if not isinstance(payload, dict) or not isinstance(payload.get("state"), (str, dict, list)):
        raise JevError("Request must contain text or structured state.")
    questions = payload.get("questions")
    if not isinstance(questions, dict) or not questions:
        raise JevError("Request must contain a non-empty questions map.")
    if payload.get("model", MODEL) != MODEL:
        raise JevError("This integration currently pins jev-1.13.0; review model changes explicitly.")
    if set(payload) - {"state", "questions", "model"}:
        raise JevError("Unexpected top-level request fields.")
    for qid, question in questions.items():
        if not isinstance(qid, str) or not qid or not isinstance(question, dict):
            raise JevError("Invalid question id or question object.")
        if not isinstance(question.get("instructions"), (str, dict, list)) or not question["instructions"]:
            raise JevError("Every question needs complete instructions.")
        kind = question.get("type")
        criteria = question.get("criteria")
        if kind == "choice":
            if not isinstance(criteria, dict) or not 1 <= len(criteria) <= 255:
                raise JevError("Choice needs 1 to 255 named options.")
        elif kind == "score":
            if not isinstance(criteria, list) or not 2 <= len(criteria) <= 10:
                raise JevError("Score needs 2 to 10 ordered levels.")
        elif kind == "noul":
            if criteria is not None and (not isinstance(criteria, dict) or set(criteria) - {"true", "false"}):
                raise JevError("Noul criteria may only define true and false.")
        else:
            raise JevError("Unsupported question type.")
    try:
        json.dumps(payload, ensure_ascii=False, allow_nan=False)
    except (ValueError, TypeError) as exc:
        raise JevError("Request is not valid finite JSON.") from None


def validate_response(payload: dict, response: object) -> dict:
    if not isinstance(response, dict) or response.get("model") != MODEL:
        raise JevError("Response model missing or different from the pinned version.")
    answers = response.get("answers")
    if not isinstance(answers, dict) or set(answers) != set(payload["questions"]):
        raise JevError("Response question coverage mismatch; result must not become no-change.")
    for qid, question in payload["questions"].items():
        answer = answers[qid]
        kind = question["type"]
        if not isinstance(answer, dict) or answer.get("type") != kind:
            raise JevError("Response answer type mismatch.")
        if kind == "noul":
            if not probability(answer.get("noul")):
                raise JevError("Invalid Noul probability.")
            continue
        if not probability(answer.get("confidence")):
            raise JevError("Invalid answer confidence.")
        expected = set(question["criteria"]) if kind == "choice" else {str(i) for i in range(len(question["criteria"]))}
        probs = answer.get("probabilities")
        if not isinstance(probs, dict) or set(probs) != expected:
            raise JevError("Response option coverage mismatch.")
        if not all(probability(p) for p in probs.values()) or not math.isclose(sum(probs.values()), 1, abs_tol=0.01):
            raise JevError("Invalid probability distribution.")
        if kind == "choice" and answer.get("choice") not in expected:
            raise JevError("Response selected an option not in the request.")
        if kind == "score":
            score = answer.get("score")
            if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= len(expected) - 1:
                raise JevError("Invalid Score value.")
            if not isinstance(answer.get("legend"), dict) or set(answer["legend"]) != expected:
                raise JevError("Response Score legend mismatch.")
    usage = response.get("usage")
    if not isinstance(usage, dict) or any(type(usage.get(k)) is not int or usage[k] < 0 for k in ("input_tokens", "output_tokens")):
        raise JevError("Response token usage is missing or invalid.")
    return response


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise JevError("Unexpected API redirect refused.")


def judge(payload: dict, key: str, *, opener=None, sleep=time.sleep) -> dict:
    validate_request(payload)
    request_data = {**payload, "model": MODEL}
    body = json.dumps(request_data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if key.encode() in body:
        raise JevError("Credential found in request content; request was not sent.")
    opener = opener or build_opener(NoRedirect())
    for attempt in range(3):
        request = Request(API_URL, data=body, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json"}, method="POST")
        try:
            with opener.open(request, timeout=25) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise JevError("API response exceeded the expected size.")
            if key.encode() in raw:
                raise JevError("Credential unexpectedly appeared in API output; output was discarded.")
            return validate_response(request_data, json.loads(raw))
        except HTTPError as exc:
            status = exc.code
            retry_after = exc.headers.get("Retry-After", "") if exc.headers else ""
            exc.close()
            if status in {429, 500, 502, 503, 504, 529} and attempt < 2:
                delay = min(10, float(retry_after)) if retry_after.replace(".", "", 1).isdigit() else 2 ** attempt
                sleep(max(0, delay))
                continue
            messages = {401: "API authentication failed; verify the key.", 403: "API access denied for this account.", 422: "API rejected the request schema.", 429: "API rate limit persisted after bounded retries.", 529: "API remains overloaded after bounded retries."}
            raise JevError(messages.get(status, f"API request failed with HTTP {status}.")) from None
        except (URLError, TimeoutError, OSError):
            # Do not automatically repeat requests whose server outcome is unknown.
            raise JevError("API network request failed; inference outcome is unknown. No result was recorded.") from None
        except (ValueError, UnicodeError):
            raise JevError("API returned invalid JSON; no judgment was recorded.") from None
    raise JevError("API retry budget exhausted.")
