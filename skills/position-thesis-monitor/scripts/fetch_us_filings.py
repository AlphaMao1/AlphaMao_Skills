#!/usr/bin/env python3
"""Fetch official SEC submissions incrementally for monitored U.S. securities."""

from __future__ import annotations

import argparse
import gzip
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from typing import Any


SUBMISSIONS_ROOT = "https://data.sec.gov/submissions"
TICKER_MAP_URL = "https://www.sec.gov/files/company_tickers.json"
ARCHIVES_ROOT = "https://www.sec.gov/Archives/edgar/data"
DEFAULT_FORMS = {
    "8-K",
    "8-K/A",
    "10-K",
    "10-K/A",
    "10-Q",
    "10-Q/A",
    "20-F",
    "20-F/A",
    "40-F",
    "40-F/A",
    "6-K",
    "6-K/A",
    "NT 10-K",
    "NT 10-Q",
    "3",
    "4",
    "5",
    "144",
    "SC 13D",
    "SC 13D/A",
    "SC 13G",
    "SC 13G/A",
    "SC 13E3",
    "S-1",
    "S-1/A",
    "S-3",
    "S-3/A",
    "424B2",
    "424B3",
    "424B5",
    "DEF 14A",
}


def normalize_user_agent(value: str | None) -> str:
    user_agent = (value or os.getenv("SEC_USER_AGENT") or "").strip()
    if not user_agent or "@" not in user_agent:
        raise ValueError(
            "SEC access requires --user-agent or SEC_USER_AGENT with an organization and contact email"
        )
    return user_agent


def request_json(url: str, user_agent: str) -> Any:
    error: Exception | None = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": user_agent,
                    "Accept-Encoding": "gzip, deflate",
                    "Accept": "application/json",
                },
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                body = response.read()
                if response.headers.get("Content-Encoding", "").casefold() == "gzip":
                    body = gzip.decompress(body)
                return json.loads(body.decode("utf-8"))
        except Exception as exc:
            error = exc
            if attempt < 2:
                time.sleep(0.7 * (2**attempt))
    raise RuntimeError(f"SEC request failed after 3 attempts: {error}")


def normalize_ticker(value: str) -> str:
    ticker = value.strip().upper()
    if not ticker or any(character.isspace() for character in ticker):
        raise ValueError(f"invalid U.S. ticker: {value!r}")
    return ticker


def normalize_cik(value: str | int) -> str:
    raw = str(value).strip()
    if raw.upper().startswith("CIK"):
        raw = raw[3:]
    if not raw.isdigit() or len(raw) > 10:
        raise ValueError(f"invalid CIK: {value!r}")
    return raw.zfill(10)


def resolve_ciks(tickers: list[str], user_agent: str) -> dict[str, str]:
    payload = request_json(TICKER_MAP_URL, user_agent)
    if not isinstance(payload, dict):
        raise RuntimeError("unexpected SEC ticker map response; watermark must not advance")
    mapping: dict[str, str] = {}
    wanted = {normalize_ticker(ticker) for ticker in tickers}
    for row in payload.values():
        if not isinstance(row, dict):
            continue
        ticker = str(row.get("ticker") or "").upper()
        if ticker in wanted and row.get("cik_str") is not None:
            mapping[ticker] = normalize_cik(row["cik_str"])
    missing = sorted(wanted - mapping.keys())
    if missing:
        raise ValueError(f"ticker not found in SEC company map: {', '.join(missing)}")
    return mapping


def _rows_from_columns(columns: dict[str, Any]) -> list[dict[str, Any]]:
    accessions = columns.get("accessionNumber")
    if not isinstance(accessions, list):
        raise RuntimeError("unexpected SEC submissions shape; watermark must not advance")
    rows: list[dict[str, Any]] = []
    for index in range(len(accessions)):
        row: dict[str, Any] = {}
        for key, values in columns.items():
            if isinstance(values, list):
                row[key] = values[index] if index < len(values) else None
        rows.append(row)
    return rows


def _filing_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    filings = payload.get("filings")
    if isinstance(filings, dict) and isinstance(filings.get("recent"), dict):
        return _rows_from_columns(filings["recent"])
    if isinstance(payload.get("accessionNumber"), list):
        return _rows_from_columns(payload)
    raise RuntimeError("unexpected SEC submissions response; watermark must not advance")


def _parse_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def _archive_url(cik: str, accession: str, primary_document: str) -> str:
    cik_number = str(int(cik))
    accession_dir = accession.replace("-", "")
    quoted = urllib.parse.quote(primary_document or "", safe="._-")
    if quoted:
        return f"{ARCHIVES_ROOT}/{cik_number}/{accession_dir}/{quoted}"
    return f"{ARCHIVES_ROOT}/{cik_number}/{accession_dir}/"


