# -*- coding: utf-8 -*-
"""Rev 45 (3 permintaan): (1) tanggal slot baru dipilih setelah web membukanya (default 30 menit sebelum 00:00 UTC), bukan langsung saat masa tunggu mulai;
(2) selama menunggu, tanggal dipastikan terpilih lagi bila halaman dimuat ulang/ter-logout/berpindah (jam & observer tetap di langkah eksekusi);
(3) nilai AWS Digi (angin, QFF, QFE, bola kering/basah, maks/min, hujan) dicatat ke tabel `aws_data` di synop.db.
Jalankan dari folder proyek:   python terapkan_rev45.py        (aman diulang, tahan CRLF; prasyarat: rev 44 terpasang)
Yang diubah HANYA V7SATU.py (cadangan: V7SATU.py.rev45.bak, dibuat sekali) + tests/test_rev45.py (baru) + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt.
PERHATIAN: V7SATU.py dikemas ke SynopWorker.exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa)."""
import re
import shutil
from pathlib import Path

TARGET = "V7SATU.py"
MARK = "def catat_data_aws"
CAT = ("  [2026-12-03] Rev 45 - V7SATU.py + tests/test_rev45.py: TIGA PERMINTAAN PENGGUNA.\n"
       "               (1) Ganti tanggal 23 UTC -> 00 UTC: rev 40 memilih tanggal slot berikutnya segera saat masa tunggu mulai (sesudah slot 23 selesai), padahal web baru membuka tanggal baru sekitar 23:30 UTC.\n"
       "               Kini tanggal_sudah_dibuka(tanggal): tanggal D boleh dipilih bila waktu UTC >= D 00:00 - 30 menit (config session.tanggal_buka_menit_sebelum, default 30). pra_pilih_tanggal() sebelum itu\n"
       "               hanya mencetak 'belum dibuka' dan mengembalikan None; slot di tanggal yang sama tidak terpengaruh. Langkah cadangan di eksekusi (cek tanggal, pilih ulang) tetap ada.\n"
       "               (2) Mulai ulang halaman saat belum jam kirim: di loop tunggu, tiap 20 dtk tanggal_perlu_dipilih() memeriksa (hanya membaca DOM): tanggal belum terpilih, ATAU tampilan web bukan tanggal slot\n"
       "               (mis. dimuat ulang diam-diam / ter-logout lalu login ulang). Bila ya dan tanggal sudah dibuka -> pra_pilih_tanggal(). Jadi sesudah crash/auto-restart/logout/muat ulang, tanggal diisi dulu;\n"
       "               jam & observer tetap diisi di langkah eksekusi seperti biasa (observer_selected=False sesudah muat ulang). Halaman login tidak memicu klik (tanggal_di_web = None).\n"
       "               (3) Tabel aws_data (PK tanggal_utc+jam, di synop.db; dibuat otomatis): arah_angin, kec_angin, qff, qfe, bola_kering, bola_basah, t_maks, t_min, hujan_mm (REAL, NULL bila kosong/nonaktif; t_maks\n"
       "               hanya terisi 12 UTC, t_min 00 UTC, hujan tiap 3 jam) + dicatat. ID kolom DIPASTIKAN dari HTML asli (wind_dir_deg_dd, wind_speed_ff, input_qff, input_qfe, temp_drybulb_c_tttttt,\n"
       "               temp_wetbulb_c, temp_max_c_txtxtx, temp_min_c_tntntn, rainfall_last_mm). catat_data_aws(driver, db, slot) dipanggil sebelum isi_data (nilai asli AWS, belum tertimpa override hujan);\n"
       "               menunggu maks 5 dtk sampai bola kering terisi. Galat HANYA dicetak, tak pernah menggagalkan pengisian. Retry baris = baris ditimpa.\n"
       "               Tes: tests/test_rev45.py (offline, fungsi dicuplik dari V7SATU.py). BELUM teruji di Chrome asli. Uji: log 'Tanggal ... belum dibuka' saat menunggu slot 00 UTC, lalu 'Memilih tanggal'\n"
       "               sekitar 23:30 UTC; lalu sqlite3 data/synop.db \"select * from aws_data\". Berikutnya: build_exe.bat ulang.\n")

