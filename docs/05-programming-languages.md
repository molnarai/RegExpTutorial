---
title: "5. Programming Languages"
description: "Regular expressions in Python, Julia and Java: literals, functions, groups, replacement, flags and the running example."
weight: 5
---

# 5. Programming Languages: Python, Julia, Java

**Goal.** You can use the regex library of your language idiomatically and avoid
its typical traps.

## 5.1 The same steps in three languages

| Step | Python | Julia | Java |
|------|--------|-------|------|
| Write a pattern | `r"\d+"` | `r"\d+"` | `"\\d+"` |
| Compile it | `re.compile(...)` | done by the literal | `Pattern.compile(...)` |
| Is there a match? | `re.search(p, s)` | `occursin(p, s)` | `p.matcher(s).find()` |
| Is the whole text a match? | `re.fullmatch(p, s)` | `\A(?:...)\z` | `p.matcher(s).matches()` |
| First match | `re.search(p, s)` | `match(p, s)` | `find()`, then `group()` |
| All matches | `re.finditer(p, s)` | `eachmatch(p, s)` | `p.matcher(s).results()` |
| Replace | `re.sub(p, r, s)` | `replace(s, p => r)` | `s.replaceAll(p, r)` |
| Split | `re.split(p, s)` | `split(s, p)` | `s.split(p)` |
| No match gives | `None` | `nothing` | `false` |
| Engine | its own, backtracking | PCRE2 | its own, backtracking |

## 5.2 Python

### Patterns and functions

Write patterns as **raw strings**, `r"..."`, in which Python leaves the
backslash alone. Without the `r`, `"\b"` is a backspace character.

Three functions look for one match and differ in where it may be:

```python
import re

for text in ["4711", "4711 ok", "id 4711"]:
    print(f"{text!r:10}",
          "search:", bool(re.search(r"\d+", text)),
          "match:", bool(re.match(r"\d+", text)),
          "fullmatch:", bool(re.fullmatch(r"\d+", text)))
```
```output
'4711'     search: True match: True fullmatch: True
'4711 ok'  search: True match: True fullmatch: False
'id 4711'  search: True match: False fullmatch: False
```

`match` is anchored at the beginning only. Use `fullmatch` for validation and
`search` for everything else.

### Match objects

All of them return a match object or `None`. The test for `None` is essential,
otherwise `.group()` raises an `AttributeError`:

```python
import re

line = "2026-12-26 22:37:01 ERROR user=alice id=4711"
if m := re.search(r"user=(?P<user>\w+) id=(?P<id>\d+)", line):
    print(m.group(0), m.group(1), m["id"], m.span("user"), m.groupdict(), sep="\n")
```
```output
user=alice id=4711
alice
4711
(31, 36)
{'user': 'alice', 'id': '4711'}
```

### All matches

`findall` returns strings, but as soon as the pattern contains groups it returns
the groups. That surprises everyone once. `finditer` always gives match objects:

```python
import re

text = "user=alice user=bob"
print(re.findall(r"user=\w+", text))
print(re.findall(r"user=(\w+)", text))
print(re.findall(r"(user)=(\w+)", text))
print([m.group() for m in re.finditer(r"(user)=(\w+)", text)])
```
```output
['user=alice', 'user=bob']
['alice', 'bob']
[('user', 'alice'), ('user', 'bob')]
['user=alice', 'user=bob']
```

### Replacing with a function

Instead of a text, `re.sub` accepts a function that computes the replacement from
the match:

```python
import re

line = "2026-12-26 ERROR user=alice id=4711"
print(re.sub(r"(?<=id=)\d+", lambda m: "*" * len(m[0]), line))
print(re.sub(r"user=(\w+)", lambda m: f"user={m[1].title()}", line))
```
```output
2026-12-26 ERROR user=alice id=****
2026-12-26 ERROR user=Alice id=4711
```

### Compile, or not?

`re.compile` makes sense when a pattern is used often or deserves a name. The
gain in speed is small, because Python keeps recently used patterns anyway.

### The running example

A regex checks the form, `datetime` checks the calendar:

```python
import re
from datetime import datetime

ENTRY = re.compile(r"(?P<time>\S+ \S+) (?P<level>[A-Z]+) user=(?P<user>\w+)")

for line in open("app.log"):
    m = ENTRY.match(line)
    if not m or m["level"] != "ERROR":
        continue
    try:
        when = datetime.strptime(m["time"], "%Y-%m-%d %H:%M:%S")
        print(m["user"], f"{when:%d.%m.%Y}")
    except ValueError:
        print(m["user"], "invalid date:", m["time"])
```
```output
alice 26.12.2026
bob 27.12.2026
mallory invalid date: 2026-13-45 99:99:99
```

