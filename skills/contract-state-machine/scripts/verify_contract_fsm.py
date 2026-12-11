#!/usr/bin/env python3
"""L3 Deterministic Contract FSM Verifier & Adversarial Attractor Engine.

Zero third-party dependencies (Python 3.10+ stdlib only).
Evaluates a declarative JSON contract FSM spec (no eval()) and computes:
  - Full BFS reachability with configurable --max-states bound
  - Complete terminal outcome distribution table
  - Structural broken-chain deadlocks (active states with 0 outgoing transitions)
  - Adversarial lock-in attractor (backward fixed point; never counts adversary concession as escape)
  - Dead-branch (0-hit transition) self-check & rule block/fire coverage
  - Single-guard mutation testing (--mutate-guards) to catch vacuous / decorative guards
  - Label-stripped export (--strip-for-backtranslation) for blind roundtrip verification
  - Named risk probes with shortest concrete witness path from initial_state
  - Before-vs-after patch regression diff (--patch or inline spec.patch)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, deque
from pathlib import Path
from typing import Any

RESERVED_PRED_KEYS = {"and", "or", "not", "eq", "ne", "in", "not_in", "lt", "lte", "gt", "gte"}
FIELD_OPS = {"eq", "ne", "in", "not_in", "lt", "lte", "gt", "gte"}
NUMERIC_OPS = {"lt", "lte", "gt", "gte"}
VALID_ACTORS = {"self", "adversary", "external"}
ACTOR_DISPLAY = {"self": "Self", "adversary": "Adversary", "external": "External"}


class SpecValidationError(ValueError):
    """Raised when a declarative FSM spec or patch fails strict schema validation."""


def _is_scalar(val: Any) -> bool:
    return val is None or isinstance(val, (str, int, float, bool))


def _is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _strict_eq(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def _state_key(state: dict[str, Any]) -> tuple[tuple[str, type, Any], ...]:
    return tuple((k, type(state[k]), state[k]) for k in sorted(state))


def validate_predicate(pred: Any, valid_fields: set[str], loc: str) -> None:
    if not isinstance(pred, dict):
        raise SpecValidationError(f"{loc}: predicate must be a JSON object")
    for key, val in pred.items():
        if key in {"and", "or"}:
            if not isinstance(val, list) or not val:
                raise SpecValidationError(f"{loc}.{key}: must be a non-empty list of predicates")
            for idx, sub in enumerate(val):
                validate_predicate(sub, valid_fields, f"{loc}.{key}[{idx}]")
        elif key == "not":
            validate_predicate(val, valid_fields, f"{loc}.not")
        elif key in FIELD_OPS:
            if not isinstance(val, list) or len(val) != 2 or not isinstance(val[0], str):
                raise SpecValidationError(f"{loc}.{key}: explicit operator must be [field_name, target]")
            field, target = val
            if field not in valid_fields:
                raise SpecValidationError(f"{loc}.{key}: unknown state field {field!r}")
            _validate_op_target(key, target, f"{loc}.{key}")
        else:
            if key not in valid_fields:
                raise SpecValidationError(f"{loc}: unknown state field {key!r} (valid: {sorted(valid_fields)})")
            if _is_scalar(val):
                continue
            if isinstance(val, dict) and val:
                for op, target in val.items():
                    if op not in FIELD_OPS:
                        raise SpecValidationError(f"{loc}.{key}: unsupported operator {op!r} (allowed: {sorted(FIELD_OPS)})")
                    _validate_op_target(op, target, f"{loc}.{key}.{op}")
            else:
                raise SpecValidationError(f"{loc}.{key}: matcher must be a scalar or non-empty operator object")


def _validate_op_target(op: str, target: Any, loc: str) -> None:
    if op in {"eq", "ne"}:
        if not _is_scalar(target):
            raise SpecValidationError(f"{loc}: target must be a JSON scalar")
    elif op in {"in", "not_in"}:
        if not isinstance(target, list) or not all(_is_scalar(x) for x in target):
            raise SpecValidationError(f"{loc}: target must be a list of JSON scalars")
    elif op in NUMERIC_OPS:
        if not _is_number(target):
            raise SpecValidationError(f"{loc}: numeric operator requires an int/float target")


def _eval_op(op: str, actual: Any, target: Any) -> bool:
    if op == "eq":
        return _strict_eq(actual, target)
    if op == "ne":
        return not _strict_eq(actual, target)
    if op == "in":
        return any(_strict_eq(actual, item) for item in target)
    if op == "not_in":
        return not any(_strict_eq(actual, item) for item in target)
    if not _is_number(actual):
        return False
    if op == "lt":
        return actual < target
    if op == "lte":
        return actual <= target
    if op == "gt":
        return actual > target
    if op == "gte":
        return actual >= target
    raise SpecValidationError(f"Unsupported operator: {op}")


def eval_predicate(pred: dict[str, Any], state: dict[str, Any]) -> bool:
    for key, val in pred.items():
        if key == "and":
            if not all(eval_predicate(sub, state) for sub in val):
                return False
        elif key == "or":
            if not any(eval_predicate(sub, state) for sub in val):
                return False
        elif key == "not":
            if eval_predicate(val, state):
                return False
        elif key in FIELD_OPS:
            field, target = val
            if not _eval_op(key, state[field], target):
                return False
        else:
            actual = state[key]
            if isinstance(val, dict):
                for op, target in val.items():
                    if not _eval_op(op, actual, target):
                        return False
            else:
                if not _strict_eq(actual, val):
                    return False
    return True


def _validate_transition(
    t: Any,
    loc: str,
    valid_fields: set[str],
    outcome_field: str,
    active_outcome: Any,
    outcome_labels: dict[str, str],
) -> dict[str, Any]:
    if not isinstance(t, dict):
        raise SpecValidationError(f"{loc}: transition must be a JSON object")
    for req in ("id", "clause", "actor", "when", "set"):
        if req not in t:
            raise SpecValidationError(f"{loc}: missing required field {req!r}")
    if not isinstance(t["id"], str) or not t["id"].strip():
        raise SpecValidationError(f"{loc}.id: must be a non-empty string")
    if not isinstance(t["clause"], str) or not t["clause"].strip():
        raise SpecValidationError(f"{loc}.clause: must be a non-empty string")
    if t["actor"] not in VALID_ACTORS:
        raise SpecValidationError(f"{loc}.actor: must be one of {sorted(VALID_ACTORS)}, got {t['actor']!r}")
    if "label" in t and (not isinstance(t["label"], str) or not t["label"].strip()):
        raise SpecValidationError(f"{loc}.label: must be a non-empty string when provided")
    validate_predicate(t["when"], valid_fields, f"{loc}.when")
    if not isinstance(t["set"], dict) or not t["set"]:
        raise SpecValidationError(f"{loc}.set: must be a non-empty object")
    for k, v in t["set"].items():
        if k not in valid_fields:
            raise SpecValidationError(f"{loc}.set: unknown state field {k!r}")
        if not _is_scalar(v):
            raise SpecValidationError(f"{loc}.set.{k}: value must be a JSON scalar")
        if k == outcome_field and not _strict_eq(v, active_outcome):
            if str(v) not in outcome_labels:
                raise SpecValidationError(
                    f"{loc}.set.{outcome_field}: terminal outcome {v!r} is missing from outcome_labels"
                )
    return t


def validate_spec(spec: Any) -> dict[str, Any]:
    if not isinstance(spec, dict):
        raise SpecValidationError("Spec root must be a JSON object")
    for req in ("meta", "initial_state", "bad_outcomes", "outcome_labels", "transitions"):
        if req not in spec:
            raise SpecValidationError(f"Spec missing required top-level key {req!r}")

    meta = spec["meta"]
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str) or not meta["title"].strip():
        raise SpecValidationError("meta must be an object with a non-empty 'title'")
    outcome_field = meta.get("outcome_field", "outcome")
    active_outcome = meta.get("active_outcome", "ACTIVE")
    if not isinstance(outcome_field, str) or not outcome_field:
        raise SpecValidationError("meta.outcome_field must be a non-empty string")

    initial_state = spec["initial_state"]
    if not isinstance(initial_state, dict) or not initial_state:
        raise SpecValidationError("initial_state must be a non-empty JSON object")
    for k, v in initial_state.items():
        if k in RESERVED_PRED_KEYS:
            raise SpecValidationError(f"initial_state: field name {k!r} conflicts with reserved predicate keyword")
        if not _is_scalar(v):
            raise SpecValidationError(f"initial_state.{k}: must be a JSON scalar")
    if outcome_field not in initial_state:
        raise SpecValidationError(f"initial_state must define outcome field {outcome_field!r}")
    if not _strict_eq(initial_state[outcome_field], active_outcome):
        raise SpecValidationError(
            f"initial_state.{outcome_field} must start at active_outcome ({active_outcome!r})"
        )
    valid_fields = set(initial_state.keys())

    outcome_labels = spec["outcome_labels"]
    if not isinstance(outcome_labels, dict) or not outcome_labels:
        raise SpecValidationError("outcome_labels must be a non-empty object mapping outcome -> label")
    for k, v in outcome_labels.items():
        if not isinstance(k, str) or not isinstance(v, str) or not v.strip():
            raise SpecValidationError(f"outcome_labels[{k!r}]: must map string outcome to non-empty string label")

    bad_outcomes = spec["bad_outcomes"]
    if not isinstance(bad_outcomes, list) or not all(isinstance(x, str) for x in bad_outcomes):
        raise SpecValidationError("bad_outcomes must be a list of outcome strings")
    for bo in bad_outcomes:
        if _strict_eq(bo, active_outcome):
            raise SpecValidationError(f"bad_outcomes must not include active_outcome ({active_outcome!r})")
        if bo not in outcome_labels:
            raise SpecValidationError(f"bad_outcomes entry {bo!r} is missing from outcome_labels")

    transitions = spec["transitions"]
    if not isinstance(transitions, list) or not transitions:
        raise SpecValidationError("transitions must be a non-empty list")
    seen_ids: set[str] = set()
    for idx, t in enumerate(transitions):
        _validate_transition(t, f"transitions[{idx}]", valid_fields, outcome_field, active_outcome, outcome_labels)
        if t["id"] in seen_ids:
            raise SpecValidationError(f"transitions[{idx}]: duplicate transition id {t['id']!r}")
        seen_ids.add(t["id"])

    probes = spec.get("risk_probes", [])
    if not isinstance(probes, list):
        raise SpecValidationError("risk_probes must be a list when provided")
    seen_probe_ids: set[str] = set()
    for idx, p in enumerate(probes):
        loc = f"risk_probes[{idx}]"
        if not isinstance(p, dict):
            raise SpecValidationError(f"{loc}: must be a JSON object")
        for req in ("id", "label", "clause", "when"):
            if req not in p:
                raise SpecValidationError(f"{loc}: missing required field {req!r}")
        if not isinstance(p["id"], str) or not p["id"].strip() or p["id"] in seen_probe_ids:
            raise SpecValidationError(f"{loc}.id: must be a unique non-empty string")
        seen_probe_ids.add(p["id"])
        if not isinstance(p["label"], str) or not p["label"].strip():
            raise SpecValidationError(f"{loc}.label: must be a non-empty string")
        if not isinstance(p["clause"], str) or not p["clause"].strip():
            raise SpecValidationError(f"{loc}.clause: must be a non-empty string")
        scope = p.get("scope", "all")
        if scope not in {"all", "terminal"}:
            raise SpecValidationError(f"{loc}.scope: must be 'all' or 'terminal'")
        validate_predicate(p["when"], valid_fields, f"{loc}.when")

    return {
        "outcome_field": outcome_field,
        "active_outcome": active_outcome,
        "valid_fields": valid_fields,
    }


def apply_patch(
    base_transitions: list[dict[str, Any]],
    patch: Any,
    *,
    valid_fields: set[str],
    outcome_field: str,
    active_outcome: Any,
    outcome_labels: dict[str, str],
) -> list[dict[str, Any]]:
    if not isinstance(patch, dict):
        raise SpecValidationError("patch must be a JSON object")
    disable_ids = patch.get("disable_ids", [])
    replace_list = patch.get("replace_transitions", [])
    add_list = patch.get("add_transitions", [])

    if not isinstance(disable_ids, list) or not all(isinstance(x, str) for x in disable_ids):
        raise SpecValidationError("patch.disable_ids must be a list of transition ID strings")
    if not isinstance(replace_list, list):
        raise SpecValidationError("patch.replace_transitions must be a list")
    if not isinstance(add_list, list):
        raise SpecValidationError("patch.add_transitions must be a list")

    base_ids = {t["id"] for t in base_transitions}
    disable_set = set(disable_ids)
    for did in disable_set:
        if did not in base_ids:
            raise SpecValidationError(f"patch.disable_ids: transition id {did!r} not found in base transitions")

    replacements: dict[str, dict[str, Any]] = {}
    for idx, t in enumerate(replace_list):
        _validate_transition(
            t, f"patch.replace_transitions[{idx}]", valid_fields, outcome_field, active_outcome, outcome_labels
        )
        tid = t["id"]
        if tid not in base_ids:
            raise SpecValidationError(f"patch.replace_transitions[{idx}]: id {tid!r} not found in base transitions")
        if tid in disable_set:
            raise SpecValidationError(f"patch: transition id {tid!r} cannot be in both disable_ids and replace_transitions")
        if tid in replacements:
            raise SpecValidationError(f"patch.replace_transitions[{idx}]: duplicate replacement id {tid!r}")
        replacements[tid] = t

    result: list[dict[str, Any]] = []
    for t in base_transitions:
        tid = t["id"]
        if tid in disable_set:
            continue
        result.append(replacements.get(tid, t))

    active_ids = {t["id"] for t in result}
    for idx, t in enumerate(add_list):
        _validate_transition(
            t, f"patch.add_transitions[{idx}]", valid_fields, outcome_field, active_outcome, outcome_labels
        )
        if t["id"] in active_ids:
            raise SpecValidationError(f"patch.add_transitions[{idx}]: id {t['id']!r} collides with existing transition")
        active_ids.add(t["id"])
        result.append(t)

    if not result:
        raise SpecValidationError("patch resulted in 0 active transitions")
    return result


def _reconstruct_path(
    target_key: tuple[tuple[str, type, Any], ...],
    parent: dict[tuple[tuple[str, type, Any], ...], tuple[tuple[tuple[str, type, Any], ...], dict[str, Any]] | None],
) -> list[dict[str, str]]:
    steps: list[dict[str, str]] = []
    cur = target_key
    while parent.get(cur) is not None:
        prev_key, tr = parent[cur]  # type: ignore[misc]
        steps.append({
            "actor": tr["actor"],
            "clause": tr["clause"],
            "label": tr.get("label") or tr["clause"],
        })
        cur = prev_key
    steps.reverse()
    return steps


def run_fsm(
    spec: dict[str, Any],
    transitions: list[dict[str, Any]],
    *,
    outcome_field: str,
    active_outcome: Any,
    max_states: int = 50000,
) -> dict[str, Any]:
    init_state = dict(spec["initial_state"])
    init_key = _state_key(init_state)

    q: deque[tuple[tuple[str, type, Any], ...]] = deque([init_key])
    state_of: dict[tuple[tuple[str, type, Any], ...], dict[str, Any]] = {init_key: init_state}
    bfs_order: list[tuple[tuple[str, type, Any], ...]] = []
    parent: dict[tuple[tuple[str, type, Any], ...], tuple[tuple[tuple[str, type, Any], ...], dict[str, Any]] | None] = {
        init_key: None
    }
    adj: dict[tuple[tuple[str, type, Any], ...], list[tuple[dict[str, Any], tuple[tuple[str, type, Any], ...]]]] = {}
    fired: Counter[str] = Counter()
    blocked: Counter[str] = Counter()
    terminals: list[tuple[tuple[str, type, Any], ...]] = []
    deadlocks: list[tuple[tuple[str, type, Any], ...]] = []
    truncated = False

    while q:
        sk = q.popleft()
        s = state_of[sk]
        bfs_order.append(sk)

        if not _strict_eq(s[outcome_field], active_outcome):
            adj[sk] = []
            terminals.append(sk)
            continue

        edges: list[tuple[dict[str, Any], tuple[tuple[str, type, Any], ...]]] = []
        for tr in transitions:
            if eval_predicate(tr["when"], s):
                ns = dict(s)
                ns.update(tr["set"])
                nsk = _state_key(ns)
                edges.append((tr, nsk))
                fired[tr["id"]] += 1
                if nsk not in state_of:
                    if len(state_of) >= max_states:
                        truncated = True
                        continue
                    state_of[nsk] = ns
                    parent[nsk] = (sk, tr)
                    q.append(nsk)
            else:
                blocked[tr["id"]] += 1
        adj[sk] = edges
        if not edges:
            deadlocks.append(sk)

    bad_outcomes = set(spec["bad_outcomes"])
    bad_terminals = {sk for sk in terminals if state_of[sk][outcome_field] in bad_outcomes}
    deadlock_set = set(deadlocks)

    # Backward fixed-point adversarial lock-in attractor
    # Includes bad terminal outcomes and structural broken-chain deadlocks.
    adv_trap: set[tuple[tuple[str, type, Any], ...]] = set(bad_terminals) | deadlock_set
    changed = True
    while changed:
        changed = False
        for sk in bfs_order:
            if sk in adv_trap or not adj[sk]:
                continue
            edges = adj[sk]
            # Only consider transitions whose target was expanded (relevant if truncated)
            self_escapes = any(tr["actor"] == "self" and nsk not in adv_trap for tr, nsk in edges)
            adv_can_force = any(tr["actor"] == "adversary" and nsk in adv_trap for tr, nsk in edges)
            all_bad = all(nsk in adv_trap for _, nsk in edges)
            if all_bad or (adv_can_force and not self_escapes):
                adv_trap.add(sk)
                changed = True

    # Identify boundary transitions entering adv_trap from outside
    entry_counter: Counter[tuple[str, str, str]] = Counter()
    for sk in bfs_order:
        if sk in adv_trap:
            continue
        for tr, nsk in adj[sk]:
            if nsk in adv_trap:
                entry_counter[(tr["actor"], tr["clause"], tr.get("label") or tr["clause"])] += 1

    # Terminal outcome distribution
    term_counts: Counter[str] = Counter(str(state_of[sk][outcome_field]) for sk in terminals)
    outcome_labels = spec["outcome_labels"]
    total_terminals = len(terminals)
    outcome_dist = []
    for key, label in outcome_labels.items():
        cnt = term_counts.get(key, 0)
        if cnt > 0:
            outcome_dist.append({
                "outcome": key,
                "label": label,
                "count": cnt,
                "pct": round((cnt / total_terminals * 100.0), 1) if total_terminals else 0.0,
                "is_bad": key in bad_outcomes,
            })
    outcome_dist.sort(key=lambda x: (-x["count"], x["outcome"]))

    # Dead-branch (0-hit transition) self-check & rule coverage stats
    dead_transitions = [
        {"id": tr["id"], "clause": tr["clause"], "label": tr.get("label") or tr["clause"], "actor": tr["actor"]}
        for tr in transitions
        if fired[tr["id"]] == 0
    ]
    rule_coverage = [
        {
            "id": tr["id"],
            "clause": tr["clause"],
            "actor": tr["actor"],
            "fired_count": fired[tr["id"]],
            "blocked_count": blocked[tr["id"]],
        }
        for tr in transitions
    ]

    # Risk probes with shortest concrete witness path
    probe_results = []
    for p in spec.get("risk_probes", []):
        pool = terminals if p.get("scope", "all") == "terminal" else bfs_order
        hits = [sk for sk in pool if eval_predicate(p["when"], state_of[sk])]
        witness = _reconstruct_path(hits[0], parent) if hits else []
        probe_results.append({
            "id": p["id"],
            "label": p["label"],
            "clause": p["clause"],
            "scope": p.get("scope", "all"),
            "hit_count": len(hits),
            "shortest_path": witness,
        })

    deadlock_details = [
        {
            "state": state_of[sk],
            "shortest_path": _reconstruct_path(sk, parent),
        }
        for sk in deadlocks[:20]
    ]

    total_states = len(state_of)
    lock_in_count = len(adv_trap)
    bad_terminal_count = len(bad_terminals)

    return {
        "reachable_states": total_states,
        "terminal_paths": total_terminals,
        "truncated": truncated,
        "deadlock_count": len(deadlocks),
        "deadlocks": deadlock_details,
        "bad_terminal_count": bad_terminal_count,
        "bad_terminal_pct": round((bad_terminal_count / total_terminals * 100.0), 1) if total_terminals else 0.0,
        "adversary_lock_in_count": lock_in_count,
        "adversary_lock_in_pct": round((lock_in_count / total_states * 100.0), 1) if total_states else 0.0,
        "total_rules": len(transitions),
        "fired_rules": len(transitions) - len(dead_transitions),
        "dead_transitions": dead_transitions,
        "rule_coverage": rule_coverage,
        "outcome_distribution": outcome_dist,
        "lock_in_entry_transitions": [
            {"actor": a, "clause": c, "label": lbl, "edge_count": cnt}
            for (a, c, lbl), cnt in entry_counter.most_common(15)
        ],
        "risk_probes": probe_results,
    }


def _is_skeleton_predicate(pred: dict[str, Any], skip_fields: set[str]) -> bool:
    """Return True if a sub-predicate only constrains lifecycle skeleton fields (e.g. phase/outcome)."""
    if len(pred) != 1:
        return False
    key, val = next(iter(pred.items()))
    if key in skip_fields:
        return True
    if key in FIELD_OPS and isinstance(val, list) and len(val) == 2 and val[0] in skip_fields:
        return True
    return False


def _iter_guard_mutations(
    when: dict[str, Any],
    skip_fields: set[str],
) -> list[tuple[str, dict[str, Any]]]:
    """Generate single-guard removal mutations for all non-skeleton conjuncts in `when`."""
    mutations: list[tuple[str, dict[str, Any]]] = []
    for key, val in when.items():
        if key in skip_fields:
            continue
        if key in FIELD_OPS and isinstance(val, list) and len(val) == 2 and val[0] in skip_fields:
            continue
        if key == "and" and isinstance(val, list):
            for idx, sub in enumerate(val):
                if isinstance(sub, dict) and _is_skeleton_predicate(sub, skip_fields):
                    continue
                remaining = [item for j, item in enumerate(val) if j != idx]
                mutated = dict(when)
                if remaining:
                    mutated["and"] = remaining
                else:
                    mutated.pop("and", None)
                desc = json.dumps(sub, ensure_ascii=False, sort_keys=True)
                mutations.append((desc, mutated))
            continue
        mutated = {k: v for k, v in when.items() if k != key}
        desc = json.dumps({key: val}, ensure_ascii=False, sort_keys=True)
        mutations.append((desc, mutated))
    return mutations


def run_guard_mutation_analysis(
    spec: dict[str, Any],
    transitions: list[dict[str, Any]],
    baseline: dict[str, Any],
    *,
    outcome_field: str,
    active_outcome: Any,
    max_states: int = 50000,
    max_mutations: int = 200,
    skip_fields: set[str] | None = None,
) -> dict[str, Any]:
    """Single-guard removal mutation testing (Vacuity Check).

    Removes one non-skeleton guard conjunct at a time and re-runs BFS.
    If removing a guard causes zero change across terminal outcome distribution,
    adversary lock-in count, and deadlock count, it is flagged as a vacuous guard.
    """
    skip = set(skip_fields) if skip_fields is not None else {"phase", outcome_field}
    dead_ids = {d["id"] for d in baseline["dead_transitions"]}
    base_outcomes = {row["outcome"]: row["count"] for row in baseline["outcome_distribution"]}
    base_lock = baseline["adversary_lock_in_count"]
    base_deadlocks = baseline["deadlock_count"]
    base_bad = baseline["bad_terminal_count"]

    tested = 0
    truncated = False
    vacuous_guards: list[dict[str, Any]] = []
    effective_guards: list[dict[str, Any]] = []

    for idx, tr in enumerate(transitions):
        if tr["id"] in dead_ids:
            continue
        for guard_desc, mutated_when in _iter_guard_mutations(tr["when"], skip):
            if tested >= max_mutations:
                truncated = True
                break
            tested += 1
            mut_tr = dict(tr)
            mut_tr["when"] = mutated_when
            mut_transitions = list(transitions)
            mut_transitions[idx] = mut_tr

            mut_res = run_fsm(
                spec,
                mut_transitions,
                outcome_field=outcome_field,
                active_outcome=active_outcome,
                max_states=max_states,
            )
            mut_outcomes = {row["outcome"]: row["count"] for row in mut_res["outcome_distribution"]}
            outcome_changed = mut_outcomes != base_outcomes
            lock_delta = mut_res["adversary_lock_in_count"] - base_lock
            deadlock_delta = mut_res["deadlock_count"] - base_deadlocks
            bad_delta = mut_res["bad_terminal_count"] - base_bad
            states_delta = mut_res["reachable_states"] - baseline["reachable_states"]

            entry = {
                "transition_id": tr["id"],
                "clause": tr["clause"],
                "actor": tr["actor"],
                "guard": guard_desc,
                "outcome_changed": outcome_changed,
                "lock_in_delta": lock_delta,
                "bad_terminal_delta": bad_delta,
                "deadlock_delta": deadlock_delta,
                "reachable_states_delta": states_delta,
            }
            if not outcome_changed and lock_delta == 0 and deadlock_delta == 0:
                vacuous_guards.append(entry)
            else:
                effective_guards.append(entry)
        if truncated:
            break

    return {
        "tested_guards": tested,
        "truncated": truncated,
        "skipped_skeleton_fields": sorted(skip),
        "vacuous_count": len(vacuous_guards),
        "effective_count": len(effective_guards),
        "vacuous_guards": vacuous_guards,
        "effective_guards": effective_guards,
    }


def strip_spec_for_backtranslation(
    spec: dict[str, Any],
    *,
    include_patch: bool = False,
) -> dict[str, Any]:
    """Strip all prose labels, metadata hints, and risk probes for blind roundtrip verification.

    Feed the returned JSON into a fresh zero-context subagent that has NEVER seen the
    source contract, ask it to translate the state transitions back into plain-language
    deal rules, then reconcile those rules against the clean contract baseline.
    """
    info = validate_spec(spec)
    outcome_field = info["outcome_field"]
    active_outcome = info["active_outcome"]

    def _strip_transition(tr: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": tr["id"],
            "clause": tr["clause"],
            "actor": tr["actor"],
            "when": tr["when"],
            "set": tr["set"],
        }

    stripped: dict[str, Any] = {
        "schema": {
            "outcome_field": outcome_field,
            "active_outcome": active_outcome,
            "terminal_outcomes": sorted(spec["outcome_labels"].keys()),
            "bad_outcomes": list(spec["bad_outcomes"]),
        },
        "initial_state": dict(spec["initial_state"]),
        "transitions": [_strip_transition(tr) for tr in spec["transitions"]],
    }
    if include_patch and isinstance(spec.get("patch"), dict):
        p = spec["patch"]
        stripped["patch"] = {
            "disable_ids": list(p.get("disable_ids", [])),
            "replace_transitions": [_strip_transition(tr) for tr in p.get("replace_transitions", [])],
            "add_transitions": [_strip_transition(tr) for tr in p.get("add_transitions", [])],
        }
    return stripped


def build_patch_diff(before: dict[str, Any], after: dict[str, Any], description: str = "") -> dict[str, Any]:
    before_outcomes = {row["outcome"]: row["count"] for row in before["outcome_distribution"]}
    after_outcomes = {row["outcome"]: row["count"] for row in after["outcome_distribution"]}
    all_keys = sorted(set(before_outcomes) | set(after_outcomes))
    outcome_deltas = [
        {
            "outcome": k,
            "before": before_outcomes.get(k, 0),
            "after": after_outcomes.get(k, 0),
            "delta": after_outcomes.get(k, 0) - before_outcomes.get(k, 0),
        }
        for k in all_keys
        if before_outcomes.get(k, 0) != after_outcomes.get(k, 0)
    ]

    regression_ok = (
        after["deadlock_count"] == 0
        and after["deadlock_count"] <= before["deadlock_count"]
        and after["adversary_lock_in_count"] <= before["adversary_lock_in_count"]
        and after["bad_terminal_count"] <= before["bad_terminal_count"]
    )
    return {
        "description": description,
        "reachable_states": {"before": before["reachable_states"], "after": after["reachable_states"]},
        "terminal_paths": {"before": before["terminal_paths"], "after": after["terminal_paths"]},
        "deadlock_count": {"before": before["deadlock_count"], "after": after["deadlock_count"]},
        "adversary_lock_in_count": {
            "before": before["adversary_lock_in_count"],
            "after": after["adversary_lock_in_count"],
        },
        "bad_terminal_count": {
            "before": before["bad_terminal_count"],
            "after": after["bad_terminal_count"],
        },
        "dead_transition_count": {
            "before": len(before["dead_transitions"]),
            "after": len(after["dead_transitions"]),
        },
        "outcome_deltas": outcome_deltas,
        "regression_passed": regression_ok,
    }


def _format_witness(steps: list[dict[str, str]]) -> str:
    if not steps:
        return "(initial state)"
    return " -> ".join(f"[{ACTOR_DISPLAY.get(s['actor'], s['actor'])}] {s['label']} ({s['clause']})" for s in steps)


def format_human_output(spec: dict[str, Any], result: dict[str, Any]) -> str:
    meta = spec["meta"]
    base = result["baseline"]
    lines = [
        "=" * 76,
        f"  L3 Contract FSM Verification: {meta['title']}",
        "=" * 76,
    ]
    if meta.get("perspective"):
        lines.append(f"Perspective            : {meta['perspective']}")
    if base["truncated"]:
        lines.append("WARNING: BFS state space hit --max-states limit; results are truncated.")

    lines.extend([
        f"Reachable States       : {base['reachable_states']}",
        f"Terminal Paths         : {base['terminal_paths']}",
        f"Broken-Chain Deadlocks : {base['deadlock_count']}",
        f"Rule Coverage          : {base['fired_rules']}/{base['total_rules']} fired ({len(base['dead_transitions'])} dead transitions)",
        f"Adversary Lock-In Zone : {base['adversary_lock_in_count']} states ({base['adversary_lock_in_pct']:.1f}% of reachable)",
        f"Severe Out-of-Control  : {base['bad_terminal_count']} terminal paths ({base['bad_terminal_pct']:.1f}% of terminals)",
    ])

    lines.append("\n[Terminal Outcome Distribution]")
    for row in base["outcome_distribution"]:
        tag = "[HIGH RISK] " if row["is_bad"] else "            "
        lines.append(f"  {tag}{row['label']:<48} : {row['count']:>4} ({row['pct']:5.1f}%)")

    if base["deadlocks"]:
        lines.append("\n[Broken-Chain Deadlocks (Active States With 0 Outgoing Transitions)]")
        for idx, dl in enumerate(base["deadlocks"][:10], start=1):
            lines.append(f"  #{idx} Path : {_format_witness(dl['shortest_path'])}")
            lines.append(f"      State: {json.dumps(dl['state'], ensure_ascii=False)}")

    if base["dead_transitions"]:
        lines.append("\n[Dead Transitions (0-Hit Self-Check)]")
        for dt in base["dead_transitions"]:
            lines.append(f"  - {dt['id']} ({dt['clause']}): {dt['label']}")

    if base["lock_in_entry_transitions"]:
        lines.append("\n[Top Entry Clauses Into Adversary Lock-In Zone]")
        for item in base["lock_in_entry_transitions"][:8]:
            lines.append(
                f"  - [{ACTOR_DISPLAY.get(item['actor'], item['actor'])}] {item['label']} ({item['clause']}) "
                f"[{item['edge_count']} edges]"
            )

    if base["risk_probes"]:
        lines.append("\n[Risk Probes & Shortest Concrete Witness Paths]")
        for p in base["risk_probes"]:
            lines.append(f"  - {p['label']} ({p['clause']})  [hits: {p['hit_count']}]")
            if p["shortest_path"]:
                lines.append(f"      Shortest path: {_format_witness(p['shortest_path'])}")

    if "guard_mutations" in result:
        gm = result["guard_mutations"]
        lines.extend([
            "\n" + "-" * 76,
            "  Guard Mutation Self-Check (Vacuity Detection)",
            "-" * 76,
            f"Tested Non-Skeleton Guards : {gm['tested_guards']}" + (" (truncated)" if gm["truncated"] else ""),
            f"Effective Guards           : {gm['effective_count']}",
            f"Vacuous (No-Op) Guards     : {gm['vacuous_count']}",
        ])
        if gm["vacuous_guards"]:
            lines.append("\n[Vacuous Guards (Removing Guard Changed 0 Outcomes, 0 Lock-In States, 0 Deadlocks)]")
            for vg in gm["vacuous_guards"][:15]:
                lines.append(
                    f"  - {vg['transition_id']} ({vg['clause']}, {ACTOR_DISPLAY.get(vg['actor'], vg['actor'])}) "
                    f"guard={vg['guard']} [states delta: {vg['reachable_states_delta']:+d}]"
                )

    if "patched" in result and "regression" in result:
        pat = result["patched"]
        reg = result["regression"]
        lines.extend([
            "\n" + "-" * 76,
            "  Patch Regression Verification",
            "-" * 76,
        ])
        if reg.get("description"):
            lines.append(f"Patch Summary          : {reg['description']}")
        lines.extend([
            f"Reachable States       : {reg['reachable_states']['before']} -> {reg['reachable_states']['after']}",
            f"Terminal Paths         : {reg['terminal_paths']['before']} -> {reg['terminal_paths']['after']}",
            f"Broken-Chain Deadlocks : {reg['deadlock_count']['before']} -> {reg['deadlock_count']['after']}",
            f"Adversary Lock-In Zone : {reg['adversary_lock_in_count']['before']} -> {reg['adversary_lock_in_count']['after']}",
            f"Severe Out-of-Control  : {reg['bad_terminal_count']['before']} -> {reg['bad_terminal_count']['after']}",
            f"Dead Transitions       : {len(base['dead_transitions'])} -> {len(pat['dead_transitions'])}",
            f"Regression Gate        : {'PASS' if reg['regression_passed'] else 'FAIL'}",
        ])

    lines.append("=" * 76)
    return "\n".join(lines)


def verify_spec_dict(
    spec: dict[str, Any],
    *,
    external_patch: dict[str, Any] | None = None,
    apply_inline_patch: bool = True,
    max_states: int = 50000,
    mutate_guards: bool = False,
    max_mutations: int = 200,
) -> dict[str, Any]:
    info = validate_spec(spec)
    outcome_field = info["outcome_field"]
    active_outcome = info["active_outcome"]
    valid_fields = info["valid_fields"]

    baseline = run_fsm(
        spec,
        spec["transitions"],
        outcome_field=outcome_field,
        active_outcome=active_outcome,
        max_states=max_states,
    )
    output: dict[str, Any] = {
        "meta": spec["meta"],
        "baseline": baseline,
    }

    if mutate_guards:
        output["guard_mutations"] = run_guard_mutation_analysis(
            spec,
            spec["transitions"],
            baseline,
            outcome_field=outcome_field,
            active_outcome=active_outcome,
            max_states=max_states,
            max_mutations=max_mutations,
        )

    patch_obj = external_patch if external_patch is not None else (spec.get("patch") if apply_inline_patch else None)
    if patch_obj is not None:
        patched_transitions = apply_patch(
            spec["transitions"],
            patch_obj,
            valid_fields=valid_fields,
            outcome_field=outcome_field,
            active_outcome=active_outcome,
            outcome_labels=spec["outcome_labels"],
        )
        patched_res = run_fsm(
            spec,
            patched_transitions,
            outcome_field=outcome_field,
            active_outcome=active_outcome,
            max_states=max_states,
        )
        output["patched"] = patched_res
        output["regression"] = build_patch_diff(
            baseline,
            patched_res,
            description=str(patch_obj.get("description", "")),
        )
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="L3 declarative contract FSM verifier, adversarial attractor & patch regression engine."
    )
    parser.add_argument("--spec", required=True, help="Path to declarative FSM JSON spec")
    parser.add_argument("--patch", help="Optional path to external patch JSON (overrides inline spec.patch)")
    parser.add_argument("--no-patch", action="store_true", help="Skip inline spec.patch regression run")
    parser.add_argument("--max-states", type=int, default=50000, help="BFS state exploration cap (default: 50000)")
    parser.add_argument(
        "--mutate-guards",
        action="store_true",
        help="Run single-guard removal mutation tests to detect vacuous/decorative guards",
    )
    parser.add_argument(
        "--max-mutations",
        type=int,
        default=200,
        help="Max guard mutations to run with --mutate-guards (default: 200)",
    )
    parser.add_argument(
        "--strip-for-backtranslation",
        action="store_true",
        help="Export label-stripped JSON spec for zero-context blind roundtrip verification",
    )
    parser.add_argument(
        "--output",
        help="Optional file path to write output (useful with --strip-for-backtranslation or --json)",
    )
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args(argv)

    spec_path = Path(args.spec).resolve()
    if not spec_path.is_file():
        print(f"Error: spec file not found: {spec_path}", file=sys.stderr)
        return 2

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        if args.strip_for_backtranslation:
            stripped = strip_spec_for_backtranslation(spec, include_patch=not args.no_patch and "patch" in spec)
            rendered = json.dumps(stripped, ensure_ascii=False, indent=2)
            if args.output:
                Path(args.output).resolve().write_text(rendered + "\n", encoding="utf-8")
            else:
                print(rendered)
            return 0
        ext_patch = None
        if args.patch:
            patch_path = Path(args.patch).resolve()
            if not patch_path.is_file():
                print(f"Error: patch file not found: {patch_path}", file=sys.stderr)
                return 2
            ext_patch = json.loads(patch_path.read_text(encoding="utf-8"))
        result = verify_spec_dict(
            spec,
            external_patch=ext_patch,
            apply_inline_patch=not args.no_patch,
            max_states=args.max_states,
            mutate_guards=args.mutate_guards,
            max_mutations=args.max_mutations,
        )
    except (json.JSONDecodeError, SpecValidationError) as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_human_output(spec, result)
    if args.output:
        Path(args.output).resolve().write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
