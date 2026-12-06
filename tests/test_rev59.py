# -*- coding: utf-8 -*-
"""rev 59: lebar box HP, jam aktif dashboard (fokus), template hujan ringan/petir.   python tests/test_rev59.py"""
import datetime as dt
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
    app = create_app(load_config(), db_path=str(Path(d) / "a.db"))
    c = app.test_client()
    print("== jam aktif (fokus) ==")
    now = dt.datetime.now(dt.timezone.utc)
    T, H = now.strftime("%Y-%m-%d"), now.hour

    def fokus(tgl):
        return [b["jam"] for b in c.get(f"/api/status?tanggal={tgl}").get_json()["baris"] if b["fokus"]]

    check("hari ini, belum ada yang terkirim: fokus = jam berjalan", fokus(T) == [f"{H:02d}:00"], fokus(T))
    for h in range(0, H + 1):
        jam = f"{h:02d}:00"
        app.log.register(T, jam); app.log.start_attempt(T, jam); app.log.mark_sent(T, jam, kode_synop="AAXX ...")
    check("jam berjalan sudah terkirim: fokus maju 1 jam (maks 23)", fokus(T) == [f"{min(H + 1, 23):02d}:00"], fokus(T))
    b = {x["jam"]: x for x in c.get(f"/api/status?tanggal={T}").get_json()["baris"]}
    check("'sekarang' tetap = jam berjalan sebenarnya", b[f"{H:02d}:00"]["sekarang"] and sum(x["sekarang"] for x in b.values()) == 1)
    check("tanggal lain: tidak ada fokus", fokus("2026-01-01") == [])
    print("== halaman ==")
    dsh = c.get("/").get_data(as_text=True)
    check("dashboard memakai fokus (penanda, baris, lencana 'berikutnya') & tren mengikuti kecuali dipilih manual", "b.fokus?' skrg'" in dsh and "'skrg':''}\">" in dsh and "\"berikutnya\"" in dsh and "TREN_MANUAL=true" in dsh and "else if(!TREN_MANUAL&&s.value!==f)" in dsh)
    f = c.get("/form/2026-12-06/10:00").get_data(as_text=True)
    check("HP: .dua align-items:stretch", ".dua{display:flex;flex-direction:column;gap:0;align-items:stretch}" in f)
    check("tombol 'Hujan Petir' ada", 'data-t="petir"' in f and "Hujan Petir</button>" in f)
    check("hujan ringan: CL2/NCL5/Cu 2 okta 450-2500 elev 1 + lapisan 2 Sc 3 okta 450", 'hujan:()=>({...cuaca(5,"61","6","8","2"),...lap1("2","5","8","2",450,2500,"1"),...lap2("6","3",450,"","")' in f)
    check("hujan petir: ww95 W1 9 W2 6 N8 tanah 2; Cb+Cu+Sc; As; CH '/'", 'petir:()=>({...cuacaW(2,"95","9","6","8","2"),...lap1("9","5","9","1",450,6000,"1"),...lap2("8","2",450,2500,"2"),...lap3("6","3",450),...menengah("1","4","8",3000)' in f)
print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
