#!/usr/bin/env python3
"""Offline JSON Canvas, translation catalog, and template contract tests for stanford-vibe-coding-course."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "stanford-vibe-coding-course"
REFS_DIR = SKILL_DIR / "references"
TEMPLATES_DIR = SKILL_DIR / "templates"
TRANSLATIONS_DIR = SKILL_DIR / "translations"

VALID_CANVAS_NODE_TYPES = {"text", "file", "link", "group"}
VALID_CANVAS_SIDES = {"top", "right", "bottom", "left"}


class StanfordCourseContractTests(unittest.TestCase):
    def test_skill_frontmatter_and_core_files_exist(self) -> None:
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertRegex(text, r"(?m)^name:\s*stanford-vibe-coding-course\s*$")
        self.assertRegex(text, r"(?m)^version:\s*\d+\.\d+\.\d+\s*$")
        self.assertRegex(text, r"(?m)^description:\s*.+$")

        for rel in (
            "references/assignments-guide.md",
            "references/content-audit.md",
            "references/course-content.md",
            "references/learning-methodology.md",
            "references/why-this-matters.md",
            "templates/course-overview.canvas",
            "templates/progress.md",
            "templates/note-template.md",
            "templates/flashcard-template.md",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing required file: {rel}")

    def test_course_overview_json_canvas_schema_and_edges(self) -> None:
        canvas = json.loads((TEMPLATES_DIR / "course-overview.canvas").read_text(encoding="utf-8"))
        nodes = canvas.get("nodes")
        edges = canvas.get("edges")
        self.assertIsInstance(nodes, list)
        self.assertIsInstance(edges, list)
        self.assertGreaterEqual(len(nodes), 14)
        self.assertGreaterEqual(len(edges), 10)

        node_ids: set[str] = set()
        for node in nodes:
            nid = node.get("id")
            self.assertIsInstance(nid, str)
            self.assertTrue(nid)
            self.assertNotIn(nid, node_ids, f"Duplicate canvas node id: {nid}")
            node_ids.add(nid)

            self.assertIn(node.get("type"), VALID_CANVAS_NODE_TYPES)
            for coord in ("x", "y"):
                self.assertIsInstance(node.get(coord), (int, float))
            for dim in ("width", "height"):
                self.assertIsInstance(node.get(dim), (int, float))
                self.assertGreater(node[dim], 0)
            if node["type"] == "text":
                self.assertIsInstance(node.get("text"), str)
                self.assertTrue(node["text"].strip())

        for expected_id in [f"week{i}" for i in range(1, 11)] + ["title", "vibe-path", "progress-link", "flashcards-link"]:
            self.assertIn(expected_id, node_ids)

        edge_ids: set[str] = set()
        for edge in edges:
            eid = edge.get("id")
            self.assertIsInstance(eid, str)
            self.assertTrue(eid)
            self.assertNotIn(eid, edge_ids, f"Duplicate canvas edge id: {eid}")
            edge_ids.add(eid)

            self.assertIn(edge.get("fromNode"), node_ids, f"Broken edge fromNode: {edge}")
            self.assertIn(edge.get("toNode"), node_ids, f"Broken edge toNode: {edge}")
            if "fromSide" in edge:
                self.assertIn(edge["fromSide"], VALID_CANVAS_SIDES)
            if "toSide" in edge:
                self.assertIn(edge["toSide"], VALID_CANVAS_SIDES)

    def test_translations_catalog_integrity_and_reference_sync(self) -> None:
        disk_files = sorted(p.name for p in TRANSLATIONS_DIR.glob("*.md"))
        self.assertEqual(len(disk_files), 45)
        disk_set = set(disk_files)

        for name in disk_files:
            content = (TRANSLATIONS_DIR / name).read_text(encoding="utf-8").strip()
            self.assertGreater(len(content), 100, f"Translation file looks empty or truncated: {name}")

        # content-audit.md must index the exact 45 translation files on disk
        audit_text = (REFS_DIR / "content-audit.md").read_text(encoding="utf-8")
        audit_files = re.findall(r"(?m)^\|\s*(week\d+_\d+_[^|\s]+\.md)\s*\|", audit_text)
        self.assertEqual(len(audit_files), len(set(audit_files)), "Duplicate entry in content-audit.md")
        self.assertEqual(set(audit_files), disk_set)

        # Every translation cited in course-content.md must exist on disk
        content_text = (REFS_DIR / "course-content.md").read_text(encoding="utf-8")
        cited_in_course = set(re.findall(r"\b(week\d+_\d+_[A-Za-z0-9_]+\.md)\b", content_text))
        self.assertGreaterEqual(len(cited_in_course), 40)
        self.assertTrue(cited_in_course.issubset(disk_set), f"Missing translations: {cited_in_course - disk_set}")

        # Every Needs Context item in content-audit.md must appear in why-this-matters.md,
        # and every stem in why-this-matters.md must resolve to a real translation file.
        needs_context = {
            m.group(1)[:-3]
            for m in re.finditer(r"(?m)^\|\s*(week\d+_\d+_[^|\s]+\.md)\s*\|\s*🔧\s*Needs Context", audit_text)
        }
        why_text = (REFS_DIR / "why-this-matters.md").read_text(encoding="utf-8")
        why_stems = set(re.findall(r"(?m)^\|\s*(week\d+_\d+_[A-Za-z0-9_]+)\s*\|", why_text))
        self.assertGreaterEqual(len(why_stems), 4)
        self.assertTrue(needs_context.issubset(why_stems), f"Missing Why-This-Matters entries: {needs_context - why_stems}")
        for stem in why_stems:
            self.assertIn(f"{stem}.md", disk_set, f"why-this-matters.md points to missing translation {stem}.md")

    def test_obsidian_templates_format_contracts(self) -> None:
        progress = (TEMPLATES_DIR / "progress.md").read_text(encoding="utf-8")
        for day in range(1, 8):
            self.assertIn(f"### Day {day}:", progress)
        self.assertGreaterEqual(progress.count("- [ ] "), 30)

        note = (TEMPLATES_DIR / "note-template.md").read_text(encoding="utf-8")
        self.assertTrue(note.startswith("---\n"))
        for field in ("created:", "source:", "tags:", "sr-due:", "sr-interval:", "sr-ease:"):
            self.assertIn(field, note)
        for heading in ("## 一句话定义", "## 详细解释", "## 我的理解", "## 复习记录"):
            self.assertIn(heading, note)

        flashcard = (TEMPLATES_DIR / "flashcard-template.md").read_text(encoding="utf-8")
        self.assertIn("#flashcards", flashcard)
        self.assertIn("::", flashcard)
        self.assertRegex(flashcard, r"==[^=\n]+==")
        self.assertNotIn("\n?\n", flashcard)


if __name__ == "__main__":
    unittest.main()
