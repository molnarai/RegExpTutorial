---
title: "3. Regular expressions in detail"
description: "Characters, anchors, quantifiers, alternation, grouping, lookaround, flags and common pitfalls."
weight: 3
---

# 3. Regular expressions in detail

**Goal.** You can read and write patterns with groups and lookaround, and you
know which elements are not available everywhere.

The examples use Python because its output is easy to read. Differences are
listed by group: Utils and Editors, Programming Languages, Query Languages.

## 3.1 Characters and character classes

Most characters stand for themselves. These have a special meaning:

```text
. ^ $ * + ? ( ) [ ] { } | \
```

A backslash takes the special meaning away: `\.` is a period.

| Pattern | Matches |
|---------|---------|
| `.` | any character except a newline |
| `[abc]` | one of the three |
| `[a-z0-9]` | one from these ranges |
| `[^abc]` | one character that is *not* in the list |
| `\d`, `\D` | a digit, not a digit |
| `\w`, `\W` | a letter, digit or underscore; the opposite |
| `\s`, `\S` | white space; the opposite |

Inside square brackets other rules apply. `.`, `*` and `(` are ordinary there.
Special are `]`, `\`, `^` at the beginning, and `-` between two characters. Put a
hyphen at the end if you mean one: `[a-z_-]`.

```python
import re

print(re.findall(r"3.14", "3.14 3514"))
print(re.findall(r"3\.14", "3.14 3514"))
print(re.findall(r"[^aeiou ]+", "regular expression"))
```
```output
['3.14', '3514']
['3.14']
['r', 'g', 'l', 'r', 'xpr', 'ss', 'n']
```

**POSIX classes** are written with two pairs of brackets: `[[:alpha:]]`,
`[[:digit:]]`, `[[:space:]]`, `[[:upper:]]`. **Unicode properties** select by the
Unicode database: `\p{L}` is a letter in any script, `\p{Lu}` a capital letter.

| Group | `\d` | `[[:digit:]]` | `\p{L}` |
|-------|------|---------------|---------|
| **Utils and Editors** | GNU grep only with `-P`; not in sed or awk; VS Code yes | grep, sed, awk | `grep -P`, VS Code |
| **Programming Languages** | all | Julia; Java writes `\p{Digit}` | Julia, Java; Python only in the package `regex` |
| **Query Languages** | all | PostgreSQL, MySQL | SPARQL, Cypher, MySQL; not PostgreSQL |

**What is a letter?** Python's `\w` contains all Unicode letters. Java's and
JavaScript's contains only ASCII unless you ask for more:

```python
import re

print(re.findall(r"\w+", "Zoë Müller"))
print(re.findall(r"\w+", "Zoë Müller", re.ASCII))
```
```output
['Zoë', 'Müller']
['Zo', 'M', 'ller']
```

```java
Matcher m = Pattern.compile("\\w+").matcher("Zoë Müller");
while (m.find()) System.out.print(m.group() + "|");
System.out.println();
m = Pattern.compile("\\w+", Pattern.UNICODE_CHARACTER_CLASS).matcher("Zoë Müller");
while (m.find()) System.out.print(m.group() + "|");
```
```output
Zo|M|ller|
Zoë|Müller|
```

The same question arises for `\d`, which includes digits of other scripts in
Python. Write `[0-9]` if you mean the ten ASCII digits.

## 3.2 Anchors and boundaries

Anchors match a *position*, not a character.

| Pattern | Position |
|---------|----------|
| `^` | beginning of the text; in multiline mode also of each line |
| `$` | end of the text, or before a final newline; in multiline mode end of each line |
| `\b` | word boundary: between `\w` and not `\w` |
| `\B` | not a word boundary |
| `\A` | beginning of the text, in every mode |
| `\z` | very end of the text, in every mode |

```python
import re

print(re.findall(r"\bcat\b", "cat concat cats cat."))
text = "ERROR one\nINFO two\nERROR three"
print(re.findall(r"^ERROR", text))
print(re.findall(r"^ERROR", text, re.MULTILINE))
```
```output
['cat', 'cat']
['ERROR']
['ERROR', 'ERROR']
```

**The final newline.** In Python, Java and PCRE, `$` also matches before a
newline at the end. A validation with `$` therefore accepts `"42\n"`. Use
`fullmatch`:

```python
import re

print(bool(re.search(r"^\d+$", "42\n")))
print(bool(re.fullmatch(r"\d+", "42\n")))
```
```output
True
False
```

**The end of the text has two names.** Java and PCRE use `\z` for the very end,
while `\Z` permits a final newline. In Python `\Z` means the very end, and `\z`
exists only since version 3.14.

**Word boundaries have several names, too.** GNU grep offers `\b`, `\<` and
`\>`. In PostgreSQL `\y` is the word boundary and `\b` is a *backspace
character*, so a pattern copied from Python fails without a message:

```sql
SELECT 'a cat' ~ '\bcat\b' AS "\b", 'a cat' ~ '\ycat\y' AS "\y";
```
```output
 \b | \y
