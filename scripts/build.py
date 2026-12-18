#!/usr/bin/env python3
"""Build script for the BashNotes GitHub Pages site.

Reads Markdown files from `notes/`, converts them into HTML and search metadata,
copies static assets from `src/`, and writes the final site into `dist/`.
Uses only the Python standard library.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
NOTES_DIR = ROOT_DIR / "notes"
SRC_DIR = ROOT_DIR / "src"
DIST_DIR = ROOT_DIR / "dist"

DEFAULT_CATEGORIES = [
    "ファイル操作",
    "テキスト処理",
    "検索",
    "パイプ・リダイレクト",
    "ワンライナー",
    "罠・安全対策",
]

INLINE_TOKEN_RE = re.compile(
    r"("
    r"``(?:[^`]|`(?!`))+``"
    r"|`[^`]+`"
    r"|\*\*(?:``(?:[^`]|`(?!`))+``|`[^`]+`|[^*`]|(?<!\*)\*(?!\*))+?\*\*"
    r"|(?<!\*)\*(?![*\s])(?:``(?:[^`]|`(?!`))+``|`[^`]+`|[^*`])*?(?<![*\s])\*(?!\*)"
    r"|\[[^\]]+\]\([^)]+\)"
    r")"
)

BASH_LANGS = {"bash", "sh", "shell", "zsh"}
BASH_KEYWORDS = {
    "if",
    "then",
    "elif",
    "else",
    "fi",
    "for",
    "in",
    "do",
    "done",
    "while",
    "until",
    "case",
    "esac",
    "function",
    "return",
    "exit",
    "local",
    "export",
}
BASH_VAR_RE = re.compile(r"\$\{[^}]+\}|\$[A-Za-z_][A-Za-z0-9_]*|\$[@*#?$!0-9]")
BASH_OP_RE = re.compile(r"&&|\|\||>>|<<|[|><;]")
BASH_WORD_RE = re.compile(r"[^\s|><;&(){}'\"]+")


def highlight_bash_line(line: str) -> str:
    """Syntax-highlight a single line of bash code in one pass."""
    out: list[str] = []
    n = len(line)
    idx = 0
    expect_cmd = True

    while idx < n:
        ch = line[idx]

        if ch.isspace():
            out.append(ch)
            idx += 1
            continue

        # Comment (# at start of line or preceded by whitespace)
        if ch == "#" and (idx == 0 or line[idx - 1].isspace()):
            out.append(f'<span class="tok-comment">{html.escape(line[idx:])}</span>')
            break

        # Single-quoted string
        if ch == "'":
            end = line.find("'", idx + 1)
            end = n if end == -1 else end + 1
            out.append(f'<span class="tok-string">{html.escape(line[idx:end])}</span>')
            idx = end
            expect_cmd = False
            continue

        # Double-quoted string
        if ch == '"':
            end = idx + 1
            while end < n:
                if line[end] == "\\" and end + 1 < n:
                    end += 2
                    continue
                if line[end] == '"':
                    end += 1
                    break
                end += 1
            out.append(f'<span class="tok-string">{html.escape(line[idx:end])}</span>')
            idx = end
            expect_cmd = False
            continue

        # Variable ($var, ${var}, $1, $?, ...)
        var_match = BASH_VAR_RE.match(line, idx)
        if var_match:
            out.append(
                f'<span class="tok-var">{html.escape(var_match.group(0))}</span>'
            )
            idx = var_match.end()
            expect_cmd = False
            continue

        # Operators (&&, ||, >>, <<, |, >, <, ;)
        op_match = BASH_OP_RE.match(line, idx)
        if op_match:
            out.append(
                f'<span class="tok-operator">{html.escape(op_match.group(0))}</span>'
            )
            idx = op_match.end()
            expect_cmd = True
            continue

        # Grouping characters ({, }, (, ))
        if ch in "{}()":
            out.append(html.escape(ch))
            idx += 1
            if ch in "{(":
                expect_cmd = True
            else:
                expect_cmd = False
            continue

        # Word (command, keyword, option, or argument)
        word_match = BASH_WORD_RE.match(line, idx)
        if word_match:
            word = word_match.group(0)
            preceded_by_space = idx == 0 or line[idx - 1].isspace()
            if word in BASH_KEYWORDS and expect_cmd:
                out.append(f'<span class="tok-keyword">{html.escape(word)}</span>')
                expect_cmd = word in {"then", "do", "else"}
            elif word in BASH_KEYWORDS and word in {"then", "do", "in"}:
                out.append(f'<span class="tok-keyword">{html.escape(word)}</span>')
                expect_cmd = word in {"then", "do"}
            elif preceded_by_space and word.startswith("-") and len(word) >= 2:
                out.append(f'<span class="tok-option">{html.escape(word)}</span>')
                expect_cmd = False
            elif expect_cmd and "=" not in word:
                out.append(f'<span class="tok-cmd">{html.escape(word)}</span>')
                expect_cmd = word == "sudo"
            else:
                out.append(html.escape(word))
                expect_cmd = False
            idx = word_match.end()
            continue

        out.append(html.escape(ch))
        idx += 1
        expect_cmd = False

    return "".join(out)


def highlight_bash(code: str) -> str:
    """Syntax-highlight bash code block preserving all line breaks."""
    return "\n".join(highlight_bash_line(line) for line in code.split("\n"))


def parse_list_value(raw: str) -> list[str]:
    """Parse categories from inline YAML array or comma-separated string."""
    value = raw.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    parts = re.split(r"[,、]", value)
    items: list[str] = []
    for part in parts:
        cleaned = part.strip().strip("\"'").strip()
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Extract YAML-like frontmatter and return (metadata, markdown_body)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_index = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_index = idx
            break

    if end_index is None:
        return {}, text

    meta: dict[str, object] = {}
    fm_lines = lines[1:end_index]
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not match:
            i += 1
            continue

        key = match.group(1).strip()
        val = match.group(2).strip()

        if key in ("categories", "genres"):
            if val:
                meta["categories"] = parse_list_value(val)
                i += 1
            else:
                items: list[str] = []
                i += 1
                while i < len(fm_lines):
                    sub = fm_lines[i].strip()
                    if sub.startswith("-"):
                        item = sub[1:].strip().strip("\"'").strip()
                        if item and item not in items:
                            items.append(item)
                        i += 1
                    elif not sub:
                        i += 1
                    else:
                        break
                meta["categories"] = items
        else:
            meta[key] = val.strip("\"'")
            i += 1

    body = "\n".join(lines[end_index + 1 :]).lstrip("\n")
    return meta, body


def sanitize_url(url: str) -> str:
    """Allow safe HTTP(S), mailto, and relative URLs."""
    trimmed = url.strip()
    lower = trimmed.lower()
    if lower.startswith(("http://", "https://", "mailto:", "/", "./", "../", "#")):
        return html.escape(trimmed, quote=True)
    return "#"


def format_inline(text: str) -> str:
    """Convert inline Markdown (`code`, **bold**, *italic*, [text](url)) to safe HTML."""
    parts: list[str] = []
    pos = 0
    for match in INLINE_TOKEN_RE.finditer(text):
        if match.start() > pos:
            parts.append(html.escape(text[pos : match.start()]))

        token = match.group(0)
        if token.startswith("``") and token.endswith("``") and len(token) >= 4:
            inner = token[2:-2]
            if len(inner) >= 2 and inner.startswith(" ") and inner.endswith(" "):
                inner = inner[1:-1]
            parts.append(f"<code>{html.escape(inner)}</code>")
        elif token.startswith("`") and token.endswith("`"):
            parts.append(f"<code>{html.escape(token[1:-1])}</code>")
        elif token.startswith("**") and token.endswith("**"):
            parts.append(f"<strong>{format_inline(token[2:-2])}</strong>")
        elif token.startswith("*") and token.endswith("*"):
            parts.append(f"<em>{format_inline(token[1:-1])}</em>")
        elif token.startswith("["):
            link_match = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", token)
            if link_match:
                label = format_inline(link_match.group(1))
                href = sanitize_url(link_match.group(2))
                parts.append(
                    f'<a href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
                )
            else:
                parts.append(html.escape(token))

        pos = match.end()

    if pos < len(text):
        parts.append(html.escape(text[pos:]))

    return "".join(parts)


def strip_task_prefix(text: str) -> str:
    """Strip optional `[ ] ` or `[x] ` prefix so checkboxes are never rendered."""
    return re.sub(r"^\[[ xX]\]\s+", "", text)


def split_table_row(line: str) -> list[str]:
    """Split a Markdown table row by unescaped `|` outside backticks."""
    raw = line.strip()
    if raw.startswith("|"):
        raw = raw[1:]
    if raw.endswith("|") and not raw.endswith("\\|"):
        raw = raw[:-1]

    cells: list[str] = []
    buf: list[str] = []
    in_code = False
    code_ticks = 0
    idx = 0
    length = len(raw)

    while idx < length:
        ch = raw[idx]
        if ch == "\\" and idx + 1 < length and raw[idx + 1] == "|":
            buf.append("|")
            idx += 2
            continue
        if ch == "`":
            run = 1
            while idx + run < length and raw[idx + run] == "`":
                run += 1
            if not in_code:
                in_code = True
                code_ticks = run
            elif run == code_ticks:
                in_code = False
                code_ticks = 0
            buf.append("`" * run)
            idx += run
            continue
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
            idx += 1
            continue
        buf.append(ch)
        idx += 1

    cells.append("".join(buf).strip())
    return cells


def is_table_separator(line: str) -> bool:
    """Return True if line is a GFM table separator like `| :--- | ---: |`."""
    if "|" not in line:
        return False
    cells = split_table_row(line)
    if not cells:
        return False
    return all(bool(re.match(r"^:?-{3,}:?$", cell)) for cell in cells)


def parse_table_alignments(line: str) -> list[str]:
    """Parse column alignments (`left`/`center`/`right` or empty) from separator line."""
    alignments: list[str] = []
    for cell in split_table_row(line):
        if cell.startswith(":") and cell.endswith(":"):
            alignments.append("center")
        elif cell.endswith(":"):
            alignments.append("right")
        else:
            alignments.append("")
    return alignments


def is_block_start(lines: list[str], idx: int) -> bool:
    """Return True if lines[idx] starts a blank line or any Markdown block element."""
    cur = lines[idx].strip()
    return (
        not cur
        or cur.startswith("```")
        or (
            "|" in lines[idx]
            and idx + 1 < len(lines)
            and is_table_separator(lines[idx + 1])
        )
        or bool(re.match(r"^(\*{3,}|-{3,}|_{3,})$", cur))
        or bool(re.match(r"^#{1,6}\s+", cur))
        or cur.startswith(">")
        or bool(re.match(r"^[-*]\s+.+$", cur))
        or bool(re.match(r"^\d+\.\s+.+$", cur))
    )


def parse_unordered_list(lines: list[str], start_idx: int) -> tuple[str, int]:
    """Parse an unordered list (supporting nested sublists) starting at start_idx."""
    first_match = re.match(r"^(\s*)[-*]\s+(.+)$", lines[start_idx])
    if not first_match:
        return "", start_idx
    base_indent = len(first_match.group(1))
    items: list[dict[str, str]] = []
    i = start_idx
    n = len(lines)

    while i < n:
        match = re.match(r"^(\s*)[-*]\s+(.+)$", lines[i])
        if not match:
            if items and not is_block_start(lines, i):
                items[-1]["text"] += "<br>" + format_inline(lines[i].strip())
                i += 1
                continue
            break
        indent = len(match.group(1))
        if indent < base_indent:
            break
        if indent > base_indent:
            if not items:
                break
            sub_html, i = parse_unordered_list(lines, i)
            if sub_html:
                items[-1]["sub"] = (items[-1]["sub"] + "\n" + sub_html).strip()
            continue

        item_text = strip_task_prefix(match.group(2).strip())
        items.append({"text": format_inline(item_text), "sub": ""})
        i += 1

    rendered: list[str] = []
    for entry in items:
        if entry["sub"]:
            rendered.append(f"<li>{entry['text']}\n{entry['sub']}\n</li>")
        else:
            rendered.append(f"<li>{entry['text']}</li>")
    return f"<ul>\n{chr(10).join(rendered)}\n</ul>", i


def markdown_to_html(md: str) -> str:
    """Convert Markdown text into HTML with fenced code block support."""
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block (```lang ... ```)
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n and lines[i].strip().startswith("```"):
                i += 1
            escaped_lang = html.escape(lang) if lang else "text"
            lang_class = (
                f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            )
            raw_code = "\n".join(code_lines)
            if lang.lower() in BASH_LANGS:
                rendered_code = highlight_bash(raw_code)
            else:
                rendered_code = html.escape(raw_code)
            out.append(
                '<div class="code-block">\n'
                '  <div class="code-block-header">\n'
                f'    <span class="code-lang">{escaped_lang}</span>\n'
                '    <button type="button" class="copy-btn">コピー</button>\n'
                "  </div>\n"
                f"  <pre><code{lang_class}>{rendered_code}</code></pre>\n"
                "</div>"
            )
            continue

        # Horizontal rule
        if re.match(r"^(\*{3,}|-{3,}|_{3,})$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Heading
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            content = format_inline(heading_match.group(2).strip())
            out.append(f"<h{level}>{content}</h{level}>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_line = re.sub(r"^>\s?", "", lines[i].strip())
                quote_lines.append(format_inline(q_line))
                i += 1
            out.append(f"<blockquote><p>{'<br>'.join(quote_lines)}</p></blockquote>")
            continue

        # Markdown table (header + separator + rows)
        if (
            "|" in line
            and i + 1 < n
            and is_table_separator(lines[i + 1])
        ):
            headers = split_table_row(line)
            alignments = parse_table_alignments(lines[i + 1])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1

            def cell_attr(col_idx: int) -> str:
                if col_idx < len(alignments) and alignments[col_idx]:
                    return f' style="text-align: {alignments[col_idx]}"'
                return ""

            th_html = "".join(
                f"<th{cell_attr(idx)}>{format_inline(cell)}</th>"
                for idx, cell in enumerate(headers)
            )
            tr_rows: list[str] = []
            for row in rows:
                tds = "".join(
                    f"<td{cell_attr(idx)}>{format_inline(row[idx] if idx < len(row) else '')}</td>"
                    for idx in range(len(headers))
                )
                tr_rows.append(f"<tr>{tds}</tr>")

            tbody_html = f"<tbody>\n{chr(10).join(tr_rows)}\n</tbody>" if tr_rows else ""
            out.append(
                '<div class="table-wrap">\n'
                "<table>\n"
                f"<thead><tr>{th_html}</tr></thead>\n"
                f"{tbody_html}\n"
                "</table>\n"
                "</div>"
            )
            continue

        # Unordered list (- or *, with optional nested sublists)
        if re.match(r"^[-*]\s+.+$", stripped):
            list_html, i = parse_unordered_list(lines, i)
            out.append(list_html)
            continue

        # Ordered list (1. 2. ...)
        if re.match(r"^\d+\.\s+.+$", stripped):
            ol_items: list[str] = []
            while i < n:
                if re.match(r"^\d+\.\s+.+$", lines[i].strip()):
                    item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                    item_text = strip_task_prefix(item_text)
                    ol_items.append(format_inline(item_text))
                    i += 1
                elif ol_items and not is_block_start(lines, i):
                    ol_items[-1] += "<br>" + format_inline(lines[i].strip())
                    i += 1
                else:
                    break
            rendered_ol = [
                f'<li><span class="step-text">{text}</span></li>' for text in ol_items
            ]
            out.append(f"<ol>\n{chr(10).join(rendered_ol)}\n</ol>")
            continue

        # Paragraph (collect consecutive non-block lines)
        para_lines: list[str] = []
        while i < n and not is_block_start(lines, i):
            para_lines.append(format_inline(lines[i].strip()))
            i += 1
        out.append(f"<p>{'<br>'.join(para_lines)}</p>")

    return "\n".join(out)


def markdown_to_plain(md: str) -> str:
    """Create plain searchable text from Markdown body (keeping code block contents)."""
    text = re.sub(r"^```.*$", " ", md, flags=re.MULTILINE)
    text = re.sub(r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$", " ", text, flags=re.MULTILINE)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[#>*`|]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def build() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # Copy static assets from src/
    if SRC_DIR.exists():
        for item in SRC_DIR.iterdir():
            dest = DIST_DIR / item.name
            if item.is_dir():
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)

    # Append content hashes to CSS/JS URLs in index.html to prevent stale browser cache
    index_path = DIST_DIR / "index.html"
    if index_path.exists():
        index_html = index_path.read_text(encoding="utf-8")
        for asset in ("style.css", "app.js"):
            asset_path = DIST_DIR / asset
            if asset_path.exists():
                digest = hashlib.sha256(asset_path.read_bytes()).hexdigest()[:8]
                index_html = index_html.replace(
                    f"./{asset}", f"./{asset}?v={digest}"
                )
        index_path.write_text(index_html, encoding="utf-8")

    notes: list[dict[str, object]] = []
    if NOTES_DIR.exists():
        for md_path in sorted(NOTES_DIR.glob("*.md")):
            if md_path.name.startswith(("_", ".")):
                continue
            raw_text = md_path.read_text(encoding="utf-8")
            meta, body = parse_frontmatter(raw_text)

            title = str(meta.get("title") or md_path.stem).strip()
            categories = meta.get("categories")
            if not isinstance(categories, list):
                categories = []

            body_html = markdown_to_html(body)
            plain_body = markdown_to_plain(body)
            search_text = " ".join([title, *categories, plain_body]).strip()

            notes.append(
                {
                    "id": md_path.stem,
                    "title": title,
                    "categories": categories,
                    "html": body_html,
                    "searchText": search_text,
                }
            )

    payload = {
        "defaultCategories": DEFAULT_CATEGORIES,
        "notes": notes,
    }

    (DIST_DIR / "notes.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built {len(notes)} notes into {DIST_DIR}")


if __name__ == "__main__":
    build()
