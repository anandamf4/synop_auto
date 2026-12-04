# -*- coding: utf-8 -*-
"""Rev 46: menu LAPORAN - Tabel Cuaca & Tabel Pengamatan Taman Alat otomatis dari DB (pratinjau + unduh PDF per rentang tanggal) + kirim Tabel Cuaca ke Telegram per dinas.
Jalankan dari folder proyek:   python terapkan_rev46.py        (aman diulang, tahan CRLF)
Berkas BARU: core/laporan.py, web/laporan.html, web/static/bmkg_logo.png, web/static/bmkg_teks.png, tests/test_laporan.py (cadangan .rev46.bak bila sudah ada & berbeda).
Berkas DIUBAH: app.py (import + rute), web/base.html (navbar) + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt. Cadangan: <berkas>.rev46.bak (dibuat sekali). Semua anchor diperiksa dulu; bila ada yang tak dikenal TIDAK ada berkas diubah.
Prasyarat: rev 44 terpasang. Agar kolom BK/BB/angin/hujan terisi, pasang juga rev 45 (pencatatan aws_data); tanpa itu laporan tetap jalan tetapi kolom tersebut kosong.
PERHATIAN: app.py, core/ dan web/ dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa)."""
import base64
import re
import shutil
from pathlib import Path

CAT = ("  [2026-12-03] Rev 46 - LAPORAN: Tabel Cuaca & Tabel Pengamatan Taman Alat dibuat otomatis dari DB, pratinjau + unduh PDF per rentang tanggal, kirim Tabel Cuaca ke Telegram per dinas.\n               FILE BARU: core/laporan.py (data+aturan+penggambar), web/laporan.html, web/static/bmkg_logo.png + bmkg_teks.png (diekstrak dari PDF contoh), tests/test_laporan.py.\n               DIUBAH: app.py (import + rute), web/base.html (navbar: Dashboard | LAPORAN | Riwayat). config.yaml TIDAK perlu diubah (kop surat opsional: laporan.instansi / laporan.stasiun / laporan.judul).\n               HALAMAN /laporan: (1) Pratinjau & unduh: Dari/Sampai (date picker) + preset Bulan ini / Bulan lalu / Hari ini; tab Tabel Cuaca | Taman Alat; pager hari; unduh PDF cuaca, PDF alat, atau ZIP keduanya\n               (1 halaman/hari, maks 93 hari). (2) Kirim ke Telegram: pilih tanggal (WIB) + 4 tombol dinas -> gambar tabel dipotong dari kop sampai jam: Malam 2 (18-00 UTC) 07 WIB, Pagi (01-06) 13 WIB,\n               Siang (07-12) 19 WIB, Malam 1 (13-17) 24 WIB (seluruh tabel). Ada konfirmasi sebelum kirim (+peringatan bila ada jam kosong); caption memuat dinas/tanggal/jam; dikirim lewat bot & grup notifikasi\n               yang sama (Notifier, TELEGRAM_BOT_TOKEN/CHAT_ID); tiap kiriman tercatat di Riwayat (event laporan_telegram). Rute: /laporan, /laporan/gambar/<jenis>/<tgl>.png, /laporan/unduh/<jenis>.pdf,\n               /laporan/unduh.zip, /api/laporan/info, POST /api/laporan/telegram.\n               SUMBER DATA: observasi (visibility, ww, awan, tanah, penguapan, penyinaran, hujan override) + aws_data (rev 45: BK, BB, angin, QFE, Tmax/Tmin, hujan AWS) + send_log.observer.\n               PRASYARAT PENTING: kolom BK/BB/angin/suhu/kelembaban/Tmax/Tmin/hujan hanya terisi untuk jam yang SUDAH tercatat di aws_data (mulai rev 45 dipasang). Data lama (mis. impor Excel) -> kolom itu kosong.\n               TABEL CUACA: hari WIB D = jam 01.00-24.00 WIB = 18 UTC (D-1) s.d. 17 UTC (D). Jarak = visibility km x 1000. Cuaca dari kode ww (95-99/91-94 Hujan+Petir; 17/29 Petir; 13 Kilat; 50-59 Gerimis;\n               60/61/80 Hujan Ringan; 62/63/81 Hujan; 64/65/82 Hujan Lebat; 10-12 & 40-49 Kabut; 04/05 Udara Kabur) selain itu dari tutupan awan (0-2 Cerah, 3-4 Cerah Berawan, 5-8 Berawan).\n               Arah = 8 mata angin dari derajat AWS; kec 0 = Calm. Kelembaban dihitung dari BK/BB (psikrometer, QFE bila ada): cocok 6/6 sampel stasiun. UJI BOLAK-BALIK: data dibangun dari tabel asli 01 Juni 2024,\n               hasil 24/24 baris identik (jarak, cuaca, arah, kec, suhu, RH). ASUMSI yang bisa disesuaikan di bagian ATURAN core/laporan.py: ww 10-12 = Kabut dan 04/05 = Udara Kabur (pilihan pengamat\n               stasiun tak bisa dipastikan dari contoh), ww 20-29 (hujan sudah berhenti) dianggap tidak mewakili cuaca saat ini kecuali 29.\n               TAMAN ALAT: hari UTC 00-23. 22 kolom sesuai formulir: visibility (km, seperti tulisan tangan; judul kolom tetap '(Meter)' mengikuti formulir), BK, BB, T-MAX (12 UTC), T-MIN (00 UTC), hujan (tiap 3 jam;\n               pakai hujan override pengamat bila aktif), awan rendah (jenis, dasar, puncak, arah/elevasi, banyaknya), menengah & tinggi (banyaknya/jenis, arah/tinggi), tutupan, penguapan (00 UTC),\n               penyinaran matahari (00 UTC), keadaan tanah, nama obs (inisial). '==' = memang tidak diamati jam itu; kosong = datanya belum ada. KETERBATASAN: kolom 'Dibaca' penguapan (bacaan alat) tidak\n               tersimpan di DB -> dibiarkan kosong untuk ditulis tangan; 'Di Kurang/Tambah' diisi penguapan_mm. Hanya lapisan awan ke-1 yang ditampilkan.\n               GAMBAR/PDF: satu penggambar Pillow untuk pratinjau, PDF, dan Telegram (kop: logo & teks kini di dalam kotaknya). PDF = gambar berpalet + Flate (~90 KB/halaman, tajam); TEKS DI PDF TIDAK BISA\n               DISALIN. Font Arial (Windows) / Liberation / DejaVu. PDF ditulis dengan penulis PDF minimal (tanpa pustaka baru; Pillow sudah ada di requirements).\n               TES: python tests/test_laporan.py (41 pemeriksaan, offline; Telegram dipalsukan). BELUM teruji di Chrome/Windows asli & Telegram asli. Uji manual: buka Laporan -> pratinjau -> unduh PDF; kirim dinas\n               ke grup. Berikutnya: build_exe.bat ulang (app.py, core/ dan web/ ada di paket).\n")

