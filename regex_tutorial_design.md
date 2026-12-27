# Design Document: Regular Expressions Tutorial

**Status:** Draft outline
**Audience:** Students and practitioners with programming experience (data science, systems, knowledge graphs)
**Format:** Written tutorial with runnable examples and diagrams

## 1. Goals and scope

- Motivate regular expressions through practical tasks in common tools.
- Explain the two engine families (automata-based and backtracking) and how they differ.
- Cover regex details in depth, including grouping.
- Provide language-specific details and examples.

**Running example:** log line `2026-12-26 22:37:01 ERROR user=alice id=4711`
**Tasks:** find errors, extract the user, validate the date, rewrite the date format.

Note: language-specific details come from author knowledge and must be verified against each tool's documentation before publication.

## 2. Part 1: Motivation and practical uses

### 2.1 Why regular expressions?
- Describe sets of strings compactly for search, validation, extraction, and substitution.

### 2.2 Hands-on tour (same task in each tool)

| Tool | Entry point | Notes |
|---|---|---|
| grep / egrep | `grep` (BRE), `grep -E` (ERE), `grep -P` (PCRE) | Escaping differences, `-o`, `-n`, `-i`, `-v` |
| sed / awk (optional) | `sed -E 's/.../.../'` | Substitution and backreferences |
| VS Code | Find/Replace with regex toggle | `$1` replacement, multi-file search, toggles |
| Python | `re` module | `search`, `match`, `fullmatch`, `findall`, `finditer`, `sub`, `compile` |
| Julia | `r"..."` literals, `match`, `eachmatch`, `replace` | PCRE-based, `SubstitutionString` |
| Java | `java.util.regex` (`Pattern`, `Matcher`) | Double escaping, `matches()` vs `find()` |
| SQL | `LIKE` vs regex: PostgreSQL `~`, `regexp_matches`; MySQL `REGEXP`; Oracle `REGEXP_LIKE` | Dialect variation, indexing limits |
| SPARQL | `FILTER regex(?x, "pat", "i")`, `REPLACE()` | XPath/XQuery-style syntax, flags |
| Cypher | `WHERE n.name =~ '...'` | Java regex semantics, full-string match |

### 2.3 Cheat sheet
- "Same task, nine dialects" table built from the running example.

## 3. Part 2: Two concepts, two engine families

### 3.1 Brief history
- Kleene (1950s) -> Thompson (QED/ed, 1968) -> grep (1973) -> POSIX (1986) -> Perl (1987+) -> PCRE (1997).

```mermaid
timeline
    1951-1956 : Kleene formalizes regular sets
    1968 : Thompson adds regex to QED / ed
    1973 : grep
    1986 : POSIX BRE / ERE
    1987 : Perl
    1997 : PCRE
```

### 3.2 Formal grounding
- Regular languages; regex, NFA, and DFA are equivalent.
- What "regular" excludes (e.g., balanced parentheses).
- Why backreferences go beyond regular languages.

### 3.3 Automata-based matching (Thompson NFA, DFA, RE2)
- Regex -> NFA via Thompson construction.
- Simulate all states in parallel: O(n*m); lazy DFA construction.
- Diagram: NFA for `(a|b)*abb` and state-set trace on `aabb`.
- Strengths: linear time, no catastrophic cases. Limits: no backreferences, limited lookaround.

```mermaid
stateDiagram-v2
    [*] --> q0
    q0 --> q0: a, b
    q0 --> q1: a
    q1 --> q2: b
    q2 --> q3: b
    q3 --> [*]
```

### 3.4 Backtracking matching (Perl, PCRE, Java, Python)
- Depth-first search over alternatives; choice stack; greedy vs lazy.
- Diagram: backtracking trace of `a*ab` on `aaab`.
- Strengths: backreferences, lookaround, leftmost-preferred capture semantics.
- Catastrophic backtracking: `(a+)+$` on `aaaa...b`; timing demo in Python.
- Mitigations: possessive quantifiers, atomic groups, timeouts, pattern rewriting.

### 3.5 Comparison

| Aspect | Automata-based | Backtracking |
|---|---|---|
| Time | Linear in input | Potentially exponential |
| Backreferences | No | Yes |
| Lookaround | Limited/none | Yes |
| Typical engines | RE2, grep (DFA-based), Rust regex | PCRE, Perl, Java, Python |
| Match semantics | Leftmost-longest or leftmost-first | Leftmost-first (preferred) |

