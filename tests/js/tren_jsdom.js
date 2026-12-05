// Uji UI rev 47 di jsdom (dijalankan oleh tests/test_tren.py). Argumen: URL dasar, tanggal, jam.
// Keluaran: satu baris JSON {tren, tmpl:{berawan,asap,hujan}, salinNxt, naikLive}.
const { JSDOM } = require("jsdom");
const [base, tanggal, jam] = process.argv.slice(2);
const tunggu = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const dom = await JSDOM.fromURL(`${base}/form/${tanggal}/${jam}`, {
    runScripts: "dangerously", resources: "usable", pretendToBeVisual: true,
    beforeParse(w) { w.fetch = (u, o) => fetch(new URL(u, base), o); w.confirm = () => true; w.scrollTo = () => {}; },
  });
  const w = dom.window, D = w.document;
  for (let i = 0; i < 80 && !(D.querySelector("#f_ww") && D.querySelector("#temuan") && !/memuat/.test(D.querySelector("#temuan").textContent) && D.querySelector(".tr-tab")); i++) await tunggu(100);
  const nilai = () => { const o = {}; D.querySelectorAll("[data-k]").forEach(e => { if (e.value !== "") o[e.dataset.k] = e.value; }); return o; };
  // tunggu sampai isian form stabil (validasi berulang selesai), bukan jeda tetap
  const stabil = async () => { let a = "", n = 0; for (let i = 0; i < 60 && n < 3; i++) { await tunggu(400); const b = JSON.stringify(nilai()) + D.querySelectorAll("[data-k]:disabled").length; n = b === a ? n + 1 : 0; a = b; } };
  const hasil = { tren: D.querySelector("#tren").textContent, trenBaris: D.querySelectorAll(".tr-tab tbody tr").length, tmpl: {} };
  for (const t of ["berawan", "asap", "hujan"]) {
    D.querySelector(`.t[data-t=${t}]`).click();
    await stabil();
    hasil.tmpl[t] = { nilai: nilai(), galat: (D.querySelector("#hit .b-merah") || {}).textContent, temuan: [...D.querySelectorAll("#temuan .tm.ERROR")].map(e => e.textContent), live: (D.querySelector("#tr-live") || {}).textContent, liveHidden: (D.querySelector("#tr-live") || {}).hidden };
  }
  D.querySelector("#salin-nxt").click();
  await stabil();
  hasil.salinNxt = nilai();
  console.log(JSON.stringify(hasil));
  w.close();
})().catch(e => { console.error(String(e)); process.exit(2); });