----+----
 f  | t
```

## 3.3 Quantifiers

| Greedy | Lazy | Possessive | How often |
|--------|------|------------|-----------|
| `*` | `*?` | `*+` | 0 or more |
| `+` | `+?` | `++` | 1 or more |
| `?` | `??` | `?+` | 0 or 1 |
| `{3}` | | | exactly 3 |
| `{2,4}` | `{2,4}?` | `{2,4}+` | 2 to 4 |
| `{2,}` | `{2,}?` | `{2,}+` | 2 or more |

A quantifier applies to the element directly before it: `ab+` is `a` and then
several `b`, `(ab)+` is several `ab`.

```python
import re

html = "<b>bold</b> and <i>italic</i>"
print(re.findall(r"<.+>", html))
print(re.findall(r"<.+?>", html))
print(re.findall(r"<[^>]+>", html))
```
```output
['<b>bold</b> and <i>italic</i>']
['<b>', '</b>', '<i>', '</i>']
['<b>', '</b>', '<i>', '</i>']
```

- **Greedy** takes as much as possible. `.+` runs to the end of the line and
  goes back only to the *last* `>`.
- **Lazy** takes as little as possible and stops at the *first* `>`.
- **The negated class** `[^>]+` cannot run past a `>` in the first place. It says
  what you mean, works in every tool, and gives the engine nothing to try again.
  Prefer it when a single character marks the end.
- **Possessive** takes as much as possible and never gives anything back. That
  saves time when going back cannot help, and it changes the result when it
  could:

```python
import re

print(re.search(r'".*"', 'say "hi"'))
print(re.search(r'".*+"', 'say "hi"'))
```
```output
<re.Match object; span=(4, 8), match='"hi"'>
None
```

In the second pattern `.*+` swallows the closing quotation mark and keeps it.

| Group | Lazy | Possessive |
|-------|------|------------|
| **Utils and Editors** | `grep -P`, VS Code; not `grep -E`, sed, awk | `grep -P` |
| **Programming Languages** | all | Julia, Java, Python since 3.11 |
| **Query Languages** | all | MySQL, MariaDB; Cypher and Jena through Java |

## 3.4 Alternation and precedence

`|` means "or". It binds **weaker than everything else**, so it divides the
whole pattern unless parentheses limit it:

| Pattern | Means |
|---------|-------|
| `^a\|b$` | begins with `a`, **or** ends with `b` |
| `^(a\|b)$` | is exactly `a` or `b` |
| `gr(a\|e)y` | `gray` or `grey`; `gr[ae]y` is better |

```python
import re

words = ["a", "b", "apple", "bob"]
print([w for w in words if re.search(r"^a|b$", w)])
print([w for w in words if re.search(r"^(a|b)$", w)])
```
```output
['a', 'b', 'apple', 'bob']
['a', 'b']
```

The order from strong to weak: groups and classes, quantifiers, concatenation,
alternation.

In a Perl-like engine the **order of the alternatives** matters, because the
first one that works is taken. Put the longer one first:

```python
import re

print(re.findall(r"Java|JavaScript", "Java JavaScript"))
print(re.findall(r"JavaScript|Java", "Java JavaScript"))
print(re.findall(r"\b(?:Java|JavaScript)\b", "Java JavaScript"))
```
```output
['Java', 'Java']
['Java', 'JavaScript']
['Java', 'JavaScript']
```

grep, awk and PostgreSQL would choose the longest in all three cases.

## 3.5 Grouping

Parentheses do two things at once: they hold a part of the pattern together, and
they **capture** the text that matched it.

### Numbers

Groups are numbered by their **opening** parenthesis, from left to right. Group 0
is the whole match. For `((\d{4})-(\d{2}))-(\d{2})` on `2026-12-26`:

```mermaid
flowchart TD
    G0["group 0: 2026-12-26"] --> G1["group 1: 2026-12"]
    G0 --> G4["group 4: 26"]
    G1 --> G2["group 2: 2026"]
    G1 --> G3["group 3: 12"]
```

```python
import re

m = re.search(r"((\d{4})-(\d{2}))-(\d{2})", "on 2026-12-26")
for i in range(5):
    print(i, m.group(i), m.span(i))
