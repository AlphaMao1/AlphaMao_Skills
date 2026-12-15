#!/usr/bin/env python3
"""Offline unit, mock-CDP-bridge CLI smoke, and contract tests for serenity-thesis-tracker."""

from __future__ import annotations

import ast
import datetime as dt
import http.server
import json
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "serenity-thesis-tracker"
SCRIPTS_DIR = SKILL_DIR / "scripts"
FETCH_SCRIPT = SCRIPTS_DIR / "fetch_daily.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import fetch_daily


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(FETCH_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )


class _ReusableServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class _MockCdpBridge:
    """Local HTTP server implementing /health, /new, /eval, /scroll, /close for offline tests."""

    def __init__(
        self,
        *,
        health_payload: dict[str, Any] | None = None,
        pages: list[Any] | None = None,
        eval_error: str | None = None,
        raw_eval_response: str | None = None,
        missing_target_id: bool = False,
    ) -> None:
        self.health_payload = health_payload if health_payload is not None else {"status": "ok"}
        self.pages = pages if pages is not None else [[]]
        self.eval_error = eval_error
        self.raw_eval_response = raw_eval_response
        self.missing_target_id = missing_target_id
        self.scroll_index = 0
        self.opened_urls: list[str] = []
        self.closed_targets: list[str] = []
        self.scroll_calls = 0
        self.eval_bodies: list[str] = []
        self._server: _ReusableServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> "_MockCdpBridge":
        bridge = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                pass

            def _send_raw(self, raw: str, status: int = 200) -> None:
                data = raw.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
                self._send_raw(json.dumps(payload, ensure_ascii=False), status=status)

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                qs = parse_qs(parsed.query)
                if parsed.path == "/health":
                    self._send_json(bridge.health_payload)
                elif parsed.path == "/new":
                    bridge.opened_urls.extend(qs.get("url", []))
                    if bridge.missing_target_id:
                        self._send_json({"ok": True})
                    else:
                        self._send_json({"targetId": "cdp-tab-42"})
                elif parsed.path == "/scroll":
                    bridge.scroll_calls += 1
                    bridge.scroll_index = min(bridge.scroll_index + 1, len(bridge.pages) - 1)
                    self._send_json({"ok": True})
                elif parsed.path == "/close":
                    bridge.closed_targets.extend(qs.get("target", []))
                    self._send_json({"closed": True})
                else:
                    self._send_json({"error": f"unknown route {parsed.path}"}, status=404)

            def do_POST(self) -> None:
                parsed = urlparse(self.path)
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length).decode("utf-8", errors="replace")
                if parsed.path == "/eval":
                    bridge.eval_bodies.append(body)
                    if bridge.raw_eval_response is not None:
                        self._send_raw(bridge.raw_eval_response)
                    elif bridge.eval_error is not None:
                        self._send_json({"error": bridge.eval_error})
                    else:
                        page = bridge.pages[bridge.scroll_index]
                        val = json.dumps(page, ensure_ascii=False) if isinstance(page, list) else page
                        self._send_json({"value": val})
                else:
                    self._send_json({"error": f"unknown route {parsed.path}"}, status=404)

        self._server = _ReusableServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    @property
    def base_url(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address
        return f"http://{host}:{port}"

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)


