# -*- coding: utf-8 -*-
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
KODE_ARAH_AWAN = {0: "Stnr", 1: "NE", 2: "E", 3: "SE", 4: "S", 5: "SW", 6: "W", 7: "NW", 8: "N", 9: "ALL"}   # kode WMO 0700; 0 = diam/tak ada awan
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


# [rev 49] lapisan awan: (kunci jenis, dasar, puncak, arah, elevasi, jumlah per lapisan) per lapisan di form
_LAPIS = {"rendah": [("awan_rendah_jenis", "cloud_low_base_1", "cloud_low_peak_1", "cloud_arah_awan_rendah", "cloud_elevation_1_angle_ec", "awan_rendah_jumlah"),
                     ("awan_rendah_2_jenis", "cloud_low_base_2", "cloud_low_peak_2", "cloud_arah_2", "cloud_elevation_2_angle_ec", "awan_rendah_2_jumlah"),
                     ("awan_rendah_3_jenis", "cloud_low_base_3", None, "cloud_arah_3", None, "awan_rendah_3_jumlah")],
          "menengah": [("awan_menengah_jenis_1", "cloud_med_base_1", None, "cloud_arah_menengah_1", None, "awan_menengah_jumlah_1"),
                       ("awan_menengah_jenis_2", "cloud_med_base_2", None, "cloud_arah_menengah_2", None, "awan_menengah_jumlah_2")],
          "tinggi": [("awan_tinggi_jenis", "cloud_high_base_1", None, "cloud_arah_tinggi", None, "awan_tinggi_jumlah"),
                     ("awan_tinggi_2_jenis", "cloud_high_base_2", None, "cloud_arah_tinggi_2", None, "awan_tinggi_2_jumlah")]}
_TOTAL = {"rendah": "cloud_low_cover_oktas", "menengah": "cloud_med_cover_oktas", "tinggi": "cloud_high_cover_oktas"}


def lapisan(o, tingkat):
    """Daftar lapisan terisi ('jenis' singkatan, 'dasar', 'puncak', 'arah' label|None, 'elev' angka-teks, 'jumlah' okta lapisan) untuk tingkat rendah/menengah/tinggi."""
    out = []
    for kj, kd, kp, ka, ke, kn in _LAPIS[tingkat]:
        j = singkat(o.get(kj))
        if not j:
            continue
        ca = kode(o.get(ka))
        m = re.search(r"(\d+)\s*\u00ba", str(o.get(ke) or "")) if ke else None
        n = kode(o.get(kn))
        out.append({"jenis": j, "dasar": fn(angka(o.get(kd))), "puncak": fn(angka(o.get(kp))) if kp else "", "arah": KODE_ARAH_AWAN.get(ca) if ca is not None else None,
                    "elev": m.group(1) if m else "", "jumlah": "" if n is None else str(n)})
    return out


def _uniq(xs):
    return list(dict.fromkeys(x for x in xs if x))


def _arah_ke(arah, kedua):
    """'Arah/nilai' satu lapisan: arah 0 = Stnr; sisi kosong ditulis '-' (Stnr/-, Stnr/12, NE/-); tidak ada keduanya = TIDAK_ADA."""
    k = kode(arah)
    a = KODE_ARAH_AWAN.get(k, "") if k is not None else ""
    if not a and not kedua:
        return TIDAK_ADA
    return f"{a or '-'}/{kedua or '-'}"


def arah_nilai(lap, kunci):
    """[rev 49] Gabungan banyak lapisan: arah berbeda dipisah koma, nilai berbeda dipisah '/': Stnr/45/30 (elevasi), Stnr/3000/4500 (tinggi)."""
    arah, nil = _uniq(l["arah"] for l in lap), _uniq(l[kunci] for l in lap)
    if not arah and not nil:
        return TIDAK_ADA
    return ",".join(arah or ["-"]) + "/" + ("/".join(nil) if nil else "-")


def jumlah_jenis(total, lap):
    """Okta TOTAL tingkat itu / singkatan jenis semua lapisan (6/AcAs, 3/CcCi)."""
    n = kode(total)
    n = lap[0]["jumlah"] if (n is None and lap and lap[0]["jumlah"] != "") else n
    return f"{n}/{''.join(l['jenis'] for l in lap)}" if (n not in (None, "") and lap) else TIDAK_ADA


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
            lr, lm, lt = lapisan(o, "rendah"), lapisan(o, "menengah"), lapisan(o, "tinggi")   # [rev 49] semua lapisan
            if lr:
                r[7], r[8] = "".join(l["jenis"] for l in lr), "/".join(_uniq(l["dasar"] for l in lr))
                r[9] = "/".join(_uniq(l["puncak"] for l in lr)) or TIDAK_ADA
                r[10] = arah_nilai(lr, "elev")
                n_ = kode(o.get("cloud_low_cover_oktas"))   # okta TOTAL awan rendah (NCL), bukan per jenis
                n_ = (kode(lr[0]["jumlah"]) if lr[0]["jumlah"] else None) if n_ is None else n_
                r[11] = "" if n_ is None else str(n_)
            else:
                r[7:12] = [TIDAK_ADA] * 5
            r[12] = jumlah_jenis(o.get("cloud_med_cover_oktas"), lm)
            r[13] = arah_nilai(lm, "dasar") if lm else TIDAK_ADA
            r[14] = jumlah_jenis(o.get("cloud_high_cover_oktas"), lt)
            r[15] = arah_nilai(lt, "dasar") if lt else TIDAK_ADA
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

    def teks(self, cx, cy, s, ukuran, tebal=False, rata="m", warna="black", lebar=None):
        baris = str(s).split("\n")
        if lebar:   # [rev 49] kecilkan font (min 8) sampai baris terpanjang muat di sel
            while ukuran > 8 and max(_font(ukuran * self.k, tebal).getlength(b) for b in baris) > (lebar - 6) * self.k:
                ukuran -= 0.5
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
         ("AWAN RENDAH (CL)", [("Jenis", 96), ("Tinggi\nDasar", 92), ("Tinggi\nPuncak", 92), ("Arah /\nElevasi", 108), ("Banyak\nnya", 66)]),
         ("AWAN MENENGAH (CM)", [("Banyaknya /\nJenis", 116), ("Arah /\nTinggi", 132)]),
         ("AWAN TINGGI (CH)", [("Banyaknya /\nJenis", 116), ("Arah /\nTinggi", 132)]),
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
            c.teks((x[i] + x[i + 1]) / 2, y0 + BR / 2, r[i], 17, i == 0, lebar=x[i + 1] - x[i])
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
