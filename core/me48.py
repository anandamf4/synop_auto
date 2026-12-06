# -*- coding: utf-8 -*-
"""
core/me48.py - [rev 49] Pratinjau formulir LAPORAN ME 48 (satu hari UTC, 24 jam) dengan tata letak mengikuti formulir asli:
tiap jam = blok 4 baris, sel bergabung (rowspan/colspan) sama dengan formulir, header memakai spesifikasi sel yang sama dengan data.
Sumber: observasi + aws_data (laporan.Sumber), send_log.kode_synop (iw, iR, ix, tendensi 3/24 jam, hujan 6/24 jam), baris_alat.
Tidak tersimpan di DB (dibiarkan kosong): derajat panas, koreksi QFF/QFE, radiasi, catatan, paraf.
"""
import datetime as dt
import math
import re
import sqlite3

from core import laporan as L

# (kunci, label header | None, rowspan, colspan, kelompok). Urutan = urutan sel dari kiri ke kanan pada tiap baris (sel yang tertutup rowspan dilewati).
_LAP = lambda i, lab: [(f"l{i}j", "Jenis" if lab else None, 1, 1, 7), (f"l{i}t", "Tinggi (m)" if lab else None, 1, 1, 7), (f"l{i}o", "Banyak (okta)" if lab else None, 1, 1, 7)]
SPEC = [
    [("jam", "Jam\n(WIB / UTC)", 4, 1, 1), ("iw", "Data Angin (iw)", 1, 1, 2), ("vv", "Penglihatan mendatar (km)", 4, 1, 2), ("ix", "Pengenal Data Cuaca (ix)", 1, 1, 2),
     ("derajat", "Derajat Panas (\u00b0C)", 1, 1, 3), ("kqff", "Koreksi QFF (mb)", 1, 1, 3), ("kqfe", "Koreksi QFE (mb)", 1, 1, 3),
     ("bk", "Bola Kering (\u00b0C)", 2, 1, 4), ("td", "Titik Embun (\u00b0C)", 2, 1, 4), ("tmax", "Maksimum (\u00b0C)", 2, 1, 4),
     ("ir", "Pengenal Data Hujan (iR)", 1, 1, 5),
     ("cl_jenis", "Awan Rendah (Jenis)", 2, 1, 6), ("cl_arah", "Arah/Sudut Elevasi (derajat)", 2, 1, 6), ("cm_bj", "Awan Menengah (Banyak / Jenis)", 2, 1, 6),
     ("cm_arah", "Arah (derajat)", 1, 1, 6), ("n", "Banyak Langit Tertutup Awan", 4, 1, 6)] + _LAP(1, True) +
    [("ie", "Pengenal Data Penguapan (iE)", 2, 1, 8), ("evap", "Penguapan 24 Jam Lalu", 2, 1, 8), ("tanah", "Keadaan Tanah", 2, 1, 9), ("paraf", "Paraf", 2, 1, 10)],
    [("dd", "Arah Angin (derajat)", 2, 1, 2), ("ww", "Keadaan Cuaca (ww)", 1, 1, 2), ("tek", "Tekanan Udara", 1, 1, 3), ("qff", "QFF (inch)", 1, 1, 3), ("qfe", "QFE (inch)", 1, 1, 3),
     ("hujan", "Hujan Takaran Terakhir", 1, 1, 5), ("cm_tinggi", "Tinggi (m)", 1, 1, 6)] + _LAP(2, False),
    [("w1", "Cuaca Yang Lalu 1 (W1)", 1, 1, 2), ("perub", "Perubahan Tekanan Udara", 1, 3, 3), ("bb", "Bola Basah (\u00b0C)", 2, 1, 4), ("rh", "Lembab Nisbi (%)", 2, 1, 4),
     ("tmin", "Minimum (\u00b0C)", 2, 1, 4), ("h6", "Hujan 6 Jam Lalu (mm)", 1, 1, 5), ("cl_dasar", "Tinggi Dasar (m)", 1, 1, 6), ("cl_okta", "Banyaknya (Oktas)", 2, 1, 6),
     ("ch_bj", "Awan Tinggi (Banyak / Jenis)", 2, 1, 6), ("ch_arah", "Arah (derajat)", 1, 1, 6)] + _LAP(3, True) +
    [("rad", "Radiasi 24 Jam Lalu", 1, 2, 8), ("catatan", "Catatan", 2, 1, 9), ("nama", "Nama Terang", 2, 1, 10)],
    [("ff", "Kec. Angin (knot)", 1, 1, 2), ("w2", "Cuaca Yang Lalu 2 (W2)", 1, 1, 2), ("t3", "3 Jam (mb)", 1, 1, 3), ("t24", "24 Jam (mb)", 1, 2, 3), ("h24", "Hujan 24 Jam Lalu (mm)", 1, 1, 5),
     ("cl_puncak", "Tinggi Puncak (m)", 1, 1, 6), ("ch_tinggi", "Tinggi (m)", 1, 1, 6)] + _LAP(4, False) + [("sinar", "Lamanya Penyinaran Matahari (Jam)", 1, 2, 8)],
]
# (nomor, judul, jumlah kolom, kelompok) - baris judul atas, urut seperti formulir
GRUP = [("1", "Jam", 1, 1), ("2", "Angin-Penglihatan-Keadaan Cuaca", 3, 2), ("3", "Tekanan Udara", 3, 3), ("4", "Suhu Udara \u00b7 Suhu Ekstrim", 3, 4), ("5", "Endapan", 1, 5),
        ("6", "Perawanan", 5, 6), ("7", "Lapisan Awan", 3, 7), ("8", "Penyinaran Matahari", 2, 8), ("9", "Tanah / Catatan", 1, 9), ("10", "Observer", 1, 10)]
