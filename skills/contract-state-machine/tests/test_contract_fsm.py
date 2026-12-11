#!/usr/bin/env python3
"""Unit tests for the contract-state-machine skill (Python stdlib only)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
EXAMPLE_SPEC = SKILL_ROOT / "examples" / "twitter_musk_2022" / "fsm_spec.json"

sys.path.insert(0, str(SCRIPTS_DIR))

import extract_and_lint as l1  # noqa: E402
import lint_report as l4  # noqa: E402
import verify_contract_fsm as l3  # noqa: E402


def _build_synthetic_docx(target_path: Path) -> None:
    """Create a minimal valid .docx with <w:del>, <w:ins>, and <w:comment>."""
    document_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>股权投资协议（修订稿）</w:t></w:r></w:p>
    <w:p><w:r><w:t>本协议由投资方、目标公司及实际控制人共同签署，实际控制人就本协议项下回购义务承担个人连带责任保证。</w:t></w:r></w:p>
    <w:p><w:r><w:t>第一条 投资金额与估值</w:t></w:r></w:p>
    <w:p>
      <w:r><w:t>投资方拟以人民币</w:t></w:r>
      <w:del w:id="1" w:author="CounselA" w:date="2026-01-01T00:00:00Z">
        <w:r><w:delText>5000万元（已删除旧报价）</w:delText></w:r>
      </w:del>
      <w:ins w:id="2" w:author="CounselB" w:date="2026-01-02T00:00:00Z">
        <w:r><w:t>8000万元</w:t></w:r>
      </w:ins>
      <w:r><w:t>认购目标公司10%新增股权，交割日为[●]前，详见</w:t></w:r>
      <w:commentRangeStart w:id="0"/>
      <w:r><w:t>第二条及第五条</w:t></w:r>
      <w:commentRangeEnd w:id="0"/>
      <w:r><w:commentReference w:id="0"/></w:r>
      <w:r><w:t>，并适用《公司法》第一百四十二条。</w:t></w:r>
    </w:p>
    <w:p><w:r><w:t>第二条 交割先决条件</w:t></w:r></w:p>
    <w:p><w:r><w:t>各方应于2026年6月30日前完成工商变更登记，逾期未完成的按第一条处理。</w:t></w:r></w:p>
  </w:body>
</w:document>
"""
    comments_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:comment w:id="0" w:author="Reviewer" w:date="2026-01-03T10:00:00Z">
    <w:p><w:r><w:t>请核对第五条编号是否存在，并确认交割日占位符。</w:t></w:r></w:p>
  </w:comment>
</w:comments>
"""
    with zipfile.ZipFile(target_path, "w") as zf:
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/comments.xml", comments_xml)


class TestL1ExtractAndLint(unittest.TestCase):
    def test_docx_redlines_comments_and_chinese_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = Path(tmp) / "sample_deal.docx"
            dump_path = Path(tmp) / "baseline.txt"
            _build_synthetic_docx(docx_path)

            text, meta = l1.extract_text(docx_path)
            # Deleted text must be stripped; inserted text must be accepted
            self.assertNotIn("5000万元", text)
            self.assertNotIn("已删除旧报价", text)
            self.assertIn("8000万元", text)
            self.assertEqual(meta["tracked_deletions_count"], 1)
            self.assertEqual(meta["tracked_insertions_count"], 1)
            self.assertEqual(meta["comments_count"], 1)
            self.assertEqual(meta["comments"][0]["quote"], "第二条及第五条")
            self.assertIn("请核对第五条", meta["comments"][0]["text"])

            report = l1.analyze_contract(text, suffix=".docx", docx_meta=meta)
            self.assertEqual(report["stats"]["section_count"], 2)
            # 第五条 is broken internal; 《公司法》第一百四十二条 is external statute
            broken_ids = [r["section_id"] for r in report["missing_references"]["broken_internal"]]
            ext_ids = [r["section_id"] for r in report["missing_references"]["likely_external_statutes"]]
            self.assertEqual(broken_ids, ["第5条"])
            self.assertEqual(ext_ids, ["第142条"])
            # Placeholders & anchors & direct-binding
            self.assertGreaterEqual(report["stats"]["placeholder_count"], 1)
            self.assertIn("10%", report["anchors"]["ratios"])
            self.assertIn("2026年6月30日", report["anchors"]["dates_zh"])
            self.assertGreaterEqual(report["stats"]["direct_binding_hit_count"], 1)

            # Verify CLI --dump-text & --json end-to-end
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "extract_and_lint.py"), str(docx_path), "--json", "--dump-text", str(dump_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            parsed = json.loads(proc.stdout)
            self.assertEqual(parsed["stats"]["broken_internal_ref_count"], 1)
            self.assertTrue(dump_path.is_file())
            self.assertIn("8000万元", dump_path.read_text(encoding="utf-8"))

    def test_html_and_english_toc_extraction(self) -> None:
        sample_html = """<!doctype html>
