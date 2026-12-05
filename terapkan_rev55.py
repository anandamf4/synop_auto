# -*- coding: utf-8 -*-
"""Rev 55: form pengisian - (1) jarak kartu Tren ke bilah judul saat halaman di-scroll = 16px (sama dengan jarak awal ke kartu 'Hujan ringan', sebelumnya 24px);
(2) badge 'Jendela W1/W2: n jam' di kartu tren form ditaruh tepat di KANAN teks '6 jam sebelum HH:00 UTC' (turun ke baris bawah hanya bila tak muat).
Jalankan dari folder proyek:   python terapkan_rev55.py        (aman diulang, tahan CRLF; prasyarat: rev 54 terpasang)
Yang diubah: web/form.html, web/base.html (cadangan *.rev55.bak, sekali) + tests/test_rev55.py + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt. Python TIDAK diubah.
PERHATIAN: web/ dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa).
"""
import re
import shutil
from pathlib import Path

CAT = r"""  [2026-12-05] Rev 55 - JARAK KARTU TREN SAAT SCROLL = JARAK AWAL; BADGE JENDELA W1/W2 DI KANAN TEKS JAM. (Hanya web/; Python TIDAK diubah.)
               (1) form.html: --top-samping = tinggi header + tinggi bilah judul + 12 (jarak bilah) + 12 (tambahan) -> kartu kanan menempel 24px di bawah bilah judul saat scroll, padahal jarak awal ke kartu 'Hujan ringan' = 16px (margin kartu).
               Kini tambahan 12 -> 4 sehingga jarak saat scroll = 16px. Bawah kolom kanan tetap sejajar bar Simpan (batas bawah 100vh-12 tidak berubah).
               (2) base.html: .tr-wrap.tegak .tr-top{justify-content:flex-start; gap 6px; teks 13px; badge 11.5px} -> badge 'Jendela W1/W2' rapat di kanan teks '6 jam sebelum 09:00 UTC' (sebelumnya terdorong ke ujung/baris bawah di kartu form 360px). Dashboard (datar) tetap di ujung kanan.
               TES: tests/test_rev55.py.
"""
EDIT = {
"web/form.html": [
[r"""r.setProperty('--top-samping',(h+s+12)+'px')""", r"""r.setProperty('--top-samping',(h+s+4)+'px')"""],
],
"web/base.html": [
[r""".tr-top b{font-size:13.5px;color:var(--judul)}""",
 r""".tr-top b{font-size:13.5px;color:var(--judul)}.tr-top .badge{white-space:nowrap}.tr-wrap.tegak .tr-top{justify-content:flex-start;gap:6px}.tr-wrap.tegak .tr-top b{font-size:13px}.tr-wrap.tegak .tr-top .badge{font-size:11.5px;padding:3px 8px}   /* [rev 55] badge di kanan teks jam (dirapatkan agar muat 1 baris di kartu 360px) */"""],
],
}
BARU = {
"tests/test_rev55.py": r'''# -*- coding: utf-8 -*-
"""rev 55: jarak kartu tren saat scroll, badge jendela di kanan teks jam.   python tests/test_rev55.py"""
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
    f = c.get("/form/2026-12-05/09:00").get_data(as_text=True)
    b = c.get("/").get_data(as_text=True)
    check("jarak sticky kartu kanan = 12 (bilah) + 4 = 16px, sama dengan margin kartu", "(h+s+4)" in f and "(h+s+12)" not in f)
    check("badge jendela: form rapat kanan teks jam; dashboard tetap space-between", ".tr-wrap.tegak .tr-top{justify-content:flex-start;gap:6px}" in b and "justify-content:space-between;flex-wrap:wrap;margin-bottom:10px}" in b)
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
    if not Path("web/form.html").exists() or "[rev 54]" not in Path("web/form.html").read_text(encoding="utf-8"):
        print("TIDAK ADA   web/form.html rev 54 - rev 54 belum terpasang / bukan folder proyek"); raise SystemExit(1)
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
            bak = p.with_name(p.name + ".rev55.bak")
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
            if "Rev 55" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>55", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-05", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
