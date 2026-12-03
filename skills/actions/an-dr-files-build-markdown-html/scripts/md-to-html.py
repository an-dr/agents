"""Convert a Markdown file into one HTML page in the repository report style, word for word."""

from __future__ import annotations

import argparse
import datetime
import html
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path


CHROME = 'data-md-chrome'
NOTE_RE = re.compile(r"^\s*(?:\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]|\*\*(Note|Tip|Important|Warning|Caution):?\*\*:?)", re.I)
FENCE_RE = re.compile(r"^(\s{0,3})(`{3,}|~{3,})\s*([^`\s]*).*$")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
ITEM_RE = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])(\s+|$)(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
REFDEF_RE = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*<?(\S+?)>?(?:\s+[\"'(].*[\"')])?\s*$")
HTML_BLOCK_RE = re.compile(r"^\s{0,3}<(/?[a-zA-Z][a-zA-Z0-9-]*|!--)")
INLINE_TAG_RE = re.compile(r"<(/?[a-zA-Z][a-zA-Z0-9-]*(\s[^<>]*)?/?|!--[\s\S]*?--)>")

STYLE = """
.md-doc { line-height: 1.65; }
.md-doc h1 { margin: 0 0 .3rem; }
.md-doc h2 { margin-top: 2.4rem; }
.md-doc h3, .md-doc h4, .md-doc h5, .md-doc h6 { margin: 1.6rem 0 .5rem; }
.md-doc h2 a.md-anchor, .md-doc h3 a.md-anchor { text-decoration: none; color: var(--brand-muted); margin-left: .4rem; visibility: hidden; }
.md-doc h2:hover a.md-anchor, .md-doc h3:hover a.md-anchor { visibility: visible; }
.md-doc li + li { margin-top: .25rem; }
.md-doc li.md-task { list-style: none; }
.md-doc li.md-task input { margin: 0 .45rem 0 -1.3rem; }
.md-doc blockquote { margin: 1rem 0; padding: .2rem 1rem; border-left: 3px solid var(--brand-rule); color: var(--brand-muted); }
.md-doc code { font-family: var(--brand-mono); background: var(--brand-paper); border: 1px solid var(--brand-rule); border-radius: 4px; padding: 0 .3em; font-size: .9em; }
.md-doc pre code { border: 0; padding: 0; background: none; }
.md-doc pre:not(.mermaid) { background: var(--brand-paper); border: 1px solid var(--brand-rule); border-radius: 6px; padding: .8rem 1rem; margin: 0; }
.md-scroll { overflow-x: auto; margin: 1rem 0; }
.md-doc table { border-collapse: collapse; width: 100%; }
.md-doc th, .md-doc td { border: 1px solid var(--brand-rule); padding: .4rem .7rem; vertical-align: top; }
.md-doc th { background: var(--brand-paper); text-align: left; }
.md-doc tbody tr:nth-child(even) td { background: var(--brand-lift); }
.md-doc img { max-width: 100%; }
.md-doc hr { border: 0; border-top: 1px solid var(--brand-rule); margin: 2rem 0; }
.md-toc ol { margin: .3rem 0; padding-left: 1.2rem; }
.md-toc > ol { padding-left: 1rem; }
.md-meta { font-size: .85rem; margin: 0 0 1.5rem; }
"""


def slugify(text: str, used: dict[str, int]) -> str:
    base = re.sub(r"[^\w\s-]", "", text.lower()).strip()
    base = re.sub(r"[\s]+", "-", base) or "section"
    count = used.get(base, 0)
    used[base] = count + 1
    return base if count == 0 else f"{base}-{count}"


class Converter:
    def __init__(self, refs: dict[str, tuple[str, str]]):
        self.refs = refs
        self.headings: list[tuple[int, str, str]] = []
        self.used: dict[str, int] = {}

    # ---------- inline ----------
    def inline(self, text: str) -> str:
        keep: list[str] = []

        def stash(value: str) -> str:
            keep.append(value)
            return f"\x00{len(keep) - 1}\x00"

        text = re.sub(r"(`+)(.+?)\1", lambda m: stash(f"<code>{html.escape(m.group(2).strip() if m.group(2).strip() else m.group(2))}</code>"), text)
        text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|<>~])", lambda m: stash(html.escape(m.group(1))), text)
        text = re.sub(r"<((?:https?|mailto|ftp):[^\s<>]+)>", lambda m: stash(f'<a href="{html.escape(m.group(1))}">{html.escape(m.group(1))}</a>'), text)
        text = INLINE_TAG_RE.sub(lambda m: stash(m.group(0)), text)
        text = html.escape(text, quote=False)

        def url(raw: str) -> str:
            raw = raw.strip()
            if raw.startswith("<") and raw.endswith(">"):
                raw = raw[1:-1]
            return html.escape(html.unescape(raw))

        def image(m: re.Match[str]) -> str:
            title = f' title="{m.group(3)}"' if m.group(3) else ""
            return stash(f'<img src="{url(m.group(2))}" alt="{m.group(1)}"{title}>')

        text = re.sub(r'!\[([^\]]*)\]\(\s*(\S+?)(?:\s+"(.*?)")?\s*\)', image, text)
        text = re.sub(r"!\[([^\]]*)\]\[([^\]]*)\]", lambda m: self.ref(m, image=True, stash=stash), text)

        def link(m: re.Match[str]) -> str:
            title = f' title="{m.group(3)}"' if m.group(3) else ""
            return f'<a href="{url(m.group(2))}"{title}>{m.group(1)}</a>'

        text = re.sub(r'\[((?:[^\[\]]|\[[^\]]*\])*)\]\(\s*(\S+?)(?:\s+"(.*?)")?\s*\)', link, text)
        text = re.sub(r"\[([^\]]+)\]\[([^\]]*)\]", lambda m: self.ref(m, image=False, stash=stash), text)
        text = re.sub(r"\[([^\]]+)\](?![\[(])", lambda m: self.shortcut(m), text)
        text = re.sub(r"(?<![\w\"'=/>])(https?://[^\s<]+[^\s<.,;:!?)\]'\"])", lambda m: f'<a href="{m.group(1)}">{m.group(1)}</a>', text)
        text = re.sub(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1", r"<strong>\2</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?!\*)", r"<em>\1</em>", text)
        text = re.sub(r"(?<![\w_])_(?=\S)(.+?)(?<=\S)_(?![\w_])", r"<em>\1</em>", text)
        text = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<del>\1</del>", text)
        text = re.sub(r"  +\n|\\\n", "<br>\n", text)
        while "\x00" in text:
            text = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], text)
        return text

    def ref(self, m: re.Match[str], image: bool, stash) -> str:
        key = (m.group(2) or m.group(1)).lower()
        if key not in self.refs:
            return m.group(0)
        href, title = self.refs[key]
        title_attr = f' title="{html.escape(title)}"' if title else ""
        if image:
            return stash(f'<img src="{html.escape(href)}" alt="{m.group(1)}"{title_attr}>')
        return f'<a href="{html.escape(href)}"{title_attr}>{m.group(1)}</a>'

    def shortcut(self, m: re.Match[str]) -> str:
        key = m.group(1).lower()
        if key not in self.refs:
            return m.group(0)
        href, title = self.refs[key]
        title_attr = f' title="{html.escape(title)}"' if title else ""
        return f'<a href="{html.escape(href)}"{title_attr}>{m.group(1)}</a>'

    # ---------- blocks ----------
    def blocks(self, lines: list[str], top: bool = False) -> str:
        out: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            fence = FENCE_RE.match(line)
            if fence:
                marker, lang = fence.group(2), fence.group(3)
                body: list[str] = []
                i += 1
                indent = len(fence.group(1))
                while i < len(lines) and not re.match(r"^\s{0,3}" + re.escape(marker[0]) + "{" + str(len(marker)) + r",}\s*$", lines[i]):
                    body.append(lines[i][indent:] if lines[i][:indent].strip() == "" else lines[i])
                    i += 1
                i += 1
                code = html.escape("\n".join(body))
                if lang.lower() == "mermaid":
                    out.append(f'<pre class="mermaid">{code}</pre>')
                else:
                    cls = f' class="language-{html.escape(lang)}"' if lang else ""
                    out.append(f'<div class="md-scroll"><pre><code{cls}>{code}</code></pre></div>')
                continue
            heading = HEADING_RE.match(line)
            if heading:
                out.append(self.heading(len(heading.group(1)), heading.group(2), top))
                i += 1
                continue
            if i + 1 < len(lines) and line.strip() and not ITEM_RE.match(line) and not line.lstrip().startswith(">") and re.match(r"^\s{0,3}(=+|-+)\s*$", lines[i + 1]) and not TABLE_SEP_RE.match(lines[i + 1]) or (i + 1 < len(lines) and re.match(r"^\s{0,3}=+\s*$", lines[i + 1]) and line.strip()):
                level = 1 if lines[i + 1].strip().startswith("=") else 2
                out.append(self.heading(level, line.strip(), top))
                i += 2
                continue
            if HR_RE.match(line):
                out.append("<hr>")
                i += 1
                continue
            if line.lstrip().startswith(">"):
                quote: list[str] = []
                while i < len(lines) and lines[i].strip() and (lines[i].lstrip().startswith(">") or quote):
                    stripped = lines[i].lstrip()
                    if stripped.startswith(">"):
                        quote.append(re.sub(r"^>\s?", "", stripped))
                    elif HEADING_RE.match(lines[i]) or FENCE_RE.match(lines[i]) or ITEM_RE.match(lines[i]):
                        break
                    else:
                        quote.append(stripped)
                    i += 1
                out.append(self.quote(quote))
                continue
            if "|" in line and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]) and "-" in lines[i + 1]:
                rows = [line, lines[i + 1]]
                i += 2
                while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                    rows.append(lines[i])
                    i += 1
                out.append(self.table(rows))
                continue
            if ITEM_RE.match(line) and not HR_RE.match(line):
                html_list, i = self.list_block(lines, i)
                out.append(html_list)
                continue
            if HTML_BLOCK_RE.match(line):
                chunk: list[str] = []
                while i < len(lines) and lines[i].strip():
                    chunk.append(lines[i])
                    i += 1
                out.append("\n".join(chunk))
                continue
            para: list[str] = []
            while i < len(lines) and lines[i].strip():
                nxt = lines[i]
                if para and (HEADING_RE.match(nxt) or FENCE_RE.match(nxt) or HR_RE.match(nxt) or nxt.lstrip().startswith(">") or re.match(r"^\s{0,3}([-*+]|1[.)])\s+\S", nxt)):
                    break
                if para and re.match(r"^\s{0,3}(=+|-+)\s*$", nxt):
                    break
                para.append(nxt.strip() if not nxt.endswith("  ") else nxt.lstrip())
                i += 1
            if i < len(lines) and para and re.match(r"^\s{0,3}(=+|-+)\s*$", lines[i]):
                level = 1 if lines[i].strip().startswith("=") else 2
                if len(para) > 1:
                    out.append(f"<p>{self.inline(chr(10).join(para[:-1]))}</p>")
                out.append(self.heading(level, para[-1].strip(), top))
                i += 1
                continue
            out.append(f"<p>{self.inline(chr(10).join(para))}</p>")
        return "\n".join(out)

    def heading(self, level: int, text: str, top: bool) -> str:
        inner = self.inline(text)
        plain = re.sub(r"<[^>]+>", "", inner)
        anchor = slugify(html.unescape(plain), self.used)
        if top:
            self.headings.append((level, anchor, inner))
        cls = ' class="brand-section"' if level == 2 else ""
        link = f'<a class="md-anchor" href="#{anchor}" aria-label="Link to this section" {CHROME}>#</a>' if level in (2, 3) else ""
        return f'<h{level} id="{anchor}"{cls}>{inner}{link}</h{level}>'

    def quote(self, lines: list[str]) -> str:
        first = next((l for l in lines if l.strip()), "")
        note = NOTE_RE.match(first)
        body = self.blocks(lines)
        if note:
            kind = (note.group(1) or note.group(2)).lower()
            strong = " brand-strong" if kind in ("warning", "caution", "important") else ""
            if note.group(1):
                # The GitHub marker is syntax, not words: show it as the note's label.
                body = body.replace(f"[!{note.group(1)}]", f"<strong>{note.group(1).capitalize()}</strong>", 1)
            return f'<div class="brand-note{strong}">{body}</div>'
        return f"<blockquote>{body}</blockquote>"

    def table(self, rows: list[str]) -> str:
        def cells(row: str) -> list[str]:
            row = row.strip()
            if row.startswith("|"):
                row = row[1:]
            if row.endswith("|") and not row.endswith("\\|"):
                row = row[:-1]
            parts = re.split(r"(?<!\\)\|", row)
            return [p.strip().replace("\\|", "|") for p in parts]

        aligns = []
        for spec in cells(rows[1]):
            left, right = spec.startswith(":"), spec.endswith(":")
            aligns.append("center" if left and right else "right" if right else "left" if left else "")

        def row_html(row: str, tag: str) -> str:
            values = cells(row)
            values += [""] * (len(aligns) - len(values))
            out = []
            for idx, value in enumerate(values):
                align = aligns[idx] if idx < len(aligns) else ""
                style = f' style="text-align:{align}"' if align else ""
                out.append(f"<{tag}{style}>{self.inline(value)}</{tag}>")
            return "<tr>" + "".join(out) + "</tr>"

        head = row_html(rows[0], "th")
        body = "\n".join(row_html(r, "td") for r in rows[2:])
        return f'<div class="md-scroll"><table>\n<thead>{head}</thead>\n<tbody>\n{body}\n</tbody>\n</table></div>'

    def list_block(self, lines: list[str], i: int) -> tuple[str, int]:
        first = ITEM_RE.match(lines[i])
        base = len(first.group(1))
        ordered = first.group(2)[0].isdigit()
        start = int(first.group(2)[:-1]) if ordered else 1
        items: list[list[str]] = []
        loose = False
        while i < len(lines):
            m = ITEM_RE.match(lines[i])
            if not m or len(m.group(1)) != base or m.group(2)[0].isdigit() != ordered or HR_RE.match(lines[i]):
                break
            content_indent = base + len(m.group(2)) + max(1, min(len(m.group(3)), 4))
            item = [m.group(4)]
            i += 1
            blank = False
            while i < len(lines):
                line = lines[i]
                if not line.strip():
                    blank = True
                    item.append("")
                    i += 1
                    continue
                indent = len(line) - len(line.lstrip())
                if indent >= content_indent:
                    item.append(line[content_indent:])
                elif blank:
                    break
                elif ITEM_RE.match(line) or HEADING_RE.match(line) or FENCE_RE.match(line) or line.lstrip().startswith(">") or HR_RE.match(line):
                    break
                else:
                    item.append(line.strip())
                blank = False
                i += 1
            while item and not item[-1].strip():
                item.pop()
                if i < len(lines) and ITEM_RE.match(lines[i]):
                    loose = loose or blank
            items.append(item)
            if i < len(lines) and not lines[i].strip():
                i += 1
        parts = []
        for item in items:
            task = re.match(r"^\[([ xX])\]\s+", item[0]) if item else None
            cls, box = "", ""
            if task:
                checked = " checked" if task.group(1) in "xX" else ""
                box = f'<input type="checkbox" disabled{checked}> '
                cls = ' class="md-task"'
                item = [item[0][task.end():]] + item[1:]
            body = self.blocks(item)
            if not loose and body.startswith("<p>"):
                body = re.sub(r"^<p>([\s\S]*?)</p>", r"\1", body, count=1)
            parts.append(f"<li{cls}>{box}{body}</li>")
        tag = "ol" if ordered else "ul"
        start_attr = f' start="{start}"' if ordered and start != 1 else ""
        return f"<{tag}{start_attr}>\n" + "\n".join(parts) + f"\n</{tag}>", i


