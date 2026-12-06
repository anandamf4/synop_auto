# -*- coding: utf-8 -*-
"""rev 49: awan multi-lapisan di Taman Alat, tata letak ME 48 mengikuti formulir, tombol pratinjau ME 48.   python tests/test_rev49.py"""
import datetime as dt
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


T = "2026-12-03"
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    app = create_app(load_config(), db_path=str(Path(d) / "a.db"))
    op = lambda col, kode: next(o for o in opsi_kolom(app.validator, col) if o.split(" ")[0] == kode)
    stnr = lambda col: op(col, "0")
    base = {"ww": op("ww", "02"), "w1": op("w1", "2"), "w2": op("w2", "2"), "visibility": 10, "land_cond": op("land_cond", "0"), "cloud_cover_oktas_m": op("cloud_cover_oktas_m", "7")}
    # awan rendah 3 lapisan: Cb (dasar 420, puncak 6000, elevasi 45), Cu (450, 2500, elevasi 30), Sc (450); total rendah 5 okta (jumlah per jenis berbeda)
    rendah = {"cloud_low_type_cl": op("cloud_low_type_cl", "9"), "cloud_low_cover_oktas": op("cloud_low_cover_oktas", "5"),
              "awan_rendah_jenis": op("awan_rendah_jenis", "9"), "awan_rendah_jumlah": op("awan_rendah_jumlah", "1"), "cloud_low_base_1": 420, "cloud_low_peak_1": 6000,
              "cloud_arah_awan_rendah": stnr("cloud_arah_awan_rendah"), "cloud_elevation_1_angle_ec": op("cloud_elevation_1_angle_ec", "1"),
              "awan_rendah_2_jenis": op("awan_rendah_2_jenis", "8"), "awan_rendah_2_jumlah": op("awan_rendah_2_jumlah", "2"), "cloud_low_base_2": 450, "cloud_low_peak_2": 2500,
              "cloud_arah_2": stnr("cloud_arah_2"), "cloud_elevation_2_angle_ec": op("cloud_elevation_2_angle_ec", "2"),
              "awan_rendah_3_jenis": op("awan_rendah_3_jenis", "6"), "awan_rendah_3_jumlah": op("awan_rendah_3_jumlah", "2"), "cloud_low_base_3": 450, "cloud_arah_3": stnr("cloud_arah_3")}
    menengah = {"cloud_med_type_cm": op("cloud_med_type_cm", "7"), "cloud_med_cover_oktas": op("cloud_med_cover_oktas", "6"),
                "awan_menengah_jenis_1": op("awan_menengah_jenis_1", "3"), "awan_menengah_jumlah_1": op("awan_menengah_jumlah_1", "4"), "cloud_med_base_1": 3000, "cloud_arah_menengah_1": stnr("cloud_arah_menengah_1"),
                "awan_menengah_jenis_2": op("awan_menengah_jenis_2", "4"), "awan_menengah_jumlah_2": op("awan_menengah_jumlah_2", "4"), "cloud_med_base_2": 3200, "cloud_arah_menengah_2": stnr("cloud_arah_menengah_2")}
    tinggi = {"cloud_high_type_ch": op("cloud_high_type_ch", "9"), "cloud_high_cover_oktas": op("cloud_high_cover_oktas", "3"),
              "awan_tinggi_jenis": op("awan_tinggi_jenis", "1"), "awan_tinggi_jumlah": op("awan_tinggi_jumlah", "2"), "cloud_high_base_1": 9000, "cloud_arah_tinggi": stnr("cloud_arah_tinggi"),
              "awan_tinggi_2_jenis": op("awan_tinggi_2_jenis", "0"), "awan_tinggi_2_jumlah": op("awan_tinggi_2_jumlah", "1"), "cloud_high_base_2": 9000, "cloud_arah_tinggi_2": stnr("cloud_arah_tinggi_2")}
    app.obs.upsert(T, "06:00", {**base, **rendah, **menengah, **tinggi}, "T")
    app.obs.upsert(T, "07:00", {**base, "cloud_low_type_cl": op("cloud_low_type_cl", "5"), "cloud_low_cover_oktas": op("cloud_low_cover_oktas", "3"), "awan_rendah_jenis": op("awan_rendah_jenis", "6"),
                                "awan_rendah_jumlah": op("awan_rendah_jumlah", "3"), "cloud_low_base_1": 450, "cloud_arah_awan_rendah": stnr("cloud_arah_awan_rendah")}, "T")
    r = {x[0]: x for x in L.baris_alat(L.Sumber(str(Path(d) / "a.db")), dt.date(2026, 12, 3))}["06"]
    print("== Taman Alat multi-lapisan ==")
    check("jenis awan rendah digabung: CbCuSc", r[7] == "CbCuSc", r[7])
    check("tinggi dasar: 420/450 (nilai sama digabung), puncak 6000/2500", r[8] == "420/450" and r[9] == "6000/2500", (r[8], r[9]))
    check("arah/elevasi: Stnr/45/30", r[10] == "Stnr/45/30", r[10])
    check("banyaknya awan rendah = total NCL (5), bukan jumlah satu jenis", r[11] == "5", r[11])
    check("awan menengah: 6/AcAs, arah/tinggi Stnr/3000/3200", r[12] == "6/AcAs" and r[13] == "Stnr/3000/3200", (r[12], r[13]))
    check("awan tinggi: 3/CcCi, arah/tinggi Stnr/9000 (tinggi sama digabung)", r[14] == "3/CcCi" and r[15] == "Stnr/9000", (r[14], r[15]))
    r7 = {x[0]: x for x in L.baris_alat(L.Sumber(str(Path(d) / "a.db")), dt.date(2026, 12, 3))}["07"]
    check("satu lapisan tetap seperti sebelumnya: Sc, 450, Stnr/-, 3", (r7[7], r7[8], r7[10], r7[11]) == ("Sc", "450", "Stnr/-", "3"), r7[7:12])
    from PIL import Image  # noqa: F401
    im = L.gambar_alat(dt.date(2026, 12, 3), L.baris_alat(L.Sumber(str(Path(d) / "a.db")), dt.date(2026, 12, 3)))
    check("gambar Taman Alat dibuat (teks panjang menyesuaikan sel)", im.width > 800 and im.height > 500)

    print("== ME 48 mengikuti formulir ==")
    c = app.test_client()
    h = c.get(f"/laporan/me48/{T}").get_data(as_text=True)
    check("24 blok x 4 baris + 24 baris sandi", len(re.findall(r'id="j\d\d"', h)) == 24 and h.count('class="sandi"') == 24 and len(re.findall(r'<tr class="(?:b1 )?(?:zb)?"', h)) >= 96, len(re.findall(r'id="j\d\d"', h)))
    check("sel bergabung seperti formulir (jam rowspan=4, N rowspan=4, Perubahan Tekanan colspan=3)", 'rowspan="4"' in h and 'colspan="3">Perubahan Tekanan Udara' in h)
    blok6 = h[h.index('id="j06"'):h.index('id="j07"')]
    check("jam 06: CbCuSc, 420/450, 6000/2500, Stnr/45/30, 5 (okta rendah), 6/AcAs, 3/CcCi", all(x in blok6 for x in (">CbCuSc<", ">420/450<", ">6000/2500<", ">Stnr/45/30<", ">6/AcAs<", ">3/CcCi<")))
    check("lapisan awan (kelompok 7) sesuai aturan rev 60: Cb, Cu (gabungan Cu+Sc), As (seri Ac/As -> sandi tertinggi); Sc & Ac tidak ditulis terpisah", all(f">{x}<" in blok6 for x in ("Cb", "Cu", "As")) and not any(f">{x}<" in blok6 for x in ("Sc", "Ac")))
    check("warna per kelompok (g2..g10) ada di header", all(f'class="g{i}"' in h for i in range(2, 11)))
    fr = c.get(f"/laporan/me48/{T}?frag=1").get_data(as_text=True)
    check("?frag=1 hanya tabel (tanpa <html>)", "<html" not in fr and 'class="me"' in fr)
    check("?cetak=1 membuka dialog cetak", "window.print()" in c.get(f"/laporan/me48/{T}?cetak=1").get_data(as_text=True))
    print("== tombol pratinjau ME 48 ==")
    hh = c.get(f"/laporan/me48/{T}").get_data(as_text=True)
    check("tombol kembali fleksibel (id=kembali, memakai halaman asal: Dashboard / Form jam / Laporan)", 'id="kembali"' in hh and "me48_asal" in hh and '"Dashboard"' in hh and '"Form "' in hh)
    check("ME 48 penuh: bilah alat menempel (sticky) & jam target (#jHH) diletakkan di dasar layar, seluruh blok disorot", "position:sticky" in hh and "var(--atas-h" in hh and "tgt" in hh and "innerHeight" in hh and "tr.tgt td" in open(ROOT / "web" / "static" / "me48.css", encoding="utf-8").read())
    check("form: tombol di kotak tren menuju jam ini", f'/laporan/me48/{T}#j06' in c.get(f"/form/{T}/06:00").get_data(as_text=True))
    ds = c.get("/").get_data(as_text=True)
    check("dashboard: tombol di kotak tren", 'id="tren-me48"' in ds and "/laporan/me48/" in ds)
    s = M.baca_sandi("SMID52 WIJJ 030000 AAXX 03004 96195 11450 52902 10266 20250 30091 40122 53015 60014 70522 81571 333 20240 50430 55072 56000 59014 81613 84360=")
    check("sandi: iw 4, iR 1, ix 1, dd 290, ff 2, +1.5 (3 jam), -1.4 (24 jam)", (s["iw"], s["ir"], s["ix"], s["dd"], s["ff"], s["t3"], s["t24"]) == ("4", "1", "1", "290", "2", "+1.5", "-1.4"), s)
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
