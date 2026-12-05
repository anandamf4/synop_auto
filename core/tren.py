# -*- coding: utf-8 -*-
"""
core/tren.py - [rev 47] Tren cuaca jam-jam sebelumnya untuk pengamat (form pengisian & dashboard).
Hanya membaca tabel `observasi` (+ `aws_data` bila ada). Tidak menulis apa pun.

Jendela cuaca lalu (B-WKT3): 00/06/12/18 UTC = 6 jam, 03/09/15/21 = 3 jam, jam lain = 1 jam.
Petunjuk (hint) hanya KANDIDAT untuk pengamat; tidak pernah mengisi form otomatis.
"""
import datetime as dt
import sqlite3

N_BARIS = 6          # selalu tampilkan 6 jam sebelumnya (jendela terbesar)
NAMA_W = {0: "Cloudy -", 1: "Cloudy +-", 2: "Cloudy +", 3: "Badai debu/pasir", 4: "Kabut/haze tebal",
          5: "Drizzle", 6: "Hujan", 7: "Salju", 8: "Shower", 9: "Badai guntur"}
# ww 20-29 = kejadian SEJAM LALU (B-WW8); 91-94 = hujan saat ini + petir sejam lalu (B-WW5)
_W_20 = {20: {5}, 21: {6}, 22: {7}, 23: {7}, 24: {6}, 25: {8}, 26: {8}, 27: {8}, 28: {4}, 29: {9}}


def jendela(jam):
    h = int(jam[:2])
    return 6 if h % 6 == 0 else 3 if h % 3 == 0 else 1


def _tok(v):
    """Token pertama opsi dropdown ('02 - state of sky unchanged' -> '02'); None bila kosong."""
    if v is None or str(v).strip() == "":
        return None
    return str(v).split(" ")[0]


def _int(v):
    t = _tok(v)
    return int(t) if t is not None and t.isdigit() else None


def kode_w(ww):
    """Himpunan kode W (3-9) yang diwakili satu kode ww; kosong bila tak mewakili fenomena."""
    if ww is None:
        return set()
    if ww in _W_20:
        return set(_W_20[ww])
    if 95 <= ww <= 99 or 91 <= ww <= 94:
        return {9, 6}
    if ww == 17:
        return {9}
    if 80 <= ww <= 90:
        return {8}
    if 60 <= ww <= 69:
        return {6}
    if 70 <= ww <= 79:
        return {7}
    if 50 <= ww <= 59:
        return {5}
    if 40 <= ww <= 49 or 10 <= ww <= 12 or ww in (4, 5):
        return {4}
    if 30 <= ww <= 39:
        return {3}
    return set()


def _aws_hujan(path, tanggal_jam):
    """{(tanggal, jam): hujan_mm} dari aws_data; kosong bila tabel belum ada (sebelum rev 45 berjalan)."""
    try:
        c = sqlite3.connect(path)
        try:
            ph = ",".join("(?,?)" for _ in tanggal_jam)
            flat = [x for p in tanggal_jam for x in p]
            return {(a, b): m for a, b, m in c.execute(
                f"SELECT tanggal_utc, jam, hujan_mm FROM aws_data WHERE (tanggal_utc, jam) IN (VALUES {ph})", flat)}
        finally:
            c.close()
    except Exception:
        return {}


def _baris(tanggal, jam, d, aws):
    if d is None:
        return {"tanggal": tanggal, "jam": jam, "ada": False}
    hujan = d.get("hujan_override_mm") if d.get("hujan_override_aktif") else aws
    tanah = d.get("land_cond")
    return {"tanggal": tanggal, "jam": jam, "ada": True, "ww": _int(d.get("ww")), "w1": _tok(d.get("w1")), "w2": _tok(d.get("w2")),
            "n": _tok(d.get("cloud_cover_oktas_m")), "vis": d.get("visibility"),
            "cl": _tok(d.get("cloud_low_type_cl")), "cm": _tok(d.get("cloud_med_type_cm")), "ch": _tok(d.get("cloud_high_type_ch")),
            "hujan": hujan, "tanah": str(tanah).split(" - ")[-1] if tanah else None, "tanah_kode": _tok(tanah)}


