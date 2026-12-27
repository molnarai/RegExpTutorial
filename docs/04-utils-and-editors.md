---
title: "4. Utils and Editors"
description: "grep, sed, awk and Visual Studio Code: dialects, extraction, replacement and the differences between Linux and macOS."
weight: 4
---

# 4. Utils and Editors: grep, sed, awk, VS Code

**Goal.** You can search and rewrite files with a regex, on the command line and
in the editor, and you know which dialect you are writing.

## 4.1 Three dialects on the command line

| Dialect | Used by | Special without a backslash |
|---------|---------|-----------------------------|
| **BRE**, basic | `grep`, `sed` | `. * [ ] ^ $` |
| **ERE**, extended | `grep -E`, `sed -E`, `awk` | also `+ ? { } ( ) \|` |
| **PCRE**, Perl-compatible | `grep -P` | everything in chapter 3 |

In a BRE, `+`, `|` and `(` are ordinary characters. GNU grep gives them their
special meaning when a backslash precedes them, exactly the reverse of what you
expect:

```console
$ echo 'a+b aab' | grep -o 'a+b'
a+b
$ echo 'a+b aab' | grep -o 'a\+b'
aab
$ echo 'a+b aab' | grep -oE 'a+b'
aab
```

**Recommendation:** always write `grep -E` and `sed -E`. The command `egrep` is
an old name for `grep -E`; GNU grep has declared it obsolete, and some systems
print a warning.

`\d` does not exist in BRE and ERE. Write `[0-9]`, or use `-P`:

```console
$ echo 'id=4711' | grep -oE '[0-9]+'
4711
$ echo 'id=4711' | grep -oP '\d+'
4711
```

**Always put the pattern in single quotes.** Without them, the shell interprets
`*`, `$`, `\` and `|` itself.

## 4.2 grep

| Option | Effect |
|--------|--------|
| `-E`, `-P`, `-F` | dialect ERE, PCRE, or no regex at all |
| `-i` | ignore case |
| `-v` | lines that do *not* match |
| `-n` | with line numbers |
| `-c` | only the number of matching lines |
| `-o` | only the matching part, each on its own line |
| `-w`, `-x` | match whole words, whole lines |
| `-r DIR` | search a folder |
| `-A 2`, `-B 2`, `-C 2` | lines after, before, around |

The tasks of the running example:

```console
$ grep -nE '^\S+ \S+ ERROR ' app.log
2:2026-12-26 22:37:01 ERROR user=alice id=4711
4:2026-12-27 00:02:13 ERROR user=bob id=4712 msg="timeout after 30s"
6:2026-13-45 99:99:99 ERROR user=mallory id=0
$ grep -vE '^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01]) ' app.log
2026-13-45 99:99:99 ERROR user=mallory id=0
```

The second command inverts the validation: it shows the lines with an
*invalid* date.

**Extraction.** `-o` prints the whole match, including `user=`. With `-P`, `\K`
means "forget what was matched so far":

```console
$ grep -oP 'user=\K\w+' app.log | sort | uniq -c | sort -k1,1nr -k2
      2 bob
      1 alice
      1 carol
      1 dave
      1 mallory