### Good to know

- Python has no time limit for a match in `re`. The package `regex`
  (`pip install regex`) offers one, and also `\p{L}`, lookbehind of any length
  and all captures of a repeated group:

```python
import regex

print(regex.search(r"(?:(\w+) ?)+", "one two three").captures(1))
print(regex.findall(r"\p{Lu}\p{Ll}+", "Zoë met Émile"))
try:
    regex.search(r"^(a+)+\1$", "a" * 60 + "b", timeout=0.2)
except TimeoutError as e:
    print("stopped:", e)
```
```output
['one', 'two', 'three']
['Zoë', 'Émile']
stopped: regex timed out
```

- `google-re2` offers nearly the same functions as `re`, with an automaton.

## 5.3 Julia

### Patterns and match objects

`r"..."` is a compiled regex, and the backslash needs no doubling. `match`
returns a `RegexMatch` or `nothing`:

```julia
line = "2026-12-26 22:37:01 ERROR user=alice id=4711"
m = match(r"user=(?<user>\w+) id=(?<id>\d+)", line)
println(m.match)
println(m[:user], " ", m["id"], " ", m[1])
println(m.offset, " ", m.offsets, " ", m.captures)
println(match(r"user=(\w+)", "nobody") === nothing)
```
```output
user=alice id=4711
alice 4711 alice
27 [32, 41] Union{Nothing, SubString{String}}["alice", "4711"]
true
```

The captures are `SubString`s, not numbers. Convert with `parse(Int, m[:id])`.

### All matches

`eachmatch` is an iterator. With `overlap = true` matches may share characters:

```julia
println([m[1] for m in eachmatch(r"(\w+)=", "user=alice id=4711")])
println([m.match for m in eachmatch(r"ABA", "ABABA")])
println([m.match for m in eachmatch(r"ABA", "ABABA", overlap = true)])
```
```output
SubString{String}["user", "id"]
SubString{String}["ABA"]
SubString{String}["ABA", "ABA"]
```

### Replacing

Groups in the replacement need a **substitution string**, `s"..."`. In an
ordinary string, `"\1"` is a control character. As in Python, a function is
possible; it receives the matched text:

```julia
date = "2026-12-26"
println(replace(date, r"(\d+)-(\d+)-(\d+)" => s"\3.\2.\1"))
println(replace(date, r"(?<y>\d+)-(?<m>\d+)-(?<d>\d+)" => s"\g<d>.\g<m>.\g<y>"))
println(replace("alice and bob", r"\b\w" => uppercase))
```
```output
26.12.2026
26.12.2026
Alice And Bob
```

### Flags and composition

Flags follow the closing quotation mark: `i`, `m`, `s`, `x`. In `r"..."`, `$` is
an anchor and **not** the interpolation of a variable. To build a pattern from
parts, multiply:

```julia
level = "error"
p = r"\b"i * level * r"\b"i
println(p)
println(match(p, "an ERROR here"))
println(occursin(r"a.b" , "axb"), " ", occursin(r"" * "a.b", "axb"))
```
```output
r"(?:\b)\Qerror\E(?:\b)"i
RegexMatch("ERROR")
true false
```

The string in the middle is taken literally, as the last line shows: its period
is not a wildcard. With `Regex("...$x...")` it would be part of the pattern.

### The running example

```julia
using Dates

const ENTRY = r"^(?<date>\S+) \S+ ERROR user=(?<user>\w+)"

for line in eachline("app.log")
    m = match(ENTRY, line)
    m === nothing && continue
    date = tryparse(Date, m[:date])
    println(m[:user], " ", date === nothing ? "invalid date: $(m[:date])" : Dates.format(date, "dd.mm.yyyy"))
end
```
```output
alice 26.12.2026
bob 27.12.2026
mallory invalid date: 2026-13-45
```

## 5.4 Java

### Patterns and matchers

A `Pattern` is the compiled regex, and a `Matcher` applies it to one text. The
pattern is an ordinary string, so **every backslash is doubled**.

```java
Pattern p = Pattern.compile("\\d+");
for (String s : new String[] {"4711", "4711 ok", "id 4711"}) {
    System.out.println(s + " -> find: " + p.matcher(s).find()
        + ", lookingAt: " + p.matcher(s).lookingAt()
        + ", matches: " + p.matcher(s).matches());
}
```
```output
4711 -> find: true, lookingAt: true, matches: true
4711 ok -> find: true, lookingAt: true, matches: false
id 4711 -> find: true, lookingAt: false, matches: false
```

`find` corresponds to Python's `search`, `lookingAt` to `match` and `matches` to
`fullmatch`. `String.matches` is also a test of the whole text:
`"id 4711".matches("\\d+")` is false.

