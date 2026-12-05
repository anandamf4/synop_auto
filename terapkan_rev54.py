# -*- coding: utf-8 -*-
"""Rev 54: (1) penanda 'Memuat laporan' rata TENGAH pratinjau; (2) urutan baris tren cuaca = Vis, ww, W1/W2, N, CL/CM/CH, Tanah (dashboard & form);
(3) kartu tren dashboard: sisi kanan diisi 'Kelengkapan data' (chip jam -> buka form) + cara baca; (4) form: kolom kanan (Tren + Pemeriksaan) berakhir SEJAJAR dengan bawah bar Simpan,
kartu Pemeriksaan menyusut utuh (tepi bawah bulat) alih-alih terpotong.
Jalankan dari folder proyek:   python terapkan_rev54.py        (aman diulang, tahan CRLF; prasyarat: rev 52 terpasang)
Yang diubah: web/base.html, web/laporan.html, web/form.html (cadangan *.rev54.bak, sekali) + berkas baru tests/test_rev54.py + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt.
Python (app.py, core/) TIDAK diubah. PERHATIAN: web/ dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa).
"""
import re
import shutil
from pathlib import Path

CAT = r"""  [2026-12-05] Rev 54 - LOADING RATA TENGAH, URUTAN BARIS TREN, ISI SISI KANAN TREN DASHBOARD, BAWAH KOLOM KANAN FORM SEJAJAR BAR SIMPAN. (Hanya web/; app.py, core/, V7SATU.py TIDAK diubah.)
               (1) LAPORAN: penanda 'Memuat laporan...' kini di TENGAH area pratinjau (sebelumnya padding-top 80px -> terlalu ke bawah). Overlay = grid 1 baris setinggi min(100%, 360px) supaya pada pratinjau tinggi chip tetap di layar;
               tinggi minimum pratinjau 140 -> 220px.
               (2) TREN CUACA (dashboard & form, base.html renderTren): urutan baris/kolom = Vis, ww, W1/W2, N (okta), CL/CM/CH, Tanah (sebelumnya N, Vis, ww, W1/W2, CL/CM/CH, Tanah). Lebar kolom tabel form disesuaikan.
               (3) DASHBOARD: sisi kanan kartu tren diisi blok 'Kelengkapan data' = chip tiap jam (hijau = sudah ada, kuning putus-putus = belum) berupa tautan ke form jam itu, plus 'cara baca' tabel (terang = jendela W1/W2, panah = perubahan N, '-' = kosong).
               Kolom kanan kini direntangkan setinggi tabel (align-items:stretch) sehingga tak ada ruang kosong. Hanya mode dashboard; kartu tren di form tidak berubah (sempit 360px).
               (4) FORM PENGISIAN: akar masalah 'Pemeriksaan terpotong' = kolom kanan (sticky) tertahan di ujung bawah .dua, sedangkan bar Simpan berada DI LUAR .dua -> bawah kolom kanan tidak sama dengan bawah bar.
               Perbaikan: bar Simpan dipindah ke dalam kolom kiri (div.kiri, di bawah #form); .dua kini berakhir tepat di bawah bar dan margin-bawah bar = 0 di desktop; hack margin-right:376px dihapus.
               Kartu kanan (Tren & Pemeriksaan) dibuat fleksibel (flex:0 1 auto, min-height 200/170px, overflow-y:auto) sehingga di layar pendek yang menyusut/bergulir adalah ISI tiap kartu, bukan kartunya terpotong. HP (<=1020px): .kiri display:contents + bar order:9 -> urutan & perilaku sticky sama seperti sebelumnya.
               TES: tests/test_rev54.py. Berikutnya: build_exe.bat ulang; cek visual di Chrome (laporan memuat, dashboard tren, form jam 06 scroll ke bawah) & HP asli.
"""
EDIT = {
"web/laporan.html": [
[r""".pratinjau{position:relative;min-height:140px}.pratinjau .memuat{position:absolute;inset:0;display:none;justify-content:center;align-items:flex-start;padding-top:80px;z-index:5;""",
 r""".pratinjau{position:relative;min-height:220px}.pratinjau .memuat{position:absolute;inset:0;display:none;grid-template-rows:min(100%,360px);z-index:5;"""],   # [rev 54] chip di tengah
[r""".pratinjau .memuat span{display:inline-flex;gap:10px;""",
 r""".pratinjau .memuat span{place-self:center;display:inline-flex;gap:10px;"""],
[r""".pratinjau.sibuk .memuat{display:flex}""", r""".pratinjau.sibuk .memuat{display:grid}"""],
],
"web/base.html": [
[r"""grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:22px;align-items:start}.tr-wrap.datar .tr-side{margin-top:0}}""",
 r"""grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:22px;align-items:stretch}.tr-wrap.datar .tr-side{margin-top:0}}
/* [rev 54] dashboard: blok kelengkapan data di sisi kanan tren */
.tr-kel{margin-top:14px;padding-top:12px;border-top:1px dashed var(--garis)}.tr-kel .tr-ht{margin-bottom:10px}
.tr-chips{display:flex;gap:6px;flex-wrap:wrap}.tr-chips a{min-width:36px;text-align:center;padding:4px 9px;border-radius:99px;font:600 12px var(--mono);text-decoration:none;border:1px solid var(--garis);color:var(--judul)}
.tr-chips a.ok{background:color-mix(in srgb,var(--hijau) 14%,transparent);border-color:color-mix(in srgb,var(--hijau) 45%,transparent)}.tr-chips a.kos{background:var(--kuning-t);border-style:dashed;border-color:var(--kuning)}.tr-chips a:hover{filter:brightness(.96)}
.tr-cara{margin:12px 0 0;font-size:12.5px;line-height:1.5;color:var(--redup)}"""],
[r"""<col style="width:13%"><col style="width:12%"><col style="width:11%"><col style="width:11%"><col style="width:15%"><col style="width:19%"><col style="width:19%"></colgroup>
  <thead><tr><th>Jam</th><th title="Tutupan awan total (okta)">N</th><th title="Visibility (km)">Vis</th><th title="Cuaca saat pengamatan">ww</th><th title="Cuaca lalu W1/W2">W1/W2</th><th title="Jenis awan rendah / menengah / tinggi">CL/CM/CH</th>""",
 r"""<col style="width:13%"><col style="width:11%"><col style="width:11%"><col style="width:15%"><col style="width:12%"><col style="width:19%"><col style="width:19%"></colgroup>
  <thead><tr><th>Jam</th><th title="Visibility (km)">Vis</th><th title="Cuaca saat pengamatan">ww</th><th title="Cuaca lalu W1/W2">W1/W2</th><th title="Tutupan awan total (okta)">N</th><th title="Jenis awan rendah / menengah / tinggi">CL/CM/CH</th>"""],
[r"""<td class="m">${N(b,i)}</td><td class="m">${v(b.vis)}</td><td class="ww">${ww(b)}</td><td class="m">${v(b.w1)}/${v(b.w2)}</td><td class="m">${aw(b)}</td>""",
 r"""<td class="m">${v(b.vis)}</td><td class="ww">${ww(b)}</td><td class="m">${v(b.w1)}/${v(b.w2)}</td><td class="m">${N(b,i)}</td><td class="m">${aw(b)}</td>"""],
[r"""const R=[["N (okta)",N],["Vis (km)",b=>v(b.vis)],["ww",ww],["W1/W2",b=>`${v(b.w1)}/${v(b.w2)}`],["CL/CM/CH",aw]""",
 r"""const R=[["Vis (km)",b=>v(b.vis)],["ww",ww],["W1/W2",b=>`${v(b.w1)}/${v(b.w2)}`],["N (okta)",N],["CL/CM/CH",aw]"""],
[r""" const P=(j.petunjuk||[]).map(p=>""",
 r""" const ada=H.filter(b=>b.ada).length,kel=datar?`<div class="tr-kel"><div class="tr-ht">${ico("check")}Kelengkapan data · ${ada}/${H.length} jam</div><div class="tr-chips">${H.map(b=>`<a class="${b.ada?"ok":"kos"}" href="/form/${b.tanggal}/${b.jam}" title="${b.ada?"Buka":"Isi"} form ${esc(b.jam)} UTC">${jm(b)}</a>`).join("")}</div><p class="tr-cara">Kolom terang = jendela W1/W2 · ▲▼ = perubahan tutupan awan (N) · – = belum diisi. Klik jam untuk membuka formnya; jam yang kosong bisa langsung diisi.</p></div>`:"";
 const P=(j.petunjuk||[]).map(p=>"""],
[r"""<li class="live" id="tr-live" hidden></li></ul></div></div>`}""",
 r"""<li class="live" id="tr-live" hidden></li></ul>${kel}</div></div>`}"""],
],
"web/form.html": [
[r""".samping>.kartu{margin:0}""",
 r""".samping>.kartu{margin:0;flex:0 1 auto;min-height:170px;overflow-y:auto}.samping>#tren-box{min-height:200px}   /* [rev 54] kartu kanan menyusut UTUH (isinya bergulir), bukan terpotong di tengah kartu */"""],
[r"""@media (min-width:1021px){.aksi-bawah{margin-right:376px}}""",
 r"""@media (min-width:1021px){.kiri>.aksi-bawah{margin-bottom:0}}   /* [rev 54] bar Simpan di kolom kiri (tidak menutupi kartu tren); bawahnya = bawah .dua = bawah kolom kanan */"""],
[r"""#tren-box{order:-1}}""",
 r"""#tren-box{order:-1}.kiri{display:contents}.aksi-bawah{order:9}}"""],
[r"""<div class="dua">
 <div id="form"></div>
""",
 r"""<div class="dua">
 <div class="kiri">
 <div id="form"></div>
<div class="kartu aksi-bawah">
  <button class="utama" id="simpan" type="button" disabled><svg class="i"><use href="#i-save"/></svg>Simpan</button>
  <button id="simpan-lanjut" type="button" disabled title="Simpan lalu buka jam {{ nxt[1] }} UTC"><svg class="i"><use href="#i-save"/></svg>Simpan &amp; ke {{ nxt[1] }}<svg class="i"><use href="#i-right"/></svg></button>
  <button class="bahaya" id="hapus" type="button"><svg class="i"><use href="#i-trash"/></svg><span class="tk">Hapus data jam ini</span></button>
  <span id="infosimpan" class="redup"></span>
</div>
 </div>
"""],
[r"""<div class="kartu aksi-bawah">
  <button class="utama" id="simpan" type="button" disabled><svg class="i"><use href="#i-save"/></svg>Simpan</button>
  <button id="simpan-lanjut" type="button" disabled title="Simpan lalu buka jam {{ nxt[1] }} UTC"><svg class="i"><use href="#i-save"/></svg>Simpan &amp; ke {{ nxt[1] }}<svg class="i"><use href="#i-right"/></svg></button>
  <button class="bahaya" id="hapus" type="button"><svg class="i"><use href="#i-trash"/></svg><span class="tk">Hapus data jam ini</span></button>
  <span id="infosimpan" class="redup"></span>
</div>
<script>
const NEXT_URL""",
 r"""<script>
const NEXT_URL"""],
],
}
BARU = {
"tests/test_rev54.py": r'''# -*- coding: utf-8 -*-
"""rev 54: loading rata tengah, urutan baris tren, isi sisi kanan tren dashboard, bar Simpan di kolom kiri form.   python tests/test_rev54.py"""
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("WEB_PIN", None)
from app import create_app  # noqa: E402
from core.config import load_config  # noqa: E402

passed = failed = 0


def check(n, c, info=""):
    global passed, failed
    print(("  OK   " if c else "  GAGAL"), n, "" if c else f"-> {info}")
    passed += bool(c)
    failed += (not c)


def urut(s, *kunci):
    p = [s.find(k) for k in kunci]
    return all(x >= 0 for x in p) and p == sorted(p)


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    app = create_app(load_config(), db_path=str(Path(d) / "a.db"))
    c = app.test_client()
    lp = c.get("/laporan").get_data(as_text=True)
    print("== loading ==")
    check("chip memuat di tengah: grid setinggi min(100%,360px), tanpa padding-top 80px", "grid-template-rows:min(100%,360px)" in lp and "padding-top:80px" not in lp and "place-self:center" in lp and ".pratinjau.sibuk .memuat{display:grid}" in lp)
    print("== tren ==")
    b = c.get("/").get_data(as_text=True)
    th = b[b.index('<thead><tr><th>Jam</th>'):]
    check("form: kolom Jam, Vis, ww, W1/W2, N, CL/CM/CH, Tanah", urut(th, ">Vis</th>", ">ww</th>", ">W1/W2</th>", ">N</th>", ">CL/CM/CH</th>", ">Tanah</th>"))
    check("dashboard: baris Vis, ww, W1/W2, N, CL/CM/CH, Tanah", urut(b, '["Vis (km)"', '["ww"', '["W1/W2"', '["N (okta)"', '["CL/CM/CH"', '["Tanah"'))
    check("sel data form mengikuti urutan baru (vis, ww, w1/w2, N, awan)", urut(b, "${v(b.vis)}</td><td class=\"ww\">", "${v(b.w1)}/${v(b.w2)}</td><td class=\"m\">${N(b,i)}</td><td class=\"m\">${aw(b)}"))
    check("dashboard: blok Kelengkapan data (chip jam -> /form/..) hanya mode datar; kolom kanan stretch", "Kelengkapan data" in b and 'href="/form/${b.tanggal}/${b.jam}"' in b and "datar?`<div class=\"tr-kel\">" in b and "align-items:stretch" in b)
    print("== form ==")
    f = c.get("/form/2026-12-05/06:00").get_data(as_text=True)
    i_dua, i_kiri, i_form, i_bar, i_aside = (f.index(x) for x in ('<div class="dua">', '<div class="kiri">', '<div id="form">', 'class="kartu aksi-bawah"', "<aside"))
    check("bar Simpan di dalam div.kiri, sesudah #form dan sebelum <aside>; hanya satu bar", i_dua < i_kiri < i_form < i_bar < i_aside and f.count("aksi-bawah\"") == 1 and f.count('id="simpan"') == 1)
    check("hack margin-right:376px dihapus; margin-bawah bar 0 di desktop; HP: .kiri contents + bar order:9", "margin-right:376px" not in f and ".kiri>.aksi-bawah{margin-bottom:0}" in f and ".kiri{display:contents}.aksi-bawah{order:9}" in f)
    check("kartu kanan (Tren, Pemeriksaan) fleksibel: menyusut utuh", ".samping>.kartu{margin:0;flex:0 1 auto;min-height:170px;overflow-y:auto}" in f)
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
''',
}