class FetchDailyUnitTests(unittest.TestCase):
    def test_parse_iso_and_parse_date(self) -> None:
        parsed_z = fetch_daily.parse_iso("2026-06-08T08:30:00Z")
        self.assertEqual(parsed_z, dt.datetime(2026, 6, 8, 8, 30, tzinfo=dt.timezone.utc))

        parsed_offset = fetch_daily.parse_iso("2026-06-08T16:30:00+08:00")
        self.assertEqual(parsed_offset, dt.datetime(2026, 6, 8, 8, 30, tzinfo=dt.timezone.utc))

        parsed_naive = fetch_daily.parse_iso("2026-06-08T08:30:00")
        self.assertEqual(parsed_naive, dt.datetime(2026, 6, 8, 8, 30, tzinfo=dt.timezone.utc))

        self.assertIsNone(fetch_daily.parse_iso(""))
        self.assertIsNone(fetch_daily.parse_iso("not-a-date"))

        self.assertEqual(fetch_daily.parse_date("2026-06-08"), dt.date(2026, 6, 8))
        self.assertEqual(fetch_daily.parse_date(None), dt.date.today())
        with self.assertRaises(ValueError):
            fetch_daily.parse_date("2026/06/08")

    def test_status_id_and_normalize_tweet(self) -> None:
        self.assertEqual(
            fetch_daily.status_id_from_url("https://x.com/aleabitoreddit/status/1928374650?s=20"),
            "1928374650",
        )
        self.assertEqual(fetch_daily.status_id_from_url("https://x.com/aleabitoreddit"), "")
        self.assertEqual(fetch_daily.status_id_from_url(""), "")

        # Drops rows without status ID or empty text
        self.assertIsNone(
            fetch_daily.normalize_tweet({"url": "https://x.com/a", "text": "hello"}, "@aleabitoreddit", "now")
        )
        self.assertIsNone(
            fetch_daily.normalize_tweet({"url": "https://x.com/a/status/1", "text": "  \n "}, "@aleabitoreddit", "now")
        )

        # Strips leading '@' from source_handle and uses it as fallback author_handle
        tweet = fetch_daily.normalize_tweet(
            {
                "url": "https://x.com/aleabitoreddit/status/111",
                "created_at": "2026-06-08T09:00:00Z",
                "text": "  SIVE laser moat check. ",
                "reply_label": " 2 replies ",
                "repost_label": " 5 reposts ",
                "like_label": " 42 likes ",
            },
            "@aleabitoreddit",
            "2026-06-08T10:00:00+00:00",
        )
        assert tweet is not None
        self.assertEqual(tweet["id"], "111")
        self.assertEqual(tweet["author_handle"], "aleabitoreddit")
        self.assertEqual(tweet["source_handle"], "aleabitoreddit")
        self.assertEqual(tweet["text"], "SIVE laser moat check.")
        self.assertEqual(tweet["like_label"], "42 likes")

    def test_read_existing_handles_missing_corrupt_and_duplicate_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "serenity_statuses.jsonl"
            self.assertEqual(fetch_daily.read_existing(path), {})

            path.write_text(
                "\n"
                '{"id": "10", "text": "old version"}\n'
                "{corrupt json line\n"
                '{"text": "missing id"}\n'
                '{"id": "10", "text": "new version"}\n'
                '{"id": "20", "text": "中文内容"}\n',
                encoding="utf-8",
            )
            existing = fetch_daily.read_existing(path)
            self.assertEqual(set(existing.keys()), {"10", "20"})
            self.assertEqual(existing["10"]["text"], "new version")
            self.assertEqual(existing["20"]["text"], "中文内容")

    def test_filter_daily_and_render_daily(self) -> None:
        now = dt.datetime.now(dt.timezone.utc)
        recent_iso = (now - dt.timedelta(hours=2)).isoformat()
        rows = [
            {"id": "1", "created_at": "2026-06-08T12:00:00Z", "text": "Exact date match", "url": "https://x.com/u/status/1"},
            {"id": "2", "created_at": recent_iso, "text": "Within since_hours", "url": "https://x.com/u/status/2"},
            {"id": "3", "created_at": "2020-01-01T00:00:00Z", "text": "Too old", "url": "https://x.com/u/status/3"},
            {"id": "4", "created_at": "invalid", "text": "Bad timestamp", "url": "https://x.com/u/status/4"},
        ]
        # Historical --date must not pull in recent tweets via the rolling since_hours window.
        historical = fetch_daily.filter_daily(rows, dt.date(2026, 6, 8), since_hours=24)
        self.assertEqual({r["id"] for r in historical}, {"1"})

        # Current date still applies the rolling since_hours window.
        current = fetch_daily.filter_daily(rows, now.date(), since_hours=24)
        self.assertEqual({r["id"] for r in current}, {"2"})

        md = fetch_daily.render_daily(historical, dt.date(2026, 6, 8), "@aleabitoreddit")
        self.assertIn("# Serenity Daily Intake - 2026-06-08", md)
        self.assertIn("- source: https://x.com/aleabitoreddit", md)
        self.assertIn("- tweet_count: 1", md)
        self.assertIn("```text\nExact date match\n```", md)

        empty_md = fetch_daily.render_daily([], dt.date(2026, 6, 8), "aleabitoreddit")
        self.assertIn("- tweet_count: 0", empty_md)


