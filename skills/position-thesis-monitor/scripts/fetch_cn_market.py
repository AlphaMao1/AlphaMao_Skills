#!/usr/bin/env python3
"""Fetch and cross-check completed A-share daily observations.

Uses public Tencent and Eastmoney endpoints without credentials. The output is
JSON shaped for position-thesis-monitor observations. A numeric action may use
the observation only when ``status`` is ``ready``.
"""

from __future__ import annotations

import argparse
import json
import math
import time
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo


UA = "Mozilla/5.0 (compatible; position-thesis-monitor/1.1)"
SHANGHAI = ZoneInfo("Asia/Shanghai")


def get_bytes(url: str, *, attempts: int = 3, timeout: int = 15) -> bytes:
    error: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": url})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except Exception as exc:  # network failures are reported as degraded data
            error = exc
            if attempt + 1 < attempts:
                time.sleep(0.6 * (2**attempt))
    raise RuntimeError(f"request failed after {attempts} attempts: {error}")


def normalize_ticker(value: str) -> dict[str, str]:
    raw = value.strip().upper()
    if "." in raw:
        code, market = raw.split(".", 1)
    else:
        code = raw
        market = "SH" if code.startswith(("5", "6", "9")) else "SZ"
    if market not in {"SH", "SZ"} or len(code) != 6 or not code.isdigit():
        raise ValueError(f"unsupported A-share ticker: {value!r}")
    return {
        "ticker": f"{code}.{market}",
        "code": code,
        "market": market,
        "security_kind": infer_security_kind(code, market),
        "tencent": f"{market.lower()}{code}",
        "eastmoney": f"{1 if market == 'SH' else 0}.{code}",
    }


def infer_security_kind(code: str, market: str) -> str:
    if market == "SH" and code.startswith("5"):
        return "fund"
    if market == "SZ" and code[:2] in {"15", "16", "18"}:
        return "fund"
    return "company"


def _number(value: Any) -> float | None:
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def fetch_tencent(info: dict[str, str], history: int) -> dict[str, Any]:
    url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?" + urllib.parse.urlencode(
        {"param": f"{info['tencent']},day,,,{history},qfq"}
    )
    payload = json.loads(get_bytes(url).decode("utf-8"))
    node = payload["data"][info["tencent"]]
    rows = node.get("qfqday") or node.get("day") or []
    quote = node.get("qt", {}).get(info["tencent"], [])
    if not rows or len(quote) < 53:
        raise ValueError("Tencent response lacks quote/history fields")
    series = [
        {
            "date": row[0],
            "open": _number(row[1]),
            "close": _number(row[2]),
            "high": _number(row[3]),
            "low": _number(row[4]),
            "volume": _number(row[5]),
        }
        for row in rows
    ]
    return {
        "provider": "tencent",
        "source_url": url,
        "name": quote[1],
        "timestamp": datetime.strptime(quote[30], "%Y%m%d%H%M%S").replace(tzinfo=SHANGHAI),
        "close": _number(quote[3]),
        "previous_close": _number(quote[4]),
        "open": _number(quote[5]),
        "high": _number(quote[33]),
        "low": _number(quote[34]),
        "volume": _number(quote[36]),
        "amount": (_number(quote[37]) or 0) * 10_000,
        "turnover_pct": _number(quote[38]),
        "pe_dynamic": _number(quote[52]),
        "pb": _number(quote[46]),
        "total_market_cap": (_number(quote[44]) or 0) * 100_000_000,
        "history_adjustment": "qfq" if "qfqday" in node else "none",
        "history": series,
    }


def fetch_eastmoney(info: dict[str, str], history: int) -> dict[str, Any]:
    params = {
        "secid": info["eastmoney"],
        "klt": "101",
        "fqt": "1",
        "lmt": str(history),
        "end": "20500101",
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
    }
    errors: list[str] = []
    node: dict[str, Any] | None = None
    url = ""
    # Eastmoney serves the same public K-line payload through more than one
    # official edge hostname.  The primary host can intermittently return 502
    # from cloud networks while the gray-delay edge remains healthy.  Keep the
    # provider family unchanged and accept a fallback only when it returns the
    # full daily series used by the existing cross-check.
    for host in ("push2his.eastmoney.com", "push2graydelay.eastmoney.com"):
        candidate = f"https://{host}/api/qt/stock/kline/get?" + urllib.parse.urlencode(params)
        try:
            payload = json.loads(get_bytes(candidate).decode("utf-8"))
            candidate_node = payload.get("data")
            if candidate_node and candidate_node.get("klines"):
                url = candidate
                node = candidate_node
                break
            errors.append(f"{host}: response lacks daily history")
        except Exception as exc:
            errors.append(f"{host}: {exc}")
    if node is None:
        raise RuntimeError("Eastmoney daily history unavailable; " + "; ".join(errors))
    series = []
    for line in node["klines"]:
        row = line.split(",")
        series.append(
            {
                "date": row[0],
                "open": _number(row[1]),
                "close": _number(row[2]),
                "high": _number(row[3]),
                "low": _number(row[4]),
                "volume": _number(row[5]),
                "amount": _number(row[6]),
                "turnover_pct": _number(row[10]),
            }
        )
    return {
        "provider": "eastmoney",
        "source_url": url,
        "name": node.get("name"),
        "history_adjustment": "qfq",
        "history": series,
    }