LEGENDA = ("M1M1M1M1 YYGGiw IIiii iRixhVV Nddff 1snTTT 2snTdTdTd 3PoPoPo 4PPPP 5appp 6RRRtR 7wwW1W2 8NhCLCMCH 333 (1snTxTxTx) (2snTnTnTn) (5EEEiE) (SSSSS) "
           "{(55508)(5F24F24F24F24)} (56DLDMDH) (57CDaec) (58P24P24P24) (6RRRtR) (8NsCHs) (80CHsHs)")


def titik_embun(bk, bb, p=1008.0):
    """Td (\u00b0C) dari bola kering/basah (psikrometer, rumus yang sama dengan laporan.rh)."""
    if bk is None or bb is None:
        return None
    es = lambda t: 6.1078 * 10 ** (7.5 * t / (237.3 + t))
    e = es(bb) - 0.00066 * (1 + 0.00115 * bb) * p * (bk - bb)
    if e <= 0:
        return None
    x = math.log10(e / 6.1078)
    return 237.3 * x / (7.5 - x)


def _mm(rrr):
    v = int(rrr)
    return f"{v}" if v < 989 else ("989+" if v == 989 else ("0.0" if v == 990 else f"{(v - 990) / 10:.1f}"))


def _suhu(t):
    """1snTTT / 2snTdTdTd / 1snTxTxTx / 2snTnTnTn -> derajat C (sn: 0 positif, 1 negatif); None bila ada '/'."""
    if len(t) != 5 or not t[2:].isdigit() or t[1] not in "01":
        return None
    v = int(t[2:]) / 10
    return -v if t[1] == "1" else v


def _tekanan(t):
    """3PoPoPoPo / 4PPPP -> hPa (0000-4999 = 1000.0-1499.9; selebihnya 500.0-999.9)."""
    if len(t) != 5 or not t[1:].isdigit():
        return None
    v = int(t[1:]) / 10
    return v + 1000 if v < 500 else v


