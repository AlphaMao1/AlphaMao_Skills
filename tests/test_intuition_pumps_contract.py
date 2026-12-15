#!/usr/bin/env python3
"""Offline schema, cross-reference, and 77-card integrity tests for intuition-pumps."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "intuition-pumps"
REFS_DIR = SKILL_DIR / "references"
INDEX_PATH = REFS_DIR / "tool-index.json"
TAXONOMY_PATH = REFS_DIR / "taxonomy.md"
ROUTER_TESTS_PATH = REFS_DIR / "router-tests.md"
ROUTING_REVIEW_PATH = REFS_DIR / "routing-review.md"
TOOLS_DIR = REFS_DIR / "tools"

REQUIRED_SLOTS = {
    "most_relevant",
    "different_family",
    "concept_boundary",
    "counterintuitive_breakout",
    "low_frequency_explorer",
}

REQUIRED_CARD_HEADINGS = (
    "## 身份",
    "## 名称与思想实验",
    "## 原书机制转译",
    "## 用户模式",
    "### 触发场景",
    "### 操作步骤",
    "### 输出结构",
    "## agent 自救模式",
    "### 卡住信号",
    "### 自救动作",
    "### 轻量输出",
    "## 误用边界",
    "## 小测试问题",
    "## 测试运行结果",
)

TEMPLATE_LEAK_MARKERS = (
    "这是一张工具卡模板",
    "写清楚这个工具原本解决什么认知问题",
    "设计一个服务该工具真实用途的小测试问题",
)


def parse_taxonomy_families(taxonomy_text: str) -> set[str]:
    match = re.search(r"## 工具家族\s*\n\n\| 家族 \| 用途 \|\n\|---\|---\|\n(.*?)(?=\n## |\Z)", taxonomy_text, re.S)
    if not match:
        return set()
    families: set[str] = set()
    for line in match.group(1).splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|", line.strip())
        if m:
            families.add(m.group(1).strip())
    return families


def parse_taxonomy_high_freq(taxonomy_text: str) -> dict[str, str]:
    match = re.search(r"初始高频工具候选：\s*\n\n(.*?)(?=\n## |\Z)", taxonomy_text, re.S)
    if not match:
        return {}
    items: dict[str, str] = {}
    for line in match.group(1).splitlines():
        m = re.match(r"^-\s+(\d{3})\s+(.+?)\s*$", line.strip())
        if m:
            items[m.group(1)] = m.group(2)
    return items


class IntuitionPumpsContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        cls.taxonomy_text = TAXONOMY_PATH.read_text(encoding="utf-8")
        cls.families = parse_taxonomy_families(cls.taxonomy_text)

    def test_skill_frontmatter_and_reference_files_exist(self) -> None:
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_text.startswith("---\n"))
        self.assertRegex(skill_text, r"(?m)^name:\s*intuition-pumps\s*$")
        self.assertRegex(skill_text, r"(?m)^description:\s*.+$")

        for rel in (
            "references/tool-index.json",
            "references/taxonomy.md",
            "references/routing-review.md",
            "references/router-tests.md",
            "references/tool-card-template.md",
            "references/book-structure.md",
            "references/appendix-pump-candidates.md",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing referenced file: {rel}")

    def test_tool_index_schema_ids_uniqueness_and_aliases(self) -> None:
        self.assertIsInstance(self.index, list)
        self.assertEqual(len(self.index), 77)
        self.assertEqual([entry["id"] for entry in self.index], [f"{i:03d}" for i in range(1, 78)])

        required_fields = {
            "id",
            "short_command",
            "canonical_title",
            "aliases",
            "family",
            "slots",
            "use_when",
            "avoid_when",
            "is_high_frequency",
            "taxonomy_ref",
            "card_path",
        }
        seen_commands: set[str] = set()
        alias_owner: dict[str, str] = {}

        for entry in self.index:
            self.assertEqual(set(entry.keys()), required_fields, f"Unexpected keys in {entry.get('id')}")
            cmd = entry["short_command"]
            self.assertIsInstance(cmd, str)
            self.assertTrue(cmd.strip())
            self.assertNotIn(cmd, seen_commands, f"Duplicate short_command: {cmd}")
            seen_commands.add(cmd)

            self.assertIsInstance(entry["canonical_title"], str)
            self.assertTrue(entry["canonical_title"].strip())
            self.assertIsInstance(entry["is_high_frequency"], bool)
            self.assertIn(entry["family"], self.families, f"{entry['id']} uses unknown family {entry['family']!r}")

            for list_field in ("aliases", "slots", "use_when", "avoid_when"):
                val = entry[list_field]
                self.assertIsInstance(val, list, f"{entry['id']}.{list_field} must be a list")
                self.assertGreaterEqual(len(val), 1, f"{entry['id']}.{list_field} must be non-empty")
                for elem in val:
                    self.assertIsInstance(elem, str)
                    self.assertTrue(elem.strip())

            for slot in entry["slots"]:
                self.assertIn(slot, REQUIRED_SLOTS, f"{entry['id']} uses unknown slot {slot!r}")

            for alias in entry["aliases"]:
                key = alias.strip().lower()
                if key in alias_owner:
                    self.fail(f"Alias collision {alias!r} between {alias_owner[key]} and {entry['id']}")
                alias_owner[key] = entry["id"]

            self.assertEqual(entry["taxonomy_ref"], "references/taxonomy.md")
            self.assertEqual(entry["card_path"], f"references/tools/{entry['id']}-card.md")
            self.assertTrue((SKILL_DIR / entry["card_path"]).is_file(), f"Missing card: {entry['card_path']}")

        # No orphan card files under references/tools/
        disk_cards = sorted(p.name for p in TOOLS_DIR.glob("*.md"))
        expected_cards = [f"{i:03d}-card.md" for i in range(1, 78)]
        self.assertEqual(disk_cards, expected_cards)

    def test_taxonomy_sync_and_slot_coverage(self) -> None:
        self.assertGreaterEqual(len(self.families), 9)
        for slot in REQUIRED_SLOTS:
            self.assertIn(f"`{slot}`", self.taxonomy_text)

        # High-frequency list in taxonomy.md matches tool-index.json 1:1
        tax_high_freq = parse_taxonomy_high_freq(self.taxonomy_text)
        idx_high_freq = {e["id"]: e["short_command"] for e in self.index if e["is_high_frequency"]}
        self.assertEqual(idx_high_freq, tax_high_freq)

        # Every slot has multiple candidates, and low_frequency_explorer has non-high-frequency tools
        for slot in REQUIRED_SLOTS:
            candidates = [e for e in self.index if slot in e["slots"]]
            self.assertGreaterEqual(len(candidates), 4, f"Too few candidates for slot {slot}")

        low_freq_non_hf = [
            e for e in self.index if "low_frequency_explorer" in e["slots"] and not e["is_high_frequency"]
        ]
        self.assertGreaterEqual(len(low_freq_non_hf), 5)
        self.assertGreaterEqual(len({e["family"] for e in low_freq_non_hf}), 2)

    def test_all_77_tool_cards_complete_and_consistent_with_index(self) -> None:
        for entry in self.index:
            card_path = SKILL_DIR / entry["card_path"]
            text = card_path.read_text(encoding="utf-8")
            cid = entry["id"]

            first_line = text.splitlines()[0].strip()
            self.assertEqual(first_line, f"# {cid} {entry['short_command']}", f"Bad H1 in {card_path.name}")

            for heading in REQUIRED_CARD_HEADINGS:
                self.assertIn(heading, text, f"{card_path.name} missing heading {heading!r}")

            for marker in TEMPLATE_LEAK_MARKERS:
                self.assertNotIn(marker, text, f"{card_path.name} contains template placeholder {marker!r}")

            # Identity fields must match tool-index.json
            cmd_match = re.search(r"(?m)^-\s*中文短命令：\s*/?(.+?)\s*$", text)
            self.assertIsNotNone(cmd_match, f"{card_path.name} missing 中文短命令")
            assert cmd_match is not None
            self.assertEqual(cmd_match.group(1), entry["short_command"], f"Short command mismatch in {card_path.name}")

            fam_match = re.search(r"(?m)^-\s*工具家族：\s*(.+?)\s*$", text)
            self.assertIsNotNone(fam_match, f"{card_path.name} missing 工具家族")
            assert fam_match is not None
            self.assertEqual(fam_match.group(1), entry["family"], f"Family mismatch in {card_path.name}")

            # Test run result section must contain substantive output
            res_match = re.search(r"## 测试运行结果\s*\n(.*)\Z", text, re.S)
            self.assertIsNotNone(res_match, f"{card_path.name} missing 测试运行结果 body")
            assert res_match is not None
            self.assertGreater(len(res_match.group(1).strip()), 80, f"{card_path.name} 测试运行结果 too short")

    def test_router_tests_and_routing_review_contracts(self) -> None:
        router_text = ROUTER_TESTS_PATH.read_text(encoding="utf-8")
        review_text = ROUTING_REVIEW_PATH.read_text(encoding="utf-8")

        for slot in REQUIRED_SLOTS:
            self.assertIn(f"`{slot}`", review_text)

        case_ids = re.findall(r"(?m)^### (T\d{2})\s+", router_text)
        self.assertEqual(case_ids, [f"T{i:02d}" for i in range(1, 9)])

        valid_targets = self.families | {"低频探索"}
        for m in re.finditer(r"期望覆盖：([^\n]+)", router_text):
            parts = [p.strip().rstrip("。.") for p in re.split(r"[、,，]", m.group(1)) if p.strip()]
            self.assertGreaterEqual(len(parts), 3)
            for part in parts:
                self.assertIn(part, valid_targets, f"Unknown expected coverage tag in router-tests.md: {part!r}")


if __name__ == "__main__":
    unittest.main()
