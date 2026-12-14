"""Parse Platinum's KS-5/KS-10/CX15 "Additional List" PDFs into tools/cx15_official.csv.

Needs xpdf pdftotext (Git for Windows ships one). Uses -table mode, where each row is
"Title  Code  Artist" (two such groups per line), with wrapped artists on the next line.

    python tools/parse_official.py
"""
import csv, glob, os, re, subprocess, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "official-lists")
OUT = os.path.join(ROOT, "tools", "cx15_official.csv")

TOK = re.compile(r"\S(?:.*?\S)?(?=\s{2,}|\s*$)")
CODE = re.compile(r"^\d{4,6}$")
HEAD = re.compile(r"^(title|code|popularized by:?|new songs|song title|artist|no\.?)$", re.I)


def tokens(line):
    return [(m.start(), m.group(0)) for m in TOK.finditer(line)]


def parse(path):
    txt = subprocess.run(["pdftotext", "-table", "-enc", "UTF-8", path, "-"],
                         capture_output=True).stdout.decode("utf-8", "replace")
    out = []
    for page in txt.split("\f"):
        out += parse_page_columns(page)
    return out


def parse_page_columns(page):
    """Split each line at the page's column boundaries, then title | code | artist."""
    lines = [l for l in page.splitlines()]
    # boundary = where a title column starts: the token right after an artist, before a code
    starts = collections.Counter()
    for l in lines:
        tk = tokens(l)
        for j in range(2, len(tk) - 1):
            if CODE.match(tk[j - 2][1]) and CODE.match(tk[j + 1][1]) and not CODE.match(tk[j][1]) and not CODE.match(tk[j - 1][1]):
                starts[tk[j][0]] += 1
    bounds = []
    for x, n in starts.most_common():
        if n >= 3 and all(abs(x - b) > 12 for b in bounds):
            bounds.append(x)
    bounds = sorted(bounds)
    out, last, gap = [], {}, 99

    def regions(l):
        cuts = [0] + bounds + [10**6]
        return [(c, l[c:d]) for c, d in zip(cuts, cuts[1:])]

    for l in lines:
        if not l.strip():
            gap += 1
            continue
        l = re.sub(r"title\s+code\s+popularize\s*d\s+by\s*:?", lambda m: " " * len(m.group(0)), l, flags=re.I)
        coded = False
        for ci, (off, seg) in enumerate(regions(l)):
            m = re.search(r"(?<!\S)(\d{5})(?!\S)", seg)
            if m:
                title = re.sub(r"\s+", " ", seg[:m.start()]).strip()
                artist = re.sub(r"\s+", " ", seg[m.end():]).strip()
                title = re.sub(r"^(new songs|title)\s+", "", title, flags=re.I)
                if title and not HEAD.match(title):
                    e = dict(title=title, code=m.group(1), artist=artist, cx=off + m.start())
                    out.append(e)
                    last[ci] = e
                    coded = True
        if coded:
            gap = 0
            continue
        gap += 1
        if gap > 2:
            continue
        for ci, (off, seg) in enumerate(regions(l)):
            e = last.get(ci)
            s = re.sub(r"\s+", " ", seg).strip()
            if not e or not s or HEAD.match(s):
                continue
            if off + (len(seg) - len(seg.lstrip())) > e["cx"]:
                e["artist"] = (e["artist"] + " " + s).strip()
            elif s[:1].islower() or s[:1] in "(-&'" or e["title"].count("(") > e["title"].count(")"):
                e["title"] += " " + s
    return out


