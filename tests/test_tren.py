# -*- coding: utf-8 -*-
"""rev 47: panel tren (core/tren.py + /api/tren), salin dari jam SETELAHNYA, 3 template cepat baru (UI di jsdom).   python tests/test_tren.py"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("WEB_PIN", None)
from werkzeug.serving import make_server  # noqa: E402
from app import create_app  # noqa: E402
from core import tren as TR  # noqa: E402
from core.config import load_config  # noqa: E402
from core.formschema import opsi_kolom  # noqa: E402

passed = failed = 0


def check(n, c, info=""):
    global passed, failed
    print(("  OK   " if c else "  GAGAL"), n, "" if c else f"-> {info}")
    passed += bool(c)
    failed += (not c)


T = "2026-11-14"
print("== fungsi murni ==")
check("jendela 6/3/1 jam", [TR.jendela(j) for j in ("00:00", "06:00", "03:00", "21:00", "05:00", "13:00")] == [6, 6, 3, 3, 1, 1])
check("ww 21 (hujan sejam lalu) -> W6; 29 -> W9; 91 -> W9+6; 02 -> kosong", TR.kode_w(21) == {6} and TR.kode_w(29) == {9} and TR.kode_w(91) == {9, 6} and TR.kode_w(2) == set())

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    cfg = load_config()
    app = create_app(cfg, db_path=str(Path(d) / "a.db"))
    op = lambda col, kode: next(o for o in opsi_kolom(app.validator, col) if o.split(" ")[0] == kode)
    W = lambda ww, n, vis=8, w1="2", w2="2": {"ww": op("ww", ww), "w1": op("w1", w1), "w2": op("w2", w2), "cloud_cover_oktas_m": op("cloud_cover_oktas_m", n), "visibility": vis, "land_cond": op("land_cond", "1")}
    # 00-05 UTC: 01 cerah, 02 petir (95), 03 hujan (61), 04 hujan lalu berhenti (21), jam 05 sengaja KOSONG
    app.obs.upsert(T, "00:00", W("02", "5"), "T")
    app.obs.upsert(T, "01:00", W("02", "4"), "T")
    app.obs.upsert(T, "02:00", W("95", "8", 3, "9", "6"), "T")
    app.obs.upsert(T, "03:00", W("61", "8", 5, "6", "6"), "T")
    app.obs.upsert(T, "04:00", W("21", "6"), "T")
    app.obs.upsert(T, "07:00", W("02", "3"), "T")
    c = app.test_client()
    j = c.get(f"/api/tren/{T}/06:00").get_json()
    check("6 baris, urut lama -> baru, jendela 6 untuk 06 UTC", [b["jam"] for b in j["baris"]] == ["00:00", "01:00", "02:00", "03:00", "04:00", "05:00"] and j["jendela"] == 6, j)
    check("nilai ww/N/vis terbaca (kode ringkas)", j["baris"][2]["ww"] == 95 and j["baris"][2]["n"] == "8" and j["baris"][2]["vis"] == 3 and j["baris"][3]["w1"] == "6", j["baris"][2])
    check("jam 05 tanpa data ditandai ada=False + peringatan", j["baris"][5]["ada"] is False and any(p["jenis"] == "warn" and "05:00" in p["teks"] for p in j["petunjuk"]), j["petunjuk"])
    t = " ".join(p["teks"] for p in j["petunjuk"])
    check("fenomena jendela: Badai guntur (9), Hujan (6) dan kandidat W1/W2 = 9/6", "Badai guntur (9)" in t and "Hujan (6)" in t and "9/6" in t, t)
    j3 = c.get(f"/api/tren/{T}/03:00").get_json()
    check("jam 03: jendela 3 jam = baris 00-02 saja (petir tetap ada)", j3["jendela"] == 3 and "jam 02" in " ".join(p["teks"] for p in j3["petunjuk"]), j3["petunjuk"])
    j5 = c.get(f"/api/tren/{T}/05:00").get_json()
    t5 = " ".join(p["teks"] for p in j5["petunjuk"])
    check("jam lalu ww 21 -> tidak ada saran petir; fenomena 'Hujan' dari ww 21 terhitung (jendela 1 jam)", j5["jendela"] == 1 and "Hujan (6)" in t5, t5)
    app.obs.upsert(T, "02:00", W("95", "8", 3, "9", "6"), "T")
    j4 = c.get(f"/api/tren/{T}/03:00").get_json()
    check("jam lalu petir -> saran ww 91/92/29", any("ww 91" in p["teks"] and "29" in p["teks"] for p in j4["petunjuk"]), j4["petunjuk"])
    # hujan dari aws_data; override pengamat menang
    con = sqlite3.connect(Path(d) / "a.db")
    con.execute("CREATE TABLE aws_data (tanggal_utc TEXT, jam TEXT, hujan_mm REAL, PRIMARY KEY(tanggal_utc,jam))")
    con.execute("INSERT INTO aws_data VALUES (?,?,?)", (T, "03:00", 12.5)); con.execute("INSERT INTO aws_data VALUES (?,?,?)", (T, "00:00", 1.0)); con.commit(); con.close()
    x = W("02", "5"); x["hujan_override_aktif"] = True; x["hujan_override_mm"] = 0.2
    app.obs.upsert(T, "00:00", x, "T")
    j = c.get(f"/api/tren/{T}/06:00").get_json()
    check("hujan: aws_data dipakai; override pengamat menang", j["baris"][3]["hujan"] == 12.5 and j["baris"][0]["hujan"] == 0.2, [b.get("hujan") for b in j["baris"]])
    j = c.get("/api/tren/2026-11-14/00:00").get_json()
    check("lintas tengah malam: baris pertama = 18:00 hari sebelumnya", j["baris"][0]["tanggal"] == "2026-11-13" and j["baris"][0]["jam"] == "18:00", j["baris"][0])
    check("jam tidak valid ditolak (400)", c.get("/api/tren/2026-11-14/06:30").status_code == 400)

    print("== salin dari jam setelahnya ==")
    app.obs.upsert(T, "08:00", {**W("61", "8", 5, "6", "6"), "hujan_override_aktif": True, "hujan_override_mm": 3.0, "penguapan_mm": 4.0}, "T")
    r = c.get(f"/api/salin?tanggal={T}&jam=07:00&arah=sesudah")
    js = r.get_json()
    check("arah=sesudah mengambil 08:00 (override hujan & penguapan tidak ikut)", r.status_code == 200 and js["dari"] == [T, "08:00"] and js["data"]["ww"].startswith("61") and "hujan_override_mm" not in js["data"] and "penguapan_mm" not in js["data"], js)
    r = c.get(f"/api/salin?tanggal={T}&jam=07:00")
    check("tanpa arah tetap dari jam sebelumnya (06:00 kosong -> 404)", r.status_code == 404)
    check("arah=sesudah tanpa data jam setelahnya -> 404", c.get(f"/api/salin?tanggal={T}&jam=09:00&arah=sesudah").status_code == 404)

    app.obs.upsert(T, "06:00", W("02", "5"), "T")   # jam sebelum 07:00 untuk petunjuk langsung (5 okta)
    print("== UI (jsdom) ==")
    node = shutil.which("node")
    mod = next((x for x in (ROOT / "tests" / "js", ROOT, Path.home() / "jstest", Path("/home/claude/jstest")) if (x / "node_modules" / "jsdom").exists()), None)
    if not node or not mod:
        print("  (dilewati: node/jsdom tidak tersedia -- npm install jsdom di folder tests/js)")
    else:
        srv = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            p = subprocess.run([node, str(ROOT / "tests" / "js" / "tren_jsdom.js"), f"http://127.0.0.1:{srv.server_port}", T, "07:00"],
                               capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=str(mod / "node_modules")))
        finally:
            srv.shutdown()
        check("jsdom berjalan", p.returncode == 0 and p.stdout.strip(), p.stderr[-400:])
        r = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
        check("panel tren tampil: 6 baris jam", r.get("trenBaris") == 6, r.get("tren"))
        K = lambda col, kode: op(col, kode)
        B = r.get("tmpl", {}).get("berawan", {}).get("nilai", {})
        ex = {"visibility": "10", "ww": K("ww", "02"), "w1": K("w1", "2"), "w2": K("w2", "2"), "cloud_cover_oktas_m": K("cloud_cover_oktas_m", "7"), "land_cond": K("land_cond", "0"),
              "cloud_low_type_cl": K("cloud_low_type_cl", "5"), "awan_rendah_jenis": K("awan_rendah_jenis", "6"), "cloud_low_cover_oktas": K("cloud_low_cover_oktas", "3"), "awan_rendah_jumlah": K("awan_rendah_jumlah", "3"),
              "cloud_low_base_1": "450", "cloud_arah_awan_rendah": K("cloud_arah_awan_rendah", "0"),
              "cloud_med_type_cm": K("cloud_med_type_cm", "1"), "awan_menengah_jenis_1": K("awan_menengah_jenis_1", "4"), "cloud_med_cover_oktas": K("cloud_med_cover_oktas", "4"),
              "awan_menengah_jumlah_1": K("awan_menengah_jumlah_1", "4"), "cloud_med_base_1": "3000", "cloud_arah_menengah_1": K("cloud_arah_menengah_1", "0"),
              "cloud_high_type_ch": K("cloud_high_type_ch", "1"), "awan_tinggi_jenis": K("awan_tinggi_jenis", "0"), "cloud_high_cover_oktas": K("cloud_high_cover_oktas", "1"),
              "awan_tinggi_jumlah": K("awan_tinggi_jumlah", "1"), "cloud_high_base_1": "9000", "cloud_arah_tinggi": K("cloud_arah_tinggi", "0")}
        beda = {k: (B.get(k), v) for k, v in ex.items() if B.get(k) != v}
        check("Berawan: semua kolom sesuai permintaan (vis 10, ww 02, W 2/2, 7 okta, Sc5 3 okta 450 m, As1 4 okta 3000 m, Ci1 1 okta 9000 m, stnr, kering)", not beda, beda)
        check("Berawan: tanpa kesalahan validasi", not r["tmpl"]["berawan"]["temuan"], r["tmpl"]["berawan"]["temuan"])
        A = r["tmpl"]["asap"]
        exa = {"visibility": "1", "ww": K("ww", "04"), "w1": K("w1", "4"), "w2": K("w2", "4"), "cloud_cover_oktas_m": K("cloud_cover_oktas_m", "/"), "land_cond": K("land_cond", "0")}
        check("Asap: vis 1, ww 04, W 4/4, tutupan '/', kering; sisa isian awan dikosongkan", {k: A["nilai"].get(k) for k in exa} == exa and not any(k.startswith(("cloud_low", "awan_")) for k in A["nilai"]), A["nilai"])
        check("Asap: tanpa kesalahan validasi", not A["temuan"], A["temuan"])
        H = r["tmpl"]["hujan"]
        exh = {"visibility": "5", "ww": K("ww", "61"), "w1": K("w1", "6"), "w2": K("w2", "6"), "cloud_cover_oktas_m": K("cloud_cover_oktas_m", "8"), "land_cond": K("land_cond", "2"),
               "cloud_low_type_cl": K("cloud_low_type_cl", "5"), "awan_rendah_jumlah": K("awan_rendah_jumlah", "5"), "cloud_low_base_1": "450",
               "cloud_med_type_cm": K("cloud_med_type_cm", "1"), "awan_menengah_jumlah_1": K("awan_menengah_jumlah_1", "8"), "cloud_med_base_1": "3000", "cloud_high_type_ch": K("cloud_high_type_ch", "/")}
        beda = {k: (H["nilai"].get(k), v) for k, v in exh.items() if H["nilai"].get(k) != v}
        check("Hujan ringan: vis 5, ww 61, W 6/6, 8 okta, Sc5 5 okta, As1 8 okta, awan tinggi '/', basah", not beda, beda)
        check("Hujan ringan: tanpa kesalahan validasi", not H["temuan"], H["temuan"])
        L = r["tmpl"]["berawan"]
        check("petunjuk langsung: 5 -> 7 okta (bertambah) menyarankan ww 03", L.get("liveHidden") is False and "5 → 7" in L.get("live", "") and "ww 03" in L.get("live", ""), L.get("live"))
        check("petunjuk langsung disembunyikan saat tutupan '/' (Asap)", r["tmpl"]["asap"].get("liveHidden") is True, r["tmpl"]["asap"].get("live"))
        S = r.get("salinNxt", {})
        check("tombol 'Salin dari 08:00' mengisi form dengan data 08:00 (ww 61)", S.get("ww", "").startswith("61") and "hujan_override_mm" not in S, S.get("ww"))

print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
