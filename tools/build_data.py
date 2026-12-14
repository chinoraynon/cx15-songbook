"""Build docs/songs.js for the CX15 songbook web app.

Reads the song file names in a folder (default: ~/Downloads/songs), named
"NNNNNN - Title - Artist.mid", plus tools/custom_songs.csv (number,title,artist)
for songs to add by hand, and writes docs/songs.js.

    python tools/build_data.py [songs_folder]
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/songs")
OUT = os.path.join(ROOT, "docs", "songs.js")
CUSTOM = os.path.join(ROOT, "tools", "custom_songs.csv")

ACC = {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú", "n": "ñ",
       "A": "Á", "E": "É", "I": "Í", "O": "Ó", "U": "Ú", "N": "Ñ"}
NAME = re.compile(r"^(\d{6}) - (.*?) - (.*)\.[A-Za-z0-9]+$")


def clean(s):
    s = s.replace("â€™", "'").replace("’", "'").replace("‘", "'")
    s = s.replace("^", "")
    s = re.sub(r"(^|\s)`(?=\w)", r"\1'", s)          # `Yo -> 'Yo
    s = re.sub(r"`([AEIOUNaeioun])", lambda m: ACC[m.group(1)], s)
    s = s.replace("`", "'")
    s = re.sub(r"(\d)_(\d)", r"\1:\2", s)             # 5_19 -> 5:19
    s = re.sub(r"_(?=\s|$|\))", "?", s)               # Would_ -> Would?
    s = s.replace("_", " ")
    s = re.sub(r"\b([A-Z]),(?=\S)", r"\1. ", s)       # J,A,Jimenez -> J. A. Jimenez
    s = s.replace("~", "-")
    s = re.sub(r"(\w)'(S|T|M|Re|Ll|Ve|D)\b", lambda m: m.group(1) + "'" + m.group(2).lower(), s)
    return re.sub(r"\s+", " ", s).strip()


songs, skipped = {}, []
for f in os.listdir(SRC):
    m = NAME.match(f)
    if not m:
        m2 = re.match(r"^(\d{6}) - (.*?) - ?\.[A-Za-z0-9]+$", f)
        if not m2:
            skipped.append(f)
            continue
        num, title, artist = m2.group(1), m2.group(2), ""
    else:
        num, title, artist = m.groups()
    songs[num] = [num, clean(title), clean(artist) or "Unknown"]

custom = 0
if os.path.exists(CUSTOM):
    with open(CUSTOM, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            num = (row.get("number") or "").strip()
            if not num:
                continue
            songs[num] = [num, row["title"].strip(), (row.get("artist") or "").strip() or "Unknown", 1]
            custom += 1

rows = sorted(songs.values(), key=lambda r: r[0])
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("window.SONGS=")
    json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    fh.write(";\n")
print(f"{len(rows)} songs ({custom} custom) -> {OUT}; skipped {len(skipped)}: {skipped[:5]}")
