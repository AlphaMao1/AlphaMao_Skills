#!/usr/bin/env python3
"""Classify filing risk events and screen periodic financial changes without a black-box score."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1}
EXCLUDED_FINANCIAL_PROFILES = {"bank", "broker", "insurer", "reit", "fund"}


CN_RULES = [
    (
        "listing_survival",
        "delisting_or_bankruptcy",
        "critical",
        ("终止上市", "退市决定", "破产清算", "法院受理重整", "被实施退市风险警示"),
        (),
    ),
    (
        "reporting_integrity",
        "non_reliance_or_adverse_audit",
        "critical",
        ("无法表示意见", "否定意见", "财务报告不真实", "虚假记载"),
        (),
    ),
    (
        "regulatory_enforcement",
        "formal_investigation",
        "high",
        ("立案调查", "立案告知", "行政处罚决定", "重大违法强制退市"),
        (),
    ),
    (
        "reporting_integrity",
        "accounting_correction_or_audit_issue",
        "high",
        ("会计差错更正", "保留意见", "审计机构辞任", "会计师事务所辞任"),
        (),
    ),
    (
        "debt_liquidity",
        "default_or_restructuring",
        "high",
        ("债务逾期", "未能清偿到期债务", "预重整", "债务违约", "流动性风险"),
        (),
    ),
    (
        "related_party_governance",
        "fund_occupation_or_illegal_guarantee",
        "high",
        ("资金占用", "违规担保", "非经营性占用"),
        (),
    ),
    (
        "ownership_control",
        "freeze_auction_or_control_change",
        "high",
        ("司法冻结", "轮候冻结", "司法拍卖", "控制权变更", "实际控制人变更"),
        (),
    ),
    (
        "litigation_guarantee",
        "material_litigation_or_guarantee",
        "high",
        ("重大诉讼", "重大仲裁", "重大担保"),
        (),
    ),
    (
        "operational_continuity",
        "material_operational_disruption",
        "high",
        ("停产", "停业", "主要银行账户被冻结", "核心资产被查封"),
        (),
    ),
    (
        "reporting_integrity",
        "forecast_revision_or_inquiry",
        "medium",
        ("业绩预告修正", "问询函", "监管函", "关注函", "内部控制审计报告"),
        (),
    ),
    (
        "ownership_control",
        "pledge_or_holder_reduction",
        "medium",
        ("股份质押", "减持计划", "权益变动报告书"),
        ("增持计划", "不减持"),
    ),
    (
        "financing_dilution",
        "potential_dilution",
        "medium",
        ("向特定对象发行", "非公开发行", "配股", "可转换公司债券", "限售股上市流通"),
        ("终止", "不向下修正", "回购注销"),
    ),
]


US_ITEM_RULES = {
    "1.03": ("listing_survival", "bankruptcy_or_receivership", "critical"),
    "2.04": ("debt_liquidity", "accelerated_financial_obligation", "high"),
    "2.05": ("operational_continuity", "exit_or_disposal_costs", "medium"),
    "2.06": ("reporting_integrity", "material_impairment", "high"),
    "3.01": ("listing_survival", "delisting_notice", "critical"),
    "3.02": ("financing_dilution", "unregistered_equity_sale", "high"),
    "3.03": ("ownership_control", "material_rights_modification", "high"),
    "4.01": ("auditor", "auditor_change", "high"),
    "4.02": ("reporting_integrity", "non_reliance_on_financials", "critical"),
    "5.01": ("ownership_control", "change_in_control", "high"),
    "5.02": ("ownership_control", "director_or_officer_change", "medium"),
}


US_FORM_RULES = {
    "NT 10-K": ("reporting_integrity", "late_annual_report", "high"),
    "NT 10-Q": ("reporting_integrity", "late_quarterly_report", "high"),
    "SC 13E3": ("ownership_control", "going_private_transaction", "high"),
    "S-1": ("financing_dilution", "potential_securities_offering", "medium"),
    "S-1/A": ("financing_dilution", "potential_securities_offering", "medium"),
    "S-3": ("financing_dilution", "potential_securities_offering", "medium"),
    "S-3/A": ("financing_dilution", "potential_securities_offering", "medium"),
    "424B2": ("financing_dilution", "securities_offering_terms", "medium"),
    "424B3": ("financing_dilution", "securities_offering_terms", "medium"),
    "424B5": ("financing_dilution", "securities_offering_terms", "medium"),
    "SC 13D": ("ownership_control", "beneficial_owner_change", "medium"),
    "SC 13D/A": ("ownership_control", "beneficial_owner_change", "medium"),
    "4": ("ownership_control", "insider_transaction_requires_direction_check", "medium"),
    "144": ("financing_dilution", "proposed_security_sale", "medium"),
}


PERIODIC_FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F", "40-F/A"}


def _normalized_text(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).casefold()


def _flag(category: str, signal: str, severity: str, basis: str, reason: str) -> dict[str, Any]:
    policy = "hard_review" if severity in {"critical", "high"} else "candidate"
    return {
        "category": category,
        "signal": signal,
        "severity": severity,
        "fact_basis": basis,
        "trigger_policy": policy,
        "reason": reason,
    }


def _deduplicate_flags(flags: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for flag in flags:
        key = (flag["category"], flag["signal"])
        existing = unique.get(key)
        if existing is None or SEVERITY_ORDER[flag["severity"]] > SEVERITY_ORDER[existing["severity"]]:
            unique[key] = flag
    return sorted(
        unique.values(),
        key=lambda item: (-SEVERITY_ORDER[item["severity"]], item["category"], item["signal"]),
    )


def classify_cn_event(event: dict[str, Any]) -> list[dict[str, Any]]:
    if event.get("security_kind") == "fund":
        return []
    text = _normalized_text(f"{event.get('title', '')} {event.get('announcement_category', '')}")
    flags: list[dict[str, Any]] = []
    for category, signal, severity, includes, excludes in CN_RULES:
        if any(_normalized_text(term) in text for term in includes) and not any(
            _normalized_text(term) in text for term in excludes
        ):
            flags.append(_flag(category, signal, severity, "official_title", "A-share filing title rule"))
    if any(term in text for term in ("年度报告", "半年度报告", "季度报告")) and not any(
        term in text for term in ("摘要", "提示性公告", "取消")
    ):
        flags.append(
            {
                "category": "periodic_financials",
                "signal": "financial_review_due",
                "severity": "low",
                "fact_basis": "official_title",
                "trigger_policy": "run_financial_checks",
                "reason": "new periodic report",
            }
        )
    return _deduplicate_flags(flags)


def _parse_items(value: Any) -> set[str]:
    return set(re.findall(r"\b\d+\.\d{2}\b", str(value or "")))


def classify_us_event(event: dict[str, Any]) -> list[dict[str, Any]]:
    form = str(event.get("form") or "").strip().upper()
    flags: list[dict[str, Any]] = []
    for item in sorted(_parse_items(event.get("items"))):
        rule = US_ITEM_RULES.get(item)
        if rule:
            flags.append(_flag(*rule, "sec_form_item", f"Form 8-K Item {item}"))
    if form in US_FORM_RULES:
        flags.append(_flag(*US_FORM_RULES[form], "sec_form_type", f"SEC form {form}"))
    if form in PERIODIC_FORMS:
        flags.append(
            {
                "category": "periodic_financials",
                "signal": "financial_review_due",
                "severity": "low",
                "fact_basis": "sec_form_type",
                "trigger_policy": "run_financial_checks",
                "reason": f"new SEC form {form}",
            }
        )
    return _deduplicate_flags(flags)


def classify_event(event: dict[str, Any]) -> dict[str, Any]:
    provider = str(event.get("provider") or "").strip().casefold()
    market = str(event.get("market") or "").strip().upper()
    if provider in {"sse", "szse", "bse"} or market in {"CN", "SH", "SZ", "BJ"}:
        flags = classify_cn_event(event)
        normalized_market = "CN"
    elif provider == "sec" or market == "US":
        flags = classify_us_event(event)
        normalized_market = "US"
    else:
        raise ValueError("event must identify a supported CN or US official filing source")

    severities = [flag["severity"] for flag in flags if flag["trigger_policy"] != "run_financial_checks"]
    highest = max(severities, key=SEVERITY_ORDER.get) if severities else None
    hard = [flag for flag in flags if flag["trigger_policy"] == "hard_review"]
    financial_due = any(flag["trigger_policy"] == "run_financial_checks" for flag in flags)
    required_checks: list[str] = []
    if hard:
        required_checks.extend(["read_primary_document", "forensic_event_context"])
    if financial_due:
        required_checks.extend(["financial_scope_check", "forensic_financials"])
    return {
        "market": normalized_market,
        "source_event_id": event.get("source_event_id"),
        "flags": flags,
        "highest_severity": highest,
        "recommended_trigger_type": "official_material_event" if hard else None,
        "run_financial_checks": financial_due,
        "additional_required_checks": required_checks,
        "classification_limit": "metadata_screen_only_read_primary_document_before_judgment",
    }


def _number(metrics: dict[str, Any], key: str) -> float | None:
    value = metrics.get(key)
    if isinstance(value, dict):
        value = value.get("value")
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _growth(current: float | None, prior: float | None) -> float | None:
    if current is None or prior is None or prior == 0:
        return None
    return (current - prior) / abs(prior)


def evaluate_financials(payload: dict[str, Any]) -> dict[str, Any]:
    profile = str(payload.get("industry_profile") or "industrial").strip().casefold()
    if profile in EXCLUDED_FINANCIAL_PROFILES:
        return {
            "status": "not_applicable",
            "industry_profile": profile,
            "flags": [],
            "reason": "generic corporate thresholds are invalid for this industry profile",
        }
    current = payload.get("current", {})
    prior = payload.get("prior", {})
    if not isinstance(current, dict) or not isinstance(prior, dict):
        raise ValueError("current and prior must be JSON objects")
    scope_fields = ("currency", "accounting_scope", "period_months", "accounting_standard")
    if any(current.get(field) is None or prior.get(field) is None for field in scope_fields):
        return {"status": "unknown", "flags": [], "reason": "missing_financial_scope_metadata"}
    if any(current[field] != prior[field] for field in scope_fields):
        return {"status": "unknown", "flags": [], "reason": "incomparable_financial_scope"}
    current_metrics = current.get("metrics", current)
    prior_metrics = prior.get("metrics", prior)
    if not isinstance(current_metrics, dict) or not isinstance(prior_metrics, dict):
        raise ValueError("current/prior metrics must be JSON objects")
    if not current_metrics or not prior_metrics:
        return {"status": "unknown", "flags": [], "reason": "missing_financial_fields"}
    required_metrics = ("revenue", "net_income", "operating_cash_flow")
    if any(_number(current_metrics, field) is None for field in required_metrics) or _number(prior_metrics, "revenue") is None:
        return {"status": "unknown", "flags": [], "reason": "insufficient_core_financial_fields"}

    flags: list[dict[str, Any]] = []
    revenue = _number(current_metrics, "revenue")
    prior_revenue = _number(prior_metrics, "revenue")
    net_income = _number(current_metrics, "net_income")
    operating_cash_flow = _number(current_metrics, "operating_cash_flow")
    receivables = _number(current_metrics, "receivables")
    prior_receivables = _number(prior_metrics, "receivables")
    inventory = _number(current_metrics, "inventory")
    prior_inventory = _number(prior_metrics, "inventory")
    gross_profit = _number(current_metrics, "gross_profit")
    prior_gross_profit = _number(prior_metrics, "gross_profit")
    total_assets = _number(current_metrics, "total_assets")
    total_liabilities = _number(current_metrics, "total_liabilities")
    cash = _number(current_metrics, "cash")
    short_term_debt = _number(current_metrics, "short_term_debt")

    if net_income is not None and net_income > 0 and operating_cash_flow is not None:
        cash_conversion = operating_cash_flow / net_income
        if cash_conversion <= 0:
            flags.append(_flag("reporting_integrity", "profit_without_operating_cash", "high", "derived_metric", "operating cash flow is non-positive while net income is positive"))
        elif cash_conversion < 0.5:
            flags.append(_flag("reporting_integrity", "weak_cash_conversion", "medium", "derived_metric", "operating cash flow is below half of positive net income"))

    revenue_growth = _growth(revenue, prior_revenue)
    receivable_growth = _growth(receivables, prior_receivables)
    if revenue_growth is not None and receivable_growth is not None:
        if receivable_growth > max(0.20, revenue_growth + 0.20):
            flags.append(_flag("reporting_integrity", "receivables_outgrow_revenue", "medium", "derived_metric", "receivables growth exceeds revenue growth by more than 20 percentage points"))
    inventory_growth = _growth(inventory, prior_inventory)
    if revenue_growth is not None and inventory_growth is not None:
        if inventory_growth > max(0.20, revenue_growth + 0.20):
            flags.append(_flag("reporting_integrity", "inventory_outgrow_revenue", "medium", "derived_metric", "inventory growth exceeds revenue growth by more than 20 percentage points"))

    if revenue and prior_revenue and gross_profit is not None and prior_gross_profit is not None:
        current_margin = gross_profit / revenue
        prior_margin = prior_gross_profit / prior_revenue
        if prior_margin - current_margin >= 0.05:
            flags.append(_flag("operational_continuity", "gross_margin_compression", "medium", "derived_metric", "gross margin declined by at least 5 percentage points"))

    if total_assets and total_liabilities is not None and total_assets > 0:
        if total_liabilities / total_assets >= 0.80:
            flags.append(_flag("debt_liquidity", "high_balance_sheet_leverage", "medium", "derived_metric", "liabilities are at least 80% of total assets"))
    if (
        cash is not None
        and short_term_debt is not None
        and short_term_debt > cash
        and operating_cash_flow is not None
        and operating_cash_flow < 0
    ):
        flags.append(_flag("debt_liquidity", "short_term_funding_pressure", "high", "derived_metric", "short-term debt exceeds cash while operating cash flow is negative"))

    flags = _deduplicate_flags(flags)
    return {
        "status": "screened",
        "industry_profile": profile,
        "current_period": current.get("period_end"),
        "prior_period": prior.get("period_end"),
        "flags": flags,
        "highest_severity": max((flag["severity"] for flag in flags), key=SEVERITY_ORDER.get, default=None),
        "trigger_policy": "unmapped_material_change_or_core_hypothesis_challenge" if flags else None,
        "limitations": [
            "screening_thresholds_are_not_fraud_findings",
            "compare_consistent_accounting_scope_currency_and_period_length",
            "read_notes_and_audit_opinion_before_judgment",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["event", "financial"])
    parser.add_argument("input", type=Path, help="JSON object")
    args = parser.parse_args()
    try:
        with args.input.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise ValueError("input must be a JSON object")
        result = classify_event(payload) if args.mode == "event" else evaluate_financials(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