## 4. Part 3: Regular expression details

### 4.1 Core building blocks
- Literals and escaping, dot, character classes, ranges, negation, predefined classes (`\d \w \s`).
- POSIX bracket classes (`[[:alpha:]]`), Unicode properties (`\p{L}`).

### 4.2 Anchors and boundaries
- `^ $ \b \B \A \z`; multiline vs single-line behavior.

### 4.3 Quantifiers
- `* + ? {n,m}`; greedy, lazy, possessive; worked example on HTML-like text.

### 4.4 Alternation and precedence
- `|` binding rules; `^a|b$` vs `^(a|b)$`.

### 4.5 Grouping
- Capturing groups and numbering.
- Non-capturing `(?:...)`.
- Named groups: `(?<name>...)` (Java, Julia, PCRE), `(?P<name>...)` (Python; newer versions may also accept `(?<name>...)` - verify).
- Backreferences: `\1`, `\k<name>`, `$1` in replacements.
- Nested groups; repeated captures keep only the last iteration.
- Inline and scoped flags: `(?i)`, `(?i:...)`.
- Atomic groups `(?>...)`.
- Diagram: group tree for `(\d{4})-(\d{2})-(\d{2})`.

### 4.6 Lookaround
- Positive/negative lookahead and lookbehind; lookbehind length restrictions by engine.
- Examples: password rules, thousands-separator insertion.

### 4.7 Flags and modes
- Case-insensitive, multiline, dotall, verbose/extended, Unicode.

### 4.8 Pitfalls and practice
- Over-matching, anchoring, escaping layers (shell -> string literal -> regex), Unicode/locale.
- Do not parse HTML/JSON/nested structures with regex.
- Testing: positive and negative cases, regex101, unit tests.
- Security: ReDoS and untrusted patterns.

## 5. Part 4: Language-specific details

Template per language: syntax/literals, API tour, flags and groups, replacement syntax, engine quirks, running-example solution.

- **grep family:** BRE vs ERE vs `-P`; `\+` and `\|` in GNU BRE; `-o` with `-E` for extraction.
- **VS Code:** ECMAScript flavor; multi-line search with `\n`; `$1` replacements; case-transform tokens; workspace-wide search.
- **Python:** raw strings; `re.VERBOSE`; `re.sub` with functions; `groupdict()`; third-party `regex` module; `match` vs `fullmatch`.
- **Julia:** `r"..."imsx` literals; `RegexMatch` fields; `eachmatch`; `s"\1"` substitution strings; interpolation into regex.
- **Java:** `Pattern.compile` flags; `Matcher` groups and `appendReplacement`; `String.matches` (whole string); double backslashes and `Pattern.quote`; Spark (`regexp_extract`, `rlike`).
- **SQL:** per-dialect function tables (PostgreSQL, MySQL, Oracle, SQLite extension); `LIKE`/`SIMILAR TO` vs regex; performance and trigram indexes; `regexp_replace` examples.
- **SPARQL:** `regex()` and `REPLACE()` flags; cost of `FILTER regex` vs `CONTAINS`/`STRSTARTS`; Jena/Fuseki examples; text-index alternatives.
- **Cypher:** `=~` full-match semantics; `(?i)`; comparison with `STARTS WITH`, `CONTAINS`, full-text indexes.

## 6. Part 5: Exercises and appendices

- Exercises: easy (dates, IPs), medium (log parsing, CSV edge cases), hard (nested quantifiers, lookaround validation).
- ReDoS lab: benchmark backtracking vs RE2 on the same pattern in Python.
- Appendices: dialect feature matrix, glossary, further reading (Friedl, *Mastering Regular Expressions*; regular-expressions.info; Russ Cox's regex articles).

## 7. Diagram plan

1. Lineage timeline (Mermaid).
2. Thompson NFA for `(a|b)*abb`.
3. State-set simulation trace.
4. Backtracking tree for `a*ab` on `aaab`.
5. Catastrophic backtracking timing plot.
6. Group-numbering tree.
7. Tool-to-engine-family map.

## 8. Deliverables and next steps

- Tutorial in Markdown with runnable code per language.
- Generated diagrams (Mermaid / matplotlib).
- Test script validating all examples against real engines.
- Next: draft Part 2 in full, then Part 3.