BARU = {
"core/laporan.py": r'''# -*- coding: utf-8 -*-
"""
core/laporan.py - [rev 46] Laporan harian dari data yang sudah ada di synop.db:
  * Tabel Cuaca (kondisi cuaca bandara, per jam WIB, 01.00-24.00)         -> gambar_cuaca()
  * Tabel Pengamatan Taman Alat (per jam UTC, 00-23)                      -> gambar_alat()
Sumber: tabel `observasi` (isian pengamat), `aws_data` (nilai AWS Digi, rev 45), `send_log.observer`.
Gambar digambar dengan Pillow (satu penggambar untuk pratinjau web, PDF, dan Telegram). Tanpa jaringan.

Aturan yang MUNGKIN perlu disesuaikan stasiun ada di bagian "ATURAN" (teks cuaca dari kode ww & tutupan awan).
"""
import datetime as dt
import io
import json
import re
import sqlite3
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.paths import BUNDLE

# ------------------------------------------------------------------ ATURAN (ubah di sini bila perlu)
HARI = ["SENIN", "SELASA", "RABU", "KAMIS", "JUMAT", "SABTU", "MINGGU"]
BULAN = ["JANUARI", "FEBRUARI", "MARET", "APRIL", "MEI", "JUNI", "JULI", "AGUSTUS", "SEPTEMBER", "OKTOBER", "NOVEMBER", "DESEMBER"]
KOP = {"instansi": "BADAN METEOROLOGI, KLIMATOLOGI DAN GEOFISIKA", "stasiun": "STAMET. KLAS I SULTAN THAHA JAMBI",
       "judul": "KONDISI CUACA BANDARA SULTAN THAHA JAMBI"}
# dinas -> (nama, tabel cuaca ditampilkan sampai jam WIB ke-n). Jam 24 = seluruh tabel.
DINAS = {"malam2": ("Dinas Malam 2 (18-00 UTC)", 7), "pagi": ("Dinas Pagi (01-06 UTC)", 13),
         "siang": ("Dinas Siang (07-12 UTC)", 19), "malam1": ("Dinas Malam 1 (13-17 UTC)", 24)}
MATA_ARAH = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
ARAH_ID = ["Utara", "Timur Laut", "Timur", "Tenggara", "Selatan", "Barat Daya", "Barat", "Barat Laut"]
KODE_ARAH_AWAN = {1: "NE", 2: "E", 3: "SE", 4: "S", 5: "SW", 6: "W", 7: "NW", 8: "N", 9: "ALL"}   # kode WMO 0700; 0 = diam/tak ada awan
SERING = "=="          # sel yang memang tidak diamati pada jam itu (seperti tulisan tangan di formulir)
TIDAK_ADA = "\u2014"   # awan tidak ada
JAM_HUJAN = (0, 3, 6, 9, 12, 15, 18, 21)    # curah hujan diisi tiap 3 jam
JAM_TMAX, JAM_TMIN, JAM_HARIAN = 12, 0, 0   # Tmax 12 UTC, Tmin 00 UTC, penguapan & penyinaran 00 UTC


def teks_cuaca(ww, oktas):
    """Teks kondisi cuaca. Kode ww yang menunjukkan fenomena didahulukan; selain itu dari tutupan awan (oktas)."""
    if ww is not None:
        if 91 <= ww <= 99:
            return "Hujan + Petir"
        if ww in (17, 29):
            return "Petir"
        if ww == 13:
            return "Kilat"
        if 50 <= ww <= 59:
            return "Gerimis"
        if ww in (60, 61, 80):
            return "Hujan Ringan"
        if ww in (62, 63, 81, 66, 67, 68, 69) or 70 <= ww <= 79 or 83 <= ww <= 90:
            return "Hujan"
        if ww in (64, 65, 82):
            return "Hujan Lebat"
        if 40 <= ww <= 49 or 10 <= ww <= 12:
            return "Kabut"
        if ww in (4, 5):
            return "Udara Kabur"
    if oktas is None:
        return ""
    return "Cerah" if oktas <= 2 else ("Cerah Berawan" if oktas <= 4 else "Berawan")


# ------------------------------------------------------------------ penguraian nilai
def kode(v):
    """Angka di awal teks opsi ('02 - state of sky', '3 oktas', '1 okta or less') -> int; None bila tak ada."""
    m = re.match(r"\s*(\d+)", str(v if v is not None else ""))
    return int(m.group(1)) if m else None


def angka(v):
    try:
        t = str(v).strip().replace(",", ".")
        return float(t) if t not in ("", "None", "nan") else None
    except (TypeError, ValueError):
        return None


def singkat(v):
    """'6 - stratocumulus (Sc)' -> 'Sc'."""
    m = re.search(r"\(([A-Za-z]{1,3})\)", str(v or ""))
    return m.group(1) if m else ""


def f1(x):
    return "" if x is None else f"{x:.1f}"


def fn(x):
    """Angka ringkas: 5.0 -> '5', 4.5 -> '4.5'."""
    if x is None:
        return ""
    return str(int(x)) if float(x).is_integer() else f"{x:.1f}".rstrip("0").rstrip(".")


def arah_teks(dd, ff):
    if ff is None:
        return ""
    if ff == 0:
        return "Calm"
    return "" if dd is None else ARAH_ID[int(((dd % 360) + 22.5) // 45) % 8]


def rh(bk, bb, p=1008.0):
    """Kelembaban relatif (%) dari bola kering/basah (psikrometer). Cocok dengan tabel contoh stasiun (6 dari 6 sampel)."""
    if bk is None or bb is None:
        return None
    es = lambda t: 6.1078 * 10 ** (7.5 * t / (237.3 + t))
    e = es(bb) - 0.00066 * (1 + 0.00115 * bb) * p * (bk - bb)
    return max(0, min(100, round(100 * e / es(bk))))


def inisial(nama):
    kata = [k for k in re.split(r"\s+", (nama or "").strip()) if k]
    if not kata or kata[0].lower().startswith("import"):
        return ""
    return ("".join(k[0] for k in kata[:3]) if len(kata) > 1 else kata[0][:3]).upper()


def tanggal_teks(d, dengan_hari):
    t = f"{d.day:02d} {BULAN[d.month - 1]} {d.year}"
    return f"{HARI[d.weekday()]} / {t}" if dengan_hari else t


# ------------------------------------------------------------------ data
class Sumber:
    """Membaca slot (tanggal UTC, jam UTC) -> {'obs':{..}, 'aws':{..}|None, 'oleh':str}; None bila belum ada data."""

    def __init__(self, path_db):
        self.path, self.cache = str(path_db), {}

    def _muat(self, tanggal):
        out, con = {}, sqlite3.connect(self.path, timeout=10)
        try:
            for jam, js, oleh in con.execute("SELECT jam, data_json, diubah_oleh FROM observasi WHERE tanggal_utc=?", (tanggal,)):
                out[int(jam[:2])] = {"obs": json.loads(js or "{}"), "aws": None, "oleh": oleh or ""}
            try:    # tabel aws_data baru ada sesudah rev 45 berjalan; tanpa itu kolom AWS dibiarkan kosong
                for r in con.execute("SELECT jam, arah_angin, kec_angin, qff, qfe, bola_kering, bola_basah, t_maks, t_min, hujan_mm "
                                     "FROM aws_data WHERE tanggal_utc=?", (tanggal,)):
                    s = out.setdefault(int(r[0][:2]), {"obs": {}, "aws": None, "oleh": ""})
                    s["aws"] = dict(zip(("dd", "ff", "qff", "qfe", "bk", "bb", "tmax", "tmin", "hujan"), r[1:]))
            except sqlite3.OperationalError:
                pass
            for jam, ob in con.execute("SELECT jam, observer FROM send_log WHERE tanggal_utc=? AND observer IS NOT NULL", (tanggal,)):
                if int(jam[:2]) in out and ob:
                    out[int(jam[:2])]["oleh"] = ob
        finally:
            con.close()
        return out

    def slot(self, tanggal, jam):
        if tanggal not in self.cache:
            self.cache[tanggal] = self._muat(tanggal)
        return self.cache[tanggal].get(jam)


def _slot_wib(tanggal_wib, jam_wib, tz):
    """Jam WIB ke-h (01..24) pada tanggal WIB -> (tanggal UTC 'YYYY-MM-DD', jam UTC)."""
    u = dt.datetime.combine(tanggal_wib, dt.time()) + dt.timedelta(hours=jam_wib - tz)
    return u.strftime("%Y-%m-%d"), u.hour


def baris_cuaca(sumber, tanggal_wib, tz=7):
    """24 baris: [JAM, JARAK PANDANG (m), CUACA, ARAH ANGIN, KEC (knot), SUHU, KELEMBABAN, ada]."""
    out = []
    for h in range(1, 25):
        s = sumber.slot(*_slot_wib(tanggal_wib, h, tz))
        r = [f"{h:02d}.00", "", "", "", "", "", "", bool(s)]
        if s:
            o, a = s["obs"], (s["aws"] or {})
            vis = angka(o.get("visibility"))
            r[1] = "" if vis is None else str(int(round(vis * 1000)))
            r[2] = teks_cuaca(kode(o.get("ww")), kode(o.get("cloud_cover_oktas_m")))
            ff = angka(a.get("ff"))
            r[3], r[4] = arah_teks(angka(a.get("dd")), ff), ("" if ff is None else str(int(round(ff))))
            bk, bb = angka(a.get("bk")), angka(a.get("bb"))
            r[5] = f1(bk)
            h_ = rh(bk, bb, angka(a.get("qfe")) or 1008.0)
            r[6] = "" if h_ is None else str(h_)
        out.append(r)
    return out


def _arah_elev(arah, elev):
    a = KODE_ARAH_AWAN.get(kode(arah) or 0, "")
    m = re.search(r"(\d+)\s*\u00ba", str(elev or ""))
    return "/".join(p for p in (a, m.group(1) if m else "") if p) or TIDAK_ADA


def _arah_tinggi(arah, tinggi):
    return "/".join(p for p in (KODE_ARAH_AWAN.get(kode(arah) or 0, ""), fn(angka(tinggi))) if p) or TIDAK_ADA


def _jumlah_jenis(jumlah, jenis):
    n, j = kode(jumlah), singkat(jenis)
    return f"{n}/{j}" if (n and j) else TIDAK_ADA


def baris_alat(sumber, tanggal_utc):
    """24 baris (jam UTC 00..23) sesuai kolom formulir Tabel Pengamatan Taman Alat (22 kolom) + flag ada."""
    t = tanggal_utc.strftime("%Y-%m-%d")
    out = []
    for h in range(24):
        s = sumber.slot(t, h)
        r = [f"{h:02d}"] + [""] * 21
        r[4] = SERING if h != JAM_TMAX else ""
        r[5] = SERING if h != JAM_TMIN else ""
        r[6] = SERING if h not in JAM_HUJAN else ""
        if h != JAM_HARIAN:
            r[17] = r[18] = r[19] = SERING
        if s:
            o, a = s["obs"], (s["aws"] or {})
            r[1] = fn(angka(o.get("visibility")))
            r[2], r[3] = f1(angka(a.get("bk"))), f1(angka(a.get("bb")))
            if h == JAM_TMAX:
                r[4] = f1(angka(a.get("tmax")))
            if h == JAM_TMIN:
                r[5] = f1(angka(a.get("tmin")))
            if h in JAM_HUJAN:
                hujan = angka(o.get("hujan_override_mm")) if o.get("hujan_override_aktif") is True else angka(a.get("hujan"))
                r[6] = fn(hujan) if hujan is not None else ""
            jenis = singkat(o.get("awan_rendah_jenis"))
            if jenis:
                r[7], r[8] = jenis, fn(angka(o.get("cloud_low_base_1")))
                r[9] = fn(angka(o.get("cloud_low_peak_1"))) or TIDAK_ADA
                r[10] = _arah_elev(o.get("cloud_arah_awan_rendah"), o.get("cloud_elevation_1_angle_ec"))
                n_ = kode(o.get("awan_rendah_jumlah"))
                n_ = kode(o.get("cloud_low_cover_oktas")) if n_ is None else n_
                r[11] = "" if n_ is None else str(n_)
            else:
                r[7:12] = [TIDAK_ADA] * 5
            r[12] = _jumlah_jenis(o.get("awan_menengah_jumlah_1") or o.get("cloud_med_cover_oktas"), o.get("awan_menengah_jenis_1"))
            r[13] = _arah_tinggi(o.get("cloud_arah_menengah_1"), o.get("cloud_med_base_1")) if r[12] != TIDAK_ADA else TIDAK_ADA
            r[14] = _jumlah_jenis(o.get("awan_tinggi_jumlah") or o.get("cloud_high_cover_oktas"), o.get("awan_tinggi_jenis"))
            r[15] = _arah_tinggi(o.get("cloud_arah_tinggi"), o.get("cloud_high_base_1")) if r[14] != TIDAK_ADA else TIDAK_ADA
            ok = kode(o.get("cloud_cover_oktas_m"))
            r[16] = "" if ok is None else str(ok)
            if h == JAM_HARIAN:
                r[18], r[19] = fn(angka(o.get("penguapan_mm"))), fn(angka(o.get("lama_penyinaran_jam")))   # 'Dibaca' (r[17]) = bacaan alat, tidak tersimpan
            tanah = kode(o.get("land_cond"))
            r[20] = "" if tanah is None else str(tanah)
            r[21] = inisial(s["oleh"])
        r.append(bool(s))
        out.append(r)
    return out


# ------------------------------------------------------------------ gambar
_FONT = {False: ["arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"], True: ["arialbd.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"]}


def _font(px, tebal=False):
    for nama in _FONT[tebal]:
        try:
            return ImageFont.truetype(nama, max(6, int(round(px))))
        except OSError:
            continue
    return ImageFont.load_default(max(6, int(round(px))))


class _K:
    """Kanvas berskala: semua ukuran dalam 'unit desain'; k = piksel per unit."""

    def __init__(self, w, h, k):
        self.k = k
        self.im = Image.new("RGB", (int(round(w * k)), int(round(h * k))), "white")
        self.d = ImageDraw.Draw(self.im)

    def kotak(self, x0, y0, x1, y1, isi=None, garis=1.5):
        k = self.k
        self.d.rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], fill=isi, outline="black" if garis else None, width=max(1, int(round(garis * k))))

    def teks(self, cx, cy, s, ukuran, tebal=False, rata="m", warna="black"):
        baris = str(s).split("\n")
        f = _font(ukuran * self.k, tebal)
        lh = ukuran * self.k * 1.2
        y = cy * self.k - lh * (len(baris) - 1) / 2
        for b in baris:
            self.d.text((cx * self.k, y), b, font=f, fill=warna, anchor=rata + "m")
            y += lh


def _aset(nama):
    p = Path(BUNDLE) / "web" / "static" / nama
    return Image.open(p).convert("RGBA") if p.is_file() else None


def _tempel(kv, im, cx, cy, lebar):
    if im is None:
        return
    k = kv.k
    h = int(round(lebar * k * im.height / im.width))
    ims = im.resize((int(round(lebar * k)), h), Image.LANCZOS)
    kv.im.paste(ims, (int(round(cx * k - ims.width / 2)), int(round(cy * k - h / 2))), ims)


def gambar_cuaca(tanggal_wib, baris, kop=None, sampai_jam=24, lebar=1000):
    """Tabel Cuaca: kop (logo di sel kiri), judul, tabel. sampai_jam<24 = dipotong sampai jam WIB itu (untuk Telegram per dinas)."""
    kop = {**KOP, **(kop or {})}
    lbr = [120, 110, 230, 160, 110, 110, 160]
    W, KOPH, HDR, BR = sum(lbr), 140, 66, 34
    n = max(1, min(24, sampai_jam))
    c = _K(W, KOPH + HDR + n * BR, lebar / W)
    x = [0]
    for w in lbr:
        x.append(x[-1] + w)
    c.kotak(0, 0, x[1], KOPH, "#f2f2f2", 2.5)
    _tempel(c, _aset("bmkg_logo.png"), x[1] / 2, 44, 64)
    _tempel(c, _aset("bmkg_teks.png"), x[1] / 2, 108, 84)
    c.kotak(x[1], 0, W, 70, "#0000ff", 2.5)
    c.teks((x[1] + W) / 2, 35, kop["instansi"] + "\n" + kop["stasiun"], 21, True)
    c.kotak(x[1], 70, W, KOPH, "#00ff00", 2.5)
    c.teks((x[1] + W) / 2, 94, kop["judul"], 24, True)
    c.teks((x[1] + W) / 2, 123, "HARI / TANGGAL : " + tanggal_teks(tanggal_wib, True), 17, True)
    judul = ["JAM (WIB)", "JARAK\nPANDANG\n(Meter)", "CUACA", "ARAH ANGIN", "KEC.\nANGIN\n(Knot)", "SUHU\nUDARA\n(\u00b0C)", "KELEMBABAN\nUDARA (%)"]
    for i, t in enumerate(judul):
        c.kotak(x[i], KOPH, x[i + 1], KOPH + HDR, "#b4c6e7", 2)
        c.teks((x[i] + x[i + 1]) / 2, KOPH + HDR / 2, t, 15, True)
    for j, r in enumerate(baris[:n]):
        y0 = KOPH + HDR + j * BR
        for i in range(7):
            c.kotak(x[i], y0, x[i + 1], y0 + BR, "#b4c6e7" if j % 2 else "white", 1)
            c.teks((x[i] + x[i + 1]) / 2, y0 + BR / 2, r[i], 19, True)
    c.kotak(0, KOPH, W, KOPH + HDR + n * BR, None, 3)
    return c.im


# kolom Tabel Taman Alat: (judul grup | None, [(judul kolom, lebar)]) ; grup None = kolom menyatu setinggi 2 baris header
_ALAT = [(None, [("JAM\n(UTC)", 46)]), (None, [("VISIBILITY\n(Meter)", 78)]),
         ("SUHU / TEMP  (\u00b0C)", [("BK", 62), ("BB", 62), ("T-MAX", 62), ("T-MIN", 62)]), (None, [("HUJAN\n(mm)", 66)]),
         ("AWAN RENDAH (CL)", [("Jenis", 70), ("Tinggi\nDasar", 74), ("Tinggi\nPuncak", 74), ("Arah /\nelevasi", 84), ("Banyak\nnya", 66)]),
         ("AWAN MENENGAH (CM)", [("Banyaknya /\nJenis", 104), ("Arah /\nTinggi", 112)]),
         ("AWAN TINGGI (CH)", [("Banyaknya /\nJenis", 104), ("Arah /\nTinggi", 112)]),
         (None, [("BAGIAN\nLANGIT\nTERTUTUP\nAWAN", 84)]), ("PENGUAPAN", [("Dibaca", 66), ("Di Kurang/\nTambah", 82)]),
         (None, [("MATA-\nHARI", 62)]), (None, [("KEADA\nAN\nTANAH", 62)]), (None, [("NAMA OBS", 84)])]


def gambar_alat(tanggal_utc, baris, lebar=1500):
    lbr = [w for _, kol in _ALAT for _, w in kol]
    W, TOP, G, S, BR = sum(lbr), 64, 34, 62, 38
    c = _K(W, TOP + G + S + 24 * BR, lebar / W)
    c.teks(W / 2, 16, "TABEL PENGAMATAN TAMAN ALAT", 20, True)
    c.teks(4, 46, "TANGGAL :   " + tanggal_teks(tanggal_utc, False), 17, True, "l")
    x = [0]
    for w in lbr:
        x.append(x[-1] + w)
    i = 0
    for grup, kol in _ALAT:
        if grup is None:
            c.kotak(x[i], TOP, x[i + 1], TOP + G + S, "#f8cbad", 2)
            c.teks((x[i] + x[i + 1]) / 2, TOP + (G + S) / 2, kol[0][0], 13, True)
            i += 1
            continue
        c.kotak(x[i], TOP, x[i + len(kol)], TOP + G, "#f8cbad", 2)
        c.teks((x[i] + x[i + len(kol)]) / 2, TOP + G / 2, grup, 13, True)
        for nama, _ in kol:
            c.kotak(x[i], TOP + G, x[i + 1], TOP + G + S, "#f8cbad", 2)
            c.teks((x[i] + x[i + 1]) / 2, TOP + G + S / 2, nama, 13, True)
            i += 1
    for j, r in enumerate(baris):
        y0 = TOP + G + S + j * BR
        for i in range(22):
            c.kotak(x[i], y0, x[i + 1], y0 + BR, "white", 1)
            c.teks((x[i] + x[i + 1]) / 2, y0 + BR / 2, r[i], 17 if len(r[i]) < 9 else 14, i == 0)
    c.kotak(0, TOP, W, TOP + G + S + 24 * BR, None, 3)
    return c.im


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def pdf(gambar, landscape, dpi=200):
    """PDF A4, satu halaman per gambar (tabel di atas, tengah). Gambar berpalet 64 warna + Flate: tajam & kecil (~100 KB/halaman).
    Penulis PDF minimal (tanpa pustaka tambahan). Teks di dalam PDF berupa gambar (tidak bisa disalin)."""
    import zlib
    pw, ph = (2339, 1654) if landscape else (1654, 2339)
    W, H = round(pw * 72 / dpi, 2), round(ph * 72 / dpi, 2)
    n = len(gambar)
    obj = [b"<< /Type /Catalog /Pages 2 0 R >>", ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{3 + 3 * i} 0 R" for i in range(n)), n)).encode()]
    for i, im in enumerate(gambar):
        hal = Image.new("RGB", (pw, ph), "white")
        hal.paste(im, ((pw - im.width) // 2, 90))
        q = hal.convert("P", palette=Image.ADAPTIVE, colors=64)
        pal = (q.getpalette()[:192] + [0] * 192)[:192]
        data = zlib.compress(q.tobytes(), 9)
        isi = f"q {W} 0 0 {H} 0 0 cm /Im0 Do Q".encode()
        obj.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /XObject << /Im0 {5 + 3 * i} 0 R >> >> /Contents {4 + 3 * i} 0 R >>".encode())
        obj.append(b"<< /Length %d >>\nstream\n" % len(isi) + isi + b"\nendstream")
        obj.append((f"<< /Type /XObject /Subtype /Image /Width {pw} /Height {ph} /ColorSpace [/Indexed /DeviceRGB 63 <{bytes(pal).hex()}>] "
                    f"/BitsPerComponent 8 /Filter /FlateDecode /Length {len(data)} >>\nstream\n").encode() + data + b"\nendstream")
    out, pos = bytearray(b"%PDF-1.4\n"), []
    for k, o in enumerate(obj, 1):
        pos.append(len(out))
        out += f"{k} 0 obj\n".encode() + o + b"\nendobj\n"
    xr = len(out)
    out += f"xref\n0 {len(obj) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{x:010d} 00000 n \n".encode() for x in pos)
    out += f"trailer\n<< /Size {len(obj) + 1} /Root 1 0 R >>\nstartxref\n{xr}\n%%EOF\n".encode()
    return bytes(out)


def lebar_pdf(landscape):
    return 2159 if landscape else 1434      # lebar tabel di halaman A4 (200 dpi) dengan margin ~ 0,5 inci
''',
"web/laporan.html": r'''{% extends "base.html" %}{% block judul %}Laporan{% endblock %}
{% block navlaporan %}aria-current="page"{% endblock %}
{% block kepala %}
<style>
.filter{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;align-items:end}
.filter label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--redup);font-weight:500}
.baris-aksi{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;align-items:center}
.tab{display:flex;gap:6px;margin:16px 0 10px;flex-wrap:wrap}
.tab button[aria-pressed=true]{background:var(--biru);border-color:var(--biru);color:#fff}
:root[data-tema=dark] .tab button[aria-pressed=true]{color:#06101c}
.pager{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
.pager .tgl{font-weight:600;min-width:220px;text-align:center}
.pager .info{color:var(--redup);font-size:13px}
.kertas{overflow:auto;border:1px solid var(--garis);border-radius:var(--r-s);background:#fff;padding:8px;text-align:center}
.kertas img{max-width:100%;height:auto}
.dinas{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-top:12px}
.dinas button{flex-direction:column;align-items:flex-start;text-align:left;gap:2px;min-height:62px}
.dinas small{font-weight:400;color:var(--redup)}
.catatan{color:var(--redup);font-size:13px;margin:8px 0 0}
</style>
{% endblock %}
{% block isi %}
<h1>Laporan</h1>

<section class="kartu" aria-labelledby="h-unduh">
 <h2 id="h-unduh">Pratinjau &amp; unduh</h2>
 <div class="filter">
  <label>Dari tanggal<input type="date" id="dari" value="{{ awal_bulan }}"></label>
  <label>Sampai tanggal<input type="date" id="sampai" value="{{ hari_ini }}"></label>
 </div>
 <div class="baris-aksi">
  <button type="button" id="p-bulan"><svg class="i"><use href="#i-cal"/></svg>Bulan ini</button>
  <button type="button" id="p-lalu"><svg class="i"><use href="#i-cal"/></svg>Bulan lalu</button>
  <button type="button" id="p-hari"><svg class="i"><use href="#i-cal"/></svg>Hari ini</button>
 </div>
 <div class="tab" role="group" aria-label="Pilih tabel">
  <button type="button" data-j="cuaca" aria-pressed="true">Tabel Cuaca</button>
  <button type="button" data-j="alat" aria-pressed="false">Taman Alat</button>
 </div>
 <div class="pager">
  <button type="button" id="mundur" aria-label="Hari sebelumnya"><svg class="i"><use href="#i-left"/></svg></button>
  <span class="tgl" id="tgl" aria-live="polite"></span>
  <button type="button" id="maju" aria-label="Hari berikutnya"><svg class="i"><use href="#i-right"/></svg></button>
  <span class="info" id="info"></span>
 </div>
 <div class="kertas"><img id="gb" alt="Pratinjau tabel"></div>
 <div class="baris-aksi">
  <a class="tombol utama" id="u-cuaca" href="#"><svg class="i"><use href="#i-down"/></svg>Tabel Cuaca (PDF)</a>
  <a class="tombol utama" id="u-alat" href="#"><svg class="i"><use href="#i-down"/></svg>Taman Alat (PDF)</a>
  <a class="tombol" id="u-zip" href="#"><svg class="i"><use href="#i-down"/></svg>Keduanya (ZIP)</a>
 </div>
 <p class="catatan">Satu halaman per hari. Tabel Cuaca memakai hari WIB (01.00–24.00 WIB), Taman Alat memakai hari UTC (00–23 UTC). Kolom yang datanya belum tercatat dibiarkan kosong.</p>
</section>

<section class="kartu" aria-labelledby="h-tg">
 <h2 id="h-tg">Kirim Tabel Cuaca ke Telegram</h2>
 <div class="filter"><label>Tanggal tabel (WIB)<input type="date" id="tg-tgl" value="{{ hari_ini }}"></label></div>
 <div class="dinas">
 {% for kunci, nama, jam in dinas %}
  <button type="button" class="kirim" data-d="{{ kunci }}" data-n="{{ nama }}" data-j="{{ jam }}"><svg class="i"><use href="#i-send"/></svg><span>{{ nama }}</span><small>tabel dari kop sampai jam {{ '%02d' % jam }}.00 WIB</small></button>
 {% endfor %}
 </div>
 <p class="catatan">Gambar dikirim ke grup Telegram notifikasi SYNOP (bot yang sama dengan notifikasi error). Setiap kiriman tercatat di Riwayat.</p>
</section>
<script>
const HARI_INI="{{ hari_ini }}";
const tambah=(s,n)=>{const d=new Date(s+"T00:00:00Z");d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const awalBulan=s=>s.slice(0,8)+"01";
const akhirBulan=s=>tambah(tambah(awalBulan(s),32).slice(0,8)+"01",-1);
let jenis="cuaca",tgl="{{ hari_ini }}",nomor=0;
const fmt=s=>new Date(s+"T00:00:00Z").toLocaleDateString("id-ID",{weekday:"long",day:"numeric",month:"long",year:"numeric",timeZone:"UTC"});
function rentang(){let a=$("#dari").value,b=$("#sampai").value;if(a&&b&&a>b)[a,b]=[b,a];return [a,b]}
function sinkron(){
 const [a,b]=rentang();if(!a||!b)return;
 if(tgl<a||tgl>b)tgl=b;
 $("#tgl").textContent=fmt(tgl);$("#mundur").disabled=tgl<=a;$("#maju").disabled=tgl>=b;
 const q=`dari=${a}&sampai=${b}`;
 $("#u-cuaca").href=`/laporan/unduh/cuaca.pdf?${q}`;$("#u-alat").href=`/laporan/unduh/alat.pdf?${q}`;$("#u-zip").href=`/laporan/unduh.zip?${q}`;
 const my=++nomor;
 $("#gb").src=`/laporan/gambar/${jenis}/${tgl}.png?lebar=${Math.min(1600,Math.round(innerWidth*1.2))}`;
 $("#info").textContent="memuat…";
 fetch(`/api/laporan/info?tanggal=${tgl}`).then(r=>r.json()).then(j=>{if(my!==nomor)return;
  const c=j.cuaca.filter(Boolean).length,t=j.alat.filter(Boolean).length;
  $("#info").textContent=`terisi: Tabel Cuaca ${c}/24 jam · Taman Alat ${t}/24 jam`}).catch(()=>{$("#info").textContent=""});
}
$$(".tab button").forEach(b=>b.onclick=()=>{jenis=b.dataset.j;$$(".tab button").forEach(x=>x.setAttribute("aria-pressed",x===b));sinkron()});
$("#mundur").onclick=()=>{tgl=tambah(tgl,-1);sinkron()};$("#maju").onclick=()=>{tgl=tambah(tgl,1);sinkron()};
$("#dari").onchange=$("#sampai").onchange=sinkron;
$("#p-bulan").onclick=()=>{$("#dari").value=awalBulan(HARI_INI);$("#sampai").value=HARI_INI;sinkron()};
$("#p-lalu").onclick=()=>{const u=tambah(awalBulan(HARI_INI),-1);$("#dari").value=awalBulan(u);$("#sampai").value=akhirBulan(u);sinkron()};
$("#p-hari").onclick=()=>{$("#dari").value=$("#sampai").value=HARI_INI;sinkron()};
$("#gb").onerror=()=>toast("Gambar gagal dibuat. Coba muat ulang halaman.","err");

$$("button.kirim").forEach(b=>b.onclick=async()=>{
 const d=$("#tg-tgl").value,n=+b.dataset.j;if(!d){toast("Pilih tanggal dulu.","err");return}
 let kosong=0;
 try{const j=await (await fetch(`/api/laporan/info?tanggal=${d}`)).json();kosong=j.cuaca.slice(0,n).filter(x=>!x).length}catch(e){}
 if(!confirm(`Kirim Tabel Cuaca ${b.dataset.n}\n${fmt(d)} (sampai jam ${String(n).padStart(2,"0")}.00 WIB) ke grup Telegram?`+(kosong?`\n\nPERHATIAN: ${kosong} jam belum ada datanya.`:"")))return;
 b.disabled=true;
 try{
  const r=await fetch("/api/laporan/telegram",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({tanggal:d,dinas:b.dataset.d})});
  const j=await r.json();
  toast(r.ok?`Terkirim ke Telegram: ${b.dataset.n}`:(j.error||"Gagal mengirim ke Telegram"),r.ok?"ok":"err");
 }catch(e){toast("Gagal mengirim: "+e.message,"err")}
 b.disabled=false;
});
sinkron();
</script>
{% endblock %}
''',
"tests/test_laporan.py": r'''# -*- coding: utf-8 -*-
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
    check("unduh ZIP berisi 2 PDF", z.status_code == 200 and sorted(zipfile.ZipFile(io.BytesIO(z.data)).namelist()) == ["tabel_alat_2024-06-01_2024-06-01.pdf", "tabel_cuaca_2024-06-01_2024-06-01.pdf"])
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
''',
}

