"""LegiScan client: every response is cached on disk, one request at a time, hard query cap.

Stops at CAP queries in total, to stay well inside the free API tier.
Usage: .venv/bin/python pipeline/legiscan.py STATE BILL YEAR   (e.g. NH HB2 2021)"""
import base64
import json
import re
import sys
import time
import urllib.parse
import urllib.request

from extract import ROOT

CACHE = ROOT / "data/legiscan"
COUNT = CACHE / "query_count.txt"
CAP = 2000


def key():
    for line in (ROOT / ".env").read_text().splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "LEGISCAN_API_KEY" and value.strip():
            return value.strip().strip("\"'")
    raise SystemExit("LEGISCAN_API_KEY is not set in .env")


def call(op, **params):
    name = "_".join([op] + [f"{k}-{v}" for k, v in sorted(params.items())]).replace("/", "-")
    path = CACHE / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    CACHE.mkdir(parents=True, exist_ok=True)
    used = int(COUNT.read_text()) if COUNT.exists() else 0
    if used >= CAP:
        raise SystemExit(f"query cap reached ({CAP})")
    COUNT.write_text(str(used + 1))
    time.sleep(1)
    query = urllib.parse.urlencode(dict(key=key(), op=op, **params))
    try:
        req = urllib.request.Request(f"https://api.legiscan.com/?{query}", headers={"User-Agent": "bill-text-research/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
    except OSError as e:
        raise SystemExit(f"{op} {params}: request failed ({type(e).__name__} {getattr(e, 'code', '')})") from None  # keeps the key out of tracebacks
    if data.get("status") != "OK":
        raise SystemExit(f"{op} {params}: {data.get('alert', data)}")
    path.write_text(json.dumps(data))
    return data


def plain(number):
    """'SB 0623' -> 'SB623'; some states zero-pad."""
    return re.sub(r"(?<=[A-Z])0+(?=\d)", "", number.replace(" ", "").upper())


def find(state, number, year):
    """All bills with this exact number in sessions covering the year (regular and special)."""
    out = []
    for s in call("getSessionList", state=state)["sessions"]:
        if s["year_start"] <= year <= s["year_end"]:
            for k, b in call("getMasterList", id=s["session_id"])["masterlist"].items():
                if k != "session" and plain(b["number"]) == plain(number):
                    out.append(call("getBill", id=b["bill_id"])["bill"])
    return out


def text(doc):
    """Save one bill version; returns its path."""
    t = call("getBillText", id=doc["doc_id"])["text"]
    ext = {"text/html": "html", "application/pdf": "pdf"}.get(t["mime"], "bin")
    path = CACHE / "texts" / f"{t['doc_id']}.{ext}"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(base64.b64decode(t["doc"]))
    return path


if __name__ == "__main__":
    for bill in find(sys.argv[1], sys.argv[2], int(sys.argv[3])):
        print(bill["bill_id"], bill["state"], bill["bill_number"], bill["session"]["session_name"], "|", bill["title"][:120])
        for h in bill["history"][-2:]:
            print("   ", h["date"], h["action"][:110])
        for d in bill["texts"]:
            print("    text", d["doc_id"], d["date"], d["type"], d["mime"])
    print("queries used:", COUNT.read_text() if COUNT.exists() else 0, "of", CAP)
