"""Check that every number of an article appears in the evidence files.

Usage:
    python3 -I tools/audit_numbers.py ARTICLE.(md|docx) EVIDENCE1.(md|docx) [EVIDENCE2 ...] [--skip-years]

Numbers are taken in the Russian format used by the project (1 234,5; 2284; 35,8).
The reference list of the article (after "Список литературы") is ignored. Prints each
number that is not found in the evidence with the article line numbers where it occurs.
"""
import argparse
import re
import subprocess

NUM = re.compile(r"(?<![\w.,])(\d{1,3}(?: \d{3})+(?:,\d+)?|\d+,\d+|\d{3,})(?![\w])")


def read(path):
    if path.endswith(".docx"):
        return subprocess.run(["pandoc", "-t", "plain", "--wrap=none", path], capture_output=True, text=True, check=True).stdout
    return open(path, encoding="utf-8").read()


def norm(t):
    return t.replace(" ", " ").replace(" ", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("article")
    ap.add_argument("evidence", nargs="+")
    ap.add_argument("--skip-years", action="store_true", help="ignore 1900–2099 standing alone")
    a = ap.parse_args()
    art = norm(read(a.article)).split("Список литературы")[0]
    ev = norm(" ".join(read(p) for p in a.evidence))
    missing = {}
    total = set()
    for i, line in enumerate(art.split("\n"), 1):
        for n in NUM.findall(line):
            if a.skip_years and re.fullmatch(r"(19|20)\d\d", n):
                continue
            total.add(n)
            if n not in ev and n.replace(" ", "") not in ev:
                missing.setdefault(n, []).append(i)
    for n, ls in sorted(missing.items(), key=lambda kv: kv[1][0]):
        print(f"{n}\tстроки {', '.join(map(str, ls[:8]))}")
    print(f"чисел в статье: {len(total)}; не найдено в доказательствах: {len(missing)}")


if __name__ == "__main__":
    main()