def _ma(values: list[float], window: int) -> float | None:
    return sum(values[-window:]) / window if len(values) >= window else None


def _return(series: list[dict[str, Any]], sessions: int) -> float | None:
    closes = [row["close"] for row in series if row.get("close") is not None]
    if len(closes) <= sessions or not closes[-sessions - 1]:
        return None
    return closes[-1] / closes[-sessions - 1] - 1


def observe(ticker: str, *, history: int, benchmark: dict[str, Any] | None = None) -> dict[str, Any]:
    info = normalize_ticker(ticker)
    errors: dict[str, str] = {}
    providers: dict[str, dict[str, Any]] = {}
    for name, fetcher in (("tencent", fetch_tencent), ("eastmoney", fetch_eastmoney)):
        try:
            providers[name] = fetcher(info, history)
        except Exception as exc:
            errors[name] = str(exc)

    result: dict[str, Any] = {
        "ticker": info["ticker"],
        "security_kind": info["security_kind"],
        "currency": "CNY",
        "retrieved_at": datetime.now(SHANGHAI).isoformat(),
        "providers": sorted(providers),
        "errors": errors,
        "source_urls": [item["source_url"] for item in providers.values()],
    }
    if len(providers) < 2:
        result.update(status="degraded", reason="two independent close sources are required")
        return result

    tq, em = providers["tencent"], providers["eastmoney"]
    t_last, e_last = tq["history"][-1], em["history"][-1]
    close_a, close_b = tq["close"], e_last["close"]
    same_date = t_last["date"] == e_last["date"] == tq["timestamp"].date().isoformat()
    tolerance = max(0.01, (close_a or 0) * 0.001)
    close_match = close_a is not None and close_b is not None and abs(close_a - close_b) <= tolerance
    if not same_date or not close_match:
        result.update(
            status="unknown",
            reason="provider trading dates or closes do not match",
            cross_check={
                "tencent_raw_quote": {"date": tq["timestamp"].date().isoformat(), "close": close_a},
                "tencent_qfq_history": t_last,
                "eastmoney_qfq_history": e_last,
            },
        )
        return result

    closes = [row["close"] for row in em["history"] if row.get("close") is not None]
    stock_return_20 = _return(em["history"], 20)
    benchmark_return_20 = _return(benchmark["history"], 20) if benchmark else None
    rs_20 = (
        stock_return_20 - benchmark_return_20
        if stock_return_20 is not None and benchmark_return_20 is not None
        else None
    )
    is_completed = tq["timestamp"].hour >= 15
    result.update(
        status="ready" if is_completed else "degraded",
        reason=None if is_completed else "latest session is not completed",
        name=tq["name"],
        trade_date=t_last["date"],
        as_of=tq["timestamp"].isoformat(),
        market_session="completed" if is_completed else "open",
        adjustment="none",
        history_adjustment=em["history_adjustment"],
        valuation_scope="not_applicable" if info["security_kind"] == "fund" else "company_equity",
        values={
            "close": {"value": tq["close"], "unit": "CNY"},
            "previous_close": {"value": tq["previous_close"], "unit": "CNY"},
            "change_pct": {
                "value": (tq["close"] / tq["previous_close"] - 1) * 100,
                "unit": "percent",
            },
            "open": {"value": tq["open"], "unit": "CNY"},
            "high": {"value": tq["high"], "unit": "CNY"},
            "low": {"value": tq["low"], "unit": "CNY"},
            "volume": {"value": tq["volume"], "unit": "shares_lots"},
            "amount": {"value": tq["amount"], "unit": "CNY"},
            "pb": {
                "value": None if info["security_kind"] == "fund" else tq["pb"],
                "unit": "multiple",
                "provider": "tencent",
            },
            "pe_dynamic": {
                "value": None if info["security_kind"] == "fund" else tq["pe_dynamic"],
                "unit": "multiple",
                "provider": "tencent",
            },
            "ma20_qfq": {"value": _ma(closes, 20), "unit": "CNY"},
            "ma250_qfq": {"value": _ma(closes, 250), "unit": "CNY"},
            "return_20d": {"value": stock_return_20, "unit": "ratio"},
            "rs_20d_vs_benchmark": {"value": rs_20, "unit": "ratio"},
        },
        cross_check={
            "matched": True,
            "tencent_raw_close": close_a,
            "eastmoney_latest_close": close_b,
            "eastmoney_close_adjustment": em["history_adjustment"],
            "absolute_difference": abs(close_a - close_b),
        },
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tickers", nargs="+", help="e.g. 601166.SH 300442.SZ")
    parser.add_argument("--history", type=int, default=260)
    parser.add_argument("--benchmark", default="399006.SZ")
    args = parser.parse_args()

    benchmark_info = normalize_ticker(args.benchmark)
    benchmark: dict[str, Any] | None = None
    benchmark_error: str | None = None
    try:
        benchmark = fetch_eastmoney(benchmark_info, args.history)
    except Exception as exc:
        benchmark_error = str(exc)

    observations = [observe(item, history=args.history, benchmark=benchmark) for item in args.tickers]
    print(
        json.dumps(
            {
                "schema_version": 1,
                "benchmark": args.benchmark,
                "benchmark_error": benchmark_error,
                "observations": observations,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all(item["status"] == "ready" for item in observations) else 2


if __name__ == "__main__":
    raise SystemExit(main())
