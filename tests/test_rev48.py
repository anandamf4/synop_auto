# -*- coding: utf-8 -*-
"""rev 48: Stnr di laporan taman alat, label 'Elevasi', pratinjau ME 48, urutan tab laporan.   python tests/test_rev48.py"""
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("WEB_PIN", None)
from app import create_app  # noqa: E402
from core import laporan as L, me48 as M  # noqa: E402
from core.config import load_config  # noqa: E402
from core.formschema import opsi_kolom  # noqa: E402

passed = failed = 0


def check(n, c, info=""):
    global passed, failed
    print(("  OK   " if c else "  GAGAL"), n, "" if c else f"-> {info}")
    passed += bool(c)
    failed += (not c)


print("== arah awan: Stnr ==")
st = {"arah": "Stnr", "elev": "", "dasar": "3000"}
check("arah 0 tanpa elevasi -> Stnr/-", L.arah_nilai([{**st}], "elev") == "Stnr/-", L.arah_nilai([{**st}], "elev"))
check("arah 0 dengan elevasi 12 -> Stnr/12", L.arah_nilai([{**st, "elev": "12"}], "elev") == "Stnr/12")
check("arah NE tanpa elevasi -> NE/-", L.arah_nilai([{**st, "arah": "NE"}], "elev") == "NE/-")
check("arah 0 + tinggi 3000 -> Stnr/3000", L.arah_nilai([{**st}], "dasar") == "Stnr/3000")
check("tanpa lapisan -> TIDAK_ADA", L.arah_nilai([], "elev") == L.TIDAK_ADA)
src = (ROOT / "core" / "laporan.py").read_text(encoding="utf-8")
check("judul kolom 'Arah / Elevasi'", "Arah /\\nElevasi" in src and "elevasi\"" not in src)

print("== ME 48 ==")
sandi = "SMID52 WIJJ 030000 AAXX 03004 96195 11450 52902 10266 20250 30091 40122 53015 60014 70522 81571 333 20240 50430="
check("tendensi 5appp (a=3,ppp=015 -> +1.5)", M.tendensi(sandi) == "+1.5", M.tendensi(sandi))
check("tendensi a=8 -> negatif; tanpa grup -> ''", M.tendensi(sandi.replace("53015", "58014")) == "-1.4" and M.tendensi("SNID52 WIJJ 030100 AAXX 03014 96195 42460 43102 10284 20250 30097 40127 82631 333 56000=") == "")
check("titik embun BK 33.7/BB 26.8 ~ 24.4", abs(M.titik_embun(33.7, 26.8, 1006.4) - 24.4) < 0.3, M.titik_embun(33.7, 26.8, 1006.4))
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    app = create_app(load_config(), db_path=str(Path(d) / "a.db"))
    op = lambda col, kode: next(o for o in opsi_kolom(app.validator, col) if o.split(" ")[0] == kode)
    app.obs.upsert("2026-12-03", "06:00", {"ww": op("ww", "02"), "w1": op("w1", "2"), "w2": op("w2", "2"), "cloud_cover_oktas_m": op("cloud_cover_oktas_m", "7"), "visibility": 10,
                                           "land_cond": op("land_cond", "0"), "cloud_low_type_cl": op("cloud_low_type_cl", "5"), "awan_rendah_jenis": op("awan_rendah_jenis", "6"),
                                           "cloud_low_cover_oktas": op("cloud_low_cover_oktas", "3"), "cloud_low_base_1": 450, "cloud_arah_awan_rendah": op("cloud_arah_awan_rendah", "0")}, "T")
    c = app.test_client()
    r = c.get("/laporan/me48/2026-12-03")
    h = r.get_data(as_text=True)
    check("halaman ME 48 terbuka: 24 blok jam (id j00..j23), judul formulir, kop kolom bernomor", r.status_code == 200 and len(re.findall(r'id="j\d\d"', h)) == 24 and "LAPORAN ME 48" in h and "Penglihatan mendatar" in h, r.status_code)
    check("jam 06 UTC terisi (VV 10, ww 02, Sc, Stnr/-); WIB 13:00", ">10<" in h and ">02<" in h and ">Stnr/-<" in h and "13:00" in h)
    check("tanggal tidak valid -> 400/404", c.get("/laporan/me48/xx").status_code in (400, 404))
    lp = c.get("/laporan").get_data(as_text=True)
    check("laporan: tab Taman Alat, Tabel Cuaca, ME 48 sejajar; ME 48 juga ada di baris unduh (PDF)", lp.index('data-j="alat"') < lp.index('data-j="cuaca"') < lp.index('data-j="me48"') and 'let jenis="alat"' in lp and 'id="u-me48"' in lp)
    j = c.get("/api/tren/2026-12-03/07:00").get_json()
    check("api tren menyertakan tanah_kode", j["baris"][-1]["tanah_kode"] == "0", j["baris"][-1])
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
