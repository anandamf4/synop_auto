# -*- coding: utf-8 -*-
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
