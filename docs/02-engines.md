---
title: "2. Two families of engines"
description: "Automata and backtracking: where regular expressions come from, how engines work, and why some patterns take forever."
weight: 2
---

# 2. Two families of engines

**Goal.** You can follow by hand how an engine finds a match, and you can tell
which patterns are dangerous in which tools.

## 2.1 A brief history

```mermaid
timeline
    1951-1956 : Kleene describes regular sets
    1968 : Thompson compiles patterns for the editor QED
    1973 : grep
    1986 : Spencer publishes a free regex library
    1987 : Perl
    1992 : POSIX standardizes BRE and ERE
    1997 : PCRE brings Perl's syntax to other programs
    2010 : RE2 returns to automata
```

The history explains today's split. Regular expressions began as mathematics,
and Ken Thompson's method of 1968 follows the mathematics closely. Perl then
added features that made patterns far more convenient but do not fit the
mathematics. Most programming languages copied Perl.

## 2.2 What "regular" means

In theory, a regular expression is built from only three operations:

| Operation | Example | Describes |
|-----------|---------|-----------|
| Concatenation | `ab` | an `a`, then a `b` |
| Alternation | `a\|b` | an `a` or a `b` |
| Repetition | `a*` | any number of `a`, including none |

Everything else in the classical notation is an abbreviation. `a+` is `aa*`,
`a?` is "`a` or nothing", and `[a-c]` is `a|b|c`.

The sets that can be described like this are the **regular languages**. Exactly
the same sets are recognized by **finite automata**: machines with a fixed
number of states and no other memory. An automaton is *deterministic* (DFA) if
each character leads to exactly one next state, and *nondeterministic* (NFA) if
there may be several. All three descriptions, regex, NFA and DFA, are equally
powerful, and each can be translated into the others.

A fixed number of states means that a finite automaton **cannot count without
limit**. That excludes, for example, balanced parentheses of any depth: after
reading `((((`, the machine would have to remember the number four, and there is
always a larger number than it has states. This is the reason why regular
expressions are the wrong tool for HTML, JSON or program code.

**Backreferences** go beyond regular languages. The pattern `^(a+)b\1$` demands
the same number of `a` on both sides of the `b`, which requires unlimited
counting. An engine that supports backreferences therefore cannot rely on a
finite automaton alone:

```console
$ printf '%s\n' aabaa aabaaa | grep -E '^(a+)b\1$'
aabaa
```

## 2.3 Automata: follow all possibilities at once

Used by: awk, grep, RE2, Go, the Rust regex library (and with it ripgrep).

The engine translates the pattern into an NFA. Here is one for `(a|b)*abb`,
"strings of `a` and `b` that end with `abb`". Thompson's construction produces a
larger one with additional empty transitions; this is the simplified form.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> q0
    q0 --> q0: a, b
    q0 --> q1: a
    q1 --> q2: b
    q2 --> q3: b
    q3 --> [*]
```

In state `q0` an `a` leads to two states: stay, or guess that the final `abb`
begins now. The engine does not guess. It keeps the **set of all states** in
which the machine could be. For the text `aabb`:

| Read | Possible states | Explanation |
|------|-----------------|-------------|
| (start) | q0 | |
| `a` | q0, q1 | stay, or begin `abb` |
| `a` | q0, q1 | the first attempt dies, a new one begins |
| `b` | q0, q2 | the second attempt continues |
| `b` | q0, **q3** | q3 is an accepting state: match |

Each character is read once, and each step handles at most as many states as
the pattern has. For a text of length *n* and a pattern of length *m*, the time
is at most proportional to *n · m*, **for every pattern and every text**.

If the engine remembers the state sets it has already seen, then `{q0, q1}`
becomes a single state of a DFA, and the next visit costs one table lookup. This
**lazy DFA** is what makes grep and RE2 fast.

The price: no backreferences, and usually no lookaround. RE2 rejects them when
the pattern is compiled:

```python
import re2

