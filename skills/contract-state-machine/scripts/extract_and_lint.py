#!/usr/bin/env python3
"""L1 Deterministic Contract Text Extractor & Static Linter.

Zero third-party dependencies (Python 3.10+ stdlib only).
Supports .txt, .md, .htm/.html, and .docx (strips Word <w:del> tracked deletions,
accepts <w:ins> insertions, and extracts <w:comment> annotations).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _w(tag: str) -> str:
    return f"{{{W_NS}}}{tag}"


class _HTMLTextExtractor(HTMLParser):
    """Minimal stdlib HTML-to-text extractor preserving block line breaks."""

    BLOCK_TAGS = {
        "p", "div", "tr", "li", "br", "hr", "section", "article",
        "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "pre",
    }
    SKIP_TAGS = {"script", "style", "noscript", "head"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
        elif self._skip_depth == 0:
            if t in self.BLOCK_TAGS:
                self._chunks.append("\n")
            elif t in {"td", "th"}:
                self._chunks.append(" | ")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif self._skip_depth == 0 and t in self.BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._chunks.append(data)

    def get_text(self) -> str:
        raw = html.unescape("".join(self._chunks))
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.splitlines()]
        cleaned: list[str] = []
        blank_run = 0
        for line in lines:
            if not line:
                blank_run += 1
                if blank_run <= 1:
                    cleaned.append("")
            else:
                blank_run = 0
                cleaned.append(line)
        return "\n".join(cleaned).strip() + "\n"


def _collect_text_only(elem: ET.Element, text_tag: str) -> str:
    parts: list[str] = []
    for node in elem.iter():
        if node.tag == text_tag and node.text:
            parts.append(node.text)
        elif node.tag == _w("tab"):
            parts.append("\t")
        elif node.tag in {_w("br"), _w("cr")}:
            parts.append("\n")
    return "".join(parts)


def _extract_docx(path: Path) -> tuple[str, dict[str, Any]]:
    """Extract baseline text from .docx: strip <w:del>, accept <w:ins>, extract comments."""
    insertions: list[dict[str, str]] = []
    deletions: list[dict[str, str]] = []
    comments: list[dict[str, str]] = []
    active_comments: set[str] = set()
    comment_quotes: dict[str, list[str]] = {}

    skip_tags = {
        _w("pPr"), _w("rPr"), _w("tblPr"), _w("tblGrid"),
        _w("trPr"), _w("tcPr"), _w("sectPr"), _w("instrText"),
        _w("fldChar"), _w("bookmarkStart"), _w("bookmarkEnd"),
    }

    def walk_inline(elem: ET.Element, buf: list[str]) -> None:
        tag = elem.tag
        if tag in skip_tags:
            return
        if tag == _w("commentRangeStart"):
            cid = elem.attrib.get(_w("id"))
            if cid is not None:
                active_comments.add(cid)
                comment_quotes.setdefault(cid, [])
            return
        if tag == _w("commentRangeEnd"):
            cid = elem.attrib.get(_w("id"))
            if cid is not None:
                active_comments.discard(cid)
            return
        if tag == _w("del"):
            del_text = _collect_text_only(elem, _w("delText")).strip()
            if del_text:
                deletions.append({
                    "author": elem.attrib.get(_w("author"), ""),
                    "date": elem.attrib.get(_w("date"), ""),
                    "text": del_text,
                })
            return
        if tag == _w("ins"):
            ins_buf: list[str] = []
            for child in elem:
                walk_inline(child, ins_buf)
            ins_text = "".join(ins_buf)
            if ins_text.strip():
                insertions.append({
                    "author": elem.attrib.get(_w("author"), ""),
                    "date": elem.attrib.get(_w("date"), ""),
                    "text": ins_text.strip(),
                })
            buf.append(ins_text)
            return
        if tag == _w("t"):
            txt = elem.text or ""
            buf.append(txt)
            for cid in active_comments:
                comment_quotes[cid].append(txt)
            return
        if tag == _w("tab"):
            buf.append("\t")
            return
        if tag in {_w("br"), _w("cr")}:
            buf.append("\n")
            return
        for child in elem:
            walk_inline(child, buf)

    def extract_block_children(container: ET.Element, out_lines: list[str]) -> None:
        for child in container:
            if child.tag == _w("p"):
                buf: list[str] = []
                walk_inline(child, buf)
                text = "".join(buf)
                for subline in text.splitlines() or [""]:
                    out_lines.append(subline.rstrip())
            elif child.tag == _w("tbl"):
                for tr in child.findall(_w("tr")):
                    cells: list[str] = []
                    for tc in tr.findall(_w("tc")):
                        cell_lines: list[str] = []
                        extract_block_children(tc, cell_lines)
                        cells.append(" ".join(x.strip() for x in cell_lines if x.strip()))
                    row = " | ".join(cells).strip()
                    if row:
                        out_lines.append(row)
            elif child.tag == _w("sdt"):
                sdt_content = child.find(_w("sdtContent"))
                if sdt_content is not None:
                    extract_block_children(sdt_content, out_lines)

    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            raise ValueError(f"Invalid .docx archive (missing word/document.xml): {path}")
        doc_root = ET.fromstring(zf.read("word/document.xml"))
        body = doc_root.find(_w("body"))
        lines: list[str] = []
        if body is not None:
            extract_block_children(body, lines)

        if "word/comments.xml" in zf.namelist():
            c_root = ET.fromstring(zf.read("word/comments.xml"))
            for c_elem in c_root.findall(_w("comment")):
                cid = c_elem.attrib.get(_w("id"), "")
                c_text = _collect_text_only(c_elem, _w("t")).strip()
                quote = "".join(comment_quotes.get(cid, [])).strip()
                comments.append({
                    "id": cid,
                    "author": c_elem.attrib.get(_w("author"), ""),
                    "date": c_elem.attrib.get(_w("date"), ""),
                    "quote": quote,
                    "text": c_text,
                })

    meta = {
        "tracked_insertions_count": len(insertions),
        "tracked_deletions_count": len(deletions),
        "comments_count": len(comments),
        "tracked_insertions": insertions[:50],
        "tracked_deletions": deletions[:50],
        "comments": comments,
    }
    return "\n".join(lines).rstrip() + "\n", meta


def extract_text(path: Path) -> tuple[str, dict[str, Any]]:
    """Extract clean baseline text from .txt, .md, .htm/.html, or .docx."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return _extract_docx(path)

    raw_bytes = path.read_bytes()
    text: str | None = None
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError(f"Unable to decode file: {path}")

    if suffix in {".htm", ".html"}:
        parser = _HTMLTextExtractor()
        parser.feed(text)
        parser.close()
        return parser.get_text(), {}

    return text.replace("\r\n", "\n").replace("\r", "\n"), {}


_CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000}


def _cn_to_int(token: str) -> int | None:
    if token.isdigit():
        return int(token)
    if not all(ch in _CN_DIGITS or ch in _CN_UNITS for ch in token):
        return None
    total = 0
    num = 0
    for ch in token:
        if ch in _CN_DIGITS:
            num = _CN_DIGITS[ch]
        else:
            unit = _CN_UNITS[ch]
            if num == 0 and unit == 10:
                num = 1
            total += num * unit
            num = 0
    return total + num


def _normalize_zh_clause(raw: str) -> str:
    """Canonicalize '第一条' and '第1条' to '第1条', preserving decimals like '第5.2条'."""
    m = re.fullmatch(r"第([一二三四五六七八九十百千零〇\d]+)(?:\.(\d+))?条", raw.strip())
    if not m:
        return raw.strip()
    num = _cn_to_int(m.group(1))
    if num is None:
        return raw.strip()
    if m.group(2):
        return f"第{num}.{m.group(2)}条"
    return f"第{num}条"


def detect_body_start(lines: list[str]) -> int:
    """Return 0-based line index where main operative contract body begins (skipping TOC)."""
    n = len(lines)
    toc_idx: int | None = None
    scan_limit = max(30, int(n * 0.35))
    for i in range(min(n, scan_limit)):
        s = lines[i].strip()
        if re.fullmatch(r"(?:TABLE\s+OF\s+CONTENTS|目\s*录)", s, re.I):
            toc_idx = i
            break

    search_start = toc_idx + 5 if toc_idx is not None else 50
    if search_start < n:
        for i in range(search_start, n):
            s = lines[i].strip()
            if re.match(r"^THIS\s+[A-Z0-9,\-\s]{0,60}(?:AGREEMENT|CONTRACT|DEED|INDENTURE|PLAN)\b", s):
                return i
            if toc_idx is not None and re.match(r"^(?:本协议由以下各方|鉴于[：:]?)", s):
                return i

    if toc_idx is not None:
        for i in range(toc_idx + 5, n):
            s = lines[i].strip()
            if re.match(r"^(?:ARTICLE\s+(?:I|1)\b|第一[章节条])", s) and not re.search(r"(?:\.{3,}|…{2,})\s*\d+\s*$", s):
                window = lines[i : min(n, i + 6)]
                if not any(w.strip() == "|" for w in window):
                    return i
    return 0


