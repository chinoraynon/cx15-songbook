"""Build docs/songs.js for the CX15 songbook web app.

Sources:
- tools/cx15_official.csv  - CX15 / KS-5 / KS-10 family songs from Platinum's official
  "Additional List" PDFs (made by tools/parse_official.py): number,title,artist,volume
- tools/custom_songs.csv   - songs added by hand: number,title,artist (shown with a mark)

Each entry in songs.js: [number, title, artist, volume (0 = unknown), custom (1/0)]

    python tools/build_data.py
"""
import csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFFICIAL = os.path.join(ROOT, "tools", "cx15_official.csv")
CUSTOM = os.path.join(ROOT, "tools", "custom_songs.csv")
OUT = os.path.join(ROOT, "docs", "songs.js")

# file name -> volume number (volX1 is Vol 15: its codes sit between Vol 14 and Vol 16)
VOL_FIX = {"vol02-07": 7, "volX1": 15, "volX2": 16}


def vol_of(name):
    if name in VOL_FIX:
        return VOL_FIX[name]
    m = re.match(r"vol(\d+)", name)
    return int(m.group(1)) if m else 0


songs = {}
with open(OFFICIAL, newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        songs[r["number"]] = [r["number"], r["title"], r["artist"] or "Unknown", vol_of(r["volume"]), 0]

custom = 0
if os.path.exists(CUSTOM):
    with open(CUSTOM, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            num = (r.get("number") or "").strip()
            if num:
                songs[num] = [num, r["title"].strip(), (r.get("artist") or "").strip() or "Unknown", 0, 1]
                custom += 1

rows = sorted(songs.values(), key=lambda r: int(r[0]) if r[0].isdigit() else 0)
latest = max(r[3] for r in rows)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("window.SONGS=")
    json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    fh.write(f";\nwindow.LATEST_VOL={latest};\n")
print(f"{len(rows)} songs ({custom} custom), volumes up to {latest} -> {OUT}")