```

**In scripts**, the exit code is often enough: 0 for a match, 1 for none, 2 for
an error. `-q` suppresses the output:

```console
$ grep -qE ' user=mallory ' app.log && echo 'mallory was here'
mallory was here
```

## 4.3 sed and awk

### sed

`sed -E 's/PATTERN/REPLACEMENT/FLAGS'` replaces in every line. Without the flag
`g` it replaces only the first match of each line.

```console
$ echo 'a-b-c' | sed -E 's/-/+/'
a+b-c
$ echo 'a-b-c' | sed -E 's/-/+/g'
a+b+c
$ echo '/usr/local/bin' | sed -E 's|/usr/local|/opt|'
/opt/bin
```

The last line shows that any character may separate the parts. That avoids
`\/` in paths.

With `-n` and the flag `p`, sed prints only lines in which it replaced
something. That turns it into a tool for extraction:

```console
$ sed -nE 's/^(\S+) \S+ ERROR user=(\w+).*/\2 on \1/p' app.log
alice on 2026-12-26
bob on 2026-12-27
mallory on 2026-13-45
```

GNU sed can also change upper and lower case in the replacement:

```console
$ echo 'user=alice' | sed -E 's/user=(\w)(\w*)/User: \U\1\E\2/'
User: Alice
```

`sed -i` changes the file itself. Run the command without `-i` first, or keep a
copy with `-i.bak`.

sed has no lazy quantifiers. Use a negated class, such as `<[^>]*>`.

### awk

awk splits each line into fields, which often makes a complicated pattern
unnecessary. `~` compares one field with a regex:

```console
$ awk '$3 == "ERROR" {print $1, $4}' app.log
2026-12-26 user=alice
2026-12-27 user=bob
2026-13-45 user=mallory
$ awk '$3 ~ /^(WARN|ERROR)$/ && $4 !~ /=mallory$/ {print $3, $4}' app.log
ERROR user=alice
WARN user=bob
ERROR user=bob
```

GNU awk stores the groups of a match in an array:

```console
$ gawk 'match($0, /user=(\w+) id=([0-9]+)/, m) {print m[2], m[1]}' app.log | head -3
1042 carol
4711 alice
77 bob
```

## 4.4 VS Code

*The examples in this section were not run automatically. The replacements in
4.4.2 follow from the JavaScript test at its end.*

Open Find with `Ctrl+F` (Mac: `Cmd+F`), or the search across all files with
`Ctrl+Shift+F` (`Cmd+Shift+F`). Three buttons in the box control the search:

| Button | Effect |
|--------|--------|
| `Aa` | match case |
| `ab` underlined | whole words only |
| `.*` | **regular expression**; without it, the text is searched literally |

### 4.4.1 Two engines

| | Find in one file | Search across files |
|--|------------------|---------------------|
| Engine | JavaScript | ripgrep: Rust regex, or PCRE2 if the pattern needs it |
| Family | backtracking | automaton, or backtracking |
| Lookahead, backreferences | yes | yes, through PCRE2 |
| Lookbehind | any length | fixed length |
| `^` and `$` | every line | every line |

A pattern can therefore work in one box and be rejected in the other. In
practice this concerns mostly lookbehind, for example `(?<=user=\s*)\w+`.
Possessive quantifiers and atomic groups do not exist in JavaScript.

ripgrep itself is also a command. Without help it rejects lookaround, and
`--engine auto` switches to PCRE2 when necessary:

```console
$ rg -oN 'user=(\w+)' -r '$1' app.log | head -2
carol
alice
$ rg -oN --engine auto '(?<=user=)\w+' app.log | head -2
carol
alice
```

### 4.4.2 Replacing

| Find | Replace | Result |
|------|---------|--------|
| `(\d{4})-(\d{2})-(\d{2})` | `$3.$2.$1` | `26.12.2026` |
| `user=(\w+) id=(\d+)` | `id=$2 user=$1` | fields swapped |
| `^(.*)$` | `"$1",` | every line in quotation marks, with a comma |
| `\n{3,}` | `\n\n` | at most one empty line in a row |
| `user=(\w+)` | `user=\u$1` | `user=Alice` |

- `$1` inserts a group, `$0` or `$&` the whole match.
- `\n` in the pattern lets a match extend over several lines.
- Case is changed with `\u$1` (first letter to upper case), `\U$1` (everything
  to upper case), `\l$1` and `\L$1` (the same for lower case). This is a feature
  of VS Code, not of JavaScript.

The same in JavaScript, whose `replace` handles `$1` in the same way:

```javascript
const line = "2026-12-26 22:37:01 ERROR user=alice id=4711";
console.log(line.replace(/(\d{4})-(\d{2})-(\d{2})/gm, "$3.$2.$1"));
console.log(line.replace(/user=(\w+) id=(\d+)/gm, "id=$2 user=$1"));
```
```output
26.12.2026 22:37:01 ERROR user=alice id=4711
2026-12-26 22:37:01 ERROR id=4711 user=alice
```

**Work safely.** The preview of the search across files shows every change
before it happens. Commit your work to Git first, then "Replace All" is easy to
undo.

## 4.5 Linux and macOS

macOS contains the BSD versions of these tools. They were compared on macOS with
the GNU versions used in this tutorial:

| Feature | GNU (Linux) | macOS |
|---------|-------------|-------|
| `grep -P` | yes | no |
| `grep -E` with `\d` | no | yes |
| `\w`, `\b` in sed | yes | no: `[[:alnum:]_]` |
| `\U`, `\L` in the sed replacement | yes | no |
| Change a file | `sed -i 's/…/…/' f` | `sed -i '' 's/…/…/' f` |

Portable scripts use `-E`, POSIX classes and nothing else. Alternatively install
the GNU tools with `brew install grep gnu-sed`; they are then called `ggrep` and
`gsed`.

## 4.6 Summary

| | grep | sed | awk | VS Code |
|--|------|-----|-----|---------|
| Best for | finding | replacing | fields and sums | interactive changes |
| Preferred dialect | `-E` | `-E` | always ERE | JavaScript |
| Group in the replacement | | `\1` | gawk: `gensub` with `\\1` | `$1` |
| Lazy, lookaround | `-P` | no | no | yes |
