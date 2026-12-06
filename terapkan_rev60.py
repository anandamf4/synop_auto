# -*- coding: utf-8 -*-
"""Rev 60: kolom 'Lapisan Awan' (kolom 7) pada ME 48 TIDAK lagi menulis semua lapisan, tetapi hanya lapisan yang memenuhi aturan pelaporan:
Cb selalu di baris teratas & berdiri sendiri; lapisan terendah >=1 okta; lapisan ke-2 >=3 okta; lapisan ke-3 >=5 okta; CbCuSc -> lapisan rendah ke-2 & ke-3 digabung (jumlah Cu+Sc);
pesaing satu tingkat (2 awan menengah / 2 awan rendah) -> yang oktanya terbanyak, seri -> sandi lebih tinggi (Ns>As>Ac).
Jalankan dari folder proyek:   python terapkan_rev60.py        (aman diulang, tahan CRLF; prasyarat: rev 59 terpasang)
Yang diubah: core/me48.py, tests/test_rev49.py (cadangan *.rev60.bak, sekali) + tests/test_rev60.py baru + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt.
HANYA tampilan/PDF ME 48 (pratinjau, unduh, ZIP) yang berubah; isian form, sandi, dan yang dikirim ke BMKGSatu TIDAK berubah.
PERHATIAN: core/ dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa).
"""
import re
import shutil
from pathlib import Path

