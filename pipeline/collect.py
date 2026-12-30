"""Pull every version of the candidate laws and report reuse plus the 'discomfort' clause.
Usage: .venv/bin/python pipeline/collect.py"""
import json
import re

from extract import ROOT, read
from legiscan import COUNT, find, text
from normalize import normalize
from reuse import containment, load, tokens

LAWS = [("NH", "HB2", 2021), ("AR", "SB627", 2021), ("TN", "SB623", 2021), ("TN", "HB580", 2021), ("SC", "H4100", 2021),
        ("ND", "HB1508", 2021), ("TX", "SB3", 2021), ("GA", "HB1084", 2022), ("KY", "SB1", 2022),
        ("MS", "SB2113", 2022), ("SD", "HB1012", 2022), ("TN", "SB2290", 2022), ("TN", "HB2670", 2022)]
MARKERS = {"US-racist item": r"(?:united states|america)[a-z ]{0,40} (?:is|are) fundamentally",
           "'members of' edit": r"created by a? ?members of a particular",
           "typo": r"created by a members of", "slavery": r"advent of slavery",
           "inculcate (Kurtz rev.)": r"instructional practices that serve to inculcate",
           "compel": r"personally affirm adopt or adhere"}


def main():
    eo = load("data/origins/text")["eo13950"]
    rows = []
    for state, num, year in LAWS:
        bills = find(state, num, year)
        if not bills:
            print(f"\n{state} {num} {year}: not found")
        for b in bills:
            print(f"\n{state} {b['bill_number']} {b['session']['session_name']} | status {b['status']} {b['status_date']} | {b['title'][:90]}")
            for d in b["texts"]:
                path = text(d)
                tok = tokens(read(path))
                s = " ".join(tok)
                exact, adj = containment(eo, tok), containment(normalize(eo), normalize(tok))
                feel = [m.group() for m in re.finditer(r"(?:\w+(?:'s)? ){12}(?:discomfort|anguish)(?: \w+(?:'s)?){24}", s)]
                marks = [k for k, p in MARKERS.items() if re.search(p, s)]
                rows.append(dict(state=state, bill=b["bill_number"], session=b["session"]["session_name"], status=b["status"],
                                 status_date=b["status_date"], version=d["type"], date=d["date"], words=len(tok),
                                 exact=round(exact, 1), adjusted=round(adj, 1), markers=marks, feeling=feel, file=str(path.relative_to(ROOT))))
                print(f"   {d['date']} {d['type']:12}{len(tok):7}w exact {exact:3.0f}% adj {adj:3.0f}% {marks}")
            if not b["texts"]:
                print("   no text on LegiScan")
            elif rows[-1]["feeling"]:
                print("   FEELING:", rows[-1]["feeling"][0])
    (ROOT / "data/laws.json").write_text(json.dumps(rows, indent=1))
    print("\nqueries used:", COUNT.read_text())


if __name__ == "__main__":
    main()