def baca_sandi(sandi):
    """Dict dari sandi SYNOP: iw, ir, ix, dd, ff, bk, td, qfe, qff, t3, t24, tmax, tmin, h3, h6, h24 (hanya yang bisa dibaca; kosong bila tak ada)."""
    out = {}
    if not sandi:
        return out
    g = sandi.replace("=", " ").split()
    try:
        i = g.index("AAXX")
        yygg, pos = g[i + 1], i + 3
    except (ValueError, IndexError):
        return out
    if len(yygg) == 5:
        out["iw"] = yygg[4]
    s1, _, s3 = " ".join(g[pos:]).partition("333")
    s1, s3 = s1.split(), s3.split()
    if s1 and len(s1[0]) == 5:
        out["ir"], out["ix"] = s1[0][0], s1[0][1]
    if len(s1) > 1 and len(s1[1]) == 5 and s1[1].isdigit():
        out["dd"], out["ff"] = str(int(s1[1][1:3]) * 10), str(int(s1[1][3:5]))
    for t in s1[2:6]:
        if t[:1] == "1" and (v := _suhu(t)) is not None:
            out["bk"] = v
        elif t[:1] == "2" and (v := _suhu(t)) is not None:
            out["td"] = v
        elif t[:1] == "3" and (v := _tekanan(t)) is not None:
            out["qfe"] = v
        elif t[:1] == "4" and (v := _tekanan(t)) is not None:
            out["qff"] = v
    for t in s1[6:] + s3:
        if len(t) != 5 or not t.isdigit():
            continue
        if t[0] == "5" and t in s1[6:]:
            a, v = int(t[1]), int(t[2:]) / 10
            out["t3"] = "0.0" if a == 4 else (f"+{v:.1f}" if a < 4 else f"-{v:.1f}")
        elif t[0] == "6":
            kunci = {"7": "h3", "1": "h6", "4": "h24"}.get(t[4])
            if kunci:
                out[kunci] = _mm(t[1:4])
    for j, t in enumerate(s3[:3]):   # seksi 3: 1snTxTxTx (maks), 2snTnTnTn (min), 58/59 = tekanan 24 jam, 7RRRR = hujan 24 jam (0,1 mm)
        if t[:1] == "1" and (v := _suhu(t)) is not None:
            out["tmax"] = v
        elif t[:1] == "2" and (v := _suhu(t)) is not None:
            out["tmin"] = v
    for t in s3:
        if len(t) == 5 and t.isdigit():
            if t[:2] in ("58", "59"):
                out["t24"] = ("+" if t[:2] == "58" else "-") + f"{int(t[2:]) / 10:.1f}"
            elif t[0] == "7" and "h24" not in out and t[1:] != "9999":
                out["h24"] = f"{int(t[1:]) / 10:g}"
    return out


def tendensi(sandi):
    """Perubahan tekanan 3 jam dari grup 5appp ('+1.5'); '' bila tidak ada."""
    return baca_sandi(sandi).get("t3", "")


def _sandi(path_db, tanggal):
    con = sqlite3.connect(str(path_db), timeout=10)
    try:
        return {int(j[:2]): k for j, k in con.execute("SELECT jam, kode_synop FROM send_log WHERE tanggal_utc=? AND kode_synop IS NOT NULL", (tanggal,))}
    finally:
        con.close()


def _bersih(x):
    return "" if x in (L.SERING, L.TIDAK_ADA, None) else str(x)


def _desc(v):
    return str(v).split(" - ", 1)[1] if v and " - " in str(v) else ""


def _es(t):
    return 6.1078 * 10 ** (7.5 * t / (237.3 + t))


def _h3(sumber, tanggal, h):
    """Hujan 3 jam (mm) slot ini: override pengamat bila aktif, selain itu hujan asli AWS (aws_data). None bila tak ada."""
    s = sumber.slot(tanggal, h)
    if not s:
        return None
    o, a = s["obs"], (s["aws"] or {})
    return L.angka(o.get("hujan_override_mm")) if o.get("hujan_override_aktif") is True else L.angka(a.get("hujan"))


