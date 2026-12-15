#!/usr/bin/env python3
"""Offline unit and end-to-end CLI smoke tests for creator-research-tracker."""

from __future__ import annotations

import argparse
import datetime as dt
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlparse

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "creator-research-tracker"
SCRIPTS_DIR = SKILL_DIR / "scripts"
FIXTURES_DIR = SKILL_DIR / "fixtures"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_daily_report
import creator_tracker_lib as lib
import fetch_x_daily
import fetch_youtube_transcript
import route_research_updates
import scaffold_creator_dossier


def run_script(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPTS_DIR / script_name), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )


class _ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class _MockXBridge:
    """In-process HTTP server emulating the local browser bridge (/health,/new,/eval,/scroll,/close)."""

    def __init__(
        self,
        *,
        healthy: bool = True,
        pages: list[list[dict[str, Any]]] | None = None,
        expand_clicks: int = 1,
    ) -> None:
        self.healthy = healthy
        self.pages = pages or [[]]
        self.expand_clicks = expand_clicks
        self.scroll_index = 0
        self.calls: list[tuple[str, str]] = []
        self.closed_targets: list[str] = []
        self._server: _ReusableTCPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> "_MockXBridge":
        bridge = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                pass

            def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                bridge.calls.append(("GET", parsed.path))
                if parsed.path == "/health":
                    self._send_json({"status": "ok" if bridge.healthy else "down"})
                elif parsed.path == "/new":
                    self._send_json({"targetId": "tab-x-001"})
                elif parsed.path == "/scroll":
                    bridge.scroll_index = min(bridge.scroll_index + 1, len(bridge.pages) - 1)
                    self._send_json({"ok": True})
                elif parsed.path == "/close":
                    qs = parse_qs(parsed.query)
                    bridge.closed_targets.extend(qs.get("target", []))
                    self._send_json({"closed": True})
                else:
                    self._send_json({"error": f"unknown route {parsed.path}"}, status=404)

            def do_POST(self) -> None:
                parsed = urlparse(self.path)
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length).decode("utf-8", errors="replace")
                bridge.calls.append(("POST", parsed.path))
                if parsed.path == "/eval":
                    if "show original" in body.lower():
                        self._send_json({"value": json.dumps({"clicked": bridge.expand_clicks})})
                    else:
                        rows = bridge.pages[bridge.scroll_index]
                        self._send_json({"value": json.dumps(rows, ensure_ascii=False)})
                else:
                    self._send_json({"error": f"unknown route {parsed.path}"}, status=404)

        self._server = _ReusableTCPServer(("127.0.0.1", 0), Handler)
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


