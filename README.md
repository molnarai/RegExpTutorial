# Regular Expressions Tutorial

One idea, many tools: how regular expressions work, how the dialects differ, and how to use
them safely. Start with [docs/_index.md](docs/_index.md).

- Website, once published: https://regular-expressions.molnar.ai (Hugo, GitHub Pages)
- ARC wiki, once published: namespace `tutorials:regexp` (DokuWiki)

| Group | Chapter |
|-------|---------|
| Utils and Editors | [grep, sed, awk, VS Code](docs/04-utils-and-editors.md) |
| Programming Languages | [Python, Julia, Java](docs/05-programming-languages.md) |
| Query Languages | [SQL (PostgreSQL), SPARQL, Cypher](docs/06-query-languages.md) |

## Layout

| Path | Content |
|------|---------|
| `docs/` | The chapters in plain Markdown |
| `data/` | The log file of the running example, also as SQL, Turtle and Cypher |
| `docker/`, `docker-compose.yml` | All engines in fixed versions, for the tests |
| `tools/test-docs.py` | Runs every example and compares the output |
| `tools/hugo/`, `tools/build-hugo.sh` | The website |
| `tools/publish-dokuwiki.sh`, `tools/dokuwiki-*.py`, `tools/git-hooks/` | The export to the ARC wiki |
| `regex_tutorial_design.md` | The design document |

## Testing

```bash
docker compose up -d --build --wait      # once; the first build takes a few minutes
tools/test-docs.py                       # run all examples and compare the results
tools/test-docs.py --update 05           # or write the real results into chapter 5
docker compose down -v                   # stop and delete the containers
```

`tools/test-docs.py --help` lists the words that control a test.

## Look of the website

Layouts and styles come from the shared theme
[molnar-hugo-theme](https://github.com/molnarai/molnar-hugo-theme); `tools/hugo` holds only
the settings. `tools/hugo/go.mod` pins the theme's version. The first build
downloads it, which needs [Go](https://go.dev). To take the newest version:

```bash
cd tools/hugo && hugo mod get -u github.com/molnarai/molnar-hugo-theme && hugo mod tidy
```

## Publishing

```bash
tools/build-hugo.sh serve                # preview on http://localhost:1313
DOKUWIKI_REPO=/path/to/any/git/repo tools/publish-dokuwiki.sh   # dry run of the wiki export
git config core.hooksPath tools/git-hooks                       # once per clone
SKIP_DOKUWIKI=1 git push                 # push without the wiki
```

Pushing `main` to GitHub builds the site. The pre-push hook also converts `docs/` and pushes to
`dokuwiki-arc-content`; this needs the campus network or the VPN. The namespace
`tutorials:regexp` is generated; do not edit it in the wiki.

`docs/` is plain Markdown without shortcodes or HTML. In a table, write the `|` inside a pattern
as `\|`. Formulas are not supported, because `$` is part of many patterns.
