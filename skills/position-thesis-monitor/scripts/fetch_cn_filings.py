#!/usr/bin/env python3
"""Fetch official SSE/SZSE company and fund announcements incrementally."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from typing import Any, Callable
from zoneinfo import ZoneInfo


UA = "Mozilla/5.0 (compatible; position-thesis-monitor/1.1)"
SHANGHAI = ZoneInfo("Asia/Shanghai")
PAGE_SIZE = 100
MAX_PAGES = 20


def request_json(url: str, *, payload: dict[str, Any] | None = None, referer: str) -> Any:
    error: Exception | None = None
    for attempt in range(3):
        try:
            headers = {"User-Agent": UA, "Referer": referer}
            data = None
            if payload is not None:
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                headers["Content-Type"] = "application/json"
            request = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(request, timeout=15) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            error = exc
            if attempt < 2:
                time.sleep(0.6 * (2**attempt))
    raise RuntimeError(f"request failed after 3 attempts: {error}")


def normalize_ticker(value: str) -> tuple[str, str, str]:
    raw = value.strip().upper()
    if "." not in raw:
        raise ValueError(f"ticker must include .SH or .SZ: {value!r}")
    code, market = raw.split(".", 1)
    if market not in {"SH", "SZ"} or len(code) != 6 or not code.isdigit():
        raise ValueError(f"unsupported A-share ticker: {value!r}")
    return f"{code}.{market}", code, market


def infer_security_kind(code: str, market: str) -> str:
    """Distinguish listed funds from companies for the supported A-share universe."""
    if market == "SH" and code.startswith("5"):
        return "fund"
    if market == "SZ" and code[:2] in {"15", "16", "18"}:
        return "fund"
    return "company"


def parse_security_kind_overrides(values: list[str]) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise ValueError("--security-kind must use TICKER=company|fund")
        ticker_raw, kind = value.rsplit("=", 1)
        ticker, _, _ = normalize_ticker(ticker_raw)
        if kind not in {"company", "fund"}:
            raise ValueError("--security-kind must be company or fund")
        overrides[ticker] = kind
    return overrides


def identity(provider: str, source_id: str, url: str, published_at: str) -> str:
    raw = "|".join((provider, source_id, url, published_at)).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _page_count(payload: dict[str, Any]) -> int:
    try:
        return max(1, int(payload.get("pageHelp", {}).get("pageCount") or 1))
    except (TypeError, ValueError):
        return 1


def _sse_pages(
    endpoint: str,
    params: dict[str, Any],
    *,
    referer: str,
) -> tuple[list[dict[str, Any]], str]:
    rows: list[dict[str, Any]] = []
    first_url = ""
    for page_no in range(1, MAX_PAGES + 1):
        page_params = {
            **params,
            "pageHelp.pageSize": str(PAGE_SIZE),
            "pageHelp.pageNo": str(page_no),
            "pageHelp.beginPage": str(page_no),
            "pageHelp.cacheSize": "1",
            "pageHelp.endPage": str(page_no),
        }
        url = endpoint + "?" + urllib.parse.urlencode(page_params)
        first_url = first_url or url
        response = request_json(url, referer=referer)
        if not isinstance(response, dict) or not ({"result", "pageHelp"} & response.keys()):
            raise RuntimeError("unexpected SSE response shape; watermark must not advance")
        page_rows = response.get("result") or response.get("pageHelp", {}).get("data") or []
        if not isinstance(page_rows, list):
            raise RuntimeError("unexpected SSE result rows; watermark must not advance")
        rows.extend(page_rows)
        if page_no >= _page_count(response):
            return rows, first_url
    raise RuntimeError(f"SSE result exceeds {MAX_PAGES} pages; shorten the watermark lookback window")


def _sse_event(
    ticker: str,
    row: dict[str, Any],
    *,
    security_kind: str,
) -> dict[str, Any]:
    source_url = urllib.parse.urljoin("https://www.sse.com.cn", row["URL"])
    published = row.get("ADDDATE") or f"{row['SSEDATE']} 00:00:00"
    source_id = row["URL"].rsplit("/", 1)[-1]
    event = {
        "ticker": ticker,
        "provider": "sse",
        "security_kind": security_kind,
        "source_family": "official_fund_disclosure" if security_kind == "fund" else "official_disclosure",
        "source_event_id": source_id,
        "event_identity": identity("sse", source_id, source_url, published),
        "title": row["TITLE"],
        "published_at": published,
        "url": source_url,
    }
    if security_kind == "fund":
        event["announcement_category"] = row.get("ORG_BULLETIN_TYPE_DESC") or row.get("BULLETIN_TYPE_DESC")
        event["fund_expansion_abbr"] = row.get("FUND_EXPANSION_ABBR")
    return event


def fetch_sse_company(
    ticker: str, code: str, start: date, end: date
) -> tuple[list[dict[str, Any]], str, str]:
    params = {
        "isPagination": "true",
        "productId": code,
        "keyWord": "",
        "securityType": "0101,120100,020100,020200,120200",
        "reportType2": "",
        "reportType": "ALL",
        "beginDate": start.isoformat(),
        "endDate": end.isoformat(),
    }
    endpoint = "https://query.sse.com.cn/security/stock/queryCompanyBulletin.do"
    rows, query_url = _sse_pages(
        endpoint,
        params,
        referer="https://www.sse.com.cn/disclosure/listedinfo/announcement/",
    )
    return [_sse_event(ticker, row, security_kind="company") for row in rows], query_url, "company_bulletins"


def fetch_sse_fund(
    ticker: str, code: str, start: date, end: date
) -> tuple[list[dict[str, Any]], str, str]:
    params = {
        "isPagination": "true",
        "type": "inParams",
        "sqlId": "COMMON_PL_JJXX_JJGG_NEW_L",
        "TITLE": "",
        "SECURITY_CODE": code,
        "BULLETIN_TYPE": "",
        "OTHER_TYPE": "",
        "START_DATE": start.isoformat(),
        "END_DATE": end.isoformat(),
        "DATE_DESC": "1",
        "DATE_ASC": "",
        "CODE_DESC": "",
        "CODE_ASC": "",
    }
    endpoint = "https://query.sse.com.cn/commonQuery.do"
    rows, query_url = _sse_pages(
        endpoint,
        params,
        referer="https://www.sse.com.cn/disclosure/fund/announcement/",
    )
    return [_sse_event(ticker, row, security_kind="fund") for row in rows], query_url, "fund_announcements"


def _szse_event(
    ticker: str,
    row: dict[str, Any],
    *,
    security_kind: str,
) -> dict[str, Any]:
    source_url = urllib.parse.urljoin("https://disc.static.szse.cn", row["attachPath"])
    source_id_raw = row.get("annId")
    if source_id_raw is None:
        source_id_raw = row["id"]
    source_id = str(source_id_raw)
    published = row["publishTime"]
    event = {
        "ticker": ticker,
        "provider": "szse",
        "security_kind": security_kind,
        "source_family": "official_fund_disclosure" if security_kind == "fund" else "official_disclosure",
        "source_event_id": source_id,
        "event_identity": identity("szse", source_id, source_url, published),
        "title": row["title"],
        "published_at": published,
        "url": source_url,
    }
    if security_kind == "fund":
        event["fund_name"] = (row.get("secName") or [None])[0]
    return event


def _fetch_szse(
    ticker: str,
    code: str,
    start: date,
    end: date,
    *,
    security_kind: str,
) -> tuple[list[dict[str, Any]], str, str]:
    url = "https://www.szse.cn/api/disc/announcement/annList"
    channel = "fundinfoNotice_disc" if security_kind == "fund" else "listedNotice_disc"
    referer = (
        "https://www.szse.cn/disclosure/fund/notice/index.html"
        if security_kind == "fund"
        else "https://www.szse.cn/disclosure/listed/notice/index.html"
    )
    events: list[dict[str, Any]] = []
    for page_no in range(1, MAX_PAGES + 1):
        payload = {
            "stock": [code],
            "channelCode": [channel],
            "pageSize": PAGE_SIZE,
            "pageNum": page_no,
            "seDate": [start.isoformat(), end.isoformat()],
        }
        response = request_json(url, payload=payload, referer=referer)
        if not isinstance(response, dict) or not {"announceCount", "data"}.issubset(response):
            raise RuntimeError("unexpected SZSE response shape; watermark must not advance")
        rows = response.get("data") or []
        if not isinstance(rows, list):
            raise RuntimeError("unexpected SZSE result rows; watermark must not advance")
        events.extend(_szse_event(ticker, row, security_kind=security_kind) for row in rows)
        try:
            total = int(response.get("announceCount") or 0)
        except (TypeError, ValueError):
            total = 0
        if not rows or (total > 0 and len(events) >= total) or (total == 0 and len(rows) < PAGE_SIZE):
            return events, url, channel
    raise RuntimeError(f"SZSE result exceeds {MAX_PAGES} pages; shorten the watermark lookback window")


def fetch_szse_company(
    ticker: str, code: str, start: date, end: date
) -> tuple[list[dict[str, Any]], str, str]:
    return _fetch_szse(ticker, code, start, end, security_kind="company")


def fetch_szse_fund(
    ticker: str, code: str, start: date, end: date
) -> tuple[list[dict[str, Any]], str, str]:
    return _fetch_szse(ticker, code, start, end, security_kind="fund")


def deduplicate_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep one source event per monitored ticker, even for omnibus fund notices."""
    unique = {(event["ticker"], event["event_identity"]): event for event in events}
    return sorted(unique.values(), key=lambda item: (item["published_at"], item["ticker"]))