BIN = {
"web/static/bmkg_logo.png": """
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
SUVORK5CYII=
""",
"web/static/bmkg_teks.png": """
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
SUVORK5CYII=
""",
}

ROUTES = r'''    # ------------------------------------------------------------------ [rev 46] Laporan: Tabel Cuaca & Taman Alat
    def _tgl(teks):
        try:
            return dt.date.fromisoformat((teks or "").strip())
        except ValueError:
            abort(400)

    def _hari_wib():
        return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=V.tz)).date()

    def _kop():
        k = cfg.get("laporan", {}) or {}
        return {n: k[n] for n in ("instansi", "stasiun", "judul") if k.get(n)}

    def _gambar(jenis, d, sumber, lebar, sampai=24):
        if jenis == "cuaca":
            return LAP.gambar_cuaca(d, LAP.baris_cuaca(sumber, d, V.tz), _kop(), sampai, lebar)
        if jenis == "alat":
            return LAP.gambar_alat(d, LAP.baris_alat(sumber, d), lebar)
        abort(404)

    def _rentang():
        a, b = _tgl(request.args.get("dari")), _tgl(request.args.get("sampai"))
        if a > b:
            a, b = b, a
        if (b - a).days > 92:
            abort(400, "Rentang maksimal 93 hari")
        return [a + dt.timedelta(days=i) for i in range((b - a).days + 1)], a, b

    def _pdf_jenis(jenis, hari):
        sumber, land = LAP.Sumber(path_db), jenis == "alat"
        return LAP.pdf([_gambar(jenis, d, sumber, LAP.lebar_pdf(land)) for d in hari], land)

    @app.route("/laporan")
    def laporan():
        h = _hari_wib()
        return render_template("laporan.html", stasiun=nama_stasiun, hari_ini=h.isoformat(), awal_bulan=h.replace(day=1).isoformat(),
                               dinas=[(k, n, j) for k, (n, j) in LAP.DINAS.items()])

    @app.route("/laporan/gambar/<jenis>/<tanggal>.png")
    def laporan_gambar(jenis, tanggal):
        try:
            lebar = min(2400, max(400, int(request.args.get("lebar", 1000))))
        except ValueError:
            lebar = 1000
        r = Response(LAP.png(_gambar(jenis, _tgl(tanggal), LAP.Sumber(path_db), lebar)), mimetype="image/png")
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.route("/laporan/unduh/<jenis>.pdf")
    def laporan_unduh(jenis):
        if jenis not in ("cuaca", "alat"):
            abort(404)
        hari, a, b = _rentang()
        r = Response(_pdf_jenis(jenis, hari), mimetype="application/pdf")
        r.headers["Content-Disposition"] = f'attachment; filename="tabel_{jenis}_{a.isoformat()}_{b.isoformat()}.pdf"'
        return r

    @app.route("/laporan/unduh.zip")
    def laporan_unduh_zip():
        import zipfile
        hari, a, b = _rentang()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            for jenis in ("cuaca", "alat"):
                z.writestr(f"tabel_{jenis}_{a.isoformat()}_{b.isoformat()}.pdf", _pdf_jenis(jenis, hari))
        r = Response(buf.getvalue(), mimetype="application/zip")
        r.headers["Content-Disposition"] = f'attachment; filename="laporan_{a.isoformat()}_{b.isoformat()}.zip"'
        return r

    @app.route("/api/laporan/info")
    def api_laporan_info():
        d, sumber = _tgl(request.args.get("tanggal")), LAP.Sumber(path_db)
        return jsonify(cuaca=[r[7] for r in LAP.baris_cuaca(sumber, d, V.tz)], alat=[r[22] for r in LAP.baris_alat(sumber, d)])

    @app.route("/api/laporan/telegram", methods=["POST"])
    def api_laporan_telegram():
        import tempfile
        from core.notify import Notifier
        b = request.get_json(silent=True) or {}
        d, kunci = _tgl(b.get("tanggal")), b.get("dinas")
        if kunci not in LAP.DINAS:
            return jsonify({"error": "Dinas tidak dikenal"}), 400
        nama, jam = LAP.DINAS[kunci]
        n = Notifier.from_config(cfg)
        if not n.aktif:
            return jsonify({"error": "Telegram belum diatur (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID di .env dan notify.enabled di config)"}), 400
        baris = LAP.baris_cuaca(LAP.Sumber(path_db), d, V.tz)
        kosong = sum(1 for r in baris[:jam] if not r[7])
        cap = f"Tabel Cuaca - {nama}\n{LAP.tanggal_teks(d, True)}\nsampai jam {jam:02d}.00 WIB" + (f"\n\u26a0\ufe0f {kosong} jam belum ada data" if kosong else "")
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        try:
            tmp.write(LAP.png(LAP.gambar_cuaca(d, baris, _kop(), jam, 1100)))
            tmp.close()
            ok = n._coba("sendPhoto", {"chat_id": n.chat_id, "caption": cap}, file_field=("photo", tmp.name))
        finally:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass
        catat(d.isoformat(), "", "laporan_telegram", f"{nama} s.d. {jam:02d}.00 WIB: {'terkirim' if ok else 'GAGAL'}" + (f" ({kosong} jam kosong)" if kosong else ""))
        return (jsonify(ok=True, kosong=kosong), 200) if ok else (jsonify({"error": "Gagal mengirim ke Telegram (lihat log)"}), 502)

'''

