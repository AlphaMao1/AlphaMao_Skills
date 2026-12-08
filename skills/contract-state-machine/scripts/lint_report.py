#!/usr/bin/env python3
"""L4 Delivery Report Linter for Contract State-Machine Reviews.

Zero third-party dependencies (Python 3.10+ stdlib only).
Checks that the final human-readable markdown report:
  1. Does not leak raw internal rule IDs (R01, H1, P01), ALL_CAPS_ENUMS, or snake_case variables.
  2. Expands legal/financial acronyms (e.g., MAE, MAC, LTV, ROFR, ROFO, VAM) on or before first use,
     and avoids unexplained formal-methods jargon (e.g., bare '吸引子' / 'attractor').
  3. Does not contain mind-reading / subjective-intent phrases (e.g., 'XX以为...', 'thought they could').
  4. Includes required structural sections: path/outcome distribution overview, causal chains,
     Mermaid flow diagram, and patch regression comparison.

Exit code 0 when 0 errors; exit code 1 when errors are detected.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Acronyms and accepted plain-language expansions (Chinese or English)
ACRONYM_EXPANSIONS: dict[str, re.Pattern[str]] = {
    "MAE": re.compile(r"(?:重大不利影响|重大不利变化|Material\s+Adverse\s+Effect)", re.I),
    "MAC": re.compile(r"(?:重大不利变化|重大不利影响|Material\s+Adverse\s+Change)", re.I),
    "LTV": re.compile(r"(?:贷款价值比|质押率|Loan[- ]to[- ]Value)", re.I),
    "ROFR": re.compile(r"(?:优先购买权|优先受让权|Right\s+of\s+First\s+Refusal)", re.I),
    "ROFO": re.compile(r"(?:优先报价权|优先要约权|Right\s+of\s+First\s+Offer)", re.I),
    "VAM": re.compile(r"(?:对赌|估值调整|Valuation\s+Adjustment)", re.I),
    "SPV": re.compile(r"(?:特殊目的|壳公司|持股平台|Special\s+Purpose\s+Vehicle)", re.I),
}

JARGON_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("RAW_JARGON_ATTRACTOR", re.compile(r"(?:吸引子|\battractor\b)", re.I), "Replace formal-methods jargon ('吸引子/attractor') with plain language (e.g. '对手锁死区' / 'adversary lock-in zone')."),
    ("RAW_JARGON_PROVISO", re.compile(r"但书"), "Replace legalese '但书' with plain language (e.g. '例外条款/前置限制')."),
    ("RAW_JARGON_BFS", re.compile(r"\bBFS\b"), "Replace algorithm acronym 'BFS' with plain language (e.g. '全路径遍历' / 'exhaustive traversal')."),
]

MIND_READING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ZH_MIND_READING", re.compile(r"(?:误以为|自以为|原以为|以为只要|以为[^，。；\n]{0,16}(?:退路|可以|能够|安全|免责|走人|逃生)|幻想[^，。；\n]{0,12}|心里认为|主观上认为|暗自盘算)")),
    ("ZH_SUBJ_ASSUME", re.compile(r"(?:买方|卖方|甲方|乙方|投资方|融资方|创始人|实控人|股东|对方|我方|当事人)\s*以为")),
    ("EN_MIND_READING", re.compile(r"\b(?:assumed|thought|believed|hoped|expected)\s+(?:that\s+)?(?:they|he|she|it|the\s+buyer|the\s+seller|buyer|seller)\s+(?:could|would|had)\b", re.I)),
]

FILE_EXT_RE = re.compile(r"\.(?:py|json|md|txt|docx|html|htm|csv|sh|ps1|yaml|yml|pdf)$", re.I)


def _strip_markdown_link_targets(line: str) -> str:
    """Keep link display text, remove (url/path) targets so filenames in URLs are not flagged."""
    return re.sub(r"(\[[^\]]*\])\([^)]*\)", r"\1", line)


def _extract_mermaid_labels(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Extract human-visible node/edge label text from Mermaid lines, skipping node IDs."""
    labels: list[tuple[int, str]] = []
    for lineno, line in lines:
        for m in re.finditer(r'"([^"]+)"|\|([^|]+)\|', line):
            text = m.group(1) or m.group(2) or ""
            if text.strip():
                labels.append((lineno, text))
    return labels