def _petunjuk(baris, win, jam):
    """Daftar {jenis, teks}: ringkasan fenomena dalam jendela + kemungkinan kode ww/W1W2. Hanya kandidat."""
    out = []
    dalam = baris[-win:]
    kosong = [b["jam"] for b in dalam if not b["ada"]]
    if kosong:
        out.append({"jenis": "warn", "teks": f"Data jam {', '.join(kosong)} UTC belum ada, tren jendela {win} jam tidak lengkap."})
    fen = {}      # kode W -> [jam]
    for b in dalam:
        if b["ada"]:
            for w in kode_w(b["ww"]):
                fen.setdefault(w, []).append(b["jam"][:2])
    # awan sepanjang jendela (W: 0 <=4/8, 2 >=5/8 sepanjang periode, 1 campuran)
    n = [int(b["n"]) for b in dalam if b["ada"] and b["n"] and b["n"].isdigit()]
    awan = None if not n else (0 if max(n) <= 4 else 2 if min(n) >= 5 else 1)
    if fen:
        urut = sorted(fen, reverse=True)
        rinci = "; ".join(f"{NAMA_W[w]} ({w}) jam {', '.join(fen[w])}" for w in urut)
        w1 = urut[0]
        w2 = urut[1] if len(urut) > 1 else (awan if awan is not None else w1)
        out.append({"jenis": "info", "teks": f"Fenomena {win} jam terakhir: {rinci}. Kandidat W1/W2 = {w1}/{w2} (periksa lagi)."})
    elif awan is not None:
        out.append({"jenis": "info", "teks": f"Tidak ada fenomena cuaca {win} jam terakhir. Awan: {NAMA_W[awan]} -> kandidat W1/W2 = {awan}/{awan}."})
    b = baris[-1]      # jam sebelumnya: kemungkinan ww sekarang
    if b["ada"] and b["ww"] is not None:
        w = b["ww"]
        if 95 <= w <= 99 or w == 17 or 91 <= w <= 94:
            out.append({"jenis": "info", "teks": f"Jam lalu petir (ww {w:02d}). Bila petir sudah berhenti: masih hujan = ww 91 (ringan) / 92 (sedang-lebat); tidak hujan = ww 29."})
        elif 60 <= w <= 69 or 80 <= w <= 82 or 50 <= w <= 59:
            out.append({"jenis": "info", "teks": f"Jam lalu hujan (ww {w:02d}). Bila kini sudah berhenti: ww 21 (hujan) / 25 (shower) / 20 (drizzle); bila ada petir: 95-99."})
    if len(baris) >= 2 and baris[-1]["ada"] and baris[-2]["ada"]:
        a, c = baris[-2]["n"], baris[-1]["n"]
        if a and c and a.isdigit() and c.isdigit() and a != c:
            out.append({"jenis": "info", "teks": f"Tutupan awan {a} -> {c} okta ({baris[-2]['jam']} -> {baris[-1]['jam']} UTC)."})
    return out


def tren(ambil, path_db, tanggal, jam, n=N_BARIS):
    """ambil(tanggal, jam) -> dict data slot | None. Dict untuk /api/tren: baris n jam sebelum (tanggal, jam) urut lama -> baru, jendela W1/W2, petunjuk."""
    slot = []
    t = dt.datetime.strptime(f"{tanggal} {jam}", "%Y-%m-%d %H:%M")
    for i in range(n, 0, -1):
        s = t - dt.timedelta(hours=i)
        slot.append((s.strftime("%Y-%m-%d"), s.strftime("%H:%M")))
    aws = _aws_hujan(path_db, slot)
    baris = [_baris(a, b, ambil(a, b), aws.get((a, b))) for a, b in slot]
    win = jendela(jam)
    return {"tanggal": tanggal, "jam": jam, "jendela": win, "baris": baris, "petunjuk": _petunjuk(baris, win, jam)}
