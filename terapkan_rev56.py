# -*- coding: utf-8 -*-
"""Rev 56 (MOBILE <=640px): (1) menu Dashboard/Laporan/Riwayat muncul lagi sebagai baris 3 tab di bawah merek (sebelumnya .nav disembunyikan -> tak ada jalan ke Laporan/Riwayat);
header dirapatkan (jam UTC tanpa tanggal, logo/merek lebih kecil) sehingga tingginya tetap ~2 baris. (2) kartu Tren dashboard dirapikan: judul 1 baris penuh, lalu [pilih jam][ME 48][Buka form] sebaris rata.
Jalankan dari folder proyek:   python terapkan_rev56.py        (aman diulang, tahan CRLF; prasyarat: rev 55 terpasang)
Yang diubah: web/base.html, web/dashboard.html (cadangan *.rev56.bak, sekali) + tests/test_rev56.py + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt. Python TIDAK diubah. Desktop tidak berubah.
PERHATIAN: web/ dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa).
"""
import re
import shutil
from pathlib import Path

CAT = r"""  [2026-12-05] Rev 56 - MOBILE: MENU NAVIGASI KEMBALI, TREN DASHBOARD DIRAPIKAN. (Hanya web/; Python TIDAK diubah; desktop >640px tidak berubah.)
               (1) base.html: aturan lama @media(max-width:640px){.nav{display:none}} membuat Laporan & Riwayat TIDAK bisa dijangkau di HP. Kini .nav = baris ke-2 header berisi 3 tab sama lebar (grid 3 kolom, pil, tab aktif disorot);
               baris 1 = logo + 'SYNOP Otomatis' (menyusut/elipsis bila sempit) + jam UTC + tombol tema 36px (spacer .sp dimatikan di HP; sebelumnya tombol tema turun ke baris sendiri). Jam di HP tanpa tanggal (tikJam membungkus tanggal dalam span.tgl yang disembunyikan di HP) agar muat satu baris; logo 32px, judul 14px.
               Tinggi header tetap ~2 baris (form & ME 48 mengukur tinggi header lewat JS, jadi sticky tetap benar).
               (2) dashboard.html: kartu Tren di HP: judul penuh 1 baris, baris kedua = grid [pilih jam | ME 48 | Buka form] (kata 'Pratinjau' disembunyikan di HP lewat span.dk) tinggi sama 40px; sebelumnya select & tombol berantakan/rata kanan.
               TES: tests/test_rev56.py. Berikutnya: cek di HP asli (Chrome Android + tema gelap).
"""
EDIT = {
"web/base.html": [
[r"""@media (max-width:640px){.nav,.merek small{display:none}.atas .dalam{gap:10px}main{padding:0 12px}}""",
 r"""@media (max-width:640px){.merek small{display:none}.atas .dalam{gap:8px;padding:8px 14px}main{padding:0 12px}
/* [rev 56] HP: merek+jam+tema di baris 1, menu 3 tab di baris 2 */
.atas .sp{display:none}.merek{gap:8px;flex:1 1 0;min-width:0}.merek>span:last-child{min-width:0}.merek .logo{width:32px;height:32px;border-radius:10px;flex:none}.merek b{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.jam{font-size:12px;padding:5px 9px;flex:none}.jam i{margin-right:5px}.jam .tgl{display:none}.atas .ikon-btn{flex:none;width:36px;height:36px;min-height:36px;padding:0}
.nav{order:3;flex:0 0 100%;display:grid;grid-template-columns:repeat(3,1fr);gap:4px;padding:3px;border-radius:99px;background:rgba(255,255,255,.08)}
.nav a{text-align:center;padding:7px 6px;font-size:13.5px}}"""],
[r"""const tikJam=()=>{const e=$("#jam-server");if(e)e.innerHTML='<i></i>UTC '+new Date(Date.now()+window.OFFSET_MS).toISOString().slice(0,19).replace("T"," ")};""",
 r"""const tikJam=()=>{const e=$("#jam-server");if(e){const t=new Date(Date.now()+window.OFFSET_MS).toISOString();e.innerHTML='<i></i>UTC <span class="tgl">'+t.slice(0,10)+' </span>'+t.slice(11,19)}};"""],
],
"web/dashboard.html": [
[r""".bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap}""",
 r""".bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
/* [rev 56] HP: kartu tren = judul 1 baris, lalu [jam | ME 48 | Buka form] sebaris rata */
@media (max-width:640px){.bar.tren-bar{display:grid;grid-template-columns:auto 1fr 1fr;gap:8px}.tren-bar h2{grid-column:1/-1;font-size:15px}.tren-bar .sp{display:none}.tren-bar .aksi-tren{display:contents}.tren-bar select,.tren-bar .tombol{min-height:40px;min-width:0;white-space:nowrap}.tren-bar .dk{display:none}}"""],
[r"""<div class="bar"><h2 style="margin:0;display:flex;gap:8px;align-items:center"><svg class="i"><use href="#i-trend"/></svg>Tren cuaca""",
 r"""<div class="bar tren-bar"><h2 style="margin:0;display:flex;gap:8px;align-items:center"><svg class="i"><use href="#i-trend"/></svg>Tren cuaca"""],
[r"""<svg class="i"><use href="#i-list"/></svg>Pratinjau ME 48</a><a class="tombol kecil" id="tren-buka""",
 r"""<svg class="i"><use href="#i-list"/></svg><span class="dk">Pratinjau </span>ME 48</a><a class="tombol kecil" id="tren-buka"""],
],
}
BARU = {
"tests/test_rev56.py": r'''# -*- coding: utf-8 -*-
"""rev 56: menu navigasi HP, jam tanpa tanggal di HP, tren dashboard HP.   python tests/test_rev56.py"""
import os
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


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    c = create_app(load_config(), db_path=str(Path(d) / "a.db")).test_client()
    h = c.get("/").get_data(as_text=True)
    check("HP: menu TIDAK lagi display:none; jadi grid 3 tab di baris ke-2 (order:3, 100%)", ".nav,.merek small{display:none}" not in h and ".nav{order:3;flex:0 0 100%;display:grid;grid-template-columns:repeat(3,1fr)" in h)
    check("menu tetap memuat Dashboard, Laporan, Riwayat", all(f'href="{p}"' in h for p in ("/", "/laporan", "/riwayat")))
    check("jam: tanggal dibungkus span.tgl (disembunyikan di HP)", 'class="tgl"' in h and ".jam .tgl{display:none}" in h)
    check("tren dashboard HP: tren-bar grid, tombol ME 48 memakai span.dk", 'class="bar tren-bar"' in h and ".bar.tren-bar{display:grid;grid-template-columns:auto 1fr 1fr" in h and '<span class="dk">Pratinjau </span>ME 48' in h)
    check("halaman lain ikut menu HP (laporan, riwayat, form)", all(".nav{order:3" in c.get(u).get_data(as_text=True) for u in ("/laporan", "/riwayat", "/form/2026-12-05/09:00")))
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
    if not Path("web/base.html").exists() or "[rev 55]" not in Path("web/base.html").read_text(encoding="utf-8"):
        print("TIDAK ADA   web/base.html rev 55 - rev 55 belum terpasang / bukan folder proyek"); raise SystemExit(1)
    rencana = []
    for f, hk in EDIT.items():
        p = Path(f)
        s, nl = baca(p)
        try:
            rencana.append((p, terapkan(s, hk), nl))
        except ValueError as e:
            print("GAGAL      ", f, "- teks tidak dikenali (%s); berkas lain TIDAK diubah" % e); gagal += 1
    if not gagal:
        for p, baru, nl in rencana:
            if baru is None:
                print("sudah      ", p); continue
            bak = p.with_name(p.name + ".rev56.bak")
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
            if "Rev 56" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>56", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-05", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