def _jumlah(sumber, tanggal, jam_slot):
    """Jumlah hujan 3-jaman dari daftar (tanggal, jam); None bila ada komponen yang belum tercatat (jangan menebak)."""
    v = [_h3(sumber, t, h) for t, h in jam_slot]
    return None if any(x is None for x in v) else round(sum(v), 1)


def hujan_akumulasi(sumber, tanggal, h):
    """(h6, h24) teks untuk jam h hari `tanggal` (datetime.date): h6 hanya jam 00/06/12/18 = hujan 3-jaman jam itu + 3 jam sebelumnya;
    h24 hanya jam 00 = 8 slot 3-jaman (03,06,...,21 kemarin + 00 hari ini). Kosong bila komponen belum lengkap."""
    t, kemarin = tanggal.strftime("%Y-%m-%d"), (tanggal - dt.timedelta(days=1)).strftime("%Y-%m-%d")
    h6 = h24 = None
    if h in (0, 6, 12, 18):
        h6 = _jumlah(sumber, t, [(t, h), (t, h - 3)] if h else [(t, 0), (kemarin, 21)])
    if h == 0:
        h24 = _jumlah(sumber, t, [(t, 0)] + [(kemarin, x) for x in range(3, 24, 3)])
    return (L.fn(h6) if h6 is not None else ""), (L.fn(h24) if h24 is not None else "")


def _nilai(h, tz, s, sandi, r, hujan_acc):
    """Dict kunci -> teks untuk satu jam. Sumber: database (observasi/aws_data) lebih dulu, cadangan = sandi terkirim."""
    d = {"jam": f"{(h + tz) % 24:02d}:00\n{h:02d} UTC"}
    k = baca_sandi(sandi)
    d.update({x: k.get(x, "") for x in ("iw", "ir", "ix", "t3", "t24")})
    f1 = lambda v: "" if v is None else L.f1(v)
    d.update({"dd": k.get("dd", ""), "ff": k.get("ff", ""), "bk": f1(k.get("bk")), "td": f1(k.get("td")), "qfe": f1(k.get("qfe")), "qff": f1(k.get("qff")),
              "tmax": f1(k.get("tmax")) if h == L.JAM_TMAX else "", "tmin": f1(k.get("tmin")) if h == L.JAM_TMIN else "",
              "hujan": k.get("h3", "") if h in L.JAM_HUJAN else "", "h6": k.get("h6", ""), "h24": k.get("h24", "")})
    if hujan_acc[0]:
        d["h6"] = hujan_acc[0]
    if hujan_acc[1]:
        d["h24"] = hujan_acc[1]
    if not s:
        return d, {}
    o, a = s["obs"], (s["aws"] or {})
    bk, bb, qfe, qff = L.angka(a.get("bk")), L.angka(a.get("bb")), L.angka(a.get("qfe")), L.angka(a.get("qff"))
    p = qfe or k.get("qfe") or 1008.0
    bk_ = bk if bk is not None else k.get("bk")
    td = titik_embun(bk, bb, p) if bb is not None else k.get("td")
    rh_ = L.rh(bk, bb, p) if bb is not None else (round(100 * _es(td) / _es(bk_)) if (td is not None and bk_ is not None) else None)
    kd = L.kode
    num = lambda v: "" if v is None else str(v)
    lr, lm, lt = L.lapisan(o, "rendah"), L.lapisan(o, "menengah"), L.lapisan(o, "tinggi")
    semua = pilih_lapisan_awan(lr, lm, lt)   # [rev 60] bukan semua lapisan
    pilih = lambda a_, b_: a_ if a_ else b_
    d.update({"vv": L.fn(L.angka(o.get("visibility"))), "dd": pilih(L.fn(L.angka(a.get("dd"))), d["dd"]), "ff": pilih(L.fn(L.angka(a.get("ff"))), d["ff"]),
              "ww": "" if kd(o.get("ww")) is None else f"{kd(o.get('ww')):02d}", "w1": num(kd(o.get("w1"))), "w2": num(kd(o.get("w2"))),
              "qff": pilih(f1(qff), d["qff"]), "qfe": pilih(f1(qfe), d["qfe"]), "bk": pilih(f1(bk), d["bk"]), "bb": f1(bb), "td": pilih(f1(td), d["td"]), "rh": num(rh_),
              "tmax": pilih(_bersih(r[4]), d["tmax"]), "tmin": pilih(_bersih(r[5]), d["tmin"]), "hujan": pilih(_bersih(r[6]), d["hujan"]), "n": _bersih(r[16]),
              "cl_jenis": _bersih(r[7]), "cl_dasar": _bersih(r[8]), "cl_puncak": _bersih(r[9]), "cl_arah": _bersih(r[10]), "cl_okta": _bersih(r[11]),
              "cm_bj": _bersih(r[12]), "cm_arah": ",".join(L._uniq(x["arah"] for x in lm)), "cm_tinggi": "/".join(L._uniq(x["dasar"] for x in lm)),
              "ch_bj": _bersih(r[14]), "ch_arah": ",".join(L._uniq(x["arah"] for x in lt)), "ch_tinggi": "/".join(L._uniq(x["dasar"] for x in lt)),
              "evap": _bersih(r[18]), "sinar": _bersih(r[19]), "tanah": _bersih(r[20]), "nama": s["oleh"] or "",
              "ie": "" if kd(o.get("penguapan_ie")) is None else str(kd(o.get("penguapan_ie")))})
    for i in range(4):
        j, t, n = semua[i] if i < len(semua) else ("", "", "")
        d.update({f"l{i + 1}j": j, f"l{i + 1}t": t, f"l{i + 1}o": n})
    return d, {"ww": _desc(o.get("ww")), "w1": _desc(o.get("w1")), "w2": _desc(o.get("w2"))}