FUNGSI_AWS = r'''_ID_AWS = {"arah_angin": "wind_dir_deg_dd", "kec_angin": "wind_speed_ff", "qff": "input_qff", "qfe": "input_qfe", "bola_kering": "temp_drybulb_c_tttttt",
           "bola_basah": "temp_wetbulb_c", "t_maks": "temp_max_c_txtxtx", "t_min": "temp_min_c_tntntn", "hujan_mm": "rainfall_last_mm"}
_JS_AWS = "var o={};for(var k in arguments[0]){var e=document.getElementById(arguments[0][k]);o[k]=e?(e.value||'').trim():'';}return o;"


def catat_data_aws(drv, db, slot):
    """[rev 45] Simpan nilai yang diisi Fill AWS Digi ke tabel aws_data (satu baris per slot). Hanya membaca DOM; tak pernah melempar galat."""
    try:
        if not slot or not slot[0]:
            return
        v = drv.execute_script(_JS_AWS, _ID_AWS)
        akhir = time.time() + 5
        while not v.get("bola_kering") and time.time() < akhir:   # nilai AWS bisa belum tiba sesaat setelah tombol Fill
            time.sleep(0.5)
            v = drv.execute_script(_JS_AWS, _ID_AWS)
        num = {}
        for k in _ID_AWS:
            try:
                num[k] = float(str(v.get(k, "")).replace(",", "."))
            except ValueError:
                num[k] = None   # kosong / kolom nonaktif pada jam ini
        db.conn.execute("CREATE TABLE IF NOT EXISTS aws_data (tanggal_utc TEXT NOT NULL, jam TEXT NOT NULL, arah_angin REAL, kec_angin REAL, qff REAL, qfe REAL, "
                        "bola_kering REAL, bola_basah REAL, t_maks REAL, t_min REAL, hujan_mm REAL, dicatat TEXT, PRIMARY KEY (tanggal_utc, jam))")
        db.conn.execute("INSERT OR REPLACE INTO aws_data VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (slot[0], slot[1], *[num[k] for k in _ID_AWS], datetime.now().isoformat(timespec="seconds")))
        db.conn.commit()
        print(f"🗃️ Data AWS dicatat ke DB ({sum(x is not None for x in num.values())} dari {len(num)} nilai terbaca)")
    except Exception as e:
        print(f"⚠️ Data AWS gagal dicatat (diabaikan): {type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}")


'''

FUNGSI_TGL = r'''def tanggal_sudah_dibuka(tanggal, sekarang_utc=None):
    """[rev 45] Web BMKG Satu baru membuka tanggal D sekitar 23:30 UTC pada D-1. True bila waktu UTC >= D 00:00 - session.tanggal_buka_menit_sebelum (default 30)."""
    try:
        menit = float((CFG.get("session", {}) or {}).get("tanggal_buka_menit_sebelum", 30))
        buka = datetime.strptime(tanggal, "%Y-%m-%d").replace(tzinfo=timezone.utc) - timedelta(minutes=menit)
    except Exception:
        return True   # format tak dikenali: jangan menahan; langkah eksekusi punya cadangan
    return (sekarang_utc or datetime.now(timezone.utc)) >= buka


def tanggal_perlu_dipilih(tanggal, aktif):
    """[rev 45] Selama menunggu: True bila tanggal slot sudah dibuka di web tetapi belum terpilih / tampilan web bukan tanggal itu (muat ulang diam-diam, logout-login)."""
    if not tanggal or not tanggal_sudah_dibuka(tanggal):
        return False
    return aktif != tanggal or tanggal_di_web(driver) not in (None, tanggal)


'''

