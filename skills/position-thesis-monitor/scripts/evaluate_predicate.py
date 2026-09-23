#!/usr/bin/env python3
"""Evaluate a structured action predicate against a timestamped observation."""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


NUMERIC_OPERATORS = {
    "lt": lambda left, right: left < right,
    "lte": lambda left, right: left <= right,
    "gt": lambda left, right: left > right,
    "gte": lambda left, right: left >= right,
    "eq": lambda left, right: math.isclose(left, right),
    "ne": lambda left, right: not math.isclose(left, right),
}


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return parsed


def unknown(reason: str, **extra: Any) -> dict[str, Any]:
    return {"status": "unknown", "triggered": None, "reason": reason, **extra}


def metric_entry(observation: dict[str, Any], metric: str) -> dict[str, Any] | None:
    values = observation.get("values")
    if not isinstance(values, dict):
        return None
    entry = values.get(metric)
    return entry if isinstance(entry, dict) else None


def check_freshness(predicate: dict[str, Any], observation: dict[str, Any], now: datetime) -> str | None:
    max_age = predicate.get("max_age_seconds")
    if max_age is None:
        return None
    as_of = observation.get("as_of")
    if not isinstance(as_of, str):
        return "observation.as_of is required for freshness check"
    try:
        age = (now - parse_datetime(as_of)).total_seconds()
    except ValueError as exc:
        return str(exc)
    if age < 0:
        return "observation.as_of is in the future"
    if age > max_age:
        return f"observation is stale: age={int(age)}s max={max_age}s"
    return None


def numeric_value(entry: dict[str, Any] | None, name: str) -> tuple[float | None, str | None]:
    if entry is None:
        return None, f"missing metric {name!r}"
    value = entry.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None, f"metric {name!r} is not numeric"
    if not math.isfinite(value):
        return None, f"metric {name!r} must be finite"
    return float(value), None


def check_unit(predicate: dict[str, Any], entries: list[dict[str, Any]]) -> str | None:
    expected = predicate.get("unit")
    if expected is None:
        return None
    for entry in entries:
        if entry.get("unit") != expected:
            return f"unit mismatch: expected {expected!r}, got {entry.get('unit')!r}"
    return None


def evaluate(predicate: dict[str, Any], observation: dict[str, Any], now: datetime) -> dict[str, Any]:
    kind = predicate.get("type")
    if kind == "date":
        target = predicate.get("target")
        operator = predicate.get("operator")
        timezone_name = predicate.get("timezone")
        try:
            target_date = date.fromisoformat(target)
        except (TypeError, ValueError):
            return unknown("invalid date predicate target")
        if not isinstance(timezone_name, str) or not timezone_name:
            return unknown("date predicate timezone is required")
        try:
            current_date = now.astimezone(ZoneInfo(timezone_name)).date()
        except ZoneInfoNotFoundError:
            return unknown(f"unknown timezone {timezone_name!r}")
        comparisons = {
            "on": current_date == target_date,
            "on_or_after": current_date >= target_date,
            "on_or_before": current_date <= target_date,
        }
        if operator not in comparisons:
            return unknown("unsupported date operator")
        return {"status": "evaluated", "triggered": comparisons[operator], "reason": None, "actual": str(current_date)}

    freshness_error = check_freshness(predicate, observation, now)
    if freshness_error:
        return unknown(freshness_error)

    if kind in {"metric", "event_state"}:
        metric = predicate.get("metric")
        entry = metric_entry(observation, metric)
        if entry is None:
            return unknown(f"missing metric {metric!r}")
        unit_error = check_unit(predicate, [entry])
        if unit_error:
            return unknown(unit_error)
        actual = entry.get("value")
        expected = predicate.get("value")
        operator = predicate.get("operator")
        if kind == "event_state":
            if operator not in {"eq", "ne"}:
                return unknown("unsupported event_state operator")
            triggered = actual == expected if operator == "eq" else actual != expected
        else:
            actual_num, error = numeric_value(entry, metric)
            if error:
                return unknown(error)
            if not isinstance(expected, (int, float)) or isinstance(expected, bool) or not math.isfinite(expected):
                return unknown("predicate value is not numeric")
            operation = NUMERIC_OPERATORS.get(operator)
            if operation is None:
                return unknown("unsupported numeric operator")
            triggered = operation(actual_num, float(expected))
        return {"status": "evaluated", "triggered": triggered, "reason": None, "actual": actual, "expected": expected}

    if kind == "range":
        metric = predicate.get("metric")
        entry = metric_entry(observation, metric)
        unit_error = check_unit(predicate, [entry] if entry else [])
        if unit_error:
            return unknown(unit_error)
        actual, error = numeric_value(entry, metric)
        if error:
            return unknown(error)
        lower, upper = predicate.get("lower"), predicate.get("upper")
        if not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) for value in (lower, upper)):
            return unknown("range bounds must be numeric")
        if lower > upper:
            return unknown("range lower is greater than upper")
        inside = float(lower) <= actual <= float(upper)
        operator = predicate.get("operator")
        if operator not in {"between", "outside"}:
            return unknown("unsupported range operator")
        triggered = inside if operator == "between" else not inside
        return {"status": "evaluated", "triggered": triggered, "reason": None, "actual": actual, "range": [lower, upper]}

    if kind == "spread":
        left_name, right_name = predicate.get("left_metric"), predicate.get("right_metric")
        left_entry = metric_entry(observation, left_name)
        right_entry = metric_entry(observation, right_name)
        if left_entry is None or right_entry is None:
            return unknown("missing spread metric")
        unit_error = check_unit(predicate, [left_entry, right_entry])
        if unit_error:
            return unknown(unit_error)
        left, left_error = numeric_value(left_entry, left_name)
        right, right_error = numeric_value(right_entry, right_name)
        if left_error or right_error:
            return unknown(left_error or right_error or "invalid spread")
        expected = predicate.get("value")
        if not isinstance(expected, (int, float)) or isinstance(expected, bool) or not math.isfinite(expected):
            return unknown("spread predicate value is not numeric")
        operation = NUMERIC_OPERATORS.get(predicate.get("operator"))
        if operation is None:
            return unknown("unsupported spread operator")
        actual = left - right
        return {"status": "evaluated", "triggered": operation(actual, float(expected)), "reason": None, "actual": actual, "expected": expected}

    return unknown(f"unsupported predicate type {kind!r}")