IMPOR_LAMA = "from core.formschema import"
IMPOR_BARU = "from core import laporan as LAP  # noqa: E402  [rev 46]\nfrom core.formschema import"
RUTE_JANGKAR = '    @app.route("/riwayat")\n'
NAV_LAMA = '>Dashboard</a><a href="/riwayat"'
NAV_BARU = '>Dashboard</a><a href="/laporan" {% block navlaporan %}{% endblock %}>Laporan</a><a href="/riwayat"'


def terapkan_app(s):
    """None bila sudah terpasang; ValueError bila anchor tak dikenal."""
    if "from core import laporan as LAP" in s:
        return None
    for lama in (IMPOR_LAMA, RUTE_JANGKAR):
        if s.count(lama) != 1:
            raise ValueError(lama.strip()[:50])
    return s.replace(IMPOR_LAMA, IMPOR_BARU, 1).replace(RUTE_JANGKAR, ROUTES + RUTE_JANGKAR, 1)


def terapkan_nav(s):
    if 'href="/laporan"' in s:
        return None
    if s.count(NAV_LAMA) != 1:
        raise ValueError(NAV_LAMA[:50])
    return s.replace(NAV_LAMA, NAV_BARU)


def baca(p):
    b = p.read_bytes().decode("utf-8")
    return b.replace("\r\n", "\n"), ("\r\n" if "\r\n" in b else "\n")


