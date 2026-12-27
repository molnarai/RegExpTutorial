---
title: "6. Query Languages"
description: "Regular expressions in SQL (PostgreSQL, with notes on MySQL, MariaDB and SQLite), SPARQL and Cypher, and their effect on performance."
weight: 6
---

# 6. Query Languages: SQL, SPARQL, Cypher

**Goal.** You can filter, extract and rewrite text in a query, and you know when
a regex makes the query slow.

The six lines of `app.log` are stored in each database:

| Language | Data |
|----------|------|
| SQL | table `log(n, line)` |
| SPARQL | `:e1 :n 1 ; :line "2026-12-26 …"` |
| Cypher | nodes `(:Entry {n: 1, line: "2026-12-26 …"})` |

## 6.1 First ask whether you need a regex

All three languages have simpler tests for fixed text. They are easier to read,
and a database can support them better with an index:

| Test | SQL | SPARQL | Cypher |
|------|-----|--------|--------|
| begins with | `LIKE 'abc%'` | `STRSTARTS(?s, "abc")` | `STARTS WITH 'abc'` |
| contains | `LIKE '%abc%'` | `CONTAINS(?s, "abc")` | `CONTAINS 'abc'` |
| ends with | `LIKE '%abc'` | `STRENDS(?s, "abc")` | `ENDS WITH 'abc'` |
| pattern | `~ 'P'` (PostgreSQL) | `REGEX(?s, "P")` | `=~ 'P'` |

A better design often makes the question disappear: if the level of a log entry
had its own column, `level = 'ERROR'` would be enough. Regular expressions are
at their best in the step that *creates* such columns.

## 6.2 SQL with PostgreSQL

### Operators

| Operator | Meaning |
|----------|---------|
| `~` | matches |
| `~*` | matches, ignoring case |
| `!~`, `!~*` | does not match |

The match may be anywhere in the text. Backslashes are **not** doubled in
ordinary `'...'` strings.

```sql
SELECT n, line FROM log WHERE line ~ '^\S+ \S+ ERROR ';
SELECT n FROM log WHERE line ~* 'TIMEOUT|DISK';
```
```output
 n |                                line
---+--------------------------------------------------------------------
 2 | 2026-12-26 22:37:01 ERROR user=alice id=4711
 4 | 2026-12-27 00:02:13 ERROR user=bob id=4712 msg="timeout after 30s"
 6 | 2026-13-45 99:99:99 ERROR user=mallory id=0

 n
---
 3
 4
```

`LIKE` is not a regex: `%` stands for any text and `_` for one character, and the
whole text must match. The standard's `SIMILAR TO` is a mixture of both that has
little use in PostgreSQL.

### Functions

| Function | Returns |
|----------|---------|
| `substring(s from 'P')` | the first group, or the whole match if there is no group |
| `regexp_match(s, 'P')` | all groups of the first match, as an array |
| `regexp_matches(s, 'P', 'g')` | one row for each match |
| `regexp_replace(s, 'P', 'R', 'g')` | the text with replacements |
| `regexp_split_to_table(s, 'P')` | one row for each part |
| `regexp_like`, `regexp_count`, `regexp_substr` | since version 15, as in other databases |

**One regex, several columns.** This turns the text into a proper table:

```sql
SELECT n, m[1] AS level, m[2] AS username, m[3]::int AS id
FROM log, regexp_match(line, '^\S+ \S+ ([A-Z]+) user=(\w+) id=(\d+)') AS m
ORDER BY n;
```
```output
 n | level | username |  id
---+-------+----------+------
 1 | INFO  | carol    | 1042
 2 | ERROR | alice    | 4711
 3 | WARN  | bob      |   77
 4 | ERROR | bob      | 4712
 5 | INFO  | dave     | 1043
 6 | ERROR | mallory  |    0
```

**One row for each match** with the flag `g`:

```sql
SELECT n, m[1] AS key, m[2] AS value
FROM log, regexp_matches(line, '(\w+)=(\w+|"[^"]*")', 'g') AS m
WHERE n = 3;
```
```output
 n | key  |      value
---+------+-----------------
 3 | user | bob
 3 | id   | 77
 3 | msg  | "disk 91% full"
```

**Rewriting.** Without `g`, only the first match is replaced:

```sql
SELECT regexp_replace(line, '(\d{4})-(\d{2})-(\d{2})', '\3.\2.\1') AS line
FROM log WHERE n = 2;
SELECT regexp_replace('a1b22', '\d+', '#') AS first,
       regexp_replace('a1b22', '\d+', '#', 'g') AS "all";
```
```output
                     line
----------------------------------------------
 26.12.2026 22:37:01 ERROR user=alice id=4711

 first | all
-------+------
 a#b22 | a#b#
```

### Validation as a constraint

A `CHECK` constraint keeps wrong values out of the table. The anchors are
essential, because `~` is satisfied with a match anywhere:

```sql
CREATE TEMP TABLE entry (
  day text CHECK (day ~ '^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$')
);
INSERT INTO entry VALUES ('2026-12-26');
INSERT INTO entry VALUES ('2026-13-45');
```
```error
ERROR:  new row for relation "entry" violates check constraint "entry_day_check"
DETAIL:  Failing row contains (2026-13-45).
```

For a date, the type `date` is better still. The same technique suits product
codes, postal codes and the like.

### What is different in PostgreSQL

- Word boundaries are `\y`, `\m` (beginning of a word) and `\M` (end). `\b` is a
  backspace.
- Alternatives compete by length, not by order.
- No named groups, no possessive quantifiers, no `\p{L}`. Lookahead and
  lookbehind are available.
- **Greedy or lazy is decided for the whole pattern.** The first quantifier
  sets the preference for everything that follows. In Python, the pattern
  below would give `{abc,01234,xyz}`:

```sql
SELECT regexp_match('abc01234xyz', '(.*?)(\d+)(.*)') AS "all lazy",
       regexp_match('abc01234xyz', '(\D*)(\d+)(.*)') AS "clear";
```
```output
  all lazy  |      clear
------------+-----------------
 {abc,0,""} | {abc,01234,xyz}
```

  Because `.*?` comes first, the whole pattern becomes lazy, and `\d+` takes only
  one digit. The second version avoids the mixture and works everywhere.

### Performance

A regex condition normally reads every row. An ordinary index helps only if the
pattern begins with `^` and fixed text, and then only with the collation `C` or
the operator class `text_pattern_ops`.

The extension `pg_trgm` changes that. It indexes all sequences of three
characters, and PostgreSQL derives from the regex which of them must occur:

```sql
SET client_min_messages = warning;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE TEMP TABLE big AS
  SELECT i AS n, 'INFO user=user' || i || ' id=' || i AS line FROM generate_series(1, 50000) AS i;
EXPLAIN (COSTS OFF) SELECT * FROM big WHERE line ~ 'user=user4711\M';
CREATE INDEX ON big USING gin (line gin_trgm_ops);
ANALYZE big;
EXPLAIN (COSTS OFF) SELECT * FROM big WHERE line ~ 'user=user4711\M';
```
```output
                 QUERY PLAN
--------------------------------------------
 Seq Scan on big
   Filter: (line ~ 'user=user4711\M'::text)

                      QUERY PLAN
------------------------------------------------------
 Bitmap Heap Scan on big
   Recheck Cond: (line ~ 'user=user4711\M'::text)
   ->  Bitmap Index Scan on big_line_idx
         Index Cond: (line ~ 'user=user4711\M'::text)
```

The sequential scan has become an index scan. A pattern without three fixed
characters in a row, such as `\d+`, gains nothing.

Against patterns from strangers, set a limit: `SET statement_timeout = '2s';`.

### Other SQL databases

SQL databases agree on little here. The same two tasks elsewhere:

**MySQL** uses the ICU library. The pattern passes through a string literal, so
backslashes are doubled, and the replacement uses `$1`:

```sql db=mysql
SELECT n, REGEXP_SUBSTR(line, '(?<=user=)\\w+') AS username,
       REGEXP_REPLACE(line, '^(\\d+)-(\\d+)-(\\d+) .*', '$3.$2.$1') AS day
FROM log WHERE line REGEXP '^\\S+ \\S+ ERROR ';
```
```output
+---+----------+------------+
| n | username | day        |
+---+----------+------------+
| 2 | alice    | 26.12.2026 |
| 4 | bob      | 27.12.2026 |
| 6 | mallory  | 45.13.2026 |
+---+----------+------------+
```