class CreatorTrackerLibTests(unittest.TestCase):
    def test_qualification_gates_for_raw_text_x_rows_and_collections(self) -> None:
        self.assertEqual(lib.unqualified_raw_text_reason("Clean English source post about NVDA."), "")
        self.assertIn("翻译自", lib.unqualified_raw_text_reason("翻译自 英语 这是自动翻译"))
        self.assertIn("Show original", lib.unqualified_raw_text_reason("Click Show original to expand"))
        self.assertIn("Show more", lib.unqualified_raw_text_reason("Long thread... Show more"))

        valid_row = {
            "canonical_url": "https://x.com/aleabitoreddit/status/1234567890",
            "text": "NVDA optical interconnect supply chain update.",
            "source_status": "creator-original-live-chrome",
        }
        self.assertEqual(lib.x_row_qualification_reason(valid_row), "")

        bad_cases = [
            ({**valid_row, "canonical_url": "https://nitter.net/aleabitoreddit/status/123"}, "非 X 原帖"),
            ({**valid_row, "canonical_url": "https://example.com/status/123"}, "不是 X/Twitter 原帖"),
            ({**valid_row, "canonical_url": "https://x.com/aleabitoreddit"}, "不是具体 status"),
            ({**valid_row, "raw_ref": "archive/creator-rejected/2026-06-08.jsonl"}, "rejected/镜像"),
            ({**valid_row, "source_status": "public-mirror"}, "source_status 不合格"),
            ({**valid_row, "source_status": "unknown-vendor"}, "不在允许列表"),
            ({**valid_row, "text": "Translated from Japanese: AI chips"}, "raw 文本不合格"),
        ]
        for bad_row, needle in bad_cases:
            reason = lib.x_row_qualification_reason(bad_row)
            self.assertIn(needle, reason)
            with self.assertRaises(SystemExit):
                lib.assert_qualified_x_row(bad_row)

        # Collection status / gap gates
        lib.assert_ingestible_collection(status="ok", gaps=["fixture-mode"])
        with self.assertRaises(SystemExit):
            lib.assert_ingestible_collection(status="blocked", gaps=[])
        with self.assertRaises(SystemExit):
            lib.assert_ingestible_collection(status="dependency-missing", gaps=[])
        with self.assertRaises(SystemExit):
            lib.assert_ingestible_collection(status="partial", gaps=["x-ui-auto-translated"])

    def test_topic_ticker_action_classification_and_jsonl_bom(self) -> None:
        self.assertEqual(lib.extract_tickers("Comparing $NVDA, AVGO and AAOI margins"), ["AAOI", "AVGO", "NVDA"])
        topics = lib.infer_topics("CPO photonics and data center power constraints for NVIDIA")
        self.assertIn("photonics-cpo", topics)
        self.assertIn("data-center-power", topics)
        self.assertIn("nvidia", topics)

        self.assertEqual(lib.infer_action_and_importance("short", []), ("archive-only", "noise"))
        self.assertEqual(
            lib.infer_action_and_importance("This breaks thesis and proves our wrong model on capex.", []),
            ("current-model-update", "P0"),
        )
        self.assertEqual(
            lib.infer_action_and_importance("Updated TAM estimate and unit economics forecast for racks.", []),
            ("model-candidate", "P1"),
        )
        self.assertEqual(
            lib.infer_action_and_importance("Need to verify whether gross margin holds into next quarter?", []),
            ("open-question", "P1"),
        )

        # UTF-8 BOM roundtrip
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bom.jsonl"
            p.write_text('{"a": 1}\n\n{"b": "中文"}\n', encoding="utf-8-sig")
            self.assertEqual(lib.read_jsonl(p), [{"a": 1}, {"b": "中文"}])

    def test_registered_platforms_and_supporting_source_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dossier = Path(tmp)
            self.assertEqual(lib.registered_platforms(dossier, "serenity"), {"x"})
            self.assertEqual(lib.registered_platforms(dossier, "rihardjarc"), {"x", "newsletter"})

            self.assertTrue(lib.require_registered_platform(dossier, "serenity", "x"))
            with self.assertRaises(SystemExit):
                lib.require_registered_platform(dossier, "serenity", "youtube")
            self.assertFalse(
                lib.require_registered_platform(dossier, "serenity", "youtube", allow_supporting_source=True)
            )

            lib.write_json(
                dossier / "archive" / "creator-sources.json",
                {"sources": [{"source_id": "custom", "platforms": [{"platform": "youtube"}]}]},
            )
            self.assertTrue(lib.platform_is_registered(dossier, "custom", "youtube"))


