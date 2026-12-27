---
title: "Regular Expressions Tutorial"
description: "Regular expressions in utilities and editors, programming languages and query languages: how they work, how they differ, and how to use them safely."
weight: 0
---

# Regular expressions: one idea, many tools

A regular expression, or **regex**, describes a set of strings in a compact
notation. You meet the same notation in `grep`, in your editor, in Python and
Java, and in database queries. It is *almost* the same everywhere, and the
differences cause most of the trouble. This tutorial teaches the common core,
the two kinds of engines behind it, and what is special in each tool.

It is written for people who can program. No knowledge of regular expressions
is assumed.

## Three groups of tools

| Group | Tools | You use a regex to |
|-------|-------|--------------------|
| **Utils and Editors** | grep, sed, awk, VS Code | search and change files by hand or in a shell script |
| **Programming Languages** | Python, Julia, Java | validate, extract and rewrite text in a program |
| **Query Languages** | SQL (mainly PostgreSQL), SPARQL, Cypher | filter and transform text stored in a database |

Every comparison in the tutorial uses these three groups, and each group has its
own chapter.

## Chapters

| Chapter | Topic |
|---------|-------|
| 1 | [Why regular expressions? A first tour](01-first-tour.md) |
| 2 | [Two families of engines](02-engines.md) |
| 3 | [Regular expressions in detail](03-regex-details.md) |
| 4 | [Utils and Editors](04-utils-and-editors.md) |
| 5 | [Programming Languages](05-programming-languages.md) |
| 6 | [Query Languages](06-query-languages.md) |
| 7 | [Exercises and the ReDoS lab](07-exercises.md) |
| A | [Solutions to the exercises](08-solutions.md) |
| B | [Reference: feature matrix, glossary, versions, reading](09-reference.md) |

## Reading paths

- **New to regular expressions:** chapters 1 and 3, then the chapter for your
  tool.
- **You know the basics:** chapter 2 explains *why* patterns behave as they do,
  then [grouping](03-regex-details.md#35-grouping) and
  [lookaround](03-regex-details.md#36-lookaround).
- **You are switching tools:** chapter 4, 5 or 6 and the
  [feature matrix](09-reference.md#feature-matrix).
- **You accept patterns or text from strangers:**
  [Catastrophic backtracking](02-engines.md#catastrophic-backtracking) and
  [3.8](03-regex-details.md#38-pitfalls-and-practice), then the
  [ReDoS lab](07-exercises.md#74-redos-lab).

## Conventions

- Lines beginning with `$` are typed in a terminal, without the `$`. The other
  lines are the output.
- Java examples show only the lines inside `main`. They need
  `import java.util.regex.*;` and `import java.util.*;`.
- SQL examples are for PostgreSQL unless the text says otherwise.
- The outputs are real: a script runs the examples in fixed versions of the tools,
  listed in the [reference](09-reference.md#versions). Examples for VS Code
  cannot be run this way and are marked in the text.
