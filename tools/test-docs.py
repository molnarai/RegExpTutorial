#!/usr/bin/env python3
"""Run every example in docs/*.md in the pinned containers and compare the printed output.

    docker compose up -d --build --wait     once, before the first test
    tools/test-docs.py                      check all chapters
    tools/test-docs.py 02 05                check some chapters
    tools/test-docs.py --update 05          write the real output into the document

    ```output after a block   the example must succeed and print this text
    ```error after a block    the example must fail with this message
    ```console                "$ command" lines with their output, one folder per chapter
Words after the language of a block:
    db=NAME      for sql: postgres (default), mysql, mariadb or sqlite
    no-test      not executed
    volatile     executed, output not compared (timings)
Java examples without a class are placed into a main method. Links between chapters are checked too.
Needs only Python 3.9 and Docker.
"""
import argparse
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PW = "tutorial-pw"
FENCE = re.compile(r"^```(?P<lang>\w+)(?P<flags>[^\n]*)\n(?P<code>.*?)^```\n"
                   r"(?:\n?^```(?P<kind>output|error)\n(?P<out>.*?)^```\n)?", re.M | re.S)
SQL = {
    "postgres": ("postgres", ["psql", "-q", "-X", "-U", "postgres", "-v", "ON_ERROR_STOP=1", "-P", "footer=off"]),
    "mysql": ("mysql", ["env", f"MYSQL_PWD={PW}", "mysql", "--default-character-set=utf8mb4", "-uroot", "--table", "tutorial"]),
    "mariadb": ("mariadb", ["env", f"MYSQL_PWD={PW}", "mariadb", "--default-character-set=utf8mb4", "-uroot", "--table", "tutorial"]),
}
TMP = 'd=$(mktemp -d); cd "$d"; cp /data/app.log .; cat > '
RUN = {
    "python": TMP + "main.py; python3 main.py",
    "julia": TMP + "main.jl; julia --startup-file=no --color=no main.jl",
    "javascript": TMP + "main.js; node main.js",
    "java": TMP + "Main.java; java -Xshare:auto Main.java",
    "sparql": TMP + "q.rq; arq --data /data/log.ttl --query q.rq",
    "sqlite": TMP + "q.sql; sqlite3 -bail -box t.db '.read /data/log.sql' '.read q.sql'",
}
JAVA = "import java.util.*;\nimport java.util.regex.*;\nimport java.util.stream.*;\n\n"


def execute(service, command, stdin):
    try:
        p = subprocess.run(["docker", "compose", "exec", "-T", service, *command], cwd=ROOT, input=stdin, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", True
    lines = [x.rstrip() for x in p.stdout.split("\n")]
    return re.sub(r"/tmp/tmp\.\w+/", "", "\n".join(lines)).strip("\n"), p.returncode != 0


def example(lang, code, db):
    if lang == "sql" and db != "sqlite":
        return execute(*SQL[db], code)
    if lang == "cypher":
        return execute("neo4j", ["cypher-shell", "-u", "neo4j", "-p", PW, "--format", "plain"], code)
    if lang == "java" and "class " not in code:
        code = JAVA + "public class Main {\n  public static void main(String[] args) throws Exception {\n" \
               + code + "  }\n}\n"
    return execute("toolbox", ["bash", "-c", RUN["sqlite" if lang == "sql" else lang]], code)


def console(chapter, code):
    """Run the commands of a block, separated by a marker, and return the block with the real output."""
    commands = [c.replace("\n> ", "\n") for c in re.findall(r"^\$ (.*(?:\n> .*)*)", code, re.M)]
    script = f"mkdir -p /work/{chapter}; cd /work/{chapter}; [ -e app.log ] || cp /data/app.log .\n"
    script += "".join(f"{c}\necho; echo '@@@'\n" for c in commands)
    out, _ = execute("toolbox", ["bash", "-c", script], "")
    parts = [p.strip("\n") for p in out.split("@@@")]
    return "\n".join("$ " + c.replace("\n", "\n> ") + ("\n" + p if p else "") for c, p in zip(commands, parts)), False


def slug(heading):
    return re.sub(r"[^\w\- ]", "", re.sub(r"[`*]", "", heading.strip().lower())).replace(" ", "-")


def links():
    text = {p.name: re.sub(r"^```.*?^```", "", p.read_text(), flags=re.M | re.S) for p in (ROOT / "docs").glob("*.md")}
    anchors = {n: {slug(h) for h in re.findall(r"^#+ (.*)$", t, re.M)} for n, t in text.items()}
    return [f"LINK {n}: {file}#{a}" for n, t in text.items()
            for file, a in re.findall(r"\]\(([\w-]+\.md)?(?:#([^)]*))?\)", t)
            if (file or n) not in anchors or (a and a not in anchors[file or n])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chapters", nargs="*")
    ap.add_argument("--update", action="store_true")
    a = ap.parse_args()
    start = time.time()

    load = [(*SQL[db], (ROOT / "data/log.sql").read_text()) for db in SQL]
    load.append(("neo4j", ["cypher-shell", "-u", "neo4j", "-p", PW], (ROOT / "data/log.cypher").read_text()))
    load.append(("toolbox", ["bash", "-c", "rm -rf /work/*"], ""))
    with ThreadPoolExecutor(6) as pool:
        for out, failed in pool.map(lambda job: execute(*job), load):
            if failed:
                sys.exit("cannot load the data; run: docker compose up -d --build --wait\n" + out)

        docs = {}
        for f in sorted((ROOT / "docs").glob("[0-9]*.md")):
            if a.chapters and f.name[:2] not in a.chapters:
                continue
            text, blocks, previous = f.read_text(), [], None
            for m in FENCE.finditer(text):
                flags = dict(x.partition("=")[::2] for x in m["flags"].split())
                if m["lang"] not in [*RUN, "sql", "cypher", "console"] or "no-test" in flags:
                    continue
                if m["lang"] == "console":      # in order within a chapter
                    previous = pool.submit(lambda c, code, p: (p and p.result(), console(c, code))[1],
                                           f.name[:2], m["code"], previous)
                    blocks.append((m, flags, previous))
                else:
                    blocks.append((m, flags, pool.submit(example, m["lang"], m["code"], flags.get("db", "postgres"))))
            docs[f] = (text, blocks)

        bad = count = 0
        for f, (text, blocks) in docs.items():
            edits = []
            for m, flags, job in blocks:
                count += 1
                out, failed = job.result()
                where = f"{f.name}:{text.count(chr(10), 0, m.start()) + 1} {m['lang']}"
                part = "code" if m["lang"] == "console" else "out"
                want = m[part]
                if failed != (m["kind"] == "error"):
                    bad += 1
                    print(f"{'FAIL' if failed else 'SHOULD FAIL'} {where}\n{out[:1200]}\n")
                elif want is not None and out != want.strip("\n"):
                    if a.update:
                        edits.append((*m.span(part), out + "\n"))
                    elif "volatile" not in flags:
                        bad += 1
                        print(f"DIFF {where}\n--- document\n{want}--- real\n{out}\n")
            for s, e, new in reversed(edits):
                text = text[:s] + new + text[e:]
            if edits:
                f.write_text(text)
            print(f"{f.name}: {len(blocks)} examples, {len(edits)} outputs written")
    broken = links()
    print(*broken, sep="\n", end="\n" if broken else "")
    bad += len(broken)
    print(f"{count} examples, {bad} problems, {time.time() - start:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