class FetchXDailyTests(unittest.TestCase):
    def test_helpers_and_date_filtering(self) -> None:
        self.assertEqual(fetch_x_daily.parse_date("2026-06-08"), dt.date(2026, 6, 8))
        self.assertEqual(fetch_x_daily.status_id_from_url("https://x.com/u/status/987654321"), "987654321")
        self.assertEqual(fetch_x_daily.status_id_from_url("https://x.com/u"), "")
        self.assertIsNotNone(fetch_x_daily.parse_iso("2026-06-08T02:10:00Z"))
        self.assertIsNone(fetch_x_daily.parse_iso("not-a-timestamp"))

        self.assertIsNone(fetch_x_daily.normalize_post({"url": "https://x.com/u", "text": "hi"}, "s", "u", "now"))
        self.assertIsNone(
            fetch_x_daily.normalize_post({"url": "https://x.com/u/status/1", "text": "   "}, "s", "u", "now")
        )
        post = fetch_x_daily.normalize_post(
            {"url": "https://x.com/u/status/1", "text": "Valid body", "created_at": "2026-06-08T01:00:00Z"},
            "s",
            "@u",
            "2026-06-08T02:00:00Z",
        )
        assert post is not None
        self.assertEqual(post["author_handle"], "u")

        rows = [
            {"id": "1", "posted_at": "2026-06-08T01:00:00+00:00"},
            {"id": "2", "posted_at": "2020-01-01T00:00:00+00:00"},
            {"id": "3", "posted_at": "unknown"},
        ]
        filtered = fetch_x_daily.filter_daily(rows, dt.date(2026, 6, 8), since_hours=24)
        self.assertEqual({r["id"] for r in filtered}, {"1", "3"})

    def test_live_bridge_happy_partial_blocked_and_unhealthy(self) -> None:
        pages = [
            [
                {
                    "url": "https://x.com/demo/status/2001",
                    "created_at": "2026-06-08T04:00:00.000Z",
                    "author_label": "Demo Creator",
                    "author_handle": "demo",
                    "text": "NVDA rack power density is forcing 800V DC upgrades across hyperscalers.",
                }
            ],
            [
                {
                    "url": "https://x.com/demo/status/2001",
                    "created_at": "2026-06-08T04:00:00.000Z",
                    "author_label": "Demo Creator",
                    "author_handle": "demo",
                    "text": "NVDA rack power density is forcing 800V DC upgrades across hyperscalers.",
                },
                {
                    "url": "https://x.com/demo/status/2002",
                    "created_at": "2026-06-08T05:00:00.000Z",
                    "author_label": "Demo Creator",
                    "author_handle": "demo",
                    "text": "AAOI optical transceiver ramp check for Q3.",
                },
            ],
        ]

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "raw"
            with _MockXBridge(pages=pages) as bridge:
                res = run_script(
                    "fetch_x_daily.py",
                    "--source-id", "demo",
                    "--handle", "@demo",
                    "--display-name", "Demo",
                    "--output-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--scrolls", "1",
                    "--pause-s", "0",
                    "--date", "2026-06-08",
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                manifest = json.loads(res.stdout)
                self.assertEqual(manifest["collection_status"], "ok")
                self.assertEqual(manifest["items_daily"], 2)
                self.assertEqual(bridge.closed_targets, ["tab-x-001"])
                saved = lib.read_jsonl(Path(manifest["output_jsonl"]))
                self.assertEqual([r["id"] for r in saved], ["2002", "2001"])

            # Partial: 1 good + 1 UI-translated -> exit 0, collection_status="partial", rejected file written
            mixed_pages = [
                [
                    {
                        "url": "https://x.com/demo/status/3001",
                        "created_at": "2026-06-08T06:00:00.000Z",
                        "text": "Valid original post on Broadcom ASIC orders.",
                    },
                    {
                        "url": "https://x.com/demo/status/3002",
                        "created_at": "2026-06-08T06:10:00.000Z",
                        "text": "翻译自 英语 显示原文 被浏览器自动翻译的文本",
                    },
                ]
            ]
            with _MockXBridge(pages=mixed_pages) as bridge:
                res = run_script(
                    "fetch_x_daily.py",
                    "--source-id", "demo_partial",
                    "--handle", "demo",
                    "--output-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--scrolls", "0",
                    "--pause-s", "0",
                    "--date", "2026-06-08",
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                manifest = json.loads(res.stdout)
                self.assertEqual(manifest["collection_status"], "partial")
                self.assertEqual(manifest["items_daily"], 1)
                self.assertIn("x-unqualified-items-excluded:1", manifest["known_gaps"])
                rejected_file = out_dir / "x" / "demo_partial" / "2026-06-08-rejected-unqualified.jsonl"
                self.assertTrue(rejected_file.is_file())
                self.assertEqual(len(lib.read_jsonl(rejected_file)), 1)

            # All rejected -> exit code 3 and status="blocked"
            all_bad = [
                [
                    {
                        "url": "https://x.com/demo/status/4001",
                        "created_at": "2026-06-08T07:00:00.000Z",
                        "text": "Translated from Chinese Show original",
                    }
                ]
            ]
            with _MockXBridge(pages=all_bad) as bridge:
                res = run_script(
                    "fetch_x_daily.py",
                    "--source-id", "demo_blocked",
                    "--handle", "demo",
                    "--output-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--scrolls", "0",
                    "--pause-s", "0",
                    "--date", "2026-06-08",
                )
                self.assertEqual(res.returncode, 3)
                manifest = json.loads(res.stdout)
                self.assertEqual(manifest["collection_status"], "blocked")

            # Unhealthy bridge -> exit code 2 and blocked manifest on disk
            with _MockXBridge(healthy=False) as bridge:
                res = run_script(
                    "fetch_x_daily.py",
                    "--source-id", "demo_down",
                    "--handle", "demo",
                    "--output-dir", str(out_dir),
                    "--proxy-url", bridge.base_url,
                    "--date", "2026-06-08",
                )
                self.assertEqual(res.returncode, 2)
                manifest = json.loads((out_dir / "x" / "demo_down" / "2026-06-08-manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["collection_status"], "blocked")


class FetchYoutubeTranscriptTests(unittest.TestCase):
    def test_read_urls_file_and_subtitle_to_text_cleaning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            urls_file = root / "urls.txt"
            urls_file.write_text(
                "# comment line\n\nhttps://www.youtube.com/watch?v=abc\n  https://youtu.be/xyz  \n",
                encoding="utf-8",
            )
            self.assertEqual(
                fetch_youtube_transcript.read_urls_file(urls_file),
                ["https://www.youtube.com/watch?v=abc", "https://youtu.be/xyz"],
            )

            vtt = root / "sample.vtt"
            vtt.write_text(
                "WEBVTT\nKind: captions\nLanguage: en\nNOTE ignore\n\n"
                "1\n00:00:01.000 --> 00:00:03.000\n<c>Hello &amp; welcome</c>\n\n"
                "2\n00:00:03.000 --> 00:00:05.000\nHello &amp; welcome\n\n"
                "3\n00:00:05,000 --> 00:00:07,500\n<i>AI &lt;power&gt;   grid</i>\n",
                encoding="utf-8",
            )
            cleaned = fetch_youtube_transcript.subtitle_to_text(vtt)
            self.assertEqual(cleaned, "Hello & welcome\nAI <power> grid\n")

    def test_mocked_ytdlp_channel_listing_and_fetch_one(self) -> None:
        fake_playlist = json.dumps(
            {
                "channel": "Macro Tech",
                "entries": [
                    {"id": "vid1", "title": "First"},
                    {"id": "vid2", "url": "vid2", "title": "Second"},
                    {"id": "vid3", "title": "Third"},
                ],
            }
        )
        with mock.patch.object(
            fetch_youtube_transcript,
            "run",
            return_value=subprocess.CompletedProcess(["yt-dlp"], 0, fake_playlist, ""),
        ) as mocked_run:
            videos = fetch_youtube_transcript.list_channel_videos("https://youtube.com/@demo", 2, "http://127.0.0.1:7890")
            self.assertEqual(len(videos), 2)
            self.assertEqual(videos[0]["url"], "https://www.youtube.com/watch?v=vid1")
            self.assertEqual(videos[1]["url"], "https://www.youtube.com/watch?v=vid2")
            self.assertIn("--proxy", mocked_run.call_args.args[0])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / "raw"
            text_dir = root / "text"
            raw_dir.mkdir()
            text_dir.mkdir()
            args = argparse.Namespace(lang="en.*", cookies_from_browser=None, proxy=None)

            def fake_run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
                if "--dump-single-json" in cmd:
                    meta = {"title": "Grid Bottlenecks", "upload_date": "20260608", "channel": "Macro Tech"}
                    return subprocess.CompletedProcess(cmd, 0, json.dumps(meta), "")
                (raw_dir / "vid1.en.srt").write_text(
                    "1\n00:00:00,000 --> 00:00:02,000\nData center power is tight.\n",
                    encoding="utf-8",
                )
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with mock.patch.object(fetch_youtube_transcript, "run", side_effect=fake_run):
                result = fetch_youtube_transcript.fetch_one(
                    "https://www.youtube.com/watch?v=vid1", raw_dir, text_dir, args
                )
            self.assertTrue(result["ok"])
            self.assertEqual(result["collection_status"], "ok")
            self.assertEqual(result["title"], "Grid Bottlenecks")
            self.assertEqual(len(result["text_paths"]), 1)
            self.assertIn("Data center power is tight.", Path(result["text_paths"][0]).read_text(encoding="utf-8"))

            # Missing transcript when yt-dlp writes nothing
            with mock.patch.object(
                fetch_youtube_transcript,
                "run",
                return_value=subprocess.CompletedProcess(["yt-dlp"], 1, "", "HTTP Error 429"),
            ):
                missing = fetch_youtube_transcript.fetch_one(
                    "https://www.youtube.com/watch?v=vid2", raw_dir, text_dir, args
                )
            self.assertFalse(missing["ok"])
            self.assertEqual(missing["collection_status"], "missing-transcript")

        with mock.patch.object(
            fetch_youtube_transcript,
            "run",
            return_value=subprocess.CompletedProcess(["yt-dlp"], 1, "", "not found"),
        ):
            with self.assertRaises(SystemExit):
                fetch_youtube_transcript.require_ytdlp()


class EndToEndPipelineAndContractTests(unittest.TestCase):
    def test_scaffold_build_route_idempotency_and_no_model_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dossier = root / "creator-serenity"

            # 1. Scaffold + idempotency
            s1 = run_script(
                "scaffold_creator_dossier.py",
                str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--platform", "x",
                "--locator", "https://x.com/aleabitoreddit",
                "--handle-or-channel", "aleabitoreddit",
            )
            self.assertEqual(s1.returncode, 0, s1.stderr)
            self.assertGreater(json.loads(s1.stdout)["created_count"], 5)

            s2 = run_script(
                "scaffold_creator_dossier.py",
                str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--platform", "x",
            )
            self.assertEqual(s2.returncode, 0, s2.stderr)
            self.assertEqual(json.loads(s2.stdout)["created_count"], 0)

            # 2. Fetch X via bundled fixture
            raw_dir = dossier / "archive" / "creator-raw"
            fx = run_script(
                "fetch_x_daily.py",
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--handle", "aleabitoreddit",
                "--output-dir", str(raw_dir),
                "--date", "2026-06-08",
                "--fixture-jsonl", str(FIXTURES_DIR / "serenity_x_posts.jsonl"),
            )
            self.assertEqual(fx.returncode, 0, fx.stderr)
            fx_manifest = json.loads(fx.stdout)
            daily_jsonl = Path(fx_manifest["output_jsonl"])
            coll_manifest = daily_jsonl.with_name(f"{daily_jsonl.stem}-manifest.json")

            # 3. Build daily report
            br = run_script(
                "build_daily_report.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-08",
                "--x-jsonl", str(daily_jsonl),
                "--collection-manifest", str(coll_manifest),
            )
            self.assertEqual(br.returncode, 0, br.stderr)
            built = json.loads(br.stdout)
            report_path = Path(built["daily_report_path"])
            report_text = report_path.read_text(encoding="utf-8")
            self.assertEqual(built["items"], 3)
            for heading in ("## 执行摘要", "## 今日综合判断", "## 今日核心变化", "## 源更新摘要"):
                self.assertIn(heading, report_text)

            # 4. Route updates + verify idempotency and no update-log pollution
            rt1 = run_script(
                "route_research_updates.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-08",
                "--daily-report", str(report_path),
                "--x-jsonl", str(daily_jsonl),
            )
            self.assertEqual(rt1.returncode, 0, rt1.stderr)
            routed1 = json.loads(rt1.stdout)
            self.assertFalse(routed1["model_change"])
            self.assertTrue(routed1["changed_files"])
            self.assertTrue((dossier / "companies" / "nvidia.md").is_file())
            self.assertIn("source-index:", (dossier / "source-leads-index.md").read_text(encoding="utf-8"))
            self.assertNotIn("source-lead-routing", (dossier / "update-log.md").read_text(encoding="utf-8"))

            rt2 = run_script(
                "route_research_updates.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-08",
                "--daily-report", str(report_path),
                "--x-jsonl", str(daily_jsonl),
            )
            self.assertEqual(rt2.returncode, 0, rt2.stderr)
            self.assertEqual(json.loads(rt2.stdout)["changed_files"], [])

            # 5. normalize_intake deprecation gate & debug-only output
            dep = run_script(
                "normalize_intake.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--platform", "x",
                "--input-jsonl", str(daily_jsonl),
                "--date", "2026-06-08",
                "--apply-research-actions",
            )
            self.assertNotEqual(dep.returncode, 0)
            self.assertIn("已废弃", dep.stderr + dep.stdout)

            dbg = run_script(
                "normalize_intake.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--platform", "x",
                "--collection-manifest", str(coll_manifest),
                "--date", "2026-06-08",
            )
            self.assertEqual(dbg.returncode, 0, dbg.stderr)
            dbg_payload = json.loads(dbg.stdout)
            self.assertIn("creator-normalized-debug", dbg_payload["daily_report_path"])
            self.assertTrue(Path(dbg_payload["daily_report_path"]).is_file())

    def test_800v_candidate_list_and_youtube_supporting_source_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dossier = root / "creator-serenity"
            run_script(
                "scaffold_creator_dossier.py",
                str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--platform", "x",
            )

            cand_jsonl = root / "800v.jsonl"
            cand_jsonl.write_text(
                json.dumps(
                    {
                        "canonical_url": "https://x.com/aleabitoreddit/status/2063869376542192013",
                        "posted_at": "2026-06-08T06:22:58Z",
                        "author_handle": "aleabitoreddit",
                        "source_status": "creator-original-live-chrome",
                        "text": "Compiled list of favorite 800V DC related ideas: $NVTS $ON $POWI $XFAB $AOSL $WOLF. Follower recommended, not mine.",
                    }
                )
                + "\n",
                encoding="utf-8-sig",
            )
            br = run_script(
                "build_daily_report.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-08",
                "--x-jsonl", str(cand_jsonl),
            )
            self.assertEqual(br.returncode, 0, br.stderr)
            report_path = Path(json.loads(br.stdout)["daily_report_path"])
            self.assertIn("candidate_list", report_path.read_text(encoding="utf-8"))

            rt = run_script(
                "route_research_updates.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-08",
                "--daily-report", str(report_path),
                "--x-jsonl", str(cand_jsonl),
            )
            self.assertEqual(rt.returncode, 0, rt.stderr)
            for slug in route_research_updates.CANDIDATE_LIST_COMPANY_SLUGS:
                self.assertTrue((dossier / "companies" / f"{slug}.md").is_file())
            self.assertFalse((dossier / "companies" / "wolfspeed.md").exists())

            # Unregistered YouTube platform: fails without --allow-supporting-source, archives safely with it
            yt_manifest = root / "youtube_demo_manifest.json"
            shutil.copy(FIXTURES_DIR / "youtube_demo_manifest.json", yt_manifest)
            (root / "fixtures").mkdir()
            shutil.copy(FIXTURES_DIR / "youtube_demo_transcript.txt", root / "fixtures" / "youtube_demo_transcript.txt")

            yt_fail = run_script(
                "build_daily_report.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-09",
                "--youtube-manifest", str(yt_manifest),
            )
            self.assertNotEqual(yt_fail.returncode, 0)
            self.assertIn("未注册 youtube 平台", yt_fail.stderr + yt_fail.stdout)

            yt_sup = run_script(
                "build_daily_report.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-09",
                "--youtube-manifest", str(yt_manifest),
                "--allow-supporting-source",
            )
            self.assertEqual(yt_sup.returncode, 0, yt_sup.stderr)
            yt_report = Path(json.loads(yt_sup.stdout)["daily_report_path"])

            rt_sup = run_script(
                "route_research_updates.py",
                "--dossier", str(dossier),
                "--source-id", "serenity",
                "--display-name", "Serenity",
                "--date", "2026-06-09",
                "--daily-report", str(yt_report),
                "--youtube-manifest", str(yt_manifest),
                "--allow-supporting-source",
            )
            self.assertEqual(rt_sup.returncode, 0, rt_sup.stderr)
            self.assertEqual(json.loads(rt_sup.stdout)["changed_files"], [])

    def test_skill_files_and_references_exist(self) -> None:
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill_text, r"(?m)^name:\s*creator-research-tracker\s*$")
        for rel in (
            "agents/openai.yaml",
            "references/intake-contract.md",
            "references/source-registry.md",
            "references/daily-analysis-prompt.md",
            "references/research-bridge.md",
            "fixtures/serenity_x_posts.jsonl",
            "fixtures/youtube_demo_manifest.json",
            "fixtures/youtube_demo_transcript.txt",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing {rel}")


if __name__ == "__main__":
    unittest.main()
