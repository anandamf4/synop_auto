# -*- coding: utf-8 -*-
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