# [rev 60] kolom 'Lapisan Awan' ME 48: hanya lapisan yang memenuhi aturan pelaporan (lihat catatan Rev 60 di handoff)
_KODE_AWAN = {"Ci": 0, "Cc": 1, "Cs": 2, "Ac": 3, "As": 4, "Ns": 5, "Sc": 6, "St": 7, "Cu": 8, "Cb": 9}
_AMBANG = (1, 3, 5)   # oktas minimal lapisan ke-1, ke-2, ke-3 (Cb di luar hitungan)


def _okta(l):
    try:
        return int(l["jumlah"])
    except (TypeError, ValueError):
        return 0


def pilih_lapisan_awan(lr, lm, lt):
    '''[(jenis, dasar, jumlah)] <= 4 baris: Cb dulu, lalu lapisan terpilih berurutan naik. lr/lm/lt = keluaran L.lapisan() rendah/menengah/tinggi.'''
    lap = [dict(l, tk=t) for t, ls in enumerate((lr, lm, lt)) for l in ls]
    lap = [l for l in lap if _okta(l) > 0]
    cb = [l for l in lap if l["jenis"] == "Cb"][:1]
    sisa = [l for l in lap if l["jenis"] != "Cb"]
    rendah = [l for l in sisa if l["tk"] == 0]
    if cb and len(rendah) == 2:   # CbCuSc: lapisan rendah ke-2 & ke-3 digabung (jumlah Cu+Sc)
        sisa = [dict(rendah[0], jumlah=str(min(8, _okta(rendah[0]) + _okta(rendah[1]))))] + [l for l in sisa if l["tk"] != 0]
    hasil, i = [], 0
    for k, perlu in enumerate(_AMBANG):
        kand = [l for l in sisa[i:] if _okta(l) >= perlu]
        if not kand:
            break
        pilih = kand[0]
        if k > 0:   # pesaing setingkat: oktas terbanyak, seri -> sandi tertinggi
            pilih = max((l for l in kand if l["tk"] == pilih["tk"]), key=lambda l: (_okta(l), _KODE_AWAN.get(l["jenis"], -1)))
        hasil.append(pilih)
        i = next(n for n, l in enumerate(sisa) if l is pilih) + 1
    return [(l["jenis"], l["dasar"], l["jumlah"]) for l in cb + hasil]