def split_front_matter(text: str) -> tuple[str, str]:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            close = text.find("\n", end + 4)
            close = len(text) if close == -1 else close + 1
            return text[4:end], text[close:]
    return "", text


def collect_refs(lines: list[str]) -> tuple[list[str], dict[str, tuple[str, str]]]:
    refs: dict[str, tuple[str, str]] = {}
    kept: list[str] = []
    in_fence = False
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
        m = None if in_fence else REFDEF_RE.match(line)
        if m and not m.group(1).startswith("^"):
            title = re.search(r"\s[\"'(](.*)[\"')]\s*$", line)
            refs[m.group(1).lower()] = (m.group(2), title.group(1) if title else "")
            continue
        kept.append(line)
    return kept, refs


def git_stamp(source: Path) -> str:
    try:
        result = subprocess.run(["git", "-C", str(source.parent), "log", "-1", "--format=%h", "--", source.name], capture_output=True, text=True, check=False)
        return result.stdout.strip()
    except OSError:
        return ""


def convert(source: Path, title: str | None = None) -> str:
    text = source.read_text(encoding="utf-8").replace("\r\n", "\n").expandtabs(4)
    front, body = split_front_matter(text)
    lines, refs = collect_refs(body.split("\n"))
    conv = Converter(refs)
    content = conv.blocks(lines, top=True)
    h1 = next((h for h in conv.headings if h[0] == 1), None)
    page_title = title or (html.unescape(re.sub(r"<[^>]+>", "", h1[2])) if h1 else source.stem)
    toc_items = [h for h in conv.headings if h[0] in (2, 3)]
    toc = ""
    own_toc = any(re.search(r"\b(table of )?contents\b|\btoc\b", re.sub(r"<[^>]+>", "", h[2]), re.I) for h in conv.headings)
    if len(toc_items) >= 3 and not own_toc:
        rows, open_sub = [], False
        for level, anchor, inner in toc_items:
            plain = re.sub(r"<(?!/?(code|em|strong)\b)[^>]+>", "", inner)
            if level == 3 and not open_sub:
                rows.append("<ol>")
                open_sub = True
            elif level == 2 and open_sub:
                rows.append("</ol>")
                open_sub = False
            rows.append(f'<li><a href="#{anchor}">{plain}</a></li>')
        if open_sub:
            rows.append("</ol>")
        toc = f'<nav class="brand-card md-toc" {CHROME}><details open><summary><strong>Contents</strong></summary><ol>{"".join(rows)}</ol></details></nav>'
    if toc:
        # Contents go after the title and introduction, right before the first section.
        at = content.find("<h2")
        content = content[:at] + toc + "\n" + content[at:] if at >= 0 else toc + "\n" + content
    commit = git_stamp(source)
    stamp = f"Source: <code>{html.escape(source.name)}</code>" + (f" at <code>{commit}</code>" if commit else "") + f" · converted {datetime.date.today().isoformat()}"
    front_html = f'<details class="brand-note"><summary {CHROME}>Front matter</summary><pre><code>{html.escape(front)}</code></pre></details>' if front else ""
    if h1 is None:
        header = f'<h1 {CHROME}>{html.escape(page_title)}</h1>'
    else:
        header = ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title)}</title>