# (anchor lama, pengganti)
GANTI = [
    ("def pra_pilih_tanggal(tanggal, aktif):", FUNGSI_TGL + "def pra_pilih_tanggal(tanggal, aktif):"),
    ("    if not tanggal:\n        return aktif\n    try:\n        if tanggal_di_web(driver) == tanggal or memilih_tanggal(driver, tanggal) is True:\n",
     "    if not tanggal:\n        return aktif\n"
     "    if not tanggal_sudah_dibuka(tanggal):   # [rev 45] mis. slot 00 UTC tanggal baru: web baru membuka ~23:30 UTC\n"
     "        print(f\"⏳ Tanggal {tanggal} belum dibuka di web (dibuka sekitar 30 menit sebelum 00:00 UTC); dipilih nanti\")\n"
     "        return None\n"
     "    try:\n        if tanggal_di_web(driver) == tanggal or memilih_tanggal(driver, tanggal) is True:\n"),
    ("            tick_sesi = 0.0\n            tanggal_aktif = pra_pilih_tanggal(slot0[0], tanggal_aktif)   # [rev 40] tanggal dipilih di awal tunggu\n",
     "            tick_sesi = 0.0\n            tanggal_aktif = pra_pilih_tanggal(slot0[0], tanggal_aktif)   # [rev 40] tanggal dipilih di awal tunggu\n"
     "            tick_tgl = time.time()   # [rev 45]\n"),
    ("                if not sesi_dicek and waktu_tunggu <= pra_cek:\n                    sesi_dicek = True\n",
     "                if time.time() - tick_tgl >= 20:   # [rev 45] tanggal baru dibuka web / halaman dimuat ulang diam-diam: pastikan tanggal terpilih\n"
     "                    tick_tgl = time.time()\n"
     "                    if tanggal_perlu_dipilih(slot0[0], tanggal_aktif):\n"
     "                        tanggal_aktif = pra_pilih_tanggal(slot0[0], None)\n\n"
     "                if not sesi_dicek and waktu_tunggu <= pra_cek:\n                    sesi_dicek = True\n"),
    ("def baca_sandi(driver):", FUNGSI_AWS + "def baca_sandi(driver):"),
    ("                    _t_isi = time.time()\n                    if not isi_data(driver, row, plan=rr.plan):\n",
     "                    catat_data_aws(driver, db, slot)   # [rev 45] nilai asli Fill AWS Digi, sebelum bot mengisi/menimpa apa pun\n"
     "                    _t_isi = time.time()\n                    if not isi_data(driver, row, plan=rr.plan):\n"),
]

TES = r'''# -*- coding: utf-8 -*-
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
'''


def terapkan(s):
    """Teks baru, atau None bila sudah terpasang. ValueError bila teks tak dikenali (berkas tidak disentuh)."""
    if MARK in s:
        return None
    for lama, _ in GANTI:
        if s.count(lama) != 1:
            raise ValueError(lama.strip()[:50])
    for lama, baru in GANTI:
        s = s.replace(lama, baru)
    return s


def baca(p):
    b = p.read_bytes().decode("utf-8"); return b.replace("\r\n", "\n"), ("\r\n" if "\r\n" in b else "\n")


def tulis(p, s, nl): p.write_bytes(s.replace("\n", nl).encode("utf-8"))


if __name__ == "__main__":
    gagal = 0
    p = Path(TARGET)
    if not p.exists():
        print("TIDAK ADA  ", TARGET, "- jalankan dari folder proyek"); gagal += 1
    else:
        s, nl = baca(p)
        try:
            baru = terapkan(s)
        except ValueError as e:
            print("GAGAL      ", TARGET, "- teks tidak dikenali (%s; rev 44 sudah terpasang?); berkas TIDAK diubah" % e); gagal += 1; baru = None
        if baru is None and not gagal:
            print("sudah      ", TARGET)
        elif baru is not None:
            bak = p.with_name(p.name + ".rev45.bak")
            if not bak.exists():
                shutil.copy2(p, bak)
            tulis(p, baru, nl); print("DIPASANG   ", TARGET, "- cadangan:", bak.name)
    T = Path("tests/test_rev45.py")
    if not gagal:
        if T.exists():
            print("sudah       tests/test_rev45.py")
        elif T.parent.exists():
            tulis(T, TES, "\n"); print("DIPASANG    tests/test_rev45.py")
    H = Path("docs/SYNOP_UPGRADE_HANDOFF.txt")
    if H.exists() and not gagal:
        s, nl = baca(H)
        if "Rev 45" in s:
            print("sudah       handoff")
        else:
            k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
            s = (s[:k].rstrip("\n") + "\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n" + CAT
            s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>45", s, count=1)
            tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat (V7SATU ada di SynopWorker.exe), lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
