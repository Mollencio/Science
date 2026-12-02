"""Find pages of a PDF whose text matches a regular expression.

Usage:
    python3 -I tools/pdf_find.py FILE.pdf "REGEX" [--pages 100-140] [--context 1] [--ignore-case]

Prints "page N: line" for every matching line (page = page of the PDF file, 1-based),
so the page number can be used directly in pdftotext -f N and in annotate_pdf specs.
"""
import argparse
import re
import subprocess
import sys


def page_count(pdf):
    out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", out).group(1))


def page_text(pdf, page):
    return subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), pdf, "-"],
                          capture_output=True, text=True).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf")
    ap.add_argument("regex")
    ap.add_argument("--pages", help="range, e.g. 100-140")
    ap.add_argument("--context", type=int, default=0, help="lines of context around a match")
    ap.add_argument("--ignore-case", action="store_true")
    a = ap.parse_args()
    rx = re.compile(a.regex, re.I if a.ignore_case else 0)
    n = page_count(a.pdf)
    p0, p1 = 1, n
    if a.pages:
        p0, p1 = (int(x) for x in a.pages.split("-"))
    hits = 0
    for p in range(p0, min(p1, n) + 1):
        lines = page_text(a.pdf, p).split("\n")
        for i, line in enumerate(lines):
            if rx.search(line):
                hits += 1
                lo, hi = max(0, i - a.context), min(len(lines), i + a.context + 1)
                for j in range(lo, hi):
                    mark = ">" if j == i else " "
                    print(f"page {p}:{mark} {lines[j].rstrip()[:220]}")
                if a.context:
                    print("--")
    print(f"matches: {hits} (pages {p0}-{min(p1, n)} of {n})", file=sys.stderr)


if __name__ == "__main__":
    main()
