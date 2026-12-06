# -*- coding: utf-8 -*-
"""rev 58: toast naik di atas bar Simpan (layar sempit).   python tests/test_rev58.py"""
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
    d0 = c.get("/").get_data(as_text=True)
    check("toast: bottom mengikuti --toast-bawah (default 16px)", "#toasts{position:fixed;right:16px;bottom:var(--toast-bawah,16px);" in f and "bottom:16px;z-index:60" not in f)
    check("form menghitung --toast-bawah dari sisi atas bar (<=1020px), update scroll/resize/ResizeObserver/MutationObserver", "--toast-bawah" in f and "innerWidth<=1020" in f and "addEventListener('scroll',T" in f and "MutationObserver(T)" in f and "o.observe(bw)" in f)
    check("HP: label/dropdown Observer boleh menyusut (halaman tidak melebar)", ".kepala label{flex:1 1 100%;min-width:0}.kepala label select{flex:1;min-width:0}" in f)
    check("halaman lain tidak menyetel --toast-bawah (tetap 16px)", "setProperty('--toast-bawah'" not in d0)
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