options = re2.Options()
options.log_errors = False
for pattern in [r"(a|b)*abb", r"(a+)b\1", r"foo(?=bar)"]:
    try:
        re2.compile(pattern, options)
        print(pattern, "-> ok")
    except re2.error as e:
        print(pattern, "->", e.args[0].decode())
```
```output
(a|b)*abb -> ok
(a+)b\1 -> invalid escape sequence: \1
foo(?=bar) -> invalid perl operator: (?=
```

GNU grep does accept backreferences. For such patterns it hands over to a slower
matcher that can backtrack, and gives up the guarantee.

## 2.4 Backtracking: try one possibility after another

Used by: Perl, PCRE (Julia, `grep -P`, MariaDB), Java (Cypher, Jena), Python,
JavaScript (VS Code), ICU (MySQL).

A backtracking engine works through the pattern from left to right, like a
person in a maze. At every choice it takes the first option and remembers the
others. If it gets stuck, it returns to the most recent choice and tries the
next option.

Here is `a*ab` on `aaab`. The star is **greedy**: it first takes as much as it
can.

```mermaid
flowchart TD
    S["a* on aaab"] --> A["a* takes aaa<br>rest: b"]
    A --> A1["a needs an a, finds b"]
    A1 -->|"stuck: go back,<br>give up one a"| B["a* takes aa<br>rest: ab"]
    B --> B1["a matches a<br>rest: b"]
    B1 --> B2["b matches b"]
    B2 --> M(["match: aaab"])
```

A **lazy** star, `a*?`, makes the opposite choice first: it takes as little as
possible, and more only when stuck. Both find a match if there is one. They
differ in *which* one they find.

The advantages are considerable. The engine always knows which path it took, so
groups, backreferences and lookaround are easy to provide. The author of the
pattern controls the order of the attempts.

### Catastrophic backtracking

The disadvantage appears when there is **no** match, because then *all* paths
have to be tried. In `^(a+)+$` a row of `a` can be split between the inner and
the outer plus in very many ways: `aaa` is `(aaa)`, `(aa)(a)`, `(a)(aa)` or
`(a)(a)(a)`. For *n* letters there are 2ⁿ⁻¹ ways, and a `b` at the end makes all
of them fail:

```python volatile
import re, time

for n in (18, 20, 22, 24, 26):
    text = "a" * n + "b"
    start = time.perf_counter()
    re.search(r"^(a+)+$", text)
    print(n, f"{time.perf_counter() - start:.3f} s")
```
```output
18 0.011 s
20 0.047 s
22 0.199 s
24 0.748 s
26 2.811 s
```

Two more letters take four times as long:

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#c2410c"}}}}%%
xychart-beta
    title "Python, ^(a+)+$ on n letters a and one b"
    x-axis "n" [18, 20, 22, 24, 26]
    y-axis "seconds"
    line [0.011, 0.047, 0.199, 0.748, 2.811]
```

At this rate, 40 letters take about half a day. RE2 needs a few milliseconds for the same
pattern with a *million* letters; the
[lab in chapter 7](07-exercises.md#74-redos-lab) compares the two.

If an attacker can supply the text, this is a security hole called **ReDoS**,
regular expression denial of service: one short request occupies a processor for
hours.

### Which tools are affected?

The same pattern does not have the same effect in all backtracking engines. Some
contain a safety net:

| Group | Tool | `^(a+)+$` on `aaa…ab` |
|-------|------|------------------------|
| Utils and Editors | grep, awk | harmless, automaton |
| Utils and Editors | VS Code, find in one file | exponential, JavaScript |
| Programming Languages | Python | **exponential, no limit** |
| Programming Languages | Julia | stops with an error: `match limit exceeded` |
| Programming Languages | Java | harmless here: the engine remembers failed positions |
| Query Languages | PostgreSQL | harmless here: automaton without backreferences |
| Query Languages | MySQL | stops with an error: `Timeout exceeded` |
| Query Languages | MariaDB | gives up, reports **no match** and only a warning |

Do not rely on Java's memory. It is switched off for patterns with
backreferences, and then the time explodes again. The first pattern below
answers immediately, the second one needs four times as long for every two
letters:

```java volatile
for (String regex : new String[] {"^(a+)+$", "^(a+)+\\1$"}) {
    for (int n : new int[] {20, 22, 24}) {
        long start = System.nanoTime();
        Pattern.compile(regex).matcher("a".repeat(n) + "!").find();
        System.out.println(regex + "  n=" + n + "  " + (System.nanoTime() - start) / 1_000_000 + " ms");
    }
}
```
```output
^(a+)+$  n=20  1 ms
^(a+)+$  n=22  0 ms
^(a+)+$  n=24  0 ms
^(a+)+\1$  n=20  50 ms
^(a+)+\1$  n=22  104 ms
^(a+)+\1$  n=24  430 ms
```

Julia reports the problem instead of hanging:

```julia
try
    match(r"^(a+)+$", "a"^30 * "b")
catch e
    println(sprint(showerror, e))
end
```
```output
PCRE.exec error: match limit exceeded
```

### Remedies

1. **Rewrite the pattern** so that every text can be matched in only one way.
   `^(a+)+$` is simply `^a+$`. The warning sign is a repetition inside a
   repetition, or alternatives that can begin with the same text, as in
   `(a|aa)+`.
2. **Forbid going back** with possessive quantifiers (`a++`) or atomic groups
   (`(?>a+)`), see [section 3.3](03-regex-details.md#33-quantifiers).
3. **Limit** the length of the text before matching, and the time if the tool
   allows it.
4. **Use an automaton**, such as RE2, for patterns or texts from strangers.

Possessive quantifiers in Python (3.11 or later):

```python
import re

text = "a" * 5000 + "b"
print(re.search(r"^(?:a++)+$", text))
```
```output
None
```

## 2.5 Comparison

| Aspect | Automata | Backtracking |
|--------|----------|--------------|
| Time | proportional to the text | exponential in the worst case |
| Backreferences | no | yes |
| Lookaround | limited or none | yes |
| Which match? | leftmost-longest (POSIX) or leftmost-first | leftmost-first |
| Lazy quantifiers | in RE2 and Rust, not in grep and awk | yes |
| Examples | grep, awk, RE2, Rust | Perl, PCRE, Java, Python, JavaScript |

**Leftmost** always wins: the match that begins first. The families differ when
several matches begin at the same place. POSIX tools take the **longest**.
Perl-like engines take the **first alternative that works**, in the order you
wrote them:

```console
$ echo 'aab' | grep -oE 'a|aab'
aab
$ echo 'aab' | grep -oP 'a|aab'
a
a
```

RE2 shows that this is a choice and not a consequence of the technique. It is an
automaton, but it imitates Perl and finds `a`.

## 2.6 Which family is my tool in?

```mermaid
flowchart LR
    subgraph U["Utils and Editors"]
        grep["grep, awk"]
        grepP["grep -P"]
        code1["VS Code:<br>one file"]
        code2["VS Code:<br>all files"]
    end
    subgraph P["Programming Languages"]
        py["Python re"]
        jl["Julia"]
        jv["Java"]
    end
    subgraph Q["Query Languages"]
        pg["PostgreSQL"]
        my["MySQL, MariaDB"]
        sp["SPARQL (Jena)"]
        cy["Cypher (Neo4j)"]
    end
    AU(["Automaton"])
    HY(["Hybrid"])
    BT(["Backtracking"])
    grep --> AU
    code2 --> AU
    pg --> HY
    grepP --> BT
    code1 --> BT
    py --> BT
    jl --> BT
    jv --> BT
    my --> BT
    sp --> BT
    cy --> BT
```

PostgreSQL is a **hybrid**: Henry Spencer's engine uses automata where possible
and additional steps for backreferences and groups. VS Code uses two engines,
which [section 4.4](04-utils-and-editors.md#44-vs-code) explains.
