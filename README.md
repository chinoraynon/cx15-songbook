# CX15 Songbook

Searchable karaoke songbook (47,997 songs) for phones: search by title, artist or number,
Title A–Z and Artist views, and a ★ My list saved on each phone.

Live: https://chinoraynon.github.io/cx15-songbook/

## Update the list

1. Put the song files (`NNNNNN - Title - Artist.mid`) in a folder.
2. Add any hand-made entries to `tools/custom_songs.csv` (`number,title,artist`). They show with a ✚.
3. `python tools/build_data.py "<songs folder>"` (default: `~/Downloads/songs`), then commit and push `docs/songs.js`.
