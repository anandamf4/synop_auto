# -*- coding: utf-8 -*-
"""Uji rev 46: Laporan (Tabel Cuaca & Taman Alat) - aturan, gambar/PDF, rute web, kirim Telegram (dipalsukan).   python tests/test_laporan.py"""
import datetime as dt
import io
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("WEB_PIN", None)
from PIL import Image  # noqa: E402
from app import create_app  # noqa: E402
from core import laporan as L  # noqa: E402
from core.config import load_config  # noqa: E402

passed = failed = 0


def check(n, c, info=""):
    global passed, failed
    print(("  OK   " if c else "  GAGAL"), n, "" if c else f"-> {info}")
    passed += bool(c)
    failed += (not c)


# tabel cuaca asli stasiun 01 Juni 2024 (dari PDF pengguna): jam WIB, jarak (m), cuaca, arah, kec, suhu, RH
T1 = """01 8000 Udara Kabur|Barat|4|26.6|91
02 8000 Udara Kabur|Barat|4|26.4|91
03 8000 Udara Kabur|Barat Daya|4|26.2|92
04 8000 Udara Kabur|Barat Daya|4|26.0|94
05 8000 Udara Kabur|Barat Daya|4|25.8|95
06 5000 Udara Kabur|Barat Daya|2|25.8|95
07 5000 Udara Kabur|Barat Daya|4|25.6|94
08 5000 Udara Kabur|Barat|3|26.8|89
09 4500 Udara Kabur|Selatan|2|27.3|87
10 4500 Udara Kabur|Barat Daya|3|27.8|85
11 3700 Udara Kabur|Barat Daya|3|27.7|88
12 3000 Hujan Ringan|Calm|0|27.4|92
13 2300 Hujan Ringan|Selatan|3|27.3|92
14 2000 Hujan Ringan|Timur Laut|5|27.0|93
15 2200 Hujan Ringan|Timur Laut|3|27.0|93
16 2000 Hujan Ringan|Timur|3|26.4|95
17 2500 Kabut|Timur Laut|2|26.0|95
18 2000 Kabut|Selatan|2|25.8|96
19 3000 Kabut|Tenggara|4|25.8|97
20 3700 Kabut|Tenggara|2|25.4|97
21 5000 Kabut|Calm|0|25.4|95
22 3800 Kabut|Tenggara|2|24.8|98
23 3200 Kabut|Selatan|2|24.8|97
24 3300 Kabut|Selatan|2|24.6|97"""
KW = {"Udara Kabur": "05 - haze", "Hujan Ringan": "61 - rain slight", "Kabut": "10 - mist"}
DD = {"Utara": 0, "Timur Laut": 45, "Timur": 90, "Tenggara": 135, "Selatan": 180, "Barat Daya": 225, "Barat": 270, "Barat Laut": 315, "Calm": 0}


def parse(t):
    out = []
    for ln in t.splitlines():
        a, *b = ln.split("|")
        h, m, c = a.split(" ", 2)
        out.append((int(h), int(m), c, b[0], int(b[1]), float(b[2]), int(b[3])))
    return out


def bb_untuk(bk, rhv):
    return min((abs(L.rh(bk, x / 10) - rhv), x / 10) for x in range(int((bk - 12) * 10), int(bk * 10) + 1))[1]