def header():
    """Baris judul tabel: 4 baris sel (kunci, label, rs, cs, kelompok)."""
    return SPEC


def baris_me48(sumber, path_db, tanggal, tz=7):
    """24 blok: {'h', 'ada', 'sandi', 'baris': 4 daftar sel {'k','t','rs','cs','g','tip'}}."""
    t = tanggal.strftime("%Y-%m-%d")
    alat, sandi = {r[0]: r for r in L.baris_alat(sumber, tanggal)}, _sandi(path_db, t)
    out = []
    for h in range(24):
        s = sumber.slot(t, h)
        d, tip = _nilai(h, tz, s, sandi.get(h, ""), alat[f"{h:02d}"], hujan_akumulasi(sumber, tanggal, h))
        baris = [[{"k": k, "t": d.get(k, ""), "rs": rs, "cs": cs, "g": g, "tip": tip.get(k, "")} for k, _, rs, cs, g in row] for row in SPEC]
        out.append({"h": h, "ada": bool(s), "sandi": sandi.get(h, ""), "baris": baris})
    return out


# ---------------------------------------------------------------- PDF / gambar (6 jam per halaman, seperti formulir asli)
LEBAR_KOL = [64, 60, 52, 76, 56, 56, 56, 56, 56, 58, 62, 74, 84, 84, 72, 56, 42, 46, 44, 66, 66, 62, 104]   # 23 kolom, satuan desain
WARNA = {1: "#e3e8f0", 2: "#d6e6fb", 3: "#e6dcf7", 4: "#fde3c8", 5: "#cdeef2", 6: "#d9efd2", 7: "#c9ece3", 8: "#fbf0b8", 9: "#f9d5e2", 10: "#dfe3ea"}
JAM_PER_HALAMAN = 6


def tata_kolom():
    """Per baris SPEC: [(kolom_awal, baris, sel)] - posisi kolom tiap sel setelah memperhitungkan rowspan dari baris di atasnya."""
    terisi, out = set(), []
    for r, row in enumerate(SPEC):
        c, pos = 0, []
        for sel in row:
            while (r, c) in terisi:
                c += 1
            pos.append((c, r, sel))
            for dr in range(sel[2]):
                for dc in range(sel[3]):
                    terisi.add((r + dr, c + dc))
            c += sel[3]
        out.append(pos)
    return out


def _bungkus(teks, ukuran, lebar, tebal, k):
    """Pecah teks menjadi baris-baris yang muat dalam `lebar` (unit desain) dengan font `ukuran`."""
    f, baris = L._font(ukuran * k, tebal), []
    for para in str(teks).split("\n"):
        cur = ""
        for w in para.split(" "):
            c = (cur + " " + w).strip()
            if cur and f.getlength(c) > (lebar - 4) * k:
                baris.append(cur)
                cur = w
            else:
                cur = c
        baris.append(cur)
    return baris


def _isi_sel(c, x0, y0, x1, y1, teks, ukuran, tebal=False, warna="black"):
    """Tulis teks di tengah sel, bungkus per kata dan kecilkan font (min 5.5) sampai muat lebar & tinggi sel."""
    if teks == "":
        return
    while True:
        baris = _bungkus(teks, ukuran, x1 - x0, tebal, c.k)
        lebar_maks = max(L._font(ukuran * c.k, tebal).getlength(b) for b in baris)
        if ukuran <= 5.5 or (lebar_maks <= (x1 - x0 - 3) * c.k and len(baris) * ukuran * 1.15 <= (y1 - y0 - 2)):
            break
        ukuran -= 0.5
    f, lh = L._font(ukuran * c.k, tebal), ukuran * c.k * 1.15
    y = (y0 + y1) / 2 * c.k - lh * (len(baris) - 1) / 2
    for b in baris:
        c.d.text(((x0 + x1) / 2 * c.k, y), b, font=f, fill=warna, anchor="mm")
        y += lh


