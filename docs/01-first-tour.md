---
title: "1. Why regular expressions? A first tour"
description: "Four everyday tasks on a log file, solved in utilities and editors, programming languages and query languages."
weight: 1
---

# 1. Why regular expressions? A first tour

**Goal.** You see what regular expressions are good for, and you recognize the
same pattern in nine different tools.

## 1.1 A set of strings, written compactly

Suppose you want every date in a file. You cannot list them all, but you can
describe them: four digits, a hyphen, two digits, a hyphen, two digits. As a
regular expression:

```text
\d{4}-\d{2}-\d{2}
```

`\d` stands for a digit and `{4}` for "four times". A hyphen stands for itself.
The pattern describes a **set of strings**, and a **regex engine** decides
whether a text contains a member of that set. Four kinds of work build on that:

| Work | Question |
|------|----------|
| Search | Which lines contain a match? |
| Extraction | Which part of the line is it? |
| Validation | Is the *whole* text a match? |
| Substitution | What does the text look like with every match replaced? |

## 1.2 The running example

All chapters use one small log file, `app.log`:

```console
$ cat app.log
2026-12-26 22:36:58 INFO user=carol id=1042
2026-12-26 22:37:01 ERROR user=alice id=4711
2026-12-26 22:37:05 WARN user=bob id=77 msg="disk 91% full"
2026-12-27 00:02:13 ERROR user=bob id=4712 msg="timeout after 30s"
2026-12-27 00:02:14 INFO user=dave id=1043 msg="no ERROR found"
2026-13-45 99:99:99 ERROR user=mallory id=0
```

The second line is our standard example. The others contain traps: line 5
mentions `ERROR` in its message although it is not an error, and line 6 has an
impossible date.

There are four tasks, one for each kind of work:

1. **Find the errors:** lines whose *level* is `ERROR`.
2. **Extract the user:** `alice` from `user=alice`.
3. **Validate the date:** accept `2026-12-26`, reject `2026-13-45`.
4. **Rewrite the date:** `2026-12-26` becomes `26.12.2026`.

The patterns:

| Task | Pattern | In words |
|------|---------|----------|
| 1 | `^\S+ \S+ ERROR ` | from the start of the line: something without spaces, twice, then `ERROR` |
| 2 | `user=(\w+)` | `user=`, then one or more word characters, which are captured |
| 3 | `^\d{4}-(0[1-9]\|1[0-2])-(0[1-9]\|[12]\d\|3[01])` | month 01 to 12, day 01 to 31 |
| 4 | `(\d{4})-(\d{2})-(\d{2})` | three captured groups, rearranged in the replacement |

Why not simply search for `ERROR`? Because line 5 contains it too:

```console
$ grep -c 'ERROR' app.log
4
$ grep -cE '^\S+ \S+ ERROR ' app.log
3
```

Do not worry about the details of the notation yet.
[Chapter 3](03-regex-details.md) explains every element.

## 1.3 Utils and Editors

Here the pattern is typed directly, for a file you have at hand.

**grep** prints the lines that match. With `-o` it prints only the matching
part:

```console
$ grep -E '^\S+ \S+ ERROR ' app.log
2026-12-26 22:37:01 ERROR user=alice id=4711
2026-12-27 00:02:13 ERROR user=bob id=4712 msg="timeout after 30s"
2026-13-45 99:99:99 ERROR user=mallory id=0
$ grep -oE 'user=\w+' app.log
user=carol
user=alice
user=bob
user=bob
user=dave
user=mallory
```

**sed** replaces. The parentheses capture, and `\1` to `\3` insert what was
captured:

```console
$ sed -E 's/^([0-9]{4})-([0-9]{2})-([0-9]{2})/\3.\2.\1/' app.log | head -2
26.12.2026 22:36:58 INFO user=carol id=1042
26.12.2026 22:37:01 ERROR user=alice id=4711
```

**VS Code** does the same in its Find and Replace box, once the `.*` button is
switched on. Find `(\d{4})-(\d{2})-(\d{2})`, replace with `$3.$2.$1`. Note the
dollar sign where sed wants a backslash.

More in [chapter 4](04-utils-and-editors.md).

## 1.4 Programming Languages

Here the pattern is part of a program, and the match becomes an object with
groups and positions.

**Python**

```python
import re

line = "2026-12-26 22:37:01 ERROR user=alice id=4711"
print(re.search(r"user=(\w+)", line).group(1))
print(re.sub(r"(\d{4})-(\d{2})-(\d{2})", r"\3.\2.\1", line))
```
```output
alice
26.12.2026 22:37:01 ERROR user=alice id=4711
```

**Julia**

