(() => {
  const ROW = 56;
  const $ = (id) => document.getElementById(id);
  const list = $("list"), rowsEl = $("rows"), spacer = $("spacer"), q = $("q");

  const norm = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const sortKey = (s) => norm(s).replace(/^[^a-z0-9]+/, "");
  const letterOf = (k) => (/[a-z]/.test(k[0] || "") ? k[0].toUpperCase() : "#");

  // song: {n, t, a, c, tk, ak, hay}
  const songs = window.SONGS.map(([n, t, a, v, c]) => {
    const tk = sortKey(t), ak = sortKey(a);
    return { n, t, a, v, c: !!c, tk, ak, hay: norm(t + " " + a) + " " + n + " " + String(+n) };
  });
  // "My CX15 has songs up to Vol N": hide songs from later volumes
  const LATEST = window.LATEST_VOL || 0;
  const volSel = $("vol");
  for (let v = LATEST; v >= 7; v--) volSel.add(new Option(v === LATEST ? `Vol ${v} (latest)` : `Vol ${v}`, v));
  let maxVol = +(localStorage.getItem("cx15.maxvol") || LATEST);
  volSel.value = maxVol;
  volSel.onchange = () => { maxVol = +volSel.value; localStorage.setItem("cx15.maxvol", maxVol); build(); };
  const owned = (s) => !s.v || s.v <= maxVol;
  const byTitle = songs.slice().sort((x, y) => x.tk.localeCompare(y.tk) || x.ak.localeCompare(y.ak) || x.n.localeCompare(y.n));
  const byArtist = songs.slice().sort((x, y) => x.ak.localeCompare(y.ak) || x.a.localeCompare(y.a) || x.tk.localeCompare(y.tk));
  const byNum = Object.fromEntries(songs.map((s) => [s.n, s]));

  let favs = new Set(JSON.parse(localStorage.getItem("cx15.favs") || "[]"));
  const saveFavs = () => localStorage.setItem("cx15.favs", JSON.stringify([...favs]));

  let view = "title", items = [], letterIdx = {};

  function build() {
    const terms = norm(q.value).trim().split(/\s+/).filter(Boolean);
    const match = (s) => owned(s) && terms.every((w) => s.hay.includes(w));
    $("count").textContent = songs.filter(owned).length.toLocaleString() + " songs";
    items = []; letterIdx = {};
    if (view === "fav") {
      const list = [...favs].map((n) => byNum[n]).filter(Boolean).filter(match).sort((x, y) => x.tk.localeCompare(y.tk));
      list.forEach((s) => items.push({ s }));
    } else if (view === "title") {
      let cur = null;
      for (const s of byTitle) {
        if (!match(s)) continue;
        const L = letterOf(s.tk);
        if (L !== cur) { cur = L; letterIdx[L] = items.length; items.push({ h: L }); }
        items.push({ s });
      }
    } else {
      let cur = null;
      for (const s of byArtist) {
        if (!match(s)) continue;
        if (s.a !== cur) {
          cur = s.a;
          const L = letterOf(s.ak);
          if (!(L in letterIdx)) letterIdx[L] = items.length;
          items.push({ h: s.a, cnt: 0 });
        }
        items.push({ s, inArtist: true });
      }
      // counts for artist headers
      let hi = -1;
      items.forEach((it, i) => { if (it.h !== undefined) hi = i; else items[hi].cnt++; });
    }
    spacer.style.height = items.length * ROW + "px";
    const shown = items.filter((it) => it.s).length;
    const empty = $("empty");
    empty.hidden = shown > 0;
    if (!shown) empty.textContent = view === "fav" && !favs.size
      ? "Your list is empty. Tap a song, then “Add to my list”."
      : "No songs match “" + q.value + "”.";
    letters();
    list.scrollTop = 0;
    render();
  }

  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function render() {
    const top = list.scrollTop, h = list.clientHeight;
    const a = Math.max(0, Math.floor(top / ROW) - 10), b = Math.min(items.length, Math.ceil((top + h) / ROW) + 10);
    let html = "";
    for (let i = a; i < b; i++) {
      const it = items[i], y = i * ROW;
      if (it.h !== undefined) {
        html += `<div class="h" style="top:${y}px">${esc(it.h)}${it.cnt ? `<small>${it.cnt}</small>` : ""}</div>`;
      } else {
        const s = it.s;
        html += `<div class="r${s.c ? " c" : ""}" data-n="${s.n}" style="top:${y}px"><span class="n">${s.n}</span>` +
          `<span class="tx"><div class="t">${esc(s.t)}</div>${it.inArtist ? "" : `<div class="a">${esc(s.a)}</div>`}</span>` +
          (favs.has(s.n) ? `<span class="s">★</span>` : "") + `</div>`;
      }
    }
    rowsEl.innerHTML = html;
  }

  // letter jump bar
  const lettersEl = $("letters");
  function letters() {
    const keys = Object.keys(letterIdx);
    lettersEl.hidden = view === "fav" || keys.length < 2;
    lettersEl.innerHTML = keys.map((k) => `<span data-l="${k}">${k}</span>`).join("");
    const r = list.getBoundingClientRect();
    lettersEl.style.top = r.top + "px"; lettersEl.style.height = r.height + "px";
  }
  function jumpAt(y) {
    const spans = lettersEl.children; if (!spans.length) return;
    const r = lettersEl.getBoundingClientRect();
    const i = Math.max(0, Math.min(spans.length - 1, Math.floor(((y - r.top) / r.height) * spans.length)));
    list.scrollTop = letterIdx[spans[i].dataset.l] * ROW;
  }
  lettersEl.addEventListener("pointerdown", (e) => { lettersEl.setPointerCapture(e.pointerId); jumpAt(e.clientY); });
  lettersEl.addEventListener("pointermove", (e) => { if (e.buttons) jumpAt(e.clientY); });

  list.addEventListener("scroll", () => requestAnimationFrame(render), { passive: true });
  window.addEventListener("resize", () => { letters(); render(); });

  let t;
  q.addEventListener("input", () => { $("clear").hidden = !q.value; clearTimeout(t); t = setTimeout(build, 120); });
  $("clear").onclick = () => { q.value = ""; $("clear").hidden = true; build(); q.focus(); };

  function setView(v) {
    view = v;
    document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("on", b.dataset.view === v));
    build();
  }
  document.querySelectorAll(".tabs button").forEach((b) => (b.onclick = () => setView(b.dataset.view)));

  // song sheet
  let cur = null;
  const sheet = $("sheet");
  function openSheet(s) {
    cur = s;
    $("sNum").textContent = s.n; $("sTitle").textContent = s.t; $("sArtist").textContent = s.a;
    $("sVol").textContent = s.c ? "Added by you" : s.v ? `Added in Vol ${s.v === 7 ? "2–7" : s.v}` : "";
    $("sFav").textContent = favs.has(s.n) ? "★ Remove from my list" : "☆ Add to my list";
    sheet.hidden = false;
  }
  rowsEl.addEventListener("click", (e) => { const r = e.target.closest(".r"); if (r) openSheet(byNum[r.dataset.n]); });
  $("sClose").onclick = () => (sheet.hidden = true);
  sheet.addEventListener("click", (e) => { if (e.target === sheet) sheet.hidden = true; });
  $("sFav").onclick = () => {
    favs.has(cur.n) ? favs.delete(cur.n) : favs.add(cur.n); saveFavs();
    openSheet(cur); view === "fav" ? build() : render();
  };
  $("sArtistBtn").onclick = () => {
    sheet.hidden = true; q.value = cur.a; $("clear").hidden = false; setView("artist");
  };
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") sheet.hidden = true; });

  build();
})();