def tulis(p, s, nl):
    p.write_bytes(s.replace("\n", nl).encode("utf-8"))


def cadangan(p):
    bak = p.with_name(p.name + ".rev46.bak")
    if p.exists() and not bak.exists():
        shutil.copy2(p, bak)


if __name__ == "__main__":
    ubah = {}
    for nama, fn in (("app.py", terapkan_app), ("web/base.html", terapkan_nav)):
        p = Path(nama)
        if not p.exists():
            print("TIDAK ADA  ", nama, "- jalankan dari folder proyek"); raise SystemExit(1)
        s, nl = baca(p)
        try:
            baru = fn(s)
        except ValueError as e:
            print("GAGAL      ", nama, "- teks tidak dikenali (%s; rev 44 terpasang?); TIDAK ADA berkas diubah" % e); raise SystemExit(1)
        ubah[nama] = (p, baru, nl)
    for nama, (p, baru, nl) in ubah.items():
        if baru is None:
            print("sudah      ", nama)
        else:
            cadangan(p); tulis(p, baru, nl); print("DIPASANG   ", nama)
    for nama, isi in BARU.items():
        p = Path(nama)
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists() and baca(p)[0] == isi:
            print("sudah      ", nama)
        else:
            cadangan(p); tulis(p, isi, "\n"); print("DIPASANG   ", nama)
    for nama, b64 in BIN.items():
        p = Path(nama)
        p.parent.mkdir(parents=True, exist_ok=True)
        data = base64.b64decode("".join(b64.split()))
        if p.exists() and p.read_bytes() == data:
            print("sudah      ", nama)
        else:
            cadangan(p); p.write_bytes(data); print("DIPASANG   ", nama)
    H = Path("docs/SYNOP_UPGRADE_HANDOFF.txt")
    if H.exists():
        s, nl = baca(H)
        if "Rev 46" in s:
            print("sudah       handoff")
        else:
            k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
            s = (s[:k].rstrip("\n") + "\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n" + CAT
            s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>46", s, count=1)
            tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan: python tests/test_laporan.py ; lalu build_exe.bat, ganti folder aplikasi tanpa menimpa data/.env")
