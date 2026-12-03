# -*- coding: utf-8 -*-
"""Tes offline rev 45: fungsi dicuplik dari V7SATU.py (tanpa Chrome). Jalankan: python tests/test_rev45.py"""
import re, sqlite3, sys, tempfile, time
from datetime import datetime, timezone, timedelta
from pathlib import Path

src = (Path(__file__).resolve().parent.parent / "V7SATU.py").read_text(encoding="utf-8")
ns = {"re": re, "time": time, "datetime": datetime, "timezone": timezone, "timedelta": timedelta, "CFG": {}}
exec(src[src.index("def tanggal_sudah_dibuka"):src.index("def pra_pilih_tanggal")], ns)
exec(src[src.index("_ID_AWS = {"):src.index("def baca_sandi")], ns)
U = lambda *a: datetime(*a, tzinfo=timezone.utc)
ok = ns["tanggal_sudah_dibuka"]
assert not ok("2026-12-04", U(2026, 12, 3, 23, 5)), "23:05 UTC tanggal 4 belum boleh dipilih"
assert ok("2026-12-04", U(2026, 12, 3, 23, 30)), "23:30 UTC tanggal 4 boleh"
assert ok("2026-12-03", U(2026, 12, 3, 8, 0)), "tanggal berjalan selalu boleh"
assert ok("rusak"), "format tak dikenali tidak menahan"
ns["tanggal_di_web"] = lambda d: "2026-12-03"; ns["driver"] = None
assert ns["tanggal_perlu_dipilih"]("2026-12-03", "2026-12-03") is False
ns["tanggal_di_web"] = lambda d: ""
assert ns["tanggal_perlu_dipilih"]("2026-12-03", "2026-12-03") is True, "muat ulang diam-diam -> pilih ulang"
ns["tanggal_di_web"] = lambda d: None
assert ns["tanggal_perlu_dipilih"]("2026-12-03", "2026-12-03") is False, "halaman login: jangan klik"

class D:
    def execute_script(self, js, ids):
        return {"arah_angin": "341", "kec_angin": "8", "qff": "1009.6", "qfe": "1006.4", "bola_kering": "33.7",   # kunci = nama kolom, seperti hasil _JS_AWS
                "bola_basah": "26.8", "t_maks": "", "t_min": "", "hujan_mm": "0"}
class DB:
    def __init__(self): self.conn = sqlite3.connect(tempfile.mktemp(suffix=".db"))
db = DB()
for _ in range(2):   # dua kali: retry harus menimpa, bukan menggandakan
    ns["catat_data_aws"](D(), db, ("2026-12-03", "06:00"))
ns["catat_data_aws"](D(), db, (None, None)); ns["catat_data_aws"](object(), db, ("x", "y"))   # tak boleh melempar galat
r = db.conn.execute("select arah_angin,kec_angin,qff,qfe,bola_kering,bola_basah,t_maks,t_min,hujan_mm from aws_data").fetchall()
assert r == [(341.0, 8.0, 1009.6, 1006.4, 33.7, 26.8, None, None, 0.0)], r
print("test_rev45: semua lulus")