ROUTES: dict[
    tuple[str, str],
    Callable[[str, str, date, date], tuple[list[dict[str, Any]], str, str]],
] = {
    ("SH", "company"): fetch_sse_company,
    ("SH", "fund"): fetch_sse_fund,
    ("SZ", "company"): fetch_szse_company,
    ("SZ", "fund"): fetch_szse_fund,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tickers", nargs="+", help="e.g. 601166.SH 300442.SZ 588710.SH 159558.SZ")
    parser.add_argument("--since", help="successful cursor date, YYYY-MM-DD")
    parser.add_argument("--until", help="inclusive end date, YYYY-MM-DD")
    parser.add_argument("--lookback-days", type=int, default=7)
    parser.add_argument(
        "--security-kind",
        action="append",
        default=[],
        metavar="TICKER=KIND",
        help="override auto classification with company or fund; repeatable",
    )
    args = parser.parse_args()

    try:
        overrides = parse_security_kind_overrides(args.security_kind)
        end = date.fromisoformat(args.until) if args.until else datetime.now(SHANGHAI).date()
        cursor = date.fromisoformat(args.since) if args.since else end - timedelta(days=args.lookback_days)
        if cursor > end:
            raise ValueError("--since cannot be after --until")
    except ValueError as exc:
        parser.error(str(exc))
    start = cursor - timedelta(days=2)
    sources = []
    events = []
    for value in args.tickers:
        ticker, code, market = normalize_ticker(value)
        security_kind = overrides.get(ticker) or infer_security_kind(code, market)
        try:
            found, source_url, channel = ROUTES[(market, security_kind)](ticker, code, start, end)
            events.extend(found)
            sources.append(
                {
                    "ticker": ticker,
                    "provider": "sse" if market == "SH" else "szse",
                    "security_kind": security_kind,
                    "channel": channel,
                    "status": "ready",
                    "cursor_before": cursor.isoformat(),
                    "cursor_after": end.isoformat(),
                    "source_url": source_url,
                    "event_count": len(found),
                }
            )
        except Exception as exc:
            sources.append(
                {
                    "ticker": ticker,
                    "provider": "sse" if market == "SH" else "szse",
                    "security_kind": security_kind,
                    "status": "degraded",
                    "cursor_before": cursor.isoformat(),
                    "cursor_after": cursor.isoformat(),
                    "error": str(exc),
                }
            )
    print(
        json.dumps(
            {
                "schema_version": 1,
                "window": {"start": start.isoformat(), "end": end.isoformat()},
                "sources": sources,
                "events": deduplicate_events(events),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all(source["status"] == "ready" for source in sources) else 2


if __name__ == "__main__":
    raise SystemExit(main())