```
```output
0 2026-12-26 (3, 13)
1 2026-12 (3, 10)
2 2026 (3, 7)
3 12 (8, 10)
4 26 (11, 13)
```

### Groups that do not capture

`(?:...)` only holds together. Use it when you do not need the text; the
numbers of the other groups then stay as they are:

```python
import re

line = "2026-12-26 22:37:01 ERROR user=alice"
print(re.search(r"(ERROR|WARN) user=(\w+)", line).groups())
print(re.search(r"(?:ERROR|WARN) user=(\w+)", line).groups())
```
```output
('ERROR', 'alice')
('alice',)
```

### Names

Numbers change when somebody inserts a group. Names do not:

```python
import re

m = re.search(r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})", "2026-12-26")
print(m["day"], m.groupdict())
```
```output
26 {'year': '2026', 'month': '12', 'day': '26'}
```

| Group | Notation |
|-------|----------|
| **Utils and Editors** | `grep -P` and VS Code: `(?<year>...)`; `grep -E`, sed and awk have no names |
| **Programming Languages** | Python: `(?P<year>...)`; Java: `(?<year>...)`; Julia: both |
| **Query Languages** | PostgreSQL: no names; MySQL and MariaDB: `(?<year>...)`, but no function returns a group by its name; SPARQL: not in the standard |

Python rejects the notation without `P`, even in version 3.14. RE2 accepts both.

### Backreferences

`\1` in the pattern matches **the same text again** that group 1 captured. That
is different from repeating the pattern:

```python
import re

text = "this is is a test of the the parser"
print(re.findall(r"\b(\w+) \1\b", text))
print(re.sub(r"\b(\w+) \1\b", r"\1", text))
print(re.search(r"(?P<quote>['\"]).*?(?P=quote)", """say "it's" now""").group())
```
```output
['is', 'the']
this is a test of the parser
"it's"
```

The last pattern finds a text in quotation marks that ends with the *same* mark
with which it began. By name, Python writes `(?P=quote)`; Java, Julia and VS Code
write `\k<quote>`.

### Groups in the replacement

| Group | Group 1 | Whole match | Named group |
|-------|---------|-------------|-------------|
| **Utils and Editors** | sed `\1`, VS Code `$1` | sed `&`, VS Code `$0` or `$&` | |
| **Programming Languages** | Python `\1`, Julia `s"\1"`, Java `$1` | Python `\g<0>`, Julia `s"\0"`, Java `$0` | Python `\g<name>`, Julia `s"\g<name>"`, Java `${name}` |
| **Query Languages** | PostgreSQL `\1`, MariaDB `\\1`, MySQL `$1`, SPARQL `$1` | PostgreSQL `\&`, MySQL `$0`, SPARQL `$0` | |

If a digit follows, `\10` would mean group 10. Write `\g<1>0` in Python.

### Repeated groups keep only the last text

```python
import re

print(re.search(r"(?:(\w+) ?)+", "one two three").groups())
print(re.findall(r"\w+", "one two three"))
```
```output
('three',)
['one', 'two', 'three']
```

The group matched three times, but there is only one group 1. To get all parts,
search for the part repeatedly, as in the second line.

### Atomic groups

`(?>...)` matches like `(?:...)`, but once it is complete, the engine does not go
back into it. `(?>a+)` is the same as `a++`. Atomic groups exist in PCRE, Julia,
Java, MySQL and, since version 3.11, in Python.

## 3.6 Lookaround

Lookaround tests what comes before or after the current position **without
consuming it**. The text does not become part of the match.

| Pattern | Condition |
|---------|-----------|
| `(?=...)` | followed by |
| `(?!...)` | not followed by |
| `(?<=...)` | preceded by |
| `(?<!...)` | not preceded by |

```python
import re

line = "2026-12-26 22:37:01 ERROR user=alice id=4711"
print(re.search(r"(?<=user=)\w+", line).group())
print(re.findall(r"\w+(?==)", line))
print(re.findall(r"\b\d+\b(?!:)", "10:20:30"))
```
```output
alice
['user', 'id']
['30']
```

**Several conditions at once.** A password with at least 8 characters, a digit
and a capital letter. Every lookahead starts at the same position, the
beginning:

```python
import re

rule = r"(?=.*\d)(?=.*[A-Z]).{8,}"
for password in ["Secret123", "secret123", "Se1"]:
    print(password, bool(re.fullmatch(rule, password)))
```
```output
Secret123 True
secret123 False
Se1 False
```

**Thousands separators.** Insert a comma at every position that has a digit
before it and a multiple of three digits after it:

```python
import re