**MariaDB** uses PCRE2 and looks almost the same, but the replacement uses `\\1`:

```sql db=mariadb
SELECT n, REGEXP_SUBSTR(line, '(?<=user=)\\w+') AS username,
       REGEXP_REPLACE(line, '^(\\d+)-(\\d+)-(\\d+) .*', '\\3.\\2.\\1') AS day
FROM log WHERE line REGEXP '^\\S+ \\S+ ERROR ';
```
```output
+---+----------+------------+
| n | username | day        |
+---+----------+------------+
| 2 | alice    | 26.12.2026 |
| 4 | bob      | 27.12.2026 |
| 6 | mallory  | 45.13.2026 |
+---+----------+------------+
```

**SQLite** knows the operator `REGEXP`, but the library contains no
implementation. The command `sqlite3` brings one along. In a program you provide
it yourself:

```python
import re, sqlite3

db = sqlite3.connect(":memory:")
try:
    db.execute("SELECT 'a1' REGEXP '\\d'")
except sqlite3.OperationalError as e:
    print(e)
db.create_function("regexp", 2, lambda pattern, text: bool(re.search(pattern, text)))
print(db.execute("SELECT 'a1' REGEXP '\\d'").fetchone())
```
```output
no such function: REGEXP
(1,)
```

| | PostgreSQL | MySQL 8 | MariaDB | SQLite |
|--|------------|---------|---------|--------|
| Test | `~`, `regexp_like` | `REGEXP`, `REGEXP_LIKE` | `REGEXP` | `REGEXP`, if provided |
| Ignores case by default | no | yes, by collation | yes, by collation | depends on the function |
| Digit | `'\d'` | `'\\d'` | `'\\d'` | `'\d'` |
| First match | `substring`, `regexp_substr` | `REGEXP_SUBSTR` | `REGEXP_SUBSTR` | |
| Group in the replacement | `\1` | `$1` | `\\1` | |
| Replaces | the first match, all with `'g'` | all | all | |

## 6.3 SPARQL

SPARQL refers to the functions of XPath and XQuery. There are two:

| Function | Purpose |
|----------|---------|
| `REGEX(text, pattern, flags)` | true if the pattern matches anywhere |
| `REPLACE(text, pattern, replacement, flags)` | replaces all matches, groups are `$1` |

