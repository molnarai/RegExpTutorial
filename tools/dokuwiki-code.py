#!/usr/bin/env python3
"""Carry regular expressions unharmed through the conversion to DokuWiki.

    dokuwiki-code.py protect DOCS < chapter.md | dokuwiki-converter --to-dokuwiki | dokuwiki-code.py restore

Regexes are full of characters with a meaning in DokuWiki: | ends a table cell, (( begins a
footnote, \\\\ breaks a line. "protect" replaces inline code by plain words that the converter
leaves alone, and "restore" writes it as ''%%code%%'', where %% switches the wiki syntax off.

"protect" also removes the test flags of code blocks (DokuWiki would take the word after the
language for a file name) and translates the anchors of links between chapters, given as files in
the folder DOCS, into the section ids of DokuWiki.
"""
import re
import sys
from pathlib import Path

MARK = re.compile(r"QXC([0-9a-f]+)CXQ")


def headings(path):
    text = re.sub(r"^```.*?^```", "", path.read_text(), flags=re.M | re.S)
    return re.findall(r"^#+ (.*)$", text, re.M)


def markdown_id(heading):
    return re.sub(r"[^\w\- ]", "", heading.strip().lower().replace("`", "")).replace(" ", "-")


def wiki_id(heading):
    """The section id as computed by cleanID() and sectionID() of DokuWiki."""
    s = re.sub(r"[^\w:.\-]+", "_", heading.strip().lower())
    s = re.sub(r"[:._\-]*:[:._\-]*", ":", re.sub(r"_+", "_", s)).strip(":._-")
    return s.replace(":", "").replace(".", "").lstrip("0123456789_-")


def protect(text, docs):
    def link(m):
        ids = {markdown_id(h): wiki_id(h) for h in headings(docs / m[1])}
        return f"]({m[1]}#{ids[m[2]]})"         # an unknown anchor is an error

    out, code = [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
            line = re.match(r"```\w*", line)[0]
        elif not code:
            line = re.sub(r"\]\(([\w-]+\.md)#([^)]+)\)", link, line)
            # in a Markdown table the | inside code is written \|
            unescape = (lambda s: s.replace(r"\|", "|")) if line.startswith("|") else (lambda s: s)
            line = re.sub(r"`([^`]+)`", lambda m: f"QXC{unescape(m[1]).encode().hex()}CXQ", line)
        out.append(line)
    return "\n".join(out)


def restore(text):
    def plain(m):
        return bytes.fromhex(m[1]).decode()

    def code(m):
        s = plain(m)
        return f"''<nowiki>{s}</nowiki>''" if "%%" in s else f"''%%{s}%%''"

    text = re.sub(r"\[\[[^\]\n]*\]\]", lambda m: MARK.sub(plain, m[0]), text)    # no markup in link texts
    return MARK.sub(code, text)


if __name__ == "__main__":
    if sys.argv[1:2] == ["protect"] and len(sys.argv) == 3:
        sys.stdout.write(protect(sys.stdin.read(), Path(sys.argv[2])))
    elif sys.argv[1:] == ["restore"]:
        sys.stdout.write(restore(sys.stdin.read()))
    else:
        sys.exit(__doc__)