def lint_report_text(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    prose_lines: list[tuple[int, str]] = []
    mermaid_lines: list[tuple[int, str]] = []
    has_mermaid = False

    in_fence = False
    fence_lang = ""
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_fence:
                in_fence = True
                fence_lang = stripped[3:].strip().lower()
                if fence_lang == "mermaid":
                    has_mermaid = True
            else:
                in_fence = False
                fence_lang = ""
            continue
        if in_fence:
            if fence_lang == "mermaid":
                mermaid_lines.append((lineno, line))
        else:
            prose_lines.append((lineno, line))

    # 1. Check raw rule IDs, ALL_CAPS_SNAKE_CASE enums, and lower_snake_case variables
    scan_targets = [(ln, _strip_markdown_link_targets(txt), "prose") for ln, txt in prose_lines]
    scan_targets.extend((ln, txt, "mermaid_label") for ln, txt in _extract_mermaid_labels(mermaid_lines))

    rule_id_re = re.compile(r"(?<![A-Za-z0-9_/\-.])(?:R\d{2,3}|H\d{1,2}|T\d{2,3}|P\d{2,3})(?![A-Za-z0-9_])")
    upper_enum_re = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")
    lower_snake_re = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b(?:\.[a-z0-9]+)?")

    for lineno, line, zone in scan_targets:
        # Remove plain URLs before token checks
        cleaned = re.sub(r"https?://\S+", "", line)

        for m in rule_id_re.finditer(cleaned):
            tok = m.group(0)
            # Allow HTTP/heading references only if clearly not a rule ID; flag R01/H1/H01/P01/T01
            errors.append({
                "code": "LEAKED_RULE_ID",
                "line": lineno,
                "zone": zone,
                "token": tok,
                "message": f"Raw internal rule/hypothesis ID {tok!r} leaked into report; replace with plain-language description + clause number.",
            })

        for m in upper_enum_re.finditer(cleaned):
            tok = m.group(0)
            if FILE_EXT_RE.search(tok):
                continue
            errors.append({
                "code": "LEAKED_ENUM_NAME",
                "line": lineno,
                "zone": zone,
                "token": tok,
                "message": f"Raw internal enum identifier {tok!r} leaked into report; translate to plain language.",
            })

        for m in lower_snake_re.finditer(cleaned):
            tok = m.group(0)
            if FILE_EXT_RE.search(tok):
                continue
            errors.append({
                "code": "LEAKED_SNAKE_CASE",
                "line": lineno,
                "zone": zone,
                "token": tok,
                "message": f"Raw snake_case variable {tok!r} leaked into report; use plain language.",
            })

    # 2. Check unexpanded legal/financial acronyms on first mention + raw formal-methods jargon
    prose_full = "\n".join(_strip_markdown_link_targets(txt) for _, txt in prose_lines)
    for acronym, exp_re in ACRONYM_EXPANSIONS.items():
        m = re.search(rf"\b{acronym}\b", prose_full)
        if not m:
            continue
        # Check if explanation appears anywhere up to 80 chars after the first occurrence
        window = prose_full[: min(len(prose_full), m.end() + 80)]
        if not exp_re.search(window):
            lineno = prose_full[: m.start()].count("\n") + 1
            errors.append({
                "code": "UNEXPANDED_ACRONYM",
                "line": lineno,
                "zone": "prose",
                "token": acronym,
                "message": f"Acronym {acronym!r} used without a plain-language explanation on or before first mention.",
            })

    for code, pat, msg in JARGON_PATTERNS:
        for lineno, line, zone in scan_targets:
            m = pat.search(line)
            if m:
                errors.append({
                    "code": code,
                    "line": lineno,
                    "zone": zone,
                    "token": m.group(0),
                    "message": msg,
                })

    # 3. Check mind-reading / subjective intent fabrication
    for lineno, line, zone in scan_targets:
        for code, pat in MIND_READING_PATTERNS:
            m = pat.search(line)
            if m:
                errors.append({
                    "code": code,
                    "line": lineno,
                    "zone": zone,
                    "token": m.group(0),
                    "message": f"Mind-reading / subjective-intent phrasing {m.group(0)!r} detected; state only objective clause triggers and legal/economic consequences.",
                })

    # 4. Structural completeness checks
    has_dist_section = bool(
        re.search(r"(?:终局|分布|总览|可达状态|Outcome\s+Distribution|Reachable\s+States|Path\s+Overview)", prose_full, re.I)
        and re.search(r"^\|[\s:|-]+\|$", prose_full, re.M)
    )
    if not has_dist_section:
        errors.append({
            "code": "MISSING_DISTRIBUTION_OVERVIEW",
            "line": None,
            "zone": "structure",
            "token": "",
            "message": "Missing path/outcome distribution overview section with summary table.",
        })

    has_causal_chain = (
        bool(re.search(r"(?:触发情形|触发条件|Trigger)", prose_full, re.I))
        and bool(re.search(r"(?:锁死机制|条款机制|传导机制|Lock[- ]in|Mechanism)", prose_full, re.I))
        and bool(re.search(r"(?:后果|敞口|Consequence|Exposure)", prose_full, re.I))
    )
    if not has_causal_chain:
        errors.append({
            "code": "MISSING_CAUSAL_CHAINS",
            "line": None,
            "zone": "structure",
            "token": "",
            "message": "Missing plain-language causal chain structure (Trigger -> Lock-in Mechanism -> Consequence).",
        })

    if not has_mermaid:
        errors.append({
            "code": "MISSING_MERMAID_FLOW",
            "line": None,
            "zone": "structure",
            "token": "",
            "message": "Missing ```mermaid flow diagram showing lifecycle paths and lock-in red zones.",
        })

    has_before_after_table = bool(
        re.search(r"(?:改稿前|补丁前|修改前|原协议|Baseline|Before)", prose_full, re.I)
        and re.search(r"(?:改稿后|补丁后|修改后|打补丁|Patched|After)", prose_full, re.I)
        and re.search(r"^\|[\s:|-]+\|$", prose_full, re.M)
    )
    has_patch_regression = (
        bool(re.search(r"(?:补丁|改稿|修订|Patch)", prose_full, re.I))
        and bool(re.search(r"(?:回归|重跑|Regression|Before\s*[/vs-]+\s*After)", prose_full, re.I))
        and (bool(re.search(r"(?:降至|→|->)", prose_full)) or has_before_after_table)
    )
    if not has_patch_regression:
        errors.append({
            "code": "MISSING_PATCH_REGRESSION",
            "line": None,
            "zone": "structure",
            "token": "",
            "message": "Missing patch & regression verification comparison (before vs after counts).",
        })

    if not re.search(r"(?:人工|商业判断|开放式|Human\s+(?:Commercial\s+)?Judgment)", prose_full, re.I):
        warnings.append({
            "code": "MISSING_HUMAN_JUDGMENT_ZONE",
            "line": None,
            "zone": "structure",
            "token": "",
            "message": "Consider adding an explicit Human Commercial Judgment Zone separating subjective business tradeoffs from deterministic rules.",
        })

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def format_human_lint(path: Path, result: dict[str, Any]) -> str:
    status = "PASS" if result["passed"] else "FAIL"
    lines = [
        "=" * 68,
        f"  L4 Report Delivery Lint [{status}]: {path.name}",
        "=" * 68,
        f"Errors   : {result['error_count']}",
        f"Warnings : {result['warning_count']}",
    ]
    if result["errors"]:
        lines.append("\n[Errors]")
        for e in result["errors"]:
            loc = f"L{e['line']}" if e["line"] else e["zone"]
            lines.append(f"  - [{e['code']}] ({loc}) {e['message']}")
    if result["warnings"]:
        lines.append("\n[Warnings]")
        for w in result["warnings"]:
            loc = f"L{w['line']}" if w["line"] else w["zone"]
            lines.append(f"  - [{w['code']}] ({loc}) {w['message']}")
    lines.append("=" * 68)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="L4 delivery linter for contract state-machine reports.")
    parser.add_argument("--report", help="Path to markdown report file")
    parser.add_argument("positional_report", nargs="?", help="Optional positional path to markdown report file")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args(argv)

    target = args.report or args.positional_report
    if not target:
        parser.error("Provide --report <path> or a positional report path")

    path = Path(target).resolve()
    if not path.is_file():
        print(f"Error: report file not found: {path}", file=sys.stderr)
        return 2

    result = lint_report_text(path.read_text(encoding="utf-8"))
    result["report_file"] = str(path)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_human_lint(path, result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