def _parse_optional_timestamp(value: Any, field: str) -> tuple[datetime | None, str | None]:
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be an ISO 8601 timestamp"
    try:
        return parse_datetime(value), None
    except ValueError as exc:
        return None, f"{field}: {exc}"


def evaluate_contract(contract: dict[str, Any], observation: dict[str, Any], now: datetime) -> dict[str, Any]:
    """Evaluate an Action Contract and return the state that the caller must persist."""
    raw = evaluate(contract.get("predicate", {}), observation, now)
    if raw["status"] != "evaluated":
        return unknown(
            raw["reason"],
            predicate_result=None,
            next_state={
                "status": contract.get("status"),
                "last_predicate_result": contract.get("last_predicate_result"),
                "condition_true_since": contract.get("condition_true_since"),
                "last_triggered_at": contract.get("last_triggered_at"),
            },
        )

    current = bool(raw["triggered"])
    previous = contract.get("last_predicate_result")
    if previous not in {True, False, None}:
        return unknown("last_predicate_result must be true, false, or null")

    semantics = contract.get("trigger_semantics")
    true_since, timestamp_error = _parse_optional_timestamp(
        contract.get("condition_true_since"), "condition_true_since"
    )
    if timestamp_error:
        return unknown(timestamp_error)
    last_triggered, timestamp_error = _parse_optional_timestamp(
        contract.get("last_triggered_at"), "last_triggered_at"
    )
    if timestamp_error:
        return unknown(timestamp_error)

    next_true_since = true_since
    reason = None
    if semantics == "level":
        triggered = current
    elif semantics == "enter":
        if previous is None:
            triggered = None
            reason = "enter requires a previous predicate result"
        else:
            triggered = not previous and current
    elif semantics == "exit":
        if previous is None:
            triggered = None
            reason = "exit requires a previous predicate result"
        else:
            triggered = previous and not current
    elif semantics == "remain_for":
        duration = contract.get("minimum_duration_seconds", 0)
        if not isinstance(duration, int) or duration <= 0:
            return unknown("remain_for requires a positive minimum_duration_seconds")
        if not current:
            next_true_since = None
            triggered = False
        elif true_since is None:
            next_true_since = now
            triggered = False
            reason = "duration timer started"
        else:
            triggered = (now - true_since).total_seconds() >= duration
    else:
        return unknown(f"unsupported trigger_semantics {semantics!r}")

    status = contract.get("status", "armed")
    rearm_rule = contract.get("rearm_rule", "manual")
    if status == "triggered":
        if rearm_rule == "rearm_after_exit" and not current:
            status = "armed"
        else:
            triggered = False
            reason = reason or "contract is not armed"
    elif status != "armed":
        triggered = False
        reason = reason or "contract is not armed"

    cooldown = contract.get("cooldown_seconds", 0)
    if not isinstance(cooldown, int) or cooldown < 0:
        return unknown("cooldown_seconds must be a non-negative integer")
    if triggered and last_triggered is not None:
        elapsed = (now - last_triggered).total_seconds()
        if elapsed < 0:
            return unknown("last_triggered_at is in the future")
        if elapsed < cooldown:
            triggered = False
            reason = "cooldown active"

    next_last_triggered = now if triggered else last_triggered
    next_status = "triggered" if triggered else status
    result_status = "unknown" if triggered is None else "evaluated"
    return {
        "status": result_status,
        "triggered": triggered,
        "reason": reason,
        "predicate_result": current,
        "actual": raw.get("actual"),
        "next_state": {
            "status": next_status,
            "last_predicate_result": current,
            "condition_true_since": next_true_since.isoformat() if next_true_since else None,
            "last_triggered_at": next_last_triggered.isoformat() if next_last_triggered else None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predicate", type=Path)
    parser.add_argument("observation", type=Path)
    parser.add_argument("--now", help="ISO 8601 timestamp with timezone; defaults to current UTC")
    args = parser.parse_args()

    try:
        predicate = load_json(args.predicate)
        observation = load_json(args.observation)
        now = parse_datetime(args.now) if args.now else datetime.now(timezone.utc)
        if isinstance(predicate, dict) and "predicate" in predicate and "trigger_semantics" in predicate:
            result = evaluate_contract(predicate, observation, now)
        else:
            result = evaluate(predicate, observation, now)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        result = unknown(str(exc))

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "evaluated" else 2


if __name__ == "__main__":
    sys.exit(main())
