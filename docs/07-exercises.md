---
title: "7. Exercises and the ReDoS lab"
description: "Exercises from easy to hard, tasks for each group of tools, and an experiment with catastrophic backtracking."
weight: 7
---

# 7. Exercises and the ReDoS lab

The [solutions](08-solutions.md) explain one way for each exercise. Yours may
differ. What counts is that it accepts and rejects the right texts.

## 7.1 Easy

**E1.** Write a pattern for a time from `00:00:00` to `23:59:59`. Test it with
`22:37:01`, `24:00:00` and `9:05:00`.

**E2.** What do these patterns match in `The cat scattered 3 cats`?
`cat`, `\bcat\b`, `\bcat`, `cat\w*`.

**E3.** Write a pattern for IPv4 addresses that accepts `192.168.0.1` and rejects
`256.1.1.1` and `1.2.3`.

**E4.** Why does `^ERROR|WARN$` not do what its author wanted? Correct it.

## 7.2 Medium

**E5.** Extract all pairs `key=value` from this line. A value can be a text in
quotation marks: `user=bob id=77 msg="disk 91% full"`.

**E6.** Split the CSV line `1,"Smith, Ann",,42` into its four fields. What happens
with a simple split at the comma? When would you use a CSV library instead?

**E7.** Find words that are repeated by mistake, as in `the the`, also if the
first one is capitalized: `The the end`.

**E8.** Change `lastLoginDate` to `last_login_date`.

## 7.3 Hard

**E9.** Write one pattern that accepts a password if it has 10 to 64 characters, at
least one digit, one lower-case and one upper-case letter, and no white space.

**E10.** Which of these patterns are in danger of catastrophic backtracking?
Rewrite them so that they accept the same texts.
(a) `^(\d+)*$` (b) `^(\w+\s?)*$` (c) `^[a-z]+\d+$` (d) `^(a|ab|b)*$`

**E11.** Trace the state set of the automaton in
[section 2.3](02-engines.md#23-automata-follow-all-possibilities-at-once) for the
text `abab`. Is it accepted?

### One task for each group

**E12, Utils and Editors.** With one command, list how many entries of each level
`app.log` contains. Do not count the word `ERROR` in a message.

**E13, Programming Languages.** Replace every `id=...` by `id=` and a number of
asterisks of the same length, in Python, Julia or Java.

**E14, Query Languages.** In PostgreSQL, SPARQL or Cypher, find the entries whose
message (the text after `msg=`) contains a number.

## 7.4 ReDoS lab

**Question.** How does the time grow with the length of the text, in a
backtracking engine and in an automaton?

Install RE2 with `pip install google-re2` and save this as `redos.py`:

```python volatile
import re, re2, time

PATTERN = r"^(a+)+$"

def measure(engine, text):
    start = time.perf_counter()
    engine.search(PATTERN, text)
    return time.perf_counter() - start

print("letters   Python re        RE2")
for n in (16, 18, 20, 22, 24):
    text = "a" * n + "b"
    print(f"{n:7} {measure(re, text):9.4f} s {measure(re2, text):9.6f} s")

for n in (10_000, 100_000, 1_000_000):
    print(f"{n:7}         --  {measure(re2, 'a' * n + 'b'):9.6f} s")
```
```output
letters   Python re        RE2
     16    0.0027 s  0.000042 s
     18    0.0116 s  0.000046 s
     20    0.0439 s  0.000067 s
     22    0.1699 s  0.000066 s
     24    0.6936 s  0.000070 s
  10000         --   0.000289 s
 100000         --   0.000293 s
1000000         --   0.002917 s
```

Your times will differ, but not the shape: Python's time doubles with each
letter, and RE2's time grows at most in proportion to the text.

**Tasks**

1. By what factor does the time of `re` grow from one line to the next? Predict
   the time for 30 letters, *then* measure it.
2. Remove the `b` at the end of the text. Why is it fast now?
3. Replace the pattern by `^a+$`, then by `^(?:a++)+$` (Python 3.11 or later; not
   possible in RE2). What do you observe?
4. Try `^(\w+\s?)*$` on a sentence that ends with an exclamation mark. Patterns
   like this one occur in real programs. Lengthen the sentence step by step.
5. A web form checks an input of up to 1000 characters with such a pattern. List
   three measures that prevent an attack.

Run the experiment only on your own computer. Increase the length in small steps
and stop with `Ctrl+C`.