### Groups

Call `find()` or `matches()` before you ask for a group. Otherwise Java throws an
`IllegalStateException`:

```java
String line = "2026-12-26 22:37:01 ERROR user=alice id=4711";
Matcher m = Pattern.compile("user=(?<user>\\w+) id=(?<id>\\d+)").matcher(line);
if (m.find()) {
    System.out.println(m.group("user") + " " + m.group(2) + " " + m.start("user"));
}
m.reset();
System.out.println(m.group());
```
```error
alice 4711 31
Exception in thread "main" java.lang.IllegalStateException: No match found
	at java.base/java.util.regex.Matcher.checkMatch(Matcher.java:1852)
	at java.base/java.util.regex.Matcher.group(Matcher.java:687)
	at java.base/java.util.regex.Matcher.group(Matcher.java:645)
	at Main.main(Main.java:13)
```

Names of groups consist of letters and digits only, without an underscore.

### All matches and replacement

```java
String text = "user=alice user=bob";
Pattern p = Pattern.compile("user=(\\w+)");
System.out.println(p.matcher(text).results().map(r -> r.group(1)).toList());
System.out.println(p.matcher(text).replaceAll("user=<$1>"));
System.out.println(p.matcher(text).replaceAll(r -> r.group().toUpperCase()));
```
```output
[alice, bob]
user=<alice> user=<bob>
USER=ALICE USER=BOB
```

The version with a function exists since Java 9. Older code does the same with
`appendReplacement` and `appendTail`:

```java
Matcher m = Pattern.compile("\\d+").matcher("a1 b22");
StringBuilder out = new StringBuilder();
while (m.find()) m.appendReplacement(out, String.valueOf(Integer.parseInt(m.group()) * 2));
m.appendTail(out);
System.out.println(out);
```
```output
a2 b44
```

### Literal text

`Pattern.quote` protects a text in the pattern, and `Matcher.quoteReplacement`
protects `$` and `\` in the replacement. `String.replace` uses no regex at all,
whereas `replaceAll` and `split` do:

```java
System.out.println("a.b.c".replace(".", "-") + " " + "a.b.c".replaceAll(".", "-"));
System.out.println(Arrays.toString("a|b".split(Pattern.quote("|"))));
System.out.println("price".replaceAll("price", Matcher.quoteReplacement("$5")));
```
```output
a-b-c -----
[a, b]
$5
```

### Flags

Flags are combined with `|`, or written inline:

```java
Pattern p = Pattern.compile("^error$", Pattern.CASE_INSENSITIVE | Pattern.MULTILINE);
System.out.println(p.matcher("ok\nERROR\nok").find());
System.out.println("ERROR".matches("(?i)error"));
```
```output
true
true
```

### The running example

```java
import java.nio.file.*;
import java.time.*;
import java.time.format.*;
import java.util.regex.*;

public class Main {
    static final Pattern ENTRY = Pattern.compile("^(?<date>\\S+) \\S+ ERROR user=(?<user>\\w+)");

    public static void main(String[] args) throws Exception {
        for (String line : Files.readAllLines(Path.of("app.log"))) {
            Matcher m = ENTRY.matcher(line);
            if (!m.find()) continue;
            try {
                LocalDate date = LocalDate.parse(m.group("date"));
                System.out.println(m.group("user") + " " + date.format(DateTimeFormatter.ofPattern("dd.MM.yyyy")));
            } catch (DateTimeParseException e) {
                System.out.println(m.group("user") + " invalid date: " + m.group("date"));
            }
        }
    }
}
```
```output
alice 26.12.2026
bob 27.12.2026
mallory invalid date: 2026-13-45
```

### Java regexes in Spark

Apache Spark runs on the JVM and uses Java's syntax, even when you program in
Python. `rlike` finds a match anywhere, and `regexp_extract` returns one group,
or an empty string if there is no match. (This example was not run.)

```python no-test
from pyspark.sql.functions import col, regexp_extract

errors = (logs.where(col("line").rlike(r"^\S+ \S+ ERROR "))
              .withColumn("user", regexp_extract("line", r"user=(\w+)", 1)))
```

## 5.5 Summary

| Trap | Python | Julia | Java |
|------|--------|-------|------|
| Backslash | forgotten `r` | none in `r"..."` | must be doubled |
| Whole text | `match` tests only the beginning | write `\A` and `\z` | `matches` and `find` confused |
| Forgotten check | `None.group()` | `nothing[1]` | `group()` before `find()` |
| Group in the replacement | `r"\1"` | `s"\1"`, not `"\1"` | `"$1"` |
| Literal text | `re.escape` | `r"" * text` | `Pattern.quote` |
| ReDoS | no limit | error | partly protected |
