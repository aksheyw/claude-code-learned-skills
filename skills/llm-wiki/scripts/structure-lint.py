#!/usr/bin/env python3
"""llm-wiki structure lint: broken [[links]] and finding-number order. Flag-only, never edits.

    python3 structure-lint.py [WIKI_DIR]        (default: wiki)

ERRORS (exit 1):
  1. A [[link]] that matches no page name, no file path (from the page or the wiki folder), and no
     ID heading such as "## F50" or "### L85" anywhere in the wiki. Code spans and fenced blocks are ignored.
  2. In _findings.md, a finding number (a heading like "## F12" or "## F-12") that repeats or goes backwards.
WARNINGS (exit 0):
  3. Gaps in the finding-number sequence.
Exit 2: the folder does not exist.

Ported from context-bridge's scripts/wiki-lint.py (same author, MIT), keeping only the two checks
llm-wiki's other lint steps do not cover. Stdlib only.
"""
import re
import sys
from pathlib import Path

FENCE = re.compile(r"```.*?```", re.S)
INLINE = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"\[\[([^\]]+)\]\]")
FINDING = re.compile(r"^#{2,4}\s+\**F-?(\d+)\b", re.M)
HEADING_ID = re.compile(r"^#{1,6}\s+\**([A-Za-z]{1,3}-?\d+)\b", re.M)


def target(raw):
    """[[page|text]] and [[page#section]] both point at 'page'."""
    return raw.split("|", 1)[0].split("#", 1)[0].strip()


def resolves(t, page, wiki, stems, ids):
    """A link resolves to a page name, a file path (relative to the page or the wiki), or an ID heading."""
    if Path(t).name in stems or t in ids or t.replace("-", "") in ids:
        return True
    for base in (page.parent, wiki):
        p = (base / t)
        if p.exists() or p.with_name(p.name + ".md").exists():
            return True
    return False


def lint(wiki):
    pages = sorted(wiki.rglob("*.md"))
    stems = {p.stem for p in pages}
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in pages}
    ids = set()
    for text in texts.values():
        for i in HEADING_ID.findall(text):
            ids.update({i, i.replace("-", "")})
    errors, warnings = [], []
    for page in pages:
        body = INLINE.sub("", FENCE.sub("", texts[page]))
        for raw in LINK.findall(body):
            t = target(raw)
            if t and not resolves(t, page, wiki, stems, ids):
                errors.append(f"{page.relative_to(wiki)}: broken link [[{t}]] (no page with that name)")
    findings = wiki / "_findings.md"
    if findings.exists():
        nums = [int(n) for n in FINDING.findall(findings.read_text(encoding="utf-8", errors="replace"))]
        seen, prev = set(), None
        for n in nums:
            if n in seen:
                errors.append(f"_findings.md: finding F{n} appears twice")
            elif prev is not None and n < prev:
                errors.append(f"_findings.md: finding F{n} comes after F{prev}")
            seen.add(n)
            prev = n
        if seen:
            gaps = sorted(set(range(min(seen), max(seen) + 1)) - seen)
            if gaps:
                warnings.append("_findings.md: missing finding numbers " + ", ".join(f"F{g}" for g in gaps[:20])
                                + (" ..." if len(gaps) > 20 else ""))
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
