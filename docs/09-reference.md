---
title: "Reference"
description: "Feature matrix by group, glossary, versions of the tested tools and further reading."
weight: 9
---

# Appendix B. Reference

## Feature matrix

✓ available, – not available. Caution: some tools accept a notation and give it
another meaning. `grep -E`, sed and awk read `a++` as a plain `a+`, without an
error message.

### Utils and Editors

| Feature | grep -E | grep -P | sed -E (GNU) | gawk | VS Code, one file |
|---------|---------|---------|--------------|------|-------------------|
| `\d` | – | ✓ | – | – | ✓ |
| `\w`, `\s` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `[[:alpha:]]` | ✓ | ✓ | ✓ | ✓ | – |
| `\p{L}` | – | ✓ | – | – | ✓ |
| Word boundary | `\b` | `\b` | `\b` | `\y` | `\b` |
| Lazy `*?` | – | ✓ | – | – | ✓ |
| Possessive `*+`, atomic `(?>)` | – | ✓ | – | – | – |
| `(?:...)` | – | ✓ | – | – | ✓ |
| Named groups | – | `(?<n>)` | – | – | `(?<n>)` |
| Backreference `\1` | ✓ | ✓ | ✓ | – | ✓ |
| Lookahead | – | ✓ | – | – | ✓ |
| Lookbehind | – | fixed length | – | – | any length |
| In the replacement | | | `\1` | `\\1` in `gensub` | `$1` |

### Programming Languages

| Feature | Python `re` | Julia | Java |
|---------|-------------|-------|------|
| `\d`, `\w`, `\s` | ✓ Unicode | ✓ | ✓ ASCII |
| `[[:alpha:]]` | – | ✓ | `\p{Alpha}` |
| `\p{L}` | – | ✓ | ✓ |
| Word boundary | `\b` | `\b` | `\b` |
| Lazy `*?` | ✓ | ✓ | ✓ |
| Possessive `*+`, atomic `(?>)` | since 3.11 | ✓ | ✓ |
| `(?:...)` | ✓ | ✓ | ✓ |
| Named groups | `(?P<n>)` | `(?<n>)`, `(?P<n>)` | `(?<n>)` |
| Backreference `\1` | ✓ | ✓ | ✓ |
| Lookahead | ✓ | ✓ | ✓ |
| Lookbehind | fixed length | fixed length for each alternative | with an upper limit |
| In the replacement | `\1`, `\g<n>` | `s"\1"`, `s"\g<n>"` | `$1`, `${n}` |

### Query Languages

| Feature | PostgreSQL | MySQL 8 | SPARQL (standard) | Cypher |
|---------|------------|---------|-------------------|--------|
| `\d`, `\w`, `\s` | ✓ | ✓ | ✓ | ✓ ASCII |
| `[[:alpha:]]` | ✓ | ✓ | – | `\p{Alpha}` |
| `\p{L}` | – | ✓ | ✓ | ✓ |
| Word boundary | `\y` | `\b` | – | `\b` |
| Lazy `*?` | ✓ (1) | ✓ | ✓ | ✓ |
| Possessive `*+`, atomic `(?>)` | – | ✓ | – | ✓ |
| `(?:...)` | ✓ | ✓ | ✓ (2) | ✓ |
| Named groups | – | `(?<n>)` | – | `(?<n>)` |
| Backreference `\1` | ✓ | ✓ | ✓ | ✓ |
| Lookahead, lookbehind | ✓ | ✓ | – (3) | ✓ |
| In the replacement | `\1` | `$1` | `$1` | `$1` with APOC |
| Match | anywhere | anywhere | anywhere | whole string |

1. One preference for the whole pattern, see
   [section 6.2](06-query-languages.md#what-is-different-in-postgresql).
2. Since XPath 3.0; SPARQL 1.1 refers to an older version.
3. Available in Apache Jena, which uses Java's engine.

In Java, MySQL, SPARQL and Cypher, each backslash is doubled in the string
literal.

## Glossary

| Term | Meaning |
|------|---------|
| Anchor | matches a position, such as `^`, not a character |
| Atomic group | group into which the engine does not go back |
| Automaton | machine with a fixed number of states; DFA: one next state, NFA: possibly several |
| Backreference | `\1`: the text that group 1 captured, once more |
| Backtracking | going back to the last choice and trying the next option |
| BRE, ERE | basic and extended regular expressions of the POSIX standard |
| Capture | text remembered by a group |
| Flavor, dialect | syntax and behavior of a particular engine |
| Greedy, lazy, possessive | as much as possible; as little as possible; as much as possible without giving back |
| Lookaround | condition on the text before or after a position, without consuming it |
| PCRE | Perl Compatible Regular Expressions, a widely used library |
| ReDoS | denial of service through catastrophic backtracking |

## Versions

The examples were run with these versions:

| Group | Tools |
|-------|-------|
| Utils and Editors | GNU grep 3.11, GNU sed 4.9, GNU awk 5.2.1, ripgrep 14.1.0, Node.js 18 (JavaScript); VS Code 1.151 for its search options and case conversion, by reading its program code; macOS 27 for the comparison in 4.5 |
| Programming Languages | Python 3.12 (3.14 for the remarks on that version), google-re2 1.1, Julia 1.11.6, OpenJDK 21 |
| Query Languages | PostgreSQL 16, MySQL 8.4, MariaDB 11.8, Apache Jena 6.4.0, Neo4j 2026.11 |

Not run, but taken from documentation and general knowledge: the Spark example,
the text index of Fuseki and the full-text index of Neo4j.

## Further reading

**General**

- Jeffrey Friedl, *Mastering Regular Expressions*, O'Reilly, 3rd edition. The
  standard book on backtracking engines.
- [regular-expressions.info](https://www.regular-expressions.info), a tutorial
  and detailed comparison of dialects
- Russ Cox, [Regular Expression Matching Can Be Simple And Fast](https://swtch.com/~rsc/regexp/regexp1.html),
  on automata and the ideas behind RE2
- [regex101.com](https://regex101.com), an interactive tester
- OWASP, [Regular expression Denial of Service](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)

**Utils and Editors**

- [GNU grep manual](https://www.gnu.org/software/grep/manual/grep.html)
- [GNU sed manual](https://www.gnu.org/software/sed/manual/sed.html)
- [Editing in VS Code](https://code.visualstudio.com/docs/editing/codebasics)

**Programming Languages**

- [Python `re`](https://docs.python.org/3/library/re.html)
- [Julia strings and regular expressions](https://docs.julialang.org/en/v1/manual/strings/)
- [Java `Pattern`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/regex/Pattern.html)

**Query Languages**

- [PostgreSQL pattern matching](https://www.postgresql.org/docs/current/functions-matching.html)
- [MySQL regular expressions](https://dev.mysql.com/doc/refman/8.4/en/regexp.html)
- [SPARQL 1.1](https://www.w3.org/TR/sparql11-query/) and
  [XPath functions, section 5.6](https://www.w3.org/TR/xpath-functions-31/#string.match)
- [Cypher string operators](https://neo4j.com/docs/cypher-manual/current/expressions/predicates/string-operators/)
