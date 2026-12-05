# -*- coding: utf-8 -*-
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
    check("jam: tanggal dibungkus span.tgl (disembunyikan di HP)", 'class="jt"' in h and ".jam .jt{display:none}" in h)
    check("tren dashboard HP: tren-bar grid, tombol ME 48 memakai span.dk", 'class="bar tren-bar"' in h and ".bar.tren-bar{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1fr) minmax(0,1.2fr)" in h and '<span class="dk">Pratinjau </span>ME 48' in h)
    check("halaman lain ikut menu HP (laporan, riwayat, form)", all(".nav{order:3" in c.get(u).get_data(as_text=True) for u in ("/laporan", "/riwayat", "/form/2026-12-05/09:00")))
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
