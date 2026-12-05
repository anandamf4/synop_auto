# -*- coding: utf-8 -*-
"""Rev 57: (1) PERBAIKAN BUG rev 56: jam UTC di header desktop pecah jadi 3 baris karena kelas span tanggal '.tgl' bentrok dengan '.tgl{display:flex}' di dashboard.html -> diganti '.jt'.
(2) HP: dropdown jam di kartu Tren dashboard diproporsikan dengan tombol ME 48 & Buka form (font sama 14px, tinggi sama 40px, lebar kolom 0.9 : 1 : 1.2).
Jalankan dari folder proyek:   python terapkan_rev57.py        (aman diulang, tahan CRLF; prasyarat: rev 56 terpasang)
Yang diubah: web/base.html, web/dashboard.html, tests/test_rev56.py (cadangan *.rev57.bak, sekali) + tests/test_rev57.py baru + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt. Python TIDAK diubah.
PERHATIAN: web/ dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa).
"""
import re
import shutil
from pathlib import Path

CAT = r"""  [2026-12-05] Rev 57 - FIX JAM UTC DESKTOP PECAH 3 BARIS (bug rev 56) + PROPORSI DROPDOWN JAM TREN DI HP. (Hanya web/ + 1 tes; Python TIDAK diubah.)
               (1) AKAR MASALAH: rev 56 membungkus tanggal jam header dalam <span class="tgl">; dashboard.html sudah punya aturan global .tgl{display:flex;gap:6px} (pemilih tanggal) -> span jadi flex-item, jam UTC patah jadi 3 baris di desktop.
               Perbaikan: kelas diganti .jt (unik; .jam .jt{display:none} hanya di HP). PELAJARAN: nama kelas baru harus dicek dulu lawan SEMUA web/*.html (grep) karena CSS halaman bersifat global.
               (2) HP, kartu Tren dashboard: grid kolom 0.9fr:1fr:1.2fr (sebelumnya auto:1fr:1fr -> dropdown sempit), font select = tombol = 14px, padding & gap dirapatkan; <=340px ikon tombol disembunyikan agar muat.
               tests/test_rev56.py disesuaikan (.jt, kolom grid baru). TES: tests/test_rev57.py.
"""
EDIT = {
"web/base.html": [
[r""".jam .tgl{display:none}""", r""".jam .jt{display:none}"""],
[r"""<span class="tgl">'+t.slice(0,10)""", r"""<span class="jt">'+t.slice(0,10)"""],
],
"web/dashboard.html": [
[r"""@media (max-width:640px){.bar.tren-bar{display:grid;grid-template-columns:auto 1fr 1fr;gap:8px}.tren-bar h2{grid-column:1/-1;font-size:15px}.tren-bar .sp{display:none}.tren-bar .aksi-tren{display:contents}.tren-bar select,.tren-bar .tombol{min-height:40px;min-width:0;white-space:nowrap}.tren-bar .dk{display:none}}""",
 r"""@media (max-width:640px){.bar.tren-bar{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1fr) minmax(0,1.2fr);gap:8px}.tren-bar h2{grid-column:1/-1;font-size:15px}.tren-bar .sp{display:none}.tren-bar .aksi-tren{display:contents}
 .tren-bar select,.tren-bar .tombol{min-height:40px;min-width:0;width:100%;white-space:nowrap;font-size:14px;font-weight:500;padding:4px 9px;gap:5px}.tren-bar .dk{display:none}}
@media (max-width:340px){.tren-bar .tombol svg{display:none}}"""],
],
"tests/test_rev56.py": [
[r"""'class="tgl"' in h and ".jam .tgl{display:none}" in h""", r"""'class="jt"' in h and ".jam .jt{display:none}" in h"""],
[r"""grid-template-columns:auto 1fr 1fr" in h""", r"""grid-template-columns:minmax(0,.9fr) minmax(0,1fr) minmax(0,1.2fr)" in h"""],
],
}
BARU = {
"tests/test_rev57.py": r'''# -*- coding: utf-8 -*-
"""rev 57: kelas span tanggal jam tidak bentrok lagi; proporsi dropdown tren HP.   python tests/test_rev57.py"""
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


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    c = create_app(load_config(), db_path=str(Path(d) / "a.db")).test_client()
    h = c.get("/").get_data(as_text=True)
    check("span tanggal jam memakai .jt (bukan .tgl)", '<span class="jt">' in h and 'class="tgl">\'+t.slice' not in h and ".jam .jt{display:none}" in h)
    check("kelas .jt tidak dipakai/dideklarasikan di tempat lain (anti-bentrok): tepat 1 aturan CSS", len(re.findall(r"(?<![\w-])\.jt[{ ,.:]", h)) == 1, len(re.findall(r"(?<![\w-])\.jt[{ ,.:]", h)))
    check("tren HP: kolom .9:1:1.2, select = tombol 14px/40px", "minmax(0,.9fr) minmax(0,1fr) minmax(0,1.2fr)" in h and ".tren-bar select,.tren-bar .tombol{min-height:40px;min-width:0;width:100%" in h and "font-size:14px" in h)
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
    if not Path("web/base.html").exists() or "[rev 56]" not in Path("web/base.html").read_text(encoding="utf-8"):
        print("TIDAK ADA   web/base.html rev 56 - rev 56 belum terpasang / bukan folder proyek"); raise SystemExit(1)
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
            bak = p.with_name(p.name + ".rev57.bak")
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
            if "Rev 57" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>57", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-05", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