def isi_cuaca(con, tgl_wib, rows):
    for h, m, c, a, k, s, r in rows:
        tu, hu = L._slot_wib(tgl_wib, h, 7)
        con.execute("INSERT OR REPLACE INTO observasi (tanggal_utc,jam,data_json,diubah_oleh) VALUES (?,?,?,?)",
                    (tu, f"{hu:02d}:00", json.dumps({"visibility": m / 1000, "ww": KW[c], "cloud_cover_oktas_m": "6 oktas"}), "t"))
        con.execute("INSERT OR REPLACE INTO aws_data VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (tu, f"{hu:02d}:00", DD[a], k, 1010, 1007, s, bb_untuk(s, r), None, None, None, ""))


AWS = ("CREATE TABLE IF NOT EXISTS aws_data (tanggal_utc TEXT NOT NULL, jam TEXT NOT NULL, arah_angin REAL, kec_angin REAL, qff REAL, qfe REAL, "
       "bola_kering REAL, bola_basah REAL, t_maks REAL, t_min REAL, hujan_mm REAL, dicatat TEXT, PRIMARY KEY (tanggal_utc, jam))")

print("-- aturan")
check("RH: 6 sampel stasiun cocok", all(L.rh(a, b) == r for a, b, r in [(26.8, 25.4, 89), (27.3, 25.6, 87), (27.8, 25.8, 85), (27.7, 26.1, 88), (27.4, 26.4, 92), (27.3, 26.3, 92)]))
check("arah: 0/360 Utara, 341 Utara, 45 Timur Laut, 225 Barat Daya", [L.arah_teks(x, 5) for x in (0, 360, 341, 45, 225)] == ["Utara", "Utara", "Utara", "Timur Laut", "Barat Daya"])
check("arah: kecepatan 0 = Calm; tanpa data = kosong", L.arah_teks(270, 0) == "Calm" and L.arah_teks(270, None) == "" and L.arah_teks(None, 3) == "")
check("cuaca: ww 05 Udara Kabur, 10 Kabut, 45 Kabut", (L.teks_cuaca(5, 8), L.teks_cuaca(10, 8), L.teks_cuaca(45, 0)) == ("Udara Kabur", "Kabut", "Kabut"))
check("cuaca: hujan ringan/sedang/lebat/petir/kilat", [L.teks_cuaca(w, 8) for w in (61, 63, 65, 95, 17, 13)] == ["Hujan Ringan", "Hujan", "Hujan Lebat", "Hujan + Petir", "Petir", "Kilat"])
check("cuaca: tanpa fenomena -> tutupan awan (0-2 Cerah, 3-4 Cerah Berawan, 5+ Berawan)", [L.teks_cuaca(2, o) for o in (0, 2, 3, 4, 5, 8)] == ["Cerah", "Cerah", "Cerah Berawan", "Cerah Berawan", "Berawan", "Berawan"])
check("inisial", (L.inisial("Ainun Ratna Juwita"), L.inisial("Supriono"), L.inisial("import Excel"), L.inisial(None)) == ("ARJ", "SUP", "", ""))
check("slot WIB: 01.00 WIB = 18 UTC hari sebelumnya; 08.00 WIB = 01 UTC; 24.00 WIB = 17 UTC",
      (L._slot_wib(dt.date(2024, 6, 1), 1, 7), L._slot_wib(dt.date(2024, 6, 1), 8, 7), L._slot_wib(dt.date(2024, 6, 1), 24, 7)) == (("2024-05-31", 18), ("2024-06-01", 1), ("2024-06-01", 17)))

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    cfg = load_config()
    os.environ.pop("WEB_PIN", None)
    db = str(Path(d) / "l.db")
    app = create_app(cfg, db_path=db)               # membuat skema asli (observasi, send_log, ...)
    con = sqlite3.connect(db)
    con.execute(AWS)
    D1 = dt.date(2024, 6, 1)
    isi_cuaca(con, D1, parse(T1))
    con.commit()

    print("-- Tabel Cuaca (bolak-balik dengan tabel asli)")
    rows = L.baris_cuaca(L.Sumber(db), D1)
    beda = [(r[0], r[1:7]) for r, e in zip(rows, parse(T1)) if tuple(r[1:7]) != (str(e[1]), e[2], e[3], str(e[4]), f"{e[5]:.1f}", str(e[6]))]
    check("24 baris cocok persis dengan tabel asli 01 Juni (jarak, cuaca, arah, kec, suhu, RH)", not beda, beda[:2])
    kosong = L.baris_cuaca(L.Sumber(db), dt.date(2024, 7, 1))
    check("hari tanpa data: 24 baris, semua kosong, flag ada=False", len(kosong) == 24 and all(not r[7] and not any(r[1:7]) for r in kosong))
    im = L.gambar_cuaca(D1, rows, lebar=1000)
    pot = L.gambar_cuaca(D1, rows, sampai_jam=7, lebar=1000)
    check("gambar penuh vs dipotong sampai jam 07 (lebih pendek, lebar sama)", im.width == pot.width == 1000 and pot.height < im.height * 0.5, (im.size, pot.size))

    print("-- Taman Alat")
    con.execute("INSERT OR REPLACE INTO observasi (tanggal_utc,jam,data_json,diubah_oleh) VALUES (?,?,?,?)", ("2024-06-02", "06:00", json.dumps({
        "visibility": 2.5, "cloud_cover_oktas_m": "8 oktas", "awan_rendah_jenis": "6 - stratocumulus (Sc)", "awan_rendah_jumlah": "5 oktas", "cloud_low_base_1": 450,
        "cloud_low_peak_1": 9000, "cloud_arah_awan_rendah": "4 - South", "cloud_elevation_1_angle_ec": "2 - About 30\u00ba", "awan_menengah_jenis_1": "4 - altostratus (As)",
        "awan_menengah_jumlah_1": "8 - 8 oktas", "cloud_arah_menengah_1": "4 - South", "cloud_med_base_1": 3000, "land_cond": "2 - Basah",
        "hujan_override_aktif": True, "hujan_override_mm": 0.6}), "x"))
    con.execute("INSERT OR REPLACE INTO aws_data VALUES ('2024-06-02','06:00',270,4,1010,1007,27.2,26.3,NULL,NULL,0.0,'')")
    con.execute("INSERT OR REPLACE INTO aws_data VALUES ('2024-06-02','12:00',270,4,1010,1007,31.0,25.0,32.4,NULL,0.2,'')")
    con.execute("INSERT OR REPLACE INTO aws_data VALUES ('2024-06-02','00:00',270,4,1010,1007,25.0,24.5,NULL,24.4,0.0,'')")
    con.execute("INSERT OR REPLACE INTO send_log (tanggal_utc,jam,observer) VALUES ('2024-06-02','06:00','Ainun Ratna Juwita')")
    con.commit()
    a = L.baris_alat(L.Sumber(db), dt.date(2024, 6, 2))
    check("22 kolom + flag, 24 baris", len(a) == 24 and all(len(r) == 23 for r in a))
    r6 = a[6]
    check("jam 06: visibility, BK/BB, hujan = override pengamat (0.6)", (r6[1], r6[2], r6[3], r6[6]) == ("2.5", "27.2", "26.3", "0.6"), r6[:7])
    check("jam 06: awan rendah Sc/450/9000/S-30/5", r6[7:12] == ["Sc", "450", "9000", "S/30", "5"], r6[7:12])
    check("jam 06: CM 8/As & S/3000; CH tidak ada; langit 8; tanah 2; obs ARJ", (r6[12], r6[13], r6[14], r6[15], r6[16], r6[20], r6[21]) == ("8/As", "S/3000", "\u2014", "\u2014", "8", "2", "ARJ"), r6[12:22])
    check("T-MAX hanya jam 12 (32.4), T-MIN hanya jam 00 (24.4), selain itu '=='", (a[12][4], a[0][5], a[5][4], a[5][5], a[12][5]) == ("32.4", "24.4", "==", "==", "=="))
    check("hujan hanya tiap 3 jam; jam lain '=='", (a[3][6], a[4][6], a[12][6]) == ("", "==", "0.2"), (a[3][6], a[4][6], a[12][6]))
    check("penguapan/matahari hanya jam 00 ('==' jam lain)", a[5][17:20] == ["==", "==", "=="] and a[0][17:20] != ["==", "==", "=="])
    check("jam tanpa data: flag ada=False", a[3][22] is False and a[6][22] is True)
    ima = L.gambar_alat(dt.date(2024, 6, 2), a, lebar=1500)
    check("gambar Taman Alat landscape 1500 px", ima.width == 1500 and ima.height < ima.width)

    print("-- PNG & PDF")
    p = L.png(im)
    check("PNG valid", p[:8] == b"\x89PNG\r\n\x1a\n" and Image.open(io.BytesIO(p)).size == im.size)
    hal = [L.gambar_cuaca(D1 + dt.timedelta(days=i), L.baris_cuaca(L.Sumber(db), D1 + dt.timedelta(days=i)), lebar=L.lebar_pdf(False)) for i in range(3)]
    pc = L.pdf(hal, False)
    check("PDF 3 halaman A4 portrait (< 1 MB)", pc[:5] == b"%PDF-" and pc.count(b"/Type /Page /") == 3 and len(pc) < 1_000_000, len(pc))
    check("PDF landscape", L.pdf([L.gambar_alat(D1, L.baris_alat(L.Sumber(db), D1), lebar=L.lebar_pdf(True))], True)[:5] == b"%PDF-")

    print("-- rute web")
    c = app.test_client()
    nav = c.get("/").get_data(as_text=True)
    check("navbar: Dashboard, Laporan, Riwayat (urutan)", nav.find(">Dashboard<") < nav.find(">Laporan<") < nav.find(">Riwayat<"))
    r = c.get("/laporan")
    check("/laporan 200, ada date picker & tombol 4 dinas", r.status_code == 200 and 'id="dari"' in r.get_data(as_text=True) and r.get_data(as_text=True).count('class="kirim"') == 4)
    check("/laporan: item navbar Laporan aktif", 'href="/laporan" aria-current="page"' in r.get_data(as_text=True))
    g = c.get("/laporan/gambar/cuaca/2024-06-01.png?lebar=800")
    check("gambar cuaca PNG 800 px", g.status_code == 200 and g.mimetype == "image/png" and Image.open(io.BytesIO(g.data)).width == 800)
    check("gambar alat PNG", c.get("/laporan/gambar/alat/2024-06-02.png").mimetype == "image/png")
    check("jenis/tanggal salah -> 404/400", c.get("/laporan/gambar/xx/2024-06-01.png").status_code == 404 and c.get("/laporan/gambar/cuaca/bukan-tanggal.png").status_code == 400)
    u = c.get("/laporan/unduh/cuaca.pdf?dari=2024-06-01&sampai=2024-06-03")
    check("unduh PDF cuaca 3 hari", u.status_code == 200 and u.data[:5] == b"%PDF-" and "tabel_cuaca_2024-06-01_2024-06-03.pdf" in u.headers["Content-Disposition"])
    check("rentang dibalik tetap jalan; >93 hari ditolak", c.get("/laporan/unduh/alat.pdf?dari=2024-06-03&sampai=2024-06-01").status_code == 200 and c.get("/laporan/unduh/alat.pdf?dari=2024-01-01&sampai=2024-12-31").status_code == 400)
    import zipfile
    z = c.get("/laporan/unduh.zip?dari=2024-06-01&sampai=2024-06-01")
    check("unduh ZIP berisi 3 PDF (alat, cuaca, ME 48)", z.status_code == 200 and sorted(zipfile.ZipFile(io.BytesIO(z.data)).namelist()) == ["tabel_alat_2024-06-01_2024-06-01.pdf", "tabel_cuaca_2024-06-01_2024-06-01.pdf", "tabel_me48_2024-06-01_2024-06-01.pdf"])
    inf = c.get("/api/laporan/info?tanggal=2024-06-01").get_json()
    check("info: 24 flag; cuaca terisi 24, alat terisi 17 (jam UTC 0-17 hari itu)", len(inf["cuaca"]) == 24 and sum(inf["cuaca"]) == 24 and len(inf["alat"]) == 24 and sum(inf["alat"]) == 18, (sum(inf["cuaca"]), sum(inf["alat"])))

    print("-- Telegram")
    from core.notify import Notifier
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        os.environ.pop(k, None)
    t0 = c.post("/api/laporan/telegram", json={"tanggal": "2024-06-01", "dinas": "pagi"})
    check("Telegram belum diatur -> 400 pesan jelas", t0.status_code == 400 and "Telegram belum diatur" in t0.get_json()["error"])
    os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"] = "123:abc", "-100"
    cfg.setdefault("notify", {})["enabled"] = True
    kirim = []
    asli = Notifier._coba

    def palsu(self, metode, fields, file_field=None):
        im_ = Image.open(file_field[1])
        kirim.append((metode, fields, im_.size))
        return True
    Notifier._coba = palsu
    try:
        check("dinas tak dikenal -> 400", c.post("/api/laporan/telegram", json={"tanggal": "2024-06-01", "dinas": "xx"}).status_code == 400)
        ok = c.post("/api/laporan/telegram", json={"tanggal": "2024-06-01", "dinas": "pagi"})
        check("kirim dinas pagi -> 200", ok.status_code == 200 and ok.get_json()["ok"] is True, ok.get_data(as_text=True))
        ok2 = c.post("/api/laporan/telegram", json={"tanggal": "2024-06-01", "dinas": "malam1"})
        check("sendPhoto ke chat id; caption memuat dinas, tanggal, jam", kirim[0][0] == "sendPhoto" and kirim[0][1]["chat_id"] == "-100" and "Dinas Pagi" in kirim[0][1]["caption"]
              and "SABTU / 01 JUNI 2024" in kirim[0][1]["caption"] and "sampai jam 13.00 WIB" in kirim[0][1]["caption"], kirim[0][1] if kirim else None)
        check("dinas pagi dipotong (13 jam) lebih pendek dari malam 1 (seluruh tabel)", kirim[0][2][1] < kirim[1][2][1] and kirim[0][2][0] == kirim[1][2][0] == 1100, [k[2] for k in kirim])
        o7 = c.post("/api/laporan/telegram", json={"tanggal": "2024-06-02", "dinas": "malam2"})
        check("jam belum ada data diperingatkan di caption", "jam belum ada data" in kirim[2][1]["caption"], kirim[2][1]["caption"])
        ev = sqlite3.connect(db).execute("SELECT detail FROM events WHERE event='laporan_telegram' ORDER BY rowid").fetchall()
        check("kiriman tercatat di Riwayat (events)", len(ev) == 3 and "Dinas Pagi" in ev[0][0] and "terkirim" in ev[0][0], ev)
        Notifier._coba = lambda self, *a, **k: False
        gagal = c.post("/api/laporan/telegram", json={"tanggal": "2024-06-01", "dinas": "siang"})
        check("Telegram gagal -> 502 + dicatat GAGAL", gagal.status_code == 502 and "GAGAL" in sqlite3.connect(db).execute("SELECT detail FROM events ORDER BY rowid DESC LIMIT 1").fetchone()[0])
    finally:
        Notifier._coba = asli
        for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
            os.environ.pop(k, None)
    con.close()

print(f"\nHasil: {passed} lulus, {failed} gagal")
sys.exit(1 if failed else 0)
