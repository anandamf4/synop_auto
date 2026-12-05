# -*- coding: utf-8 -*-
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