CAT = r"""  [2026-12-06] Rev 60 - ME 48: KOLOM 'LAPISAN AWAN' SESUAI ATURAN PELAPORAN (BUKAN SEMUA LAPISAN). (core/me48.py; hanya tampilan/PDF ME 48.)
               SEBELUMNYA: 4 lapisan pertama dari rendah+menengah+tinggi ditulis semua (l[:4]). SEKARANG fungsi pilih_lapisan_awan(lr, lm, lt) (me48.py):
               1) Cb (jenis 'Cb', lapisan mana pun) selalu di baris TERATAS, berdiri sendiri (tak ikut hitungan 1-3-5), jumlah = oktas Cb sendiri.
               2) Sisanya diurut dari dasar terendah (rendah -> menengah -> tinggi) lalu dipindai: lapisan ke-1 minimal 1 okta, ke-2 minimal 3 okta, ke-3 minimal 5 okta; lapisan di bawah ambang dilewati.
               3) Ada Cb + tepat 2 lapisan rendah lain (CbCuSc): keduanya digabung jadi SATU baris atas nama lapisan rendah ke-2 (Cu), jumlah = Cu+Sc (maks 8).
               4) Mulai slot ke-2: bila beberapa lapisan SETINGKAT (2 menengah / 2 rendah) sama-sama memenuhi ambang, yang ditulis hanya yang oktanya terbanyak; seri -> kode sandi lebih tinggi (Ns>As>Ac; Cu>St>Sc). Slot ke-1 tetap lapisan terendah.
               5) Maksimal 4 baris (Cb + 3). Lapisan tanpa jumlah okta dianggap 0 (tidak ditulis).
               ASUMSI YANG PERLU DIKONFIRMASI PENGGUNA: (a) aturan 3 berlaku APA PUN oktas Sc-nya (sesuai contoh 'CbCuSc'); (b) lapisan di bawah ambang DIBUANG (tidak digabung ke lapisan di bawahnya) kecuali kasus 3; (c) tanpa Cb, baris diisi dari atas (tidak menyisakan baris atas kosong).
               TES: tests/test_rev60.py (12 kasus); tests/test_rev49.py disesuaikan (kasus jam 06: kini Cb, Cu 4, As 4 - bukan 4 lapisan pertama). Berikutnya: cocokkan dengan beberapa ME 48 asli.
"""
EDIT = {
"core/me48.py": [
[r"""def header():
""",
 r"""# [rev 60] kolom 'Lapisan Awan' ME 48: hanya lapisan yang memenuhi aturan pelaporan (lihat catatan Rev 60 di handoff)
_KODE_AWAN = {"Ci": 0, "Cc": 1, "Cs": 2, "Ac": 3, "As": 4, "Ns": 5, "Sc": 6, "St": 7, "Cu": 8, "Cb": 9}
_AMBANG = (1, 3, 5)   # oktas minimal lapisan ke-1, ke-2, ke-3 (Cb di luar hitungan)


def _okta(l):
    try:
        return int(l["jumlah"])
    except (TypeError, ValueError):
        return 0


def pilih_lapisan_awan(lr, lm, lt):
    '''[(jenis, dasar, jumlah)] <= 4 baris: Cb dulu, lalu lapisan terpilih berurutan naik. lr/lm/lt = keluaran L.lapisan() rendah/menengah/tinggi.'''
    lap = [dict(l, tk=t) for t, ls in enumerate((lr, lm, lt)) for l in ls]
    lap = [l for l in lap if _okta(l) > 0]
    cb = [l for l in lap if l["jenis"] == "Cb"][:1]
    sisa = [l for l in lap if l["jenis"] != "Cb"]
    rendah = [l for l in sisa if l["tk"] == 0]
    if cb and len(rendah) == 2:   # CbCuSc: lapisan rendah ke-2 & ke-3 digabung (jumlah Cu+Sc)
        sisa = [dict(rendah[0], jumlah=str(min(8, _okta(rendah[0]) + _okta(rendah[1]))))] + [l for l in sisa if l["tk"] != 0]
    hasil, i = [], 0
    for k, perlu in enumerate(_AMBANG):
        kand = [l for l in sisa[i:] if _okta(l) >= perlu]
        if not kand:
            break
        pilih = kand[0]
        if k > 0:   # pesaing setingkat: oktas terbanyak, seri -> sandi tertinggi
            pilih = max((l for l in kand if l["tk"] == pilih["tk"]), key=lambda l: (_okta(l), _KODE_AWAN.get(l["jenis"], -1)))
        hasil.append(pilih)
        i = next(n for n, l in enumerate(sisa) if l is pilih) + 1
    return [(l["jenis"], l["dasar"], l["jumlah"]) for l in cb + hasil]


def header():
"""],
[r"""    semua = [(l["jenis"], l["dasar"], l["jumlah"]) for l in lr + lm + lt][:4]""",
 r"""    semua = pilih_lapisan_awan(lr, lm, lt)   # [rev 60] bukan semua lapisan"""],
],
"tests/test_rev49.py": [
[r"""check("lapisan awan (kelompok 7) memuat 4 lapisan pertama: Cb, Cu, Sc, Ac", all(f">{x}<" in blok6 for x in ("Cb", "Cu", "Sc", "Ac")))""",
 r"""check("lapisan awan (kelompok 7) sesuai aturan rev 60: Cb, Cu (gabungan Cu+Sc), As (seri Ac/As -> sandi tertinggi); Sc & Ac tidak ditulis terpisah", all(f">{x}<" in blok6 for x in ("Cb", "Cu", "As")) and not any(f">{x}<" in blok6 for x in ("Sc", "Ac")))"""],
],
}
BARU = {
"tests/test_rev60.py": r'''# -*- coding: utf-8 -*-
"""rev 60: pemilihan lapisan awan ME 48.   python tests/test_rev60.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.me48 import pilih_lapisan_awan as P  # noqa: E402

passed = failed = 0


def check(n, c, info=""):
    global passed, failed
    print(("  OK   " if c else "  GAGAL"), n, "" if c else f"-> {info}")
    passed += bool(c)
    failed += (not c)


def L(jenis, dasar, n):
    return {"jenis": jenis, "dasar": str(dasar), "jumlah": str(n)}


def eq(n, got, want):
    check(n, got == want, f"{got} != {want}")


eq("CbCu (Cb 1, Cu 4) + As 5 + Ci 1: Cb, Cu, As (Ci <5 tidak ditulis)", P([L("Cb", 450, 1), L("Cu", 450, 4)], [L("As", 3000, 5)], [L("Ci", 9000, 1)]), [("Cb", "450", "1"), ("Cu", "450", "4"), ("As", "3000", "5")])
eq("CbCuSc: Cu+Sc digabung (2+2=4); As 6 lapisan berikutnya", P([L("Cb", 450, 1), L("Cu", 450, 2), L("Sc", 450, 2)], [L("As", 3000, 6)], [L("Ci", 9000, 1)]), [("Cb", "450", "1"), ("Cu", "450", "4"), ("As", "3000", "6")])
eq("CbCuSc template Hujan Petir: Cu 2 + Sc 3 = 5", P([L("Cb", 450, 1), L("Cu", 450, 2), L("Sc", 450, 3)], [L("As", 3000, 8)], []), [("Cb", "450", "1"), ("Cu", "450", "5"), ("As", "3000", "8")])
eq("Cb di lapisan ke-2 form tetap dipindah ke atas", P([L("Cu", 450, 3), L("Cb", 600, 1)], [], []), [("Cb", "600", "1"), ("Cu", "450", "3")])
eq("CuSc tanpa Cb (Cu 1, Sc 3): keduanya ditulis", P([L("Cu", 450, 1), L("Sc", 600, 3)], [], []), [("Cu", "450", "1"), ("Sc", "600", "3")])
eq("Cu 1 + Sc 3 + As 5: tiga lapisan 1-3-5 semuanya ditulis", P([L("Cu", 450, 1), L("Sc", 600, 3)], [L("As", 3000, 5)], []), [("Cu", "450", "1"), ("Sc", "600", "3"), ("As", "3000", "5")])
eq("tanpa rendah: As 1 + Ci 3 -> Ci jadi lapisan ke-2", P([], [L("As", 3000, 1)], [L("Ci", 9000, 3)]), [("As", "3000", "1"), ("Ci", "9000", "3")])
eq("hanya Ci 1: lapisan pertama", P([], [], [L("Ci", 9000, 1)]), [("Ci", "9000", "1")])
eq("lapisan ke-2 di bawah 3 okta tidak ditulis (Cu 2, As 2)", P([L("Cu", 450, 2)], [L("As", 3000, 2)], []), [("Cu", "450", "2")])
eq("2 awan menengah: yang terbanyak (As 4 vs Ac 3)", P([L("Cu", 450, 2)], [L("As", 3000, 4), L("Ac", 5000, 3)], []), [("Cu", "450", "2"), ("As", "3000", "4")])
eq("2 awan menengah sama banyak: sandi tertinggi (Ns > As)", P([L("Cu", 450, 2)], [L("As", 3000, 3), L("Ns", 3500, 3)], []), [("Cu", "450", "2"), ("Ns", "3500", "3")])
eq("lapisan tanpa jumlah okta diabaikan", P([L("Cu", 450, 2), {"jenis": "Sc", "dasar": "600", "jumlah": ""}], [], []), [("Cu", "450", "2")])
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
    if not Path("app.py").exists() or "fokus = None" not in Path("app.py").read_text(encoding="utf-8"):
        print("TIDAK ADA   app.py rev 59 - rev 59 belum terpasang / bukan folder proyek"); raise SystemExit(1)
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
            bak = p.with_name(p.name + ".rev60.bak")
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
            if "Rev 60" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>60", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-06", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