```julia
line = "2026-12-26 22:37:01 ERROR user=alice id=4711"
println(match(r"user=(\w+)", line)[1])
println(replace(line, r"(\d{4})-(\d{2})-(\d{2})" => s"\3.\2.\1"))
```
```output
alice
26.12.2026 22:37:01 ERROR user=alice id=4711
```

**Java**

```java
String line = "2026-12-26 22:37:01 ERROR user=alice id=4711";
Matcher m = Pattern.compile("user=(\\w+)").matcher(line);
if (m.find()) System.out.println(m.group(1));
System.out.println(line.replaceAll("(\\d{4})-(\\d{2})-(\\d{2})", "$3.$2.$1"));
```
```output
alice
26.12.2026 22:37:01 ERROR user=alice id=4711
```

Java has no special notation for patterns, so every backslash is written twice.

More in [chapter 5](05-programming-languages.md).

## 1.5 Query Languages

Here the text is already in a database, and the pattern is one condition among
others. The log lines are stored as rows, as RDF triples and as graph nodes.

**SQL** (PostgreSQL), where `~` means "matches":

```sql
SELECT n, substring(line from 'user=(\w+)') AS username
FROM log
WHERE line ~ '^\S+ \S+ ERROR ';
```
```output
 n | username
---+----------
 2 | alice
 4 | bob
 6 | mallory
```

**SPARQL**

```sparql
PREFIX : <http://example.org/log#>
SELECT ?n (REPLACE(?line, "^.*user=(\\w+).*$", "$1") AS ?user)
WHERE {
  ?e :n ?n ; :line ?line .
  FILTER REGEX(?line, "^\\S+ \\S+ ERROR ")
}
ORDER BY ?n
```
```output
-----------------
| n | user      |
=================
| 2 | "alice"   |
| 4 | "bob"     |
| 6 | "mallory" |
-----------------
```

**Cypher**, where `=~` compares the *whole* string, so the pattern needs `.*` at
the end:

```cypher
MATCH (e:Entry)
WHERE e.line =~ '\\S+ \\S+ ERROR .*'
RETURN e.n AS n, split(split(e.line, 'user=')[1], ' ')[0] AS user
ORDER BY n;
```
```output
n, user
2, "alice"
4, "bob"
6, "mallory"
```

More in [chapter 6](06-query-languages.md).

## 1.6 Same task, nine dialects

Keep this table at hand. `P` stands for the pattern in the notation of the
tool.

**Utils and Editors**

| Tool | Find | Extract | Validate the whole text | Rewrite |
|------|------|---------|-------------------------|---------|
| grep | `grep -E 'P'` | `grep -oE 'P'` | `grep -xE 'P'` | not possible |
| sed | `sed -nE '/P/p'` | `sed -nE 's/.*user=(\w+).*/\1/p'` | `sed -nE '/^P$/p'` | `sed -E 's/P/\3.\2.\1/'` |
| VS Code | Find with `.*` on | select all matches, copy | `^P$` checks a line | replace with `$3.$2.$1` |

**Programming Languages**

| Language | Find | Extract | Validate the whole text | Rewrite |
|----------|------|---------|-------------------------|---------|
| Python | `re.search(r"P", s)` | `m.group(1)` | `re.fullmatch(r"P", s)` | `re.sub(r"P", r"\3.\2.\1", s)` |
| Julia | `occursin(r"P", s)` | `match(r"P", s)[1]` | `occursin(r"\A(?:P)\z", s)` | `replace(s, r"P" => s"\3.\2.\1")` |
| Java | `matcher.find()` | `matcher.group(1)` | `s.matches("P")` | `s.replaceAll("P", "$3.$2.$1")` |

**Query Languages**

| Language | Find | Extract | Validate the whole text | Rewrite |
|----------|------|---------|-------------------------|---------|
| SQL (PostgreSQL) | `s ~ 'P'` | `substring(s from 'P')` | `s ~ '^(?:P)$'` | `regexp_replace(s, 'P', '\3.\2.\1')` |
| SPARQL | `REGEX(?s, "P")` | `REPLACE(?s, "^.*P.*$", "$1")` | `REGEX(?s, "^(?:P)$")` | `REPLACE(?s, "P", "$3.$2.$1")` |
| Cypher | `s =~ '.*P.*'` | `split()`, or the APOC library | `s =~ 'P'` | the APOC library |

In sed, `\w` is an extension of GNU sed; on a Mac write `[[:alnum:]_]`.

Three differences explain most surprises when you switch tools:

1. **Part or whole?** Most tools look for a match anywhere. Cypher's `=~`,
   Java's `matches()` and Python's `fullmatch()` insist on the whole text.
2. **How many backslashes?** Java, SPARQL and Cypher process the backslash in
   their string literals first, so they need `\\d`.
3. **`\1` or `$1`?** sed, Python, Julia and PostgreSQL write `\1` in the
   replacement; VS Code, Java, SPARQL and MySQL write `$1`.
