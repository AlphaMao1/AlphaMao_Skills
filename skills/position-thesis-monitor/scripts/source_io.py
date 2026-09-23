"""Capture public source text with provenance and reproducible, complete chunks."""
from __future__ import annotations
import hashlib
import ipaddress
import json
import os
import re
import socket
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler


def digest(value):
    return hashlib.sha256(value.encode("utf-8") if isinstance(value, str) else value).hexdigest()


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.hidden = [], 0
        self.skip_tags = {"script", "style", "ix:header", "noscript", "svg"}
        self.stack = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        skip = tag in self.skip_tags or "display:none" in attrs.get("style", "").replace(" ", "").lower()
        if tag not in {"meta", "link", "br", "hr", "img", "input", "wbr", "source", "area", "base", "embed", "param", "col"}:
            self.stack.append((tag, skip))
        if skip:
            self.hidden += 1
        if not self.hidden:
            if tag in {"p", "div", "tr", "li", "h1", "h2", "h3", "h4", "br", "hr"}:
                self.parts.append("\n")
            elif tag in {"td", "th"}:
                self.parts.append(" | ")

    def handle_endtag(self, tag):
        if any(t == tag for t, _ in self.stack):
            while self.stack:
                t, skip = self.stack.pop()
                if skip:
                    self.hidden = max(0, self.hidden - 1)
                if t == tag:
                    break
        if not self.hidden and tag in {"p", "div", "tr", "li", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

    def text(self):
        lines = [re.sub(r"[ \t\xa0]+", " ", line).strip() for line in "".join(self.parts).splitlines()]
        return "\n".join(line for line in lines if line)


def html_text(raw):
    parser = TextParser()
    parser.feed(raw.decode("utf-8-sig", errors="replace"))
    return parser.text()


def chunks(text, max_chars=9000, overlap=500):
    if max_chars <= overlap or overlap < 0:
        raise ValueError("Invalid chunk dimensions")
    start = 0
    result = []
    while start < len(text):
        end = min(len(text), start + max_chars)
        if end < len(text):
            boundary = text.rfind("\n", start + max_chars // 2, end)
            if boundary > start:
                end = boundary
        result.append({"index": len(result), "start": start, "end": end, "text": text[start:end]})
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Redirect refused; register and fetch the final public URL explicitly")


def fetch(url, allowed_hosts, output_dir):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts or parsed.username or parsed.password or parsed.port not in {None, 443}:
        raise ValueError("URL is outside this plan's HTTPS source scope")
    for entry in socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(entry[4][0]).is_global:
            raise ValueError("Source must resolve to a public address")
    ua = "PTM/2.0 public-source reader"
    if parsed.hostname.endswith("sec.gov"):
        ua = os.environ.get("EDGAR_IDENTITY", "")
        if "@" not in ua:
            raise ValueError("SEC source needs existing EDGAR_IDENTITY; never invent an identity")
    request = Request(url, headers={"User-Agent": ua, "Accept": "text/html,text/plain,application/json"})
    with build_opener(NoRedirect()).open(request, timeout=25) as response:
        body = response.read(12_000_001)
        content_type = response.headers.get("Content-Type", "")
    if len(body) > 12_000_000:
        raise ValueError("Source exceeds this capture budget")
    if "pdf" in content_type or body.startswith(b"%PDF"):
        raise ValueError("PDF needs text extraction with page anchors before ingestion")
    text = html_text(body) if b"<html" in body[:2000].lower() or "html" in content_type else body.decode("utf-8-sig")
    if len(text.strip()) < 50:
        raise ValueError("Source yielded insufficient text")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    ident = digest(body)
    (output_dir / f"{ident}.raw").write_bytes(body)
    (output_dir / f"{ident}.txt").write_text(text, encoding="utf-8")
    receipt = {"source_url": url, "sha256": ident, "text_sha256": digest(text), "retrieved_at": datetime.now(timezone.utc).isoformat(), "content_type": content_type, "raw_file": f"{ident}.raw", "text_file": f"{ident}.txt"}
    (output_dir / f"{ident}.capture.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    return receipt