def baca(p):
    b = p.read_bytes().decode("utf-8")
    return b.replace("\r\n", "\n"), ("\r\n" if "\r\n" in b else "\n")


def tulis(p, s, nl):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s.replace("\n", nl).encode("utf-8"))


def terapkan(s, hunks):
    """Teks baru, atau None bila sudah terpasang. ValueError bila ada potongan yang tak dikenali (berkas tak disentuh)."""
    if all(n in s for _, n in hunks) and not any(s.count(o) == 1 and o != n and n not in s for o, n in hunks):
        return None
    for o, _ in hunks:
        if s.count(o) != 1:
            raise ValueError(o.strip().splitlines()[0][:60] if o.strip() else "?")
    for o, n in hunks:
        s = s.replace(o, n)
    return s


if __name__ == "__main__":
    gagal = 0
    if not Path("web/laporan.html").exists() or "[rev 52]" not in Path("web/laporan.html").read_text(encoding="utf-8"):
        print("TIDAK ADA   web/laporan.html rev 52 - rev 52 belum terpasang / bukan folder proyek"); raise SystemExit(1)
    rencana = []
    for f, hk in EDIT.items():
        p = Path(f)
        if not p.exists():
            print("TIDAK ADA  ", f); gagal += 1; continue
        s, nl = baca(p)
        try:
            rencana.append((p, terapkan(s, hk), nl))
        except ValueError as e:
            print("GAGAL      ", f, "- teks tidak dikenali (%s); berkas lain TIDAK diubah" % e); gagal += 1
    if not gagal:
        for p, baru, nl in rencana:
            if baru is None:
                print("sudah      ", p); continue
            bak = p.with_name(p.name + ".rev54.bak")
            if not bak.exists():
                shutil.copy2(p, bak)
            tulis(p, baru, nl); print("DIPASANG   ", p)
        for f, isi in BARU.items():
            p = Path(f)
            if p.exists() and baca(p)[0] == isi:
                print("sudah      ", f)
            else:
                tulis(p, isi, "\n"); print("DIPASANG   ", f)
        H = Path("docs/SYNOP_UPGRADE_HANDOFF.txt")
        if H.exists():
            s, nl = baca(H)
            if "Rev 54" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>54", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-05", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
