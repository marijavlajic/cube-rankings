#!/usr/bin/env python3
"""Write competitions.json: all upcoming WCA competitions, newest announcement first.

Usage: python3 fetch_competitions.py <output file>
Uses the WCA website's unofficial v0 API, so it can break without warning.
"""
import datetime
import json
import sys
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "competitions.json"
BASE = "https://www.worldcubeassociation.org/api/v0/competitions"
KEEP = ["id", "name", "city", "country_iso2", "start_date", "end_date",
        "announced_at", "registration_open", "registration_close",
        "competitor_limit", "event_ids", "cancelled_at", "url"]


def get(page):
    url = f"{BASE}?start={datetime.date.today()}&per_page=100&page={page}"
    req = urllib.request.Request(url, headers={
        "User-Agent": "cube-rankings (github.com/marijavlajic/cube-rankings)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


comps, seen, page = [], set(), 1
while page <= 60:
    batch = get(page)
    if not batch:
        break
    for c in batch:
        if c["id"] not in seen:          # guards against pages that repeat
            seen.add(c["id"])
            comps.append({k: c.get(k) for k in KEEP})
    page += 1

if len(comps) < 50:
    sys.exit(f"only {len(comps)} competitions returned, not writing a new file")

comps.sort(key=lambda c: c["announced_at"] or "", reverse=True)
with open(OUT, "w") as f:
    json.dump({"fetched": datetime.date.today().isoformat(), "competitions": comps},
              f, separators=(",", ":"))
print(f"{len(comps)} competitions written to {OUT}")