def halaman(sumber, path_db, tanggal, tz=7, lebar=2159, wmo="", jam_awal=None):
    """Daftar gambar PIL halaman ME 48 untuk satu hari UTC (4 halaman x 6 jam; jam_awal = hanya halaman yang memuat jam itu)."""
    kolom, x = tata_kolom(), [0]
    for w in LEBAR_KOL:
        x.append(x[-1] + w)
    W, RH, RB = x[-1] + 20, 31, 22          # lebar kanvas, tinggi baris header, tinggi baris data (unit desain)
    data = baris_me48(sumber, path_db, tanggal, tz)
    kop_h, no_h, ju_h, leg_h, sandi_h = 40, 18, 24, 20, 22
    tinggi = kop_h + no_h + ju_h + 4 * RH + leg_h + JAM_PER_HALAMAN * (4 * RB + sandi_h) + 14
    k, out = lebar / W, []
    mulai = 0 if jam_awal is None else (jam_awal // JAM_PER_HALAMAN) * JAM_PER_HALAMAN
    akhir = 24 if jam_awal is None else mulai + JAM_PER_HALAMAN
    for h0 in range(mulai, akhir, JAM_PER_HALAMAN):
        c = L._K(W, tinggi, k)
        ox, y = 10, 0
        c.teks(ox + 6, 14, f"TANGGAL (U.T.C): {L.tanggal_teks(tanggal, False)}", 11, rata="l")
        c.teks(W / 2, 16, "LAPORAN ME 48", 17, True)
        c.teks(W - 16, 14, f"WMO ID {wmo}   Hal. {h0 // JAM_PER_HALAMAN + 1}/4", 11, rata="r")
        y = kop_h
        for no, judul, n, g in GRUP:     # baris nomor + judul kelompok
            i0 = sum(q[2] for q in GRUP[:GRUP.index((no, judul, n, g))])
            for yy, hh, t, tb in ((y, no_h, no, False), (y + no_h, ju_h, judul, True)):
                c.kotak(ox + x[i0], yy, ox + x[i0 + n], yy + hh, WARNA[g], 1)
                _isi_sel(c, ox + x[i0], yy, ox + x[i0 + n], yy + hh, t, 10 if tb else 9, tb)
        y += no_h + ju_h
        for pos in kolom:                 # 4 baris header sel
            for col, r, (kunci, lab, rs, cs, g) in pos:
                c.kotak(ox + x[col], y + r * RH, ox + x[col + cs], y + (r + rs) * RH, WARNA[g], 1)
                _isi_sel(c, ox + x[col], y + r * RH, ox + x[col + cs], y + (r + rs) * RH, lab or "", 8, True)
        y += 4 * RH
        c.kotak(ox, y, ox + x[-1], y + leg_h, "#f2f5f9", 1)
        _isi_sel(c, ox, y, ox + x[-1], y + leg_h, LEGENDA, 8)
        y += leg_h
        for b in data[h0:h0 + JAM_PER_HALAMAN]:
            for pos, baris in zip(kolom, b["baris"]):
                for col, r, (kunci, lab, rs, cs, g), sel in ((p[0], p[1], p[2], q) for p, q in zip(pos, baris)):
                    x0, y0 = ox + x[col], y + r * RB
                    c.kotak(x0, y0, ox + x[col + cs], y0 + rs * RB, WARNA[1] if g == 1 else ("#eef3fb" if kunci in ("ww", "w1", "w2") else "white"), 1)
                    _isi_sel(c, x0, y0, ox + x[col + cs], y0 + rs * RB, sel["t"], 11 if kunci in ("jam", "ww", "n", "vv") else 9.5, kunci in ("jam", "ww", "n", "vv", "cl_jenis", "cm_bj", "ch_bj"))
            y += 4 * RB
            c.kotak(ox, y, ox + x[-1], y + sandi_h, "#f4f1e6", 1)
            c.teks(ox + 6, y + sandi_h / 2, b["sandi"].replace("\n", " "), 8.5, rata="l")
            y += sandi_h
        out.append(c.im)
    return out