print(re.sub(r"(?<=\d)(?=(\d{3})+$)", ",", "1234567"))
```
```output
1,234,567
```

**Lookbehind is restricted**, because most engines have to know how far to go back:

| Group | Lookahead | Lookbehind |
|-------|-----------|------------|
| **Utils and Editors** | `grep -P`, VS Code; not `grep -E`, sed, awk | `grep -P`: fixed length; VS Code: any length in one file, fixed length in the search across files |
| **Programming Languages** | all | Python: fixed length; Julia: fixed length for each alternative; Java: needs an upper limit, such as `{1,5}` |
| **Query Languages** | PostgreSQL, MySQL, MariaDB; not in the SPARQL standard, but in Jena; Cypher as in Java | the same |

```python
import re

try:
    re.search(r"(?<=user=|id=)\w+", "id=4711")
except re.error as e:
    print(e)
print(re.search(r"(?:(?<=user=)|(?<=id=))\w+", "id=4711").group())
```
```output
look-behind requires fixed-width pattern
4711
```

Often you need no lookbehind at all: `user=(\w+)` with a group does the same and
works everywhere.

## 3.7 Flags and modes

| Mode | Inline | Effect |
|------|--------|--------|
| Ignore case | `(?i)` | `error` also finds `ERROR` |
| Multiline | `(?m)` | `^` and `$` match at every line |
| Dot matches all | `(?s)` | `.` also matches a newline |
| Extended | `(?x)` | white space and comments in the pattern are ignored |

"Multiline" and "single-line" (another name for "dot matches all") sound like
opposites, but they are independent: one is about `^` and `$`, the other about
`.`.

Extended mode makes long patterns readable:

```python
import re

entry = re.compile(r"""
    ^(?P<date>\d{4}-\d{2}-\d{2}) \s
     (?P<time>[\d:]{8})          \s
     (?P<level>[A-Z]+)           \s
     user=(?P<user>\w+)          # letters, digits, underscore
""", re.VERBOSE)
print(entry.match("2026-12-26 22:37:01 ERROR user=alice id=4711").groupdict())
```
```output
{'date': '2026-12-26', 'time': '22:37:01', 'level': 'ERROR', 'user': 'alice'}
```

`(?i:...)` limits a flag to a part of the pattern:

```python
import re

print(re.findall(r"(?i:error) [A-Z]\d", "Error A1, ERROR a1, error B2"))
```
```output
['Error A1', 'error B2']
```

| Group | How to ignore case |
|-------|--------------------|
| **Utils and Editors** | `grep -i`, GNU sed `s/P/R/I`, VS Code button `Aa` |
| **Programming Languages** | Python `re.IGNORECASE`, Julia `r"P"i`, Java `Pattern.CASE_INSENSITIVE` |
| **Query Languages** | PostgreSQL `~*`, SPARQL `REGEX(?s, "P", "i")`, Cypher `(?i)`; MySQL usually ignores case already |

PostgreSQL's `(?x)` and `(?i)` stand at the beginning of the pattern and apply to
all of it. Its letters differ in part: `(?n)` is the multiline mode.

## 3.8 Pitfalls and practice

**Say what may not be there.** Most wrong patterns match too much. Anchor the
pattern, prefer `[^"]*` to `.*`, and test texts that must *not* match.

**Count the layers of escaping.** A pattern often passes through several
languages before it reaches the engine. To match one backslash, the engine needs
`\\`. In a Java string literal that becomes four characters:

| Layer | One backslash in the text | A digit |
|-------|---------------------------|---------|
| Regex engine | `\\` | `\d` |
| Shell in single quotes, Python `r"..."`, Julia `r"..."` | `\\` | `\d` |
| PostgreSQL `'...'` | `\\` | `\d` |
| Java `"..."`, SPARQL `"..."`, Cypher `'...'`, MySQL `'...'` | `\\\\` | `\\d` |

In the shell, always use **single** quotes. Double quotes let the shell change
`$` and `\`.

**Escape text that is not a pattern.** If a user searches for `a.b`, the period
is not meant as a wildcard:

```python
import re

term = "a.b"
print(re.findall(term, "a.b axb"))
print(re.findall(re.escape(term), "a.b axb"))
```
```output
['a.b', 'axb']
['a.b']
```

Java has `Pattern.quote`, grep has `-F`, SPARQL has `CONTAINS`.

**Know when to stop.** HTML, JSON and program code are nested, and
[section 2.2](02-engines.md#22-what-regular-means) showed that regular
expressions cannot count levels. Use a parser. Likewise, a pattern can check the
*form* of a date, but not whether February 30 exists; let a date library do
that.

**Test.** Write down texts that must match and texts that must not, and keep them
as a unit test. Websites such as regex101.com explain a pattern step by step.
Choose the right flavor there, and do not paste confidential data.

**Take care with strangers.** Both the text and the pattern can be an attack,
see [section 2.4](02-engines.md#catastrophic-backtracking).