The flags are `i`, `m`, `s` and `x` as in [chapter 3](03-regex-details.md#37-flags-and-modes).
XPath 3 adds `q`, "take the pattern literally". Backslashes are doubled in the
string literal.

```sparql
PREFIX : <http://example.org/log#>
SELECT ?n ?day
WHERE {
  ?e :n ?n ; :line ?line .
  FILTER REGEX(?line, "timeout|DISK", "i")
  BIND (REPLACE(?line, "^(\\d+)-(\\d+)-(\\d+) .*$", "$3.$2.$1") AS ?day)
}
ORDER BY ?n
```
```output
--------------------
| n | day          |
====================
| 3 | "26.12.2026" |
| 4 | "27.12.2026" |
--------------------
```

### Extraction

There is no function for extraction. The usual trick is a pattern that covers
the whole text and is replaced by its group. **If it does not match, `REPLACE`
returns the text unchanged**, so test first:

```sparql
SELECT ?text (REPLACE(?text, "^.*user=(\\w+).*$", "$1") AS ?unsafe)
       (IF(REGEX(?text, "user=\\w+"), REPLACE(?text, "^.*user=(\\w+).*$", "$1"), "-") AS ?safe)
WHERE { VALUES ?text { "ERROR user=alice" "no name here" } }
```
```output
-------------------------------------------------
| text               | unsafe         | safe    |
=================================================
| "ERROR user=alice" | "alice"        | "alice" |
| "no name here"     | "no name here" | "-"     |
-------------------------------------------------
```

For simple separators, `STRAFTER(?line, "user=")` and `STRBEFORE` are clearer.

### Only strings

`REGEX` expects a string. An IRI must be converted with `STR()`. Without it, the
filter raises an error, which SPARQL treats as "not true", so the result is
silently empty:

```sparql
PREFIX : <http://example.org/log#>
SELECT (COUNT(?a) AS ?without) (COUNT(?b) AS ?with)
WHERE {
  { ?a a :Entry FILTER REGEX(?a, "#e[12]$") }
  UNION
  { ?b a :Entry FILTER REGEX(STR(?b), "#e[12]$") }
}
```
```output
------------------
| without | with |
==================
| 0       | 2    |
------------------
```

### Portability and performance

- The standard's syntax has classes, quantifiers including lazy ones, groups,
  `\1` and `\p{L}`, and since XPath 3 also `(?:...)`. It has **no** `\b` and no lookaround. Apache Jena
  accepts them because it passes the pattern to Java; other servers may not.
- `FILTER REGEX` runs for every candidate, usually without an index. Put
  selective triple patterns into the query so that few candidates remain, and use
  `CONTAINS` or `STRSTARTS` for fixed text.
- For searching large texts, use a full-text index, such as `text:query` in Jena
  Fuseki. It is an extension of the server and searches words, not patterns.

## 6.4 Cypher

`=~` compares with a **Java** regex, so [section 5.4](05-programming-languages.md#54-java)
applies. There is one important rule: the pattern must match the **whole**
string.

```cypher
RETURN 'alice' =~ 'ali' AS part, 'alice' =~ 'ali.*' AS whole,
       'Alice' =~ '(?i)alice' AS ignoreCase;
```
```output
part, whole, ignoreCase
FALSE, TRUE, TRUE
```

- To search anywhere, write `.*` on both sides.
- Flags are written at the beginning: `(?i)`, `(?m)`, `(?s)`. With line breaks in
  the text, `.*` needs `(?s)`.
- Backslashes in the string literal are doubled: `'\\d+'`.
- If the property is missing, the result is `null`, and `WHERE` drops the row.

```cypher
MATCH (e:Entry)
WHERE e.line =~ '(?i).*(timeout|DISK).*'
RETURN e.n AS n
ORDER BY n;
```
```output
n
3
4
```

The validation is the natural use of `=~`, because it needs no anchors:

```cypher
MATCH (e:Entry)
WITH e.n AS n, split(e.line, ' ')[0] AS day
WHERE NOT day =~ '\\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\\d|3[01])'
RETURN n, day;
```
```output
n, day
6, "2026-13-45"
```

### Extraction and replacement

Cypher itself has neither. `replace()` works with fixed text only, and `split()`
helps with simple separators. The library **APOC**, which is available for every
Neo4j server, fills the gap:

```cypher
MATCH (e:Entry) WHERE e.n IN [2, 4]
RETURN apoc.text.regexGroups(e.line, 'user=(\\w+) id=(\\d+)')[0] AS groups,
       apoc.text.replace(e.line, '^(\\d+)-(\\d+)-(\\d+) .*', '$3.$2.$1') AS day
ORDER BY e.n;
```
```output
groups, day
["user=alice id=4711", "alice", "4711"], "26.12.2026"
["user=bob id=4712", "bob", "4712"], "27.12.2026"
```

### Performance

A text index makes `STARTS WITH`, `CONTAINS` and `ENDS WITH` fast. For `=~` it
does not help: the query plan shows that Neo4j reads all entries and tests each
one. Combine the regex with a condition that can use an index:

```cypher
MATCH (e:Entry)
WHERE e.line CONTAINS 'ERROR' AND e.line =~ '\\S+ \\S+ ERROR .*'
RETURN count(e) AS errors;
```
```output
errors
3
```

For word search in large texts there are full-text indexes, called with
`db.index.fulltext.queryNodes`.

## 6.5 Summary

| | SQL (PostgreSQL) | SPARQL | Cypher |
|--|------------------|--------|--------|
| Match | anywhere | anywhere | **whole string** |
| Ignore case | `~*` | flag `"i"` | `(?i)` |
| Digit | `'\d'` | `"\\d"` | `'\\d'` |
| Extract | `substring`, `regexp_match` | `REPLACE` with a group | APOC |
| Replace | `regexp_replace` | `REPLACE` | APOC |
| Word boundary | `\y` | not in the standard | `\\b` |
| Index | `pg_trgm` | none for `REGEX` | none for `=~` |
| Flavor | its own | XPath | Java |
