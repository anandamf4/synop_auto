# -*- coding: utf-8 -*-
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