class FetchDailyBridgeAndCliTests(unittest.TestCase):
    def test_cli_help(self) -> None:
        res = run_cli("--help")
        self.assertEqual(res.returncode, 0, res.stderr)
        for flag in ("--handle", "--out-dir", "--proxy-url", "--scrolls", "--date", "--since-hours", "--dry-run"):
            self.assertIn(flag, res.stdout)

    def test_end_to_end_scroll_dedup_incremental_merge_and_dry_run(self) -> None:
        pages_run1 = [
            [
                {
                    "url": "https://x.com/aleabitoreddit/status/5001",
                    "created_at": "2026-06-08T08:00:00.000Z",
                    "author_label": "Serenity",
                    "author_handle": "aleabitoreddit",
                    "text": "SIVE 1.6T LRO laser qualification update.",
                    "reply_label": "3",
                    "repost_label": "7",
                    "like_label": "55",
                },
                {
                    "url": "https://x.com/aleabitoreddit/status/4999",
                    "created_at": "2020-05-01T08:00:00.000Z",
                    "text": "Older historical tweet outside daily window.",
                },
            ],
            [
                {
                    "url": "https://x.com/aleabitoreddit/status/5001",
                    "created_at": "2026-06-08T08:00:00.000Z",
                    "author_handle": "aleabitoreddit",
                    "text": "SIVE 1.6T LRO laser qualification update.",
                },
                {
                    "url": "https://x.com/aleabitoreddit/status/5002",
                    "created_at": "2026-06-08T11:30:00.000Z",
                    "author_handle": "aleabitoreddit",
                    "text": "AAOI optical transceiver capacity expansion.",
                },
                {
                    "url": "https://x.com/aleabitoreddit",
                    "created_at": "2026-06-08T12:00:00.000Z",
                    "text": "Should be ignored because URL has no /status/<id>.",
                },
            ],
        ]

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "Serenity"

            # 1. Dry-run must not create any files
            with _MockCdpBridge(pages=pages_run1) as bridge:
                dry = run_cli(
                    "--handle", "@aleabitoreddit",
                    "--out-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--scrolls", "1",
                    "--pause-s", "0",
                    "--date", "2026-06-08",
                    "--dry-run",
                )
                self.assertEqual(dry.returncode, 0, dry.stderr)
                summary = json.loads(dry.stdout)
                self.assertEqual(summary, {"fetched": 3, "total": 3, "daily": 2})
                self.assertFalse(out_dir.exists())
                self.assertEqual(bridge.opened_urls, ["https://x.com/aleabitoreddit"])
                self.assertEqual(bridge.scroll_calls, 1)
                self.assertEqual(bridge.closed_targets, ["cdp-tab-42"])

            # 2. Live write run
            with _MockCdpBridge(pages=pages_run1) as bridge:
                res1 = run_cli(
                    "--handle", "aleabitoreddit",
                    "--out-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--scrolls", "1",
                    "--pause-s", "0",
                    "--date", "2026-06-08",
                )
                self.assertEqual(res1.returncode, 0, res1.stderr)
                payload1 = json.loads(res1.stdout)
                self.assertEqual(payload1["fetched"], 3)
                self.assertEqual(payload1["total"], 3)
                self.assertEqual(payload1["daily"], 2)

            statuses_path = out_dir / "raw" / "serenity_statuses.jsonl"
            ids_path = out_dir / "raw" / "serenity_status_ids.txt"
            daily_path = out_dir / "daily" / "serenity_2026-06-08.md"
            self.assertTrue(statuses_path.is_file())
            self.assertTrue(ids_path.is_file())
            self.assertTrue(daily_path.is_file())
            self.assertEqual(ids_path.read_text(encoding="utf-8").splitlines(), ["5002", "5001", "4999"])
            daily_text = daily_path.read_text(encoding="utf-8")
            self.assertIn("AAOI optical transceiver capacity expansion.", daily_text)
            self.assertNotIn("Older historical tweet", daily_text)

            # 3. Incremental second run merges with existing JSONL even if a corrupt line was appended
            with statuses_path.open("a", encoding="utf-8") as f:
                f.write("not-valid-json\n")

            pages_run2 = [
                [
                    {
                        "url": "https://x.com/aleabitoreddit/status/5003",
                        "created_at": "2026-06-08T15:00:00.000Z",
                        "text": "XFAB SiC utilization rate inflecting.",
                    }
                ]
            ]
            with _MockCdpBridge(pages=pages_run2) as bridge:
                res2 = run_cli(
                    "--out-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--scrolls", "0",
                    "--pause-s", "0",
                    "--date", "2026-06-08",
                )
                self.assertEqual(res2.returncode, 0, res2.stderr)
                payload2 = json.loads(res2.stdout)
                self.assertEqual(payload2["fetched"], 1)
                self.assertEqual(payload2["total"], 4)
                self.assertEqual(payload2["daily"], 3)

            self.assertEqual(ids_path.read_text(encoding="utf-8").splitlines(), ["5003", "5002", "5001", "4999"])

    def test_bridge_failure_modes_exit_nonzero_and_close_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "Serenity"

            # Unhealthy bridge
            with _MockCdpBridge(health_payload={"status": "degraded"}) as bridge:
                res = run_cli("--out-dir", str(out_dir), "--proxy-url", bridge.base_url, "--pause-s", "0")
                self.assertEqual(res.returncode, 1)
                self.assertIn("[fetch_daily] ERROR:", res.stderr)

            # Eval error still triggers /close in finally
            with _MockCdpBridge(eval_error="DOM detached") as bridge:
                res = run_cli("--out-dir", str(out_dir), "--proxy-url", bridge.base_url, "--pause-s", "0")
                self.assertEqual(res.returncode, 1)
                self.assertIn("DOM detached", res.stderr)
                self.assertEqual(bridge.closed_targets, ["cdp-tab-42"])

            # Non-JSON response from /eval still closes target
            with _MockCdpBridge(raw_eval_response="<html>502 Bad Gateway</html>") as bridge:
                res = run_cli("--out-dir", str(out_dir), "--proxy-url", bridge.base_url, "--pause-s", "0")
                self.assertEqual(res.returncode, 1)
                self.assertIn("non-JSON", res.stderr)
                self.assertEqual(bridge.closed_targets, ["cdp-tab-42"])

            # Missing targetId from /new
            with _MockCdpBridge(missing_target_id=True) as bridge:
                res = run_cli("--out-dir", str(out_dir), "--proxy-url", bridge.base_url, "--pause-s", "0")
                self.assertEqual(res.returncode, 1)
                self.assertIn("targetId", res.stderr)


class SerenityContractTests(unittest.TestCase):
    def test_fetch_daily_uses_only_python_stdlib(self) -> None:
        tree = ast.parse(FETCH_SCRIPT.read_text(encoding="utf-8"), filename=str(FETCH_SCRIPT))
        imports: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
        non_stdlib = imports - sys.stdlib_module_names
        self.assertEqual(non_stdlib, set(), f"fetch_daily.py must stay stdlib-only, found: {non_stdlib}")

    def test_skill_frontmatter_and_reference_schemas_exist(self) -> None:
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill_text, r"(?m)^name:\s*serenity-thesis-tracker\s*$")
        for rel in (
            "agents/openai.yaml",
            "references/schemas.md",
            "references/templates.md",
            "references/daily_report_prompt.md",
            "references/company_one_pager_prompt.md",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing {rel}")

        schemas_text = (SKILL_DIR / "references" / "schemas.md").read_text(encoding="utf-8")
        for section in ("## Thesis Schema", "## Claim Schema", "## Ticker Mention Schema"):
            self.assertIn(section, schemas_text)
        for field in ("thesis_id:", "claim_id:", "materiality_score:", "current_status:"):
            self.assertIn(field, schemas_text)


if __name__ == "__main__":
    unittest.main()