def normalize_event(ticker: str, cik: str, row: dict[str, Any]) -> dict[str, Any]:
    accession = str(row.get("accessionNumber") or "").strip()
    if not accession:
        raise RuntimeError("SEC filing missing accession number; watermark must not advance")
    form = str(row.get("form") or "").strip().upper()
    primary_document = str(row.get("primaryDocument") or "").strip()
    accepted = str(row.get("acceptanceDateTime") or "").strip()
    filed = str(row.get("filingDate") or "").strip()
    return {
        "ticker": ticker,
        "cik": cik,
        "provider": "sec",
        "security_kind": "company",
        "source_family": "official_disclosure",
        "source_event_id": accession,
        "event_identity": f"sec:{accession}",
        "title": str(row.get("primaryDocDescription") or form or primary_document),
        "form": form,
        "items": str(row.get("items") or ""),
        "filing_date": filed,
        "published_at": accepted or filed,
        "report_date": str(row.get("reportDate") or ""),
        "acceptance_datetime": accepted,
        "primary_document": primary_document,
        "is_xbrl": bool(row.get("isXBRL")),
        "is_inline_xbrl": bool(row.get("isInlineXBRL")),
        "url": _archive_url(cik, accession, primary_document),
    }


def fetch_company(
    ticker: str,
    cik: str,
    start: date,
    end: date,
    forms: set[str],
    user_agent: str,
) -> tuple[list[dict[str, Any]], str]:
    url = f"{SUBMISSIONS_ROOT}/CIK{cik}.json"
    payload = request_json(url, user_agent)
    if not isinstance(payload, dict):
        raise RuntimeError("unexpected SEC company submissions response; watermark must not advance")
    rows = _filing_rows(payload)

    recent_dates = [_parse_date(row.get("filingDate")) for row in rows]
    recent_dates = [item for item in recent_dates if item is not None]
    files = payload.get("filings", {}).get("files", []) if isinstance(payload.get("filings"), dict) else []
    if recent_dates and start < min(recent_dates) and isinstance(files, list):
        for file_meta in files:
            if not isinstance(file_meta, dict) or not file_meta.get("name"):
                continue
            file_from = _parse_date(file_meta.get("filingFrom"))
            file_to = _parse_date(file_meta.get("filingTo"))
            if file_from and file_to and (file_to < start or file_from > end):
                continue
            older = request_json(f"{SUBMISSIONS_ROOT}/{file_meta['name']}", user_agent)
            if not isinstance(older, dict):
                raise RuntimeError("unexpected SEC historical submissions response; watermark must not advance")
            rows.extend(_filing_rows(older))

    events: list[dict[str, Any]] = []
    for row in rows:
        filing_date = _parse_date(row.get("filingDate"))
        form = str(row.get("form") or "").strip().upper()
        if filing_date is None or filing_date < start or filing_date > end or form not in forms:
            continue
        events.append(normalize_event(ticker, cik, row))
    unique = {event["source_event_id"]: event for event in events}
    return sorted(unique.values(), key=lambda item: (item["published_at"], item["source_event_id"])), url


def parse_cik_overrides(values: list[str]) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise ValueError("--cik must use TICKER=CIK")
        ticker, cik = value.rsplit("=", 1)
        overrides[normalize_ticker(ticker)] = normalize_cik(cik)
    return overrides


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tickers", nargs="+", help="e.g. NVDA AAPL")
    parser.add_argument("--since", help="successful cursor date, YYYY-MM-DD")
    parser.add_argument("--until", help="inclusive end date, YYYY-MM-DD")
    parser.add_argument("--lookback-days", type=int, default=7)
    parser.add_argument("--user-agent", help="SEC-compliant organization and contact email")
    parser.add_argument("--cik", action="append", default=[], metavar="TICKER=CIK")
    parser.add_argument("--form", action="append", default=[], help="form to retain; repeatable")
    args = parser.parse_args()

    try:
        user_agent = normalize_user_agent(args.user_agent)
        tickers = [normalize_ticker(value) for value in args.tickers]
        overrides = parse_cik_overrides(args.cik)
        end = date.fromisoformat(args.until) if args.until else datetime.now(timezone.utc).date()
        cursor = date.fromisoformat(args.since) if args.since else end - timedelta(days=args.lookback_days)
        if cursor > end:
            raise ValueError("--since cannot be after --until")
        forms = {value.strip().upper() for value in args.form if value.strip()} or DEFAULT_FORMS
        unresolved = [ticker for ticker in tickers if ticker not in overrides]
        ciks = {**overrides, **resolve_ciks(unresolved, user_agent)}
    except ValueError as exc:
        parser.error(str(exc))

    start = cursor - timedelta(days=2)
    sources: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for ticker in tickers:
        cik = ciks[ticker]
        try:
            found, source_url = fetch_company(ticker, cik, start, end, forms, user_agent)
            events.extend(found)
            sources.append(
                {
                    "ticker": ticker,
                    "provider": "sec",
                    "cik": cik,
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
                    "provider": "sec",
                    "cik": cik,
                    "status": "degraded",
                    "cursor_before": cursor.isoformat(),
                    "cursor_after": cursor.isoformat(),
                    "error": str(exc),
                }
            )
    unique = {(event["ticker"], event["source_event_id"]): event for event in events}
    print(
        json.dumps(
            {
                "schema_version": 1,
                "window": {"start": start.isoformat(), "end": end.isoformat()},
                "sources": sources,
                "events": sorted(unique.values(), key=lambda item: (item["published_at"], item["ticker"])),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all(source["status"] == "ready" for source in sources) else 2


if __name__ == "__main__":
    raise SystemExit(main())