def analyze_contract(text: str, *, suffix: str = ".txt", docx_meta: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run L1 static deterministic checks on extracted contract baseline text."""
    lines = text.splitlines()
    body_start = detect_body_start(lines)
    body_lines = lines[body_start:]
    body_text = "\n".join(body_lines)

    # 1. Section headers (English + Chinese)
    en_sections: dict[str, int] = {}
    zh_sections: dict[str, int] = {}
    zh_section_raw: dict[str, str] = {}

    prev_nonempty = ""
    for lineno, line in enumerate(body_lines, start=body_start + 1):
        stripped = line.strip()
        if not stripped:
            continue
        m_en = re.match(r"^Section\s+(\d+\.\d+)(?:$|\.\s+[A-Z\"“\u4e00-\u9fff]|\s+[A-Z\"“\u4e00-\u9fff])", stripped)
        is_wrapped_cite = bool(re.search(
            r"(?:\b(?:in|of|to|under|by|with|from|and|or|see|than|per|through|pursuant\s+to|set\s+forth\s+in|defined\s+in|referenced\s+in)|,)\s*$",
            prev_nonempty,
            re.I,
        ))
        if m_en and not is_wrapped_cite:
            sec_id = m_en.group(1)
            if sec_id not in en_sections:
                en_sections[sec_id] = lineno
            prev_nonempty = stripped
            continue
        m_zh = re.match(r"^(第[一二三四五六七八九十百千零〇\d]+(?:\.\d+)?条)(?:\s|[：:（(【\u4e00-\u9fff]|$)", stripped)
        if m_zh:
            canon = _normalize_zh_clause(m_zh.group(1))
            if canon not in zh_sections:
                zh_sections[canon] = lineno
                zh_section_raw[canon] = m_zh.group(1)
            prev_nonempty = stripped
            continue
        m_zh_num = re.match(r"^(\d+\.\d+)\s+[\u4e00-\u9fff]", stripped)
        if m_zh_num:
            canon = f"第{m_zh_num.group(1)}条"
            if canon not in zh_sections:
                zh_sections[canon] = lineno
                zh_section_raw[canon] = m_zh_num.group(1)
        prev_nonempty = stripped

    # 2. Internal cross-reference verification
    missing_refs: list[dict[str, Any]] = []
    seen_missing: set[str] = set()

    if en_sections:
        for m in re.finditer(r"\bSection\s+(\d+\.\d+)\b", body_text):
            sec = m.group(1)
            if sec not in en_sections and sec not in seen_missing:
                ctx_start = max(0, m.start() - 60)
                ctx_before = body_text[ctx_start : m.start()]
                likely_statute = bool(re.search(
                    r"(?:Treasury\s+Regulations?|Internal\s+Revenue\s+Code|Code|Rule|Regulation|Act|DGCL|U\.S\.C\.|C\.F\.R\.)",
                    ctx_before,
                    re.I,
                ))
                seen_missing.add(sec)
                missing_refs.append({
                    "ref": f"Section {sec}",
                    "section_id": sec,
                    "likely_external_statute": likely_statute,
                    "context": body_text[max(0, m.start() - 35) : min(len(body_text), m.end() + 25)].replace("\n", " ").strip(),
                })

    if zh_sections:
        for m in re.finditer(r"(第[一二三四五六七八九十百千零〇\d]+(?:\.\d+)?条)", body_text):
            raw_ref = m.group(1)
            canon = _normalize_zh_clause(raw_ref)
            if canon not in zh_sections and canon not in seen_missing:
                ctx_before = body_text[max(0, m.start() - 30) : m.start()]
                likely_statute = bool(re.search(r"《[^》]{1,30}》\s*$", ctx_before))
                # Also skip sub-clause reference 第X.Y条 when parent 第X条 exists
                parent = re.sub(r"\.\d+条$", "条", canon)
                if parent != canon and parent in zh_sections:
                    continue
                seen_missing.add(canon)
                missing_refs.append({
                    "ref": raw_ref,
                    "section_id": canon,
                    "likely_external_statute": likely_statute,
                    "context": body_text[max(0, m.start() - 25) : min(len(body_text), m.end() + 25)].replace("\n", " ").strip(),
                })

    # 3. Financial, ratio, and date anchors
    en_money = sorted(set(re.findall(r"\$[\d,]+(?:\.\d+)?(?:\s*(?:billion|million|thousand))?", body_text, re.I)))
    zh_money = sorted(set(
        m.group(0).strip()
        for m in re.finditer(
            r"(?:人民币|美元|港币|RMB|CNY|USD|HKD|¥)?\s*[\d,]+(?:\.\d+)?\s*(?:亿元|万元|千元|亿美元|万美元|元)",
            body_text,
        )
    ))
    ratios = sorted(set(re.findall(r"(?<![\d.])\d+(?:\.\d+)?%", body_text) + re.findall(r"百分之[一二三四五六七八九十百零点\d]+", body_text)))
    en_dates = sorted(set(
        " ".join(d.split())
        for d in (
            re.findall(
                r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}\b",
                body_text,
            )
            + re.findall(r"\b\d{4}-\d{2}-\d{2}\b", body_text)
        )
    ))
    zh_dates = sorted(set(re.findall(r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日", body_text)))

    # 4. Unfilled placeholders
    placeholder_patterns = [
        re.compile(r"\[[●•\s_\*]{1,20}\]"),
        re.compile(r"【[●•\s_\*]{0,20}】"),
        re.compile(r"\[(?:TBD|TBC|TO\s+BE\s+DETERMINED|INSERT[^\]]{0,30}|待定|待填|待补充|空白|填写[^\]]{0,20})\]", re.I),
        re.compile(r"【(?:待定|待填|待补充|空白|填写[^】]{0,20})】"),
        re.compile(r"\b(?:TBD|TBC)\b"),
        re.compile(r"(?<!_)___+(?!_)"),
        re.compile(r"(?:待定|待补充|待确认)"),
    ]
    placeholders: list[dict[str, Any]] = []
    for lineno, line in enumerate(body_lines, start=body_start + 1):
        stripped = line.strip()
        if re.fullmatch(r"[_=\-\s|]+", stripped):
            continue
        for pat in placeholder_patterns:
            for m in pat.finditer(line):
                placeholders.append({
                    "line": lineno,
                    "token": m.group(0),
                    "context": stripped[:140],
                })
        # Generic short bracket blanks for non-markdown contracts
        if suffix != ".md":
            for m in re.finditer(r"\[([^\]]{1,40})\](?!\()", line):
                inner = m.group(1).strip()
                if re.fullmatch(r"[0-9a-zA-Z]{1,2}", inner):
                    continue
                if any(p["line"] == lineno and p["token"] == m.group(0) for p in placeholders):
                    continue
                placeholders.append({
                    "line": lineno,
                    "token": m.group(0),
                    "context": stripped[:140],
                })

    # 5. Preamble & signature-block personal direct-binding scan
    preamble_end = min(len(body_lines), 35)
    sig_start = max(0, len(body_lines) - 60)
    for idx in range(len(body_lines) - 1, -1, -1):
        if re.search(r"(?:IN\s+WITNESS\s+WHEREOF|签署页|签字盖章|以下无正文|本协议由以下各方签署)", body_lines[idx], re.I):
            sig_start = idx
            break

    direct_binding_hits: list[dict[str, Any]] = []
    seen_binding: set[tuple[int, str]] = set()

    # Check multi-line preamble specifically for "solely for purposes of Sections ..."
    preamble_joined = " ".join(l.strip() for l in body_lines[:15])
    m_spec = re.search(
        r"(solely\s+for\s+purposes\s+of\s+Sections?\s+[\d.,()\sa-zA-Z]+?\([^)]*Provisions[^)]*\)|solely\s+for\s+purposes\s+of\s+Sections?\s+[\d.,()\s]+(?:and\s+[\d.()]+)?)",
        preamble_joined,
        re.I,
    )
    if m_spec:
        direct_binding_hits.append({
            "zone": "preamble",
            "line": body_start + 1,
            "cue": "solely for purposes of (Specified Provisions)",
            "excerpt": m_spec.group(1).strip(),
        })
        seen_binding.add((body_start + 1, "solely for purposes of"))

    binding_patterns = [
        ("EN_PERSONAL_SCOPE", re.compile(r"\b(?:Guarantor|Equity\s+Investor|jointly\s+and\s+severally|personally\s+bound|Specified\s+Provisions)\b", re.I)),
        ("ZH_PERSONAL_BINDING", re.compile(r"(?:实际控制人|实控人|创始人|控股股东|自然人|个人连带|连带责任保证|连带保证|无限连带|仅就第[^，。；\n]{1,30}条|担保人)")),
    ]
    for offset, line in enumerate(body_lines):
        lineno = body_start + 1 + offset
        if offset < preamble_end:
            zone = "preamble"
        elif offset >= sig_start:
            zone = "signature_block"
        else:
            zone = "body"
        # Scan preamble + signature block broadly; in middle body scan only high-signal personal liability cues
        for cue_name, pat in binding_patterns:
            m = pat.search(line)
            if not m:
                continue
            if zone == "body" and not re.search(r"(?:solely\s+for\s+purposes|个人连带|连带责任保证|无限连带|仅就第.+条|Guarantor)", line, re.I):
                continue
            key = (lineno, m.group(0).lower())
            if key in seen_binding:
                continue
            seen_binding.add(key)
            direct_binding_hits.append({
                "zone": zone,
                "line": lineno,
                "cue": f"{cue_name}:{m.group(0)}",
                "excerpt": line.strip()[:180],
            })

    section_index = en_sections if len(en_sections) >= len(zh_sections) else {
        zh_section_raw[k]: v for k, v in zh_sections.items()
    }
    internal_broken = [r for r in missing_refs if not r["likely_external_statute"]]
    external_statute_refs = [r for r in missing_refs if r["likely_external_statute"]]

    return {
        "stats": {
            "total_lines": len(lines),
            "body_start_line": body_start + 1,
            "body_lines": len(body_lines),
            "total_chars": len(text),
            "section_count": len(section_index),
            "broken_internal_ref_count": len(internal_broken),
            "external_statute_ref_count": len(external_statute_refs),
            "placeholder_count": len(placeholders),
            "direct_binding_hit_count": len(direct_binding_hits),
        },
        "docx_review": docx_meta or {},
        "sections": section_index,
        "missing_references": {
            "broken_internal": internal_broken,
            "likely_external_statutes": external_statute_refs,
        },
        "anchors": {
            "money_en": en_money,
            "money_zh": zh_money,
            "ratios": ratios,
            "dates_en": en_dates,
            "dates_zh": zh_dates,
        },
        "placeholders": placeholders,
        "direct_binding_scan": direct_binding_hits[:40],
    }


def format_human_report(path: Path, report: dict[str, Any]) -> str:
    st = report["stats"]
    out = [
        "=" * 70,
        f"  L1 Static Contract Lint: {path.name}",
        "=" * 70,
        f"Lines / Body Start     : {st['total_lines']:,} lines (body starts at L{st['body_start_line']})",
        f"Indexed Sections       : {st['section_count']}",
        f"Broken Internal Refs   : {st['broken_internal_ref_count']} (plus {st['external_statute_ref_count']} likely external statutory citations)",
        f"Unfilled Placeholders  : {st['placeholder_count']}",
        f"Direct-Binding Cues    : {st['direct_binding_hit_count']}",
    ]

    docx_info = report.get("docx_review") or {}
    if docx_info:
        out.append(
            f"Word Tracked Changes   : +{docx_info.get('tracked_insertions_count', 0)} accepted / "
            f"-{docx_info.get('tracked_deletions_count', 0)} stripped / "
            f"{docx_info.get('comments_count', 0)} comments extracted"
        )

    anchors = report["anchors"]
    money = anchors["money_en"] + anchors["money_zh"]
    dates = anchors["dates_en"] + anchors["dates_zh"]
    def _fmt_list(items: list[str], limit: int = 25) -> str:
        head = ", ".join(items[:limit])
        return f"{head} ... (+{len(items) - limit} more)" if len(items) > limit else head

    if money:
        out.append(f"Money Anchors ({len(money):>2})     : {_fmt_list(money)}")
    if anchors["ratios"]:
        out.append(f"Ratio Anchors ({len(anchors['ratios']):>2})     : {_fmt_list(anchors['ratios'])}")
    if dates:
        out.append(f"Date Anchors  ({len(dates):>2})     : {_fmt_list(dates)}")

    broken = report["missing_references"]["broken_internal"]
    ext = report["missing_references"]["likely_external_statutes"]
    if broken:
        out.append("\n[Broken Internal Cross-References]")
        for item in broken[:20]:
            out.append(f"  - {item['ref']}  |  {item['context']}")
    if ext:
        out.append("\n[Unmatched Refs (Likely External Statutes)]")
        for item in ext[:10]:
            out.append(f"  - {item['ref']}  |  {item['context']}")

    if report["placeholders"]:
        out.append("\n[Unfilled Placeholders]")
        for item in report["placeholders"][:20]:
            out.append(f"  - L{item['line']}: {item['token']}  |  {item['context']}")

    if report["direct_binding_scan"]:
        out.append("\n[Preamble / Signature / Direct-Binding Scan]")
        for item in report["direct_binding_scan"][:15]:
            out.append(f"  - [{item['zone']}] L{item['line']} ({item['cue']}): {item['excerpt']}")

    if docx_info.get("comments"):
        out.append("\n[Extracted Word Comments]")
        for c in docx_info["comments"][:15]:
            q = f' on "{c["quote"]}"' if c.get("quote") else ""
            out.append(f"  - #{c['id']} {c['author']}{q}: {c['text']}")

    out.append("=" * 70)
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="L1 static contract extractor and linter (.txt, .md, .htm/.html, .docx)."
    )
    parser.add_argument("input", help="Path to contract file (.txt, .md, .htm, .html, .docx)")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON report")
    parser.add_argument("--dump-text", metavar="PATH", help="Save clean extracted baseline plain text to PATH")
    args = parser.parse_args(argv)

    path = Path(args.input).resolve()
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2

    text, docx_meta = extract_text(path)
    if args.dump_text:
        dump_path = Path(args.dump_text)
        dump_path.parent.mkdir(parents=True, exist_ok=True)
        dump_path.write_text(text, encoding="utf-8")

    report = analyze_contract(text, suffix=path.suffix.lower(), docx_meta=docx_meta)
    report["source_file"] = str(path)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_human_report(path, report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