def parse_old(page):
    out = []
    if True:
        last = []          # entries of the last coded line: dict(title, code, artist, tx, ax)
        gap = 99
        for line in page.splitlines():
            tk = tokens(line)
            if not tk:
                gap += 1
                continue
            idx = [i for i, (_, t) in enumerate(tk) if CODE.match(t)]
            if idx:
                cur = []
                start = 0                       # token index where this group's title begins
                for k, i in enumerate(idx):
                    if i == start or CODE.match(tk[i - 1][1]):
                        start = i + 1
                        continue
                    # title = every token between the previous group's artist and this code
                    # (letter-spaced titles like "PRETTY O  N  Y  O  U" come out as many tokens)
                    tx = tk[start][0]
                    title = " ".join(t for _, t in tk[start:i])
                    artist, ax = "", tk[i][0] + len(tk[i][1]) + 2
                    nxt = idx[k + 1] if k + 1 < len(idx) else None
                    if i + 1 < len(tk) and not CODE.match(tk[i + 1][1]) and (nxt is None or i + 1 < nxt - 1):
                        ax, artist = tk[i + 1]
                        start = i + 2
                    else:
                        start = i + 1
                    e = dict(title=title, code=tk[i][1], artist=artist, tx=tx, ax=ax)
                    cur.append(e)
                    out.append(e)
                last, gap = cur, 0
                continue
            # continuation line: wrapped artist (or title) of the row just above
            gap += 1
            if gap > 2 or not last:
                continue
            for x, t in tk:
                if HEAD.match(t):
                    continue
                best = min(last, key=lambda e: min(abs(x - e["ax"]), abs(x - e["tx"])))
                if abs(x - best["ax"]) <= 3:
                    best["artist"] = (best["artist"] + " " + t).strip()
                elif abs(x - best["tx"]) <= 3 and (t[:1].islower() or t[:1] in "(-&'"):
                    best["title"] += " " + t
    return out


rows, seen = [], {}
conflicts = []
for f in sorted(glob.glob(os.path.join(SRC, "*.pdf"))):
    vol = os.path.splitext(os.path.basename(f))[0]
    got = parse(f)
    print(f"{vol:16s} {len(got):5d} songs  codes {min((int(e['code']) for e in got), default=0)}-{max((int(e['code']) for e in got), default=0)}")
    for e in got:
        key = e["code"]
        if key in seen:
            if seen[key]["title"].lower() != e["title"].lower():
                conflicts.append((key, seen[key]["title"], seen[key]["vol"], e["title"], vol))
            continue
        e["vol"] = vol
        seen[key] = e
        rows.append(e)

# ---- repair spelling: titles/artists whose letters match the cleaned 48k reference list
import json, unicodedata
key = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower())
REF = os.path.join(ROOT, "tools", "ref_48k.json")
ref_t, ref_a = {}, {}
if os.path.exists(REF):
    for _, t, a in json.load(open(REF, encoding="utf-8")):
        ref_t.setdefault(key(t), t)
        ref_a.setdefault(key(a), a)
# titles the PDFs garble (interleaved or cut short), checked by hand against the PDFs
MANUAL = {
    "18273": "Let's Just Fall in Love Again",
    "18318": "I'm Not Supposed to Love You Anymore",
    "26443": "The Wedding Song",
    "26627": "I'll Be There for You",
    "29221": "My Love Is Gone",
    "42640": "A Parallel World (from Forgotten Island)",
    "41452": "Mayonaka no Door (Stay with Me)",
}
fixed = 0
for e in rows:
    t = re.sub(r"\s+", " ", e["title"]).strip(" &:-")
    if e["code"] in MANUAL:
        t = MANUAL[e["code"]]
    elif key(t) in ref_t:
        t = ref_t[key(t)]
    else:
        # collapse letter-spacing ("O N Y O U") then try again
        t2 = re.sub(r"\b(\w) (?=\w\b)", r"\1", t)
        t = ref_t.get(key(t2), t2)
    if t != e["title"]:
        fixed += 1
    e["title"] = t
    a = re.sub(r"\s+", " ", e["artist"]).strip()
    e["artist"] = ref_a.get(key(a), a)
print(f"titles repaired/cleaned: {fixed}")

with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["number", "title", "artist", "volume"])
    for e in sorted(rows, key=lambda e: int(e["code"])):
        w.writerow([e["code"], e["title"], e["artist"], e["vol"]])
print(f"\n{len(rows)} unique codes -> {OUT}; same code with a different title: {len(conflicts)}")
for c in conflicts[:15]:
    print("  ", c)
