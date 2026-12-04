#!/usr/bin/env python3
"""llm-wiki structure lint: broken [[links]] and finding-number order. Flag-only, never edits.

    python3 structure-lint.py [WIKI_DIR]        (default: wiki)

ERRORS (exit 1):
  1. A broken [[link]]. A bare name ([[page]], [[F50]]) must match a page name or an ID heading such
     as "## F50" anywhere in the wiki. A name with a folder ([[decisions/storage]], [[../docs/x]]) must
     be a file, relative to the page or to the wiki folder, with or without ".md".
     "#section" and "|text" parts are ignored; section names are not checked.
  2. In _findings.md, a finding number (a heading like "## F12" or "## F-12") that repeats or goes backwards.
WARNINGS (exit 0):
  3. Gaps in the finding-number sequence (at most 20 shown).
  4. A file that could not be read.
Code blocks (backtick or tilde fences, closed by a fence at least as long), inline code and HTML
comments are ignored everywhere. Fences are removed before comments.
Exit 2: the folder does not exist.

Ported from context-bridge's scripts/wiki-lint.py (same author, MIT), keeping only the two checks
llm-wiki's other lint steps do not cover. Stdlib only.
"""
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[`~]*[ \t]*$", re.S | re.M)
COMMENT = re.compile(r"<!--.*?-->", re.S)
INLINE = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"\[\[([^\]]+)\]\]")
FINDING = re.compile(r"^#{2,4}\s+\**F-?(\d+)\b", re.M)
HEADING_ID = re.compile(r"^#{1,6}\s+\**([A-Za-z]{1,3}-?\d+)\b", re.M)
MAX_SHOWN = 20


def visible(text):
    """Markdown with code blocks, HTML comments and inline code removed."""
    return INLINE.sub("", COMMENT.sub("", FENCE.sub("", text)))


def target(raw):
    """[[page|text]] and [[page#section]] both point at 'page'."""
    return raw.split("|", 1)[0].split("#", 1)[0].strip()


def resolves(t, page, wiki, stems, ids):
    if "/" not in t:
        name = t[:-3] if t.endswith(".md") else t
        return name in stems or t in ids or t.replace("-", "") in ids
    for base in (page.parent, wiki):
        p = base / t
        if p.is_file() or p.with_name(p.name + ".md").is_file():
            return True
    return False


def gaps(numbers):
    """Missing numbers between adjacent sorted IDs, bounded so a typo like F1000000000 stays cheap."""
    found, more = [], False
    for a, b in zip(numbers, numbers[1:]):
        n = a + 1
        while n < b:
            if len(found) == MAX_SHOWN:
                return found, True
            found.append(n)
            n += 1
    return found, more


def lint(wiki):
    pages = sorted(p for p in wiki.rglob("*.md") if p.is_file())
    stems = {p.stem for p in pages}
    errors, warnings, texts = [], [], {}
    for p in pages:
        try:
            texts[p] = visible(p.read_text(encoding="utf-8", errors="replace"))
        except OSError as exc:
            warnings.append(f"{p.relative_to(wiki)}: could not read ({exc.strerror})")
    ids = set()
    for text in texts.values():
        for i in HEADING_ID.findall(text):
            ids.update({i, i.replace("-", "")})
    for page, body in texts.items():
        for raw in LINK.findall(body):
            t = target(raw)
            if t and not resolves(t, page, wiki, stems, ids):
                errors.append(f"{page.relative_to(wiki)}: broken link [[{t}]]")
    findings = wiki / "_findings.md"
    if findings in texts:
        nums = [int(n) for n in FINDING.findall(texts[findings])]
        seen, prev = set(), None
        for n in nums:
            if n in seen:
                errors.append(f"_findings.md: finding F{n} appears twice")
            elif prev is not None and n < prev:
                errors.append(f"_findings.md: finding F{n} comes after F{prev}")
            seen.add(n)
            prev = n
        missing, more = gaps(sorted(seen))
        if missing:
            warnings.append("_findings.md: missing finding numbers " + ", ".join(f"F{m}" for m in missing)
                            + (" ..." if more else ""))
    return len(pages), errors, warnings


def main():
    wiki = Path(sys.argv[1] if len(sys.argv) > 1 else "wiki")
    if not wiki.is_dir():
        sys.stderr.write(f"structure-lint: no folder {wiki}\n")
        return 2
    count, errors, warnings = lint(wiki)
    print(f"structure-lint: {wiki} ({count} pages)")
    for e in errors:
        print(f"  ERROR {e}")
    for w in warnings:
        print(f"  WARN  {w}")
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