<html><head><style>.x{color:red;}</style><script>var ignored=1;</script></head>
<body>
<p>TABLE OF CONTENTS</p>
<p>Section 1.1 Definitions ... 1</p>
<p>Section 2.1 Closing ... 2</p>
<p>Section 9.9 Specific Performance ... 9</p>
<p>Section 9.99 Ghost Entry ... 99</p>
<p>THIS AGREEMENT AND PLAN OF MERGER, dated as of April 25, 2022, by and among Target Corp., Buyer Inc., and, solely for purposes of Sections 6.3, 6.8 and 9.9 (the &ldquo;Specified Provisions&rdquo;), Individual Sponsor.</p>
<p>Section 1.1 Definitions. Purchase price is $54.20 per share and reverse fee is $1,000,000,000. Outside Date is October 24, 2022.</p>
<p>Section 2.1 Closing. Subject to Section 1.1, Section 8.9, and Treasury Regulations Section 1.1502-6. Filing deadline: TBD.</p>
</body></html>
"""
        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "agreement.html"
            html_path.write_text(sample_html, encoding="utf-8")
            text, _ = l1.extract_text(html_path)
            self.assertNotIn("var ignored", text)
            self.assertNotIn("color:red", text)
            report = l1.analyze_contract(text, suffix=".html")
            self.assertGreater(report["stats"]["body_start_line"], 1)
            self.assertEqual(report["stats"]["section_count"], 2)
            broken = [r["section_id"] for r in report["missing_references"]["broken_internal"]]
            ext = [r["section_id"] for r in report["missing_references"]["likely_external_statutes"]]
            self.assertIn("8.9", broken)
            self.assertIn("1.1502", ext)
            self.assertIn("$54.20", report["anchors"]["money_en"])
            self.assertIn("$1,000,000,000", report["anchors"]["money_en"])
            self.assertIn("October 24, 2022", report["anchors"]["dates_en"])
            self.assertGreaterEqual(report["stats"]["placeholder_count"], 1)
            self.assertTrue(
                any("solely for purposes of" in h["excerpt"].lower() for h in report["direct_binding_scan"])
            )

    def test_optional_real_twitter_sec_contract(self) -> None:
        env_path = os.environ.get("CONTRACT_FSM_TWITTER_TXT", "").strip()
        if not env_path or not Path(env_path).is_file():
            self.skipTest("Set CONTRACT_FSM_TWITTER_TXT to run against local SEC filing copy")
        text, _ = l1.extract_text(Path(env_path))
        report = l1.analyze_contract(text, suffix=".txt")
        self.assertEqual(report["stats"]["section_count"], 85)
        self.assertEqual(report["stats"]["broken_internal_ref_count"], 1)
        self.assertEqual(report["missing_references"]["broken_internal"][0]["ref"], "Section 5.12")
        self.assertEqual(report["stats"]["external_statute_ref_count"], 2)
        self.assertEqual(report["stats"]["placeholder_count"], 0)
        self.assertIn("$54.20", report["anchors"]["money_en"])
        self.assertIn("$1,000,000,000", report["anchors"]["money_en"])
        self.assertTrue(
            any("Specified Provisions" in h["excerpt"] for h in report["direct_binding_scan"])
        )


class TestL3VerifyContractFSM(unittest.TestCase):
    def test_twitter_musk_golden_regression(self) -> None:
        spec = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        res = l3.verify_spec_dict(spec)
        base = res["baseline"]
        pat = res["patched"]
        reg = res["regression"]

        # Exact baseline metrics
        self.assertEqual(base["reachable_states"], 239)
        self.assertEqual(base["terminal_paths"], 130)
        self.assertEqual(base["deadlock_count"], 0)
        self.assertEqual(base["adversary_lock_in_count"], 88)
        self.assertAlmostEqual(base["adversary_lock_in_pct"], 36.8, places=1)
        self.assertEqual(base["bad_terminal_count"], 40)
        self.assertAlmostEqual(base["bad_terminal_pct"], 30.8, places=1)
        self.assertEqual(base["total_rules"], 30)
        self.assertEqual(base["fired_rules"], 30)
        self.assertEqual(len(base["dead_transitions"]), 0)

        dist = {row["outcome"]: row["count"] for row in base["outcome_distribution"]}
        self.assertEqual(dist, {
            "CLOSED_44B_NORMAL": 32,
            "BUYER_WALK_1B_SELLER_CHOICE": 32,
            "BUYER_FORCED_44B": 32,
            "BUYER_WALK_1B_BANK_COLLAPSE": 16,
            "CLEAN_EXIT_0": 7,
            "MUTUAL_BREACH_LIMBO": 4,
            "SPLIT_FORUM_STALL": 4,
            "SELLER_PAYS_1B_COMPETING": 2,
            "VOTE_FAIL_NO_TAIL_FEE_0": 1,
        })

        probe_hits = {p["id"]: p["hit_count"] for p in base["risk_probes"]}
        self.assertEqual(probe_hits, {
            "P01": 32,
            "P02": 72,
            "P03": 4,
            "P04": 8,
            "P05": 4,
            "P06": 48,
            "P07": 62,
            "P08": 1,
        })
        for p in base["risk_probes"]:
            self.assertGreater(len(p["shortest_path"]), 0)

        # Exact patch regression metrics
        self.assertEqual(pat["reachable_states"], 171)
        self.assertEqual(pat["terminal_paths"], 98)
        self.assertEqual(pat["deadlock_count"], 0)
        self.assertEqual(pat["adversary_lock_in_count"], 0)
        self.assertEqual(pat["bad_terminal_count"], 0)
        self.assertEqual(len(pat["dead_transitions"]), 0)
        self.assertTrue(reg["regression_passed"])

    def test_broken_chain_deadlock_detection(self) -> None:
        spec = {
            "meta": {"title": "Broken Chain Contract"},
            "initial_state": {"phase": "PAID", "registered": False, "outcome": "ACTIVE"},
            "bad_outcomes": ["FORFEITED"],
            "outcome_labels": {"DONE": "Completed", "FORFEITED": "Funds lost"},
            "transitions": [
                {
                    "id": "T1",
                    "clause": "Art 3.1",
                    "label": "Adversary refuses registration with no contractual deadline",
                    "actor": "adversary",
                    "when": {"phase": "PAID"},
                    "set": {"phase": "STUCK_WAIT"},
                },
                {
                    "id": "T2",
                    "clause": "Art 3.2",
                    "label": "Registration succeeds",
                    "actor": "external",
                    "when": {"phase": "PAID", "registered": True},
                    "set": {"phase": "END", "outcome": "DONE"},
                },
            ],
        }
        res = l3.verify_spec_dict(spec)
        base = res["baseline"]
        self.assertEqual(base["deadlock_count"], 1)
        self.assertEqual(base["deadlocks"][0]["state"]["phase"], "STUCK_WAIT")
        self.assertEqual(len(base["deadlocks"][0]["shortest_path"]), 1)
        # T2 never fired (registered stays False)
        self.assertEqual([d["id"] for d in base["dead_transitions"]], ["T2"])
        # Both STUCK_WAIT (deadlock) and PAID (adversary can force STUCK_WAIT with no self escape) are locked
        self.assertEqual(base["adversary_lock_in_count"], 2)

    def test_adversary_concession_not_counted_as_escape(self) -> None:
        spec = {
            "meta": {"title": "Adversary Choice Trap"},
            "initial_state": {"phase": "START", "outcome": "ACTIVE"},
            "bad_outcomes": ["TRAP"],
            "outcome_labels": {"GOOD": "Safe exit", "TRAP": "Locked loss"},
            "transitions": [
                {
                    "id": "A1",
                    "clause": "Sec 1",
                    "actor": "adversary",
                    "when": {"phase": "START"},
                    "set": {"phase": "END", "outcome": "TRAP"},
                },
                {
                    "id": "A2",
                    "clause": "Sec 2",
                    "actor": "adversary",
                    "when": {"phase": "START"},
                    "set": {"phase": "END", "outcome": "GOOD"},
                },
            ],
        }
        # Adversary voluntarily choosing GOOD is NOT a self escape -> START is locked
        res = l3.verify_spec_dict(spec)
        self.assertEqual(res["baseline"]["adversary_lock_in_count"], 2)  # START + TRAP

        # Add unilateral self escape via external patch -> START is no longer locked
        patch = {
            "description": "Grant self unilateral safe exit",
            "add_transitions": [
                {
                    "id": "S1",
                    "clause": "Sec 3",
                    "actor": "self",
                    "when": {"phase": "START"},
                    "set": {"phase": "END", "outcome": "GOOD"},
                }
            ],
        }
        res2 = l3.verify_spec_dict(spec, external_patch=patch)
        self.assertEqual(res2["patched"]["adversary_lock_in_count"], 1)  # Only TRAP terminal itself

    def test_predicates_and_validation_errors(self) -> None:
        state = {"n": 1, "flag": True, "phase": "A"}
        # Strict bool vs int equality
        self.assertFalse(l3.eval_predicate({"n": True}, state))
        self.assertFalse(l3.eval_predicate({"flag": 1}, state))
        self.assertTrue(l3.eval_predicate({"and": [{"n": {"gte": 1}}, {"or": [{"phase": "B"}, {"not": {"phase": "C"}}]}]}, state))
        self.assertTrue(l3.eval_predicate({"in": ["phase", ["A", "B"]], "not_in": ["phase", ["Z"]]}, state))

        # Validation fails fast on unknown field
        bad_spec = {
            "meta": {"title": "Bad"},
            "initial_state": {"phase": "S", "outcome": "ACTIVE"},
            "bad_outcomes": [],
            "outcome_labels": {"OK": "Ok"},
            "transitions": [
                {
                    "id": "T1",
                    "clause": "Sec 1",
                    "actor": "self",
                    "when": {"nonexistent_field": "X"},
                    "set": {"outcome": "OK"},
                }
            ],
        }
        with self.assertRaises(l3.SpecValidationError):
            l3.verify_spec_dict(bad_spec)

    def test_guard_mutation_detects_vacuous_vs_effective_guards(self) -> None:
        spec = {
            "meta": {"title": "Guard Mutation Test"},
            "initial_state": {
                "phase": "REVIEW",
                "buyer_breach": False,
                "seller_breach": False,
                "outcome": "ACTIVE",
            },
            "bad_outcomes": ["FORCED_LOSS"],
            "outcome_labels": {"SAFE_EXIT": "Safe exit", "FORCED_LOSS": "Forced loss"},
            "transitions": [
                {
                    "id": "T_SELLER_BREACH",
                    "clause": "Sec 4.1",
                    "actor": "adversary",
                    "when": {"phase": "REVIEW", "seller_breach": False},
                    "set": {"seller_breach": True},
                },
                {
                    # buyer_breach never becomes True anywhere -> vacuous guard!
                    # seller_breach == True IS effective -> removing it lets self exit before seller breaches.
                    "id": "T_SELF_EXIT",
                    "clause": "Sec 8.1(d)",
                    "actor": "self",
                    "when": {"phase": "REVIEW", "seller_breach": True, "buyer_breach": False},
                    "set": {"phase": "END", "outcome": "SAFE_EXIT"},
                },
                {
                    "id": "T_ADV_FORCE",
                    "clause": "Sec 9.9",
                    "actor": "adversary",
                    "when": {"phase": "REVIEW", "seller_breach": False},
                    "set": {"phase": "END", "outcome": "FORCED_LOSS"},
                },
            ],
        }
        res = l3.verify_spec_dict(spec, mutate_guards=True)
        gm = res["guard_mutations"]
        self.assertGreater(gm["tested_guards"], 0)
        vacuous_pairs = {(g["transition_id"], g["guard"]) for g in gm["vacuous_guards"]}
        effective_pairs = {(g["transition_id"], g["guard"]) for g in gm["effective_guards"]}
        self.assertIn(("T_SELF_EXIT", '{"buyer_breach": false}'), vacuous_pairs)
        self.assertIn(("T_SELF_EXIT", '{"seller_breach": true}'), effective_pairs)
        # Rule coverage reports both fired and blocked counts
        cov = {r["id"]: r for r in res["baseline"]["rule_coverage"]}
        self.assertGreater(cov["T_SELF_EXIT"]["fired_count"], 0)
        self.assertGreater(cov["T_SELF_EXIT"]["blocked_count"], 0)

    def test_strip_spec_for_backtranslation_cli_and_schema(self) -> None:
        spec = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        stripped = l3.strip_spec_for_backtranslation(spec, include_patch=False)
        self.assertNotIn("meta", stripped)
        self.assertNotIn("risk_probes", stripped)
        self.assertNotIn("outcome_labels", stripped)
        self.assertNotIn("patch", stripped)
        self.assertEqual(stripped["initial_state"], spec["initial_state"])
        self.assertEqual(len(stripped["transitions"]), len(spec["transitions"]))
        for tr in stripped["transitions"]:
            self.assertNotIn("label", tr)
            self.assertEqual(set(tr.keys()), {"id", "clause", "actor", "when", "set"})

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "stripped.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "verify_contract_fsm.py"),
                    "--spec",
                    str(EXAMPLE_SPEC),
                    "--strip-for-backtranslation",
                    "--no-patch",
                    "--output",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            written = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(written, stripped)


class TestL4LintReport(unittest.TestCase):
    def test_clean_report_passes(self) -> None:
        clean_md = """# 交易协议状态机审查报告

