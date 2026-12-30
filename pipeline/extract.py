"""Raw origin/bill files -> plain text. Keeps only operative model text for origins.
Usage: .venv/bin/python pipeline/extract.py"""
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    if path.suffix.lower() == ".pdf":
        return subprocess.run(
            ["pdftotext", str(path), "-"], capture_output=True, text=True, check=True
        ).stdout
    s = path.read_text(errors="ignore")
    if path.suffix.lower() in (".html", ".htm"):
        s = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return s


# origin id -> (raw file, start regex, end regex). Slices off commentary, nav, endnotes.
# The LAST match of the start regex is used, since titles recur in front matter.
ORIGINS = {
    "eo13950": ("eo13950.txt", r"\(a\) ``Divisive concepts'' means", r"\(d\) ``Senior political"),
    "cfra_2021-06": ("cfra_school_board.pdf", r"Section 1\. Definitions", None),
    "manhattan_2021-08": ("manhattan_model.pdf", r"SECTION 1\. PURPOSES", r"\n\f?Endnotes"),
    "goldwater_2022-01": ("goldwater_crt_model.pdf", r"Part I\. Affirmative", None),
    "alec_transp_2022-08": ("alec_transparency.html", r"Model Policy\s", r"Sign up to get updates"),
    "alec_honesty_2022-12": ("alec_honesty.html", r"SECTION 1: Title", r"Sign up to get updates"),
}


def slice_text(t, start, end, label):
    starts = list(re.finditer(start, t))
    if end:
        ends = list(re.finditer(end, t))
        if not ends:
            raise SystemExit(f"{label}: end marker not found")
        stop = ends[-1].start()
        starts = [m for m in starts if m.start() < stop]
    else:
        stop = len(t)
    if not starts:
        raise SystemExit(f"{label}: start marker not found")
    return t[starts[-1].start():stop]


def main():
    o = ROOT / "data/origins"
    for oid, (f, start, end) in ORIGINS.items():
        t = slice_text(read(o / "raw" / f), start, end, oid)
        (o / "text" / f"{oid}.txt").write_text(t)
        print(f"origin {oid:28}{len(t.split()):6} words")
    p = ROOT / "data/pilot"
    for f in sorted((p / "raw").iterdir()):
        if f.name.startswith("."):
            continue
        t = read(f)
        (p / "text" / f"{f.stem}.txt").write_text(t)
        print(f"bill   {f.stem:28}{len(t.split()):6} words")


if __name__ == "__main__":
    main()
