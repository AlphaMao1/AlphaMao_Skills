"""Bounded SEC increment -> source capture -> durable event -> source watermark."""
from datetime import timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from engine import stamp, require
from source_io import fetch
from fetch_us_filings import normalize_user_agent, resolve_ciks, fetch_company, DEFAULT_FORMS


def collect_us(engine, case_id, source_id, as_of):
    plan, _ = engine.plan(case_id, as_of)
    require(plan["mode"] == "live", "Historical replay uses frozen source snapshots, not live SEC collection")
    asset = plan["asset"]
    require(asset["market"] == "US", "SEC collector requires a US issuer")
    source = next(s for s in plan["sources"] if s["id"] == source_id)
    require(urlparse(source["url_prefix"]).hostname == "www.sec.gov", "SEC source scope required")
    ua = normalize_user_agent(__import__("os").environ.get("EDGAR_IDENTITY"))
    ticker = asset["ticker"]
    cik = asset.get("cik") or resolve_ciks([ticker], ua)[ticker]
    old = engine.db.execute("SELECT cursor FROM watermarks WHERE case_id=? AND source_id=?", (case_id, source_id)).fetchone()
    end = stamp(as_of).date()
    start = (stamp(old["cursor"]).date() if old and old["cursor"] else end - timedelta(days=7)) - timedelta(days=2)
    ids, failures = [], []
    try:
        filings, _ = fetch_company(ticker, cik, start, end, DEFAULT_FORMS, ua)
        if len(filings) > plan["budget"]["max_events"]:
            raise ValueError("Capture budget exceeded; shorten the source window")
        for filing in filings:
            available = filing.get("acceptance_datetime")
            require(available, "Filing needs an acceptance timestamp")
            require(stamp(available) <= stamp(as_of), "Future filing rejected")
            receipt = fetch(filing["url"], ["www.sec.gov"], engine.workspace / "captures")
            text = (engine.workspace / "captures" / receipt["text_file"]).read_text(encoding="utf-8")
            event = {"source_id": source_id, "source_url": filing["url"], "origin_id": "sec:" + filing["source_event_id"], "available_at": available, "title": filing["title"], "period": filing.get("report_date") or None, "text": text, "capture_path": str(engine.workspace / "captures" / (receipt["sha256"] + ".capture.json"))}
            ids.append(engine.ingest(case_id, event, as_of=as_of))
    except Exception:
        failures.append("source_capture_incomplete")
    status = "partial" if failures and ids else "failed" if failures else "success"
    engine.source_result(case_id, source_id, as_of, status=status, cursor=as_of if status == "success" else None, event_ids=ids, error=failures[0] if failures else None)
    return {"status": status, "event_ids": ids, "errors": failures}
