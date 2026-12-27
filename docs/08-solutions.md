---
title: "Solutions to the exercises"
description: "One solution for each exercise, with explanations."
weight: 8
---

# Appendix A. Solutions to the exercises

## A.1 Easy

**E1.** Hours need two alternatives, 00 to 19 and 20 to 23:

```python
import re

for t in ["22:37:01", "24:00:00", "9:05:00"]:
    print(t, bool(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d:[0-5]\d", t)))
```
```output
22:37:01 True
24:00:00 False
9:05:00 False
```

**E2.** `\bcat` finds the beginning of `cat` and `cats`, but not the `cat` inside
`scattered`:

```python
import re

for p in [r"cat", r"\bcat\b", r"\bcat", r"cat\w*"]:
    print(p, [(m.start(), m.group()) for m in re.finditer(p, "The cat scattered 3 cats")])
```
```output
cat [(4, 'cat'), (9, 'cat'), (20, 'cat')]
\bcat\b [(4, 'cat')]
\bcat [(4, 'cat'), (20, 'cat')]
cat\w* [(4, 'cat'), (9, 'cattered'), (20, 'cats')]
```

**E3.** One number from 0 to 255, then three times a period and such a number:

```python
import re

n = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
for ip in ["192.168.0.1", "256.1.1.1", "1.2.3"]:
    print(ip, bool(re.fullmatch(rf"{n}(?:\.{n}){{3}}", ip)))
```
```output
192.168.0.1 True
256.1.1.1 False
1.2.3 False
```

In a program, prefer `ipaddress.ip_address`.

**E4.** The alternation divides the whole pattern: "begins with `ERROR`, or ends
with `WARN`". Correct is `^(ERROR|WARN)$`.

## A.2 Medium

**E5.** The value is either a text in quotation marks or something without spaces.
The quoted version comes first, because `\S+` would also accept `"disk`:

```python
import re

line = 'user=bob id=77 msg="disk 91% full"'
print(re.findall(r'(\w+)=("[^"]*"|\S+)', line))
```
```output
[('user', 'bob'), ('id', '77'), ('msg', '"disk 91% full"')]
```

**E6.** A simple split also divides `"Smith, Ann"`. The pattern describes a field,
either in quotation marks or without a comma, at the beginning or after a comma:

```python
import csv, re

line = '1,"Smith, Ann",,42'
print(line.split(","))
print([m[1] for m in re.finditer(r'(?:^|,)("[^"]*"|[^,]*)', line)])
print(next(csv.reader([line])))
```
```output
['1', '"Smith', ' Ann"', '', '42']
['1', '"Smith, Ann"', '', '42']
['1', 'Smith, Ann', '', '42']
```

Real CSV files contain doubled quotation marks and line breaks inside fields.
Use a library for them.

**E7.** The flag also applies to the backreference:

```python
import re

print(re.sub(r"(?i)\b(\w+) \1\b", r"\1", "The the end of the theme"))
```
```output
The end of the theme
```

The `\b` at the end protects `the theme`.

**E8.** Insert an underscore before each capital letter that is not at the
beginning, then change to lower case:

```python
import re

print(re.sub(r"(?<!^)(?=[A-Z])", "_", "lastLoginDate").lower())
```
```output
last_login_date
```

## A.3 Hard

**E9.** Three conditions as lookaheads, then the length and the permitted
characters:

```python
import re

rule = re.compile(r"(?=.*\d)(?=.*[a-z])(?=.*[A-Z])\S{10,64}")
for p in ["Correct4Horse", "correct4horse", "Short4U", "With Space 42"]:
    print(p, bool(rule.fullmatch(p)))
```
```output
Correct4Horse True
correct4horse False
Short4U False
With Space 42 False
```

**E10.** (a), (b) and (d) are in danger, (c) is not: the letters end where the
digits begin, so there is only one way to divide the text.

| Pattern | Problem | Better |
|---------|---------|--------|
| `^(\d+)*$` | repetition in a repetition | `^\d*$` |
| `^(\w+\s?)*$` | without a space, `\w+` can be divided at will | `^(?:\w+(?:\s\w+)*\s?)?$` |
| `^[a-z]+\d+$` | none | |
| `^(a\|ab\|b)*$` | `ab` is `ab` or `a`, `b` | `^[ab]*$` |

A quick test that old and new accept the same short texts:

```python
import itertools, re

pairs = [("0 ", r"^(\d+)*$", r"^\d*$"),
         ("a ", r"^(\w+\s?)*$", r"^(?:\w+(?:\s\w+)*\s?)?$"),
         ("abc", r"^(a|ab|b)*$", r"^[ab]*$")]
for letters, old, new in pairs:
    texts = ["".join(t) for n in range(9) for t in itertools.product(letters, repeat=n)]
    print(len(texts), all(bool(re.search(old, t)) == bool(re.search(new, t)) for t in texts))
```
```output
511 True
511 True
9841 True
```

**E11.**

| Read | Possible states |
|------|-----------------|
| (start) | q0 |
| `a` | q0, q1 |
| `b` | q0, q2 |
| `a` | q0, q1 |
| `b` | q0, q2 |

q3 is not among them, so `abab` is not accepted. It does not end with `abb`.

## A.4 One task for each group

**E12.** The third field is the level. awk or grep:

```console
$ awk '{print $3}' app.log | sort | uniq -c
      3 ERROR
      2 INFO
      1 WARN
$ grep -oP '^\S+ \S+ \K[A-Z]+' app.log | sort | uniq -c
      3 ERROR
      2 INFO
      1 WARN
```

**E13.**

```python
import re

print(re.sub(r"\bid=(\d+)", lambda m: "id=" + "*" * len(m[1]), "user=alice id=4711"))
```
```output
user=alice id=****
```

```julia
println(replace("user=alice id=4711", r"(?<=\bid=)\d+" => m -> "*"^length(m)))
```
```output
user=alice id=****
```

```java
System.out.println(Pattern.compile("\\bid=(\\d+)").matcher("user=alice id=4711")
    .replaceAll(m -> "id=" + "*".repeat(m.group(1).length())));
```
```output
user=alice id=****
```

**E14.** `[^"]*` keeps the search inside the message:

```sql
SELECT n FROM log WHERE line ~ 'msg="[^"]*\d' ORDER BY n;
```
```output
 n
---
 3
 4
```

```sparql
PREFIX : <http://example.org/log#>
SELECT ?n WHERE { ?e :n ?n ; :line ?line FILTER REGEX(?line, "msg=\"[^\"]*\\d") } ORDER BY ?n
```
```output
-----
| n |
=====
| 3 |
| 4 |
-----
```

```cypher
MATCH (e:Entry) WHERE e.line =~ '.*msg="[^"]*\\d.*' RETURN e.n AS n ORDER BY n;
```
```output
n
3
4
```

## A.5 ReDoS lab

1. The factor is about 4 for two letters, so 2 for each letter. From 24 to 30
   letters it is 2⁶ = 64.
2. The first attempt succeeds: the inner `a+` takes everything and `$` matches.
   Only failure forces the engine to try all possibilities. Tests with valid data
   therefore never reveal the problem.
3. Both are fast. `^a+$` has only one way to divide the text. The possessive
   `a++` gives nothing back, so there is nothing to try.
4. The time explodes as soon as a *single word* before the exclamation mark is
   long, because `\w+` can be divided in many ways. Spaces do not stop it: they
   are optional.
5. For example: rewrite the pattern; limit the length before matching; use RE2; use a
   time limit, as in the package `regex`.
