# CX15 Songbook

Searchable songbook for the Platinum CX15 (KS-5 / KS-10 / LX15 / CX15 song family): search by
title, artist or number, Title A–Z and Artist views, ★ My list, and a "my CX15 has songs up to
Vol N" setting.

Songs come from Platinum's official "Additional List" PDFs for volumes 2–36
(https://platinumkaraoke.com/pages/songlist-update). The original built-in songs (codes below
17101) are not in those lists, so they are not here yet.

Live: https://chinoraynon.github.io/cx15-songbook/

## Update the list

1. Download new volume PDFs into `official-lists/` (links in `tools/cx15_list_urls.txt`; not committed).
2. `python tools/parse_official.py` → `tools/cx15_official.csv` (needs xpdf `pdftotext`).
3. Add any hand-made entries to `tools/custom_songs.csv` (`number,title,artist`). They show with a ✚.
4. `python tools/build_data.py`, then commit and push.
