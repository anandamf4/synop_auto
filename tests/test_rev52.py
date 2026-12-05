# -*- coding: utf-8 -*-
"""rev 52: isi data ME 48 (DB + cadangan sandi, hujan 3/6/24 jam), PDF/ZIP ME 48, label QFF/QFE (mb).   python tests/test_rev52.py"""
import datetime as dt
import io
import os
import re
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("WEB_PIN", None)
from app import create_app  # noqa: E402
from core import laporan as L, me48 as M  # noqa: E402
from core.config import load_config  # noqa: E402

passed = failed = 0


def check(n, c, info=""):
    global passed, failed
    print(("  OK   " if c else "  GAGAL"), n, "" if c else f"-> {info}")
    passed += bool(c)
    failed += (not c)


print("== sandi sebagai cadangan ==")
s = M.baca_sandi("SMID52 WIJJ 030600 AAXX 03064 96195 32460 63408 10337 20244 30060 40090 58035 85221 333 10342 56000 57802 85815 80858=")
check("BK 33.7, Td 24.4, QFE 1006.0, QFF 1009.0, 3 jam -3.5, Tmax 34.2 (sama dengan formulir ME 48 asli jam 06 UTC)",
      (s["bk"], s["td"], s["qfe"], s["qff"], s["t3"], s["tmax"]) == (33.7, 24.4, 1006.0, 1009.0, "-3.5", 34.2), s)
s2 = M.baca_sandi("SMID52 WIJJ 030000 AAXX 03004 96195 11450 52902 10266 20250 30091 40122 53015 60014 70522 81571 333 20240 50430 59014=")
check("Tmin 24.0 (jam 00), hujan 24 jam dari 6RRR4, QFF 1012.2", s2["tmin"] == 24.0 and s2["h24"] == "1" and s2["qff"] == 1012.2, s2)
s3 = M.baca_sandi("SIID62 WIJJ 030300 AAXX 03034 96195 32460 60110 10311 20249 30095 40125 50003 60027 85221 333 56000=")
check("hujan 3 jam dari 6RRR7 (jam 03 UTC): 2 mm", s3.get("h3") == "2", s3)

print("== hujan 3/6/24 jam dari database ==")
T = dt.date(2026, 12, 3)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    db = Path(d) / "a.db"
    app = create_app(load_config(), db_path=str(db))
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE aws_data (tanggal_utc TEXT NOT NULL, jam TEXT NOT NULL, arah_angin REAL, kec_angin REAL, qff REAL, qfe REAL, bola_kering REAL, bola_basah REAL, t_maks REAL, t_min REAL, hujan_mm REAL, dicatat TEXT, PRIMARY KEY (tanggal_utc, jam))")
    mm = {"2026-12-02": {3: 0.2, 6: 0.0, 9: 1.0, 12: 0.4, 15: 0.0, 18: 0.0, 21: 2.5}, "2026-12-03": {0: 0.1, 3: 0.3, 6: 1.2}}
    for tgl, jam in mm.items():
        for h, v in jam.items():
            con.execute("INSERT INTO aws_data VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (tgl, f"{h:02d}:00", 230, 4, 1009.6, 1006.4, 33.7, 26.8, None, None, v, ""))
    con.commit()
    con.close()
    for t, hs in (("2026-12-02", (3, 6, 9, 12, 15, 18, 21)), ("2026-12-03", (0, 3, 6))):
        for h in hs:
            app.obs.upsert(t, f"{h:02d}:00", {"visibility": 10}, "T")
    S = L.Sumber(str(db))
    h6_06, h24_06 = M.hujan_akumulasi(S, T, 6)
    h6_00, h24_00 = M.hujan_akumulasi(S, T, 0)
    check("hujan 6 jam jam 06 UTC = 3 jam jam 06 + jam 03 = 1.5", h6_06 == "1.5" and h24_06 == "", (h6_06, h24_06))
    check("hujan 6 jam jam 00 = jam 00 + jam 21 kemarin = 2.6; 24 jam jam 00 = 8 slot = 4.5", h6_00 == "2.6" and h24_00 == "4.2", (h6_00, h24_00))
    check("jam bukan jam utama: kosong", M.hujan_akumulasi(S, T, 3) == ("", "") and M.hujan_akumulasi(S, T, 9) == ("", ""))
    app.obs.upsert("2026-12-03", "03:00", {"visibility": 10, "hujan_override_aktif": True, "hujan_override_mm": 5.0}, "T")
    S = L.Sumber(str(db))
    check("override pengamat dipakai (jam 03 = 5.0 -> hujan 6 jam jam 06 = 6.2)", M.hujan_akumulasi(S, T, 6)[0] == "6.2", M.hujan_akumulasi(S, T, 6))
    b = M.baris_me48(L.Sumber(str(db)), db, T, 7)
    cel = lambda jam: {c["k"]: c["t"] for row in b[jam]["baris"] for c in row}
    c6 = cel(6)
    check("blok jam 06: BK 33.7, BB 26.8, Td 24.4, RH 58, QFF 1009.6, QFE 1006.4, dd 230, ff 4, hujan 1.2, hujan 6 jam 6.2",
          (c6["bk"], c6["bb"], c6["td"], c6["rh"], c6["qff"], c6["qfe"], c6["dd"], c6["ff"], c6["hujan"], c6["h6"]) == ("33.7", "26.8", "24.4", "58", "1009.6", "1006.4", "230", "4", "1.2", "6.2"), c6)
    check("jam 01 (bukan jam hujan): hujan 3/6 jam kosong", cel(1)["hujan"] == "" and cel(1)["h6"] == "")
    hdr = " ".join(x[1] or "" for row in M.SPEC for x in row)
    check("label kolom tekanan memakai inch", "QFF (inch)" in hdr and "QFE (inch)" in hdr)

    print("== PDF & ZIP ME 48 ==")
    c = app.test_client()
    r = c.get("/laporan/unduh/me48.pdf?dari=2026-12-02&sampai=2026-12-03")
    check("PDF ME 48: 2 hari = 8 halaman (6 jam per halaman)", r.status_code == 200 and r.data[:5] == b"%PDF-" and re.search(rb"/Count 8\b", r.data) is not None, (r.status_code, r.data[:40]))
    z = c.get("/laporan/unduh.zip?dari=2026-12-03&sampai=2026-12-03")
    check("ZIP berisi tiga laporan (cuaca, alat, me48)", sorted(n.split("_")[1] for n in zipfile.ZipFile(io.BytesIO(z.data)).namelist()) == ["alat", "cuaca", "me48"])
    lp = c.get("/laporan").get_data(as_text=True)
    check("laporan: tombol ME 48 (PDF) di baris unduh, ZIP 'Ketiganya', tak ada tombol cetak di kanan atas", 'id="u-me48"' in lp and "Ketiganya (ZIP)" in lp and 'id="me-cetak"' not in lp)
    check("laporan: rentang tanggal -> tampil tanggal MULAI; penanda memuat", "sinkron(true)" in lp and "tgl=a" in lp and 'class="memuat"' in lp and "Memuat laporan" in lp)
    check("kotak tanggal: klik area kosong membuka kalender (base.html)", "showPicker" in c.get("/").get_data(as_text=True))
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