## 一、 全协议路径与终局分布总览

运行 `verify_contract_fsm.py` 遍历全部 `100` 个可达状态与 `50` 条终态路径。

| 终局类别 | 路径数 | 占比 |
| :--- | :---: | :---: |
| 正常交割 | 40 | 80.0% |
| 高危强制交割 | 10 | 20.0% |

## 二、 核心风险因果链

### 1. 缺乏单方分手权
- **触发情形**：市场下跌且未达到重大不利影响（MAE）门槛。
- **条款锁死机制**：第 8.1 条未赋予买方解约开关，第 9.9 条赋予卖方强制履行权，同时贷款价值比（LTV）超线触发补仓。
- **法律与经济后果**：买方承担全部交割敞口。
- **最小改稿补丁**：A. 文字堵漏型；B. 商业改底型。

## 三、 状态动线与补丁回归

```mermaid
flowchart TD
    S0["签约日"] -->|"买方拒付"| F1["卖方诉请强制交割"]
```

施加补丁重跑回归后，对手锁死区由 `20` 降至 `0`，失控终局由 `10` 降至 `0`。

## 四、 留给人工拍板的商业判断区

1. 反向分手费定价上限由商业团队拍板。
"""
        res = l4.lint_report_text(clean_md)
        self.assertTrue(res["passed"], res["errors"])
        self.assertEqual(res["error_count"], 0)
        self.assertEqual(res["warning_count"], 0)

    def test_dirty_report_flags_leaks_acronyms_mind_reading_and_missing_sections(self) -> None:
        dirty_md = """# 审查草稿

根据 R01 和 H1，当 buyer_willing 为假时进入 BUYER_FORCED_44B 吸引子，且未满足 MAE 但书。
买方以为只要付钱就能走人，没想到落入陷阱。
"""
        res = l4.lint_report_text(dirty_md)
        self.assertFalse(res["passed"])
        codes = {e["code"] for e in res["errors"]}
        self.assertIn("LEAKED_RULE_ID", codes)
        self.assertIn("LEAKED_SNAKE_CASE", codes)
        self.assertIn("LEAKED_ENUM_NAME", codes)
        self.assertIn("UNEXPANDED_ACRONYM", codes)
        self.assertIn("RAW_JARGON_ATTRACTOR", codes)
        self.assertIn("RAW_JARGON_PROVISO", codes)
        self.assertIn("ZH_MIND_READING", codes)
        self.assertIn("MISSING_DISTRIBUTION_OVERVIEW", codes)
        self.assertIn("MISSING_MERMAID_FLOW", codes)
        self.assertIn("MISSING_PATCH_REGRESSION", codes)


if __name__ == "__main__":
    unittest.main()