<style>{STYLE}</style>
</head>
<body>
<main class="brand-page md-doc">
{header}
<p class="md-meta brand-muted" {CHROME}>{stamp}</p>
{front_html}
{content}
</main>
</body>
</html>
"""


# ---------- word-for-word check ----------
WORD_RE = re.compile(r"[^\W_]+")


class TextOf(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.words: list[str] = []
        self.skip = 0
        self.stack: list[bool] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and attrs.get("alt"):
            if not self.skip:
                self.words += WORD_RE.findall(attrs["alt"])
            return
        if tag in ("img", "br", "hr", "input", "meta", "link"):
            return
        hidden = CHROME in attrs or tag in ("script", "style", "title")
        self.stack.append(hidden)
        self.skip += hidden

    def handle_endtag(self, tag):
        if tag in ("img", "br", "hr", "input", "meta", "link"):
            return
        if self.stack:
            self.skip -= self.stack.pop()

    def handle_data(self, data):
        if not self.skip:
            self.words += WORD_RE.findall(data)


def html_words(page: str) -> list[str]:
    parser = TextOf()
    parser.feed(page)
    return parser.words


def markdown_words(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").expandtabs(4)
    front, body = split_front_matter(text)
    lines, _ = collect_refs(body.split("\n"))
    words = WORD_RE.findall(front)
    in_fence = None
    for line in lines:
        fence = FENCE_RE.match(line)
        if in_fence:
            if re.match(r"^\s{0,3}" + re.escape(in_fence[0]) + "{" + str(len(in_fence)) + r",}\s*$", line):
                in_fence = None
            else:
                words += WORD_RE.findall(line)
            continue
        if fence:
            in_fence = fence.group(2)
            continue
        line = re.sub(r"^\s*(>\s?)+", "", line)
        line = re.sub(r"^(\s*)(\d{1,9}[.)])(\s+)", r"\1\3", line)
        line = re.sub(r"^(\s*[-*+]\s+)\[[ xX]\]\s", r"\1", line)
        line = re.sub(r"^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", lambda m: m.group(1), line, flags=re.I)
        spans: list[str] = []
        line = re.sub(r"(`+)(.+?)\1", lambda m: spans.append(m.group(2)) or f" \x00{len(spans) - 1} ", line)
        line = re.sub(r"<((?:https?|mailto|ftp):[^\s<>]+)>", r"\1", line)
        line = re.sub(r"\]\(\s*\S+?(?:\s+\"[^\"]*\")?\s*\)", "]", line)
        line = re.sub(r"\]\[[^\]]*\]", "]", line)
        line = INLINE_TAG_RE.sub(" ", line)
        line = html.unescape(line)
        for token in re.split(r"(\x00\d+)", line):
            if token.startswith("\x00"):
                words += WORD_RE.findall(html.unescape(spans[int(token[1:])]))
            else:
                words += WORD_RE.findall(token)
    return words


def compare(md: list[str], page: list[str]) -> str | None:
    md, page = [w.lower() for w in md], [w.lower() for w in page]
    if md == page:
        return None
    for index, (a, b) in enumerate(zip(md, page)):
        if a != b:
            return f"word {index + 1}: Markdown has {' '.join(md[index:index + 8])!r}, HTML has {' '.join(page[index:index + 8])!r}"
    longer, name = (md, "Markdown") if len(md) > len(page) else (page, "HTML")
    short = min(len(md), len(page))
    return f"{name} has extra words after word {short}: {' '.join(longer[short:short + 8])!r}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Markdown file to convert")
    parser.add_argument("--out", type=Path, help="HTML file to write; defaults to the source path with .html")
    parser.add_argument("--title", help="Page title; defaults to the first level-1 heading, then the file name")
    args = parser.parse_args()
    if not args.source.is_file():
        print(f"Markdown file not found: {args.source}", file=sys.stderr)
        return 2
    args.out = args.out or args.source.with_suffix(".html")
    page = convert(args.source.resolve(), args.title)
    problem = compare(markdown_words(args.source.read_text(encoding="utf-8")), html_words(page))
    if problem:
        print(f"Content check failed, nothing written: {problem}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")
    print(f"Wrote {args.out} ({len(html_words(page))} words, identical to the Markdown).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
