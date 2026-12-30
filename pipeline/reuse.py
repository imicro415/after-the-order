"""Baseline text reuse, standard library only.

containment = share of the ORIGIN's n-word shingles that also appear in the bill.
Asymmetric on purpose: a long bill that swallows the whole EO list should score high.
normalized = same, after collapsing protected-class lists and possessives.
SW words = matched words in the best Smith-Waterman local alignment with the EO.

Usage: .venv/bin/python pipeline/reuse.py [n=5]"""
import re
import sys
from pathlib import Path

from normalize import clean, normalize

ROOT = Path(__file__).resolve().parent.parent


def tokens(t):
    t = clean(t).lower().replace("’", "'").replace("­", "")
    t = re.sub(r"-\s*\n\s*", "", t)  # rejoin words hyphenated across lines
    t = re.sub(r"\(\s*(?:[a-z]{1,4}|\d{1,2})(?:-\d+)?\s*\)", " ", t)  # (a) (1) (iv) (h-3)
    return re.findall(r"[a-z]+(?:'[a-z]+)?", t)  # drops digits, incl. line numbers


def shingles(tok, n):
    return {tuple(tok[i:i + n]) for i in range(len(tok) - n + 1)}


def align(a, b, match=2, mismatch=-1, gap=-1):
    """Smith-Waterman: score, span in a, span in b, count of matched words."""
    prev = [0] * (len(b) + 1)
    best = (0, 0, 0)
    trace = []
    for i, x in enumerate(a, 1):
        cur = [0] * (len(b) + 1)
        row = bytearray(len(b) + 1)
        for j, y in enumerate(b, 1):
            d = prev[j - 1] + (match if x == y else mismatch)
            u = prev[j] + gap
            left = cur[j - 1] + gap
            s = max(0, d, u, left)
            cur[j] = s
            row[j] = 0 if s == 0 else 1 if s == d else 2 if s == u else 3
            if s > best[0]:
                best = (s, i, j)
        trace.append(row)
        prev = cur
    s, i, j = best
    end_i, end_j, hits = i, j, 0
    while i and j and trace[i - 1][j]:
        step = trace[i - 1][j]
        if step == 1:
            hits += a[i - 1] == b[j - 1]
            i, j = i - 1, j - 1
        elif step == 2:
            i -= 1
        else:
            j -= 1
    return s, (i, end_i), (j, end_j), hits


def load(d):
    return {p.stem: tokens(p.read_text()) for p in sorted((ROOT / d).glob("*.txt"))}


def containment(origin, text, n=5):
    g = shingles(origin, n)
    return 100 * len(g & shingles(text, n)) / len(g)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    origins, bills = load("data/origins/text"), load("data/pilot/text")
    eo = origins["eo13950"]
    texts = {**origins, **bills}
    print(f"% of EO 13950 sec. 2(a)-(c) {n}-grams found in each text")
    print(f"{'':28}{'exact':>8}{'normalized':>12}{'SW words':>10}")
    for name, tok in texts.items():
        hits = align(eo, tok)[3]
        print(f"{name:28}{containment(eo, tok, n):8.1f}{containment(normalize(eo), normalize(tok), n):12.1f}{hits:10}")

    print(f"\nnormalized {n}-grams shared by each pair that are NOT in the EO")
    base = shingles(normalize(eo), n)
    g = {k: shingles(normalize(v), n) - base for k, v in texts.items() if k != "eo13950"}
    print(" " * 28 + "".join(f"{k[:9]:>10}" for k in g))
    for a in g:
        print(f"{a:28}" + "".join(f"{'-' if a == b else len(g[a] & g[b]):>10}" for b in g))


if __name__ == "__main__":
    main()
