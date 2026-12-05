# -*- coding: utf-8 -*-
"""Rev 50: tombol kembali di halaman ME 48 fleksibel: kembali ke Dashboard / Form jam tertentu / Laporan sesuai halaman asal (diingat per tab).
Jalankan dari folder proyek:   python terapkan_rev50.py        (aman diulang, tahan CRLF; prasyarat: rev 49 terpasang)
Yang diubah: web/me48.html, tests/test_rev49.py (cadangan *.rev50.bak, sekali) + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt. V7SATU.py TIDAK diubah.
PERHATIAN: core/, web/, app.py dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa)."""
import re
import shutil
from pathlib import Path

MARK = "[rev 50]"
CAT = "  [2026-12-05] Rev 50 - ME 48: TOMBOL KEMBALI FLEKSIBEL. web/me48.html: tombol di kiri-atas kini kembali ke halaman ASAL: Dashboard (tanggal yang sama), Form jam tertentu ('Form 06:00 UTC') atau Laporan.\n               Asal dibaca dari document.referrer (satu situs, bukan halaman ME 48) dan disimpan di sessionStorage per tab, sehingga tetap benar setelah pindah hari (< >) di ME 48; tanpa asal = Laporan.\n               Diuji di Chromium: dashboard -> ME 48 -> hari berikutnya -> kembali = dashboard; form -> idem = form; tab ME 48 di Laporan -> Layar penuh = Laporan. tests/test_rev49.py +1 pemeriksaan (19).\n"
EDIT = {
"tests/test_rev49.py": [
[
"    check(\"?cetak=1 membuka dialog cetak\", \"window.print()\" in c.get(f\"/laporan/me48/{T}?cetak=1\").get_data(as_text=True))\n    print(\"== tombol pratinjau ME 48 ==\")\n    check(\"form: tombol di kotak tren menuju jam ini\", f'/laporan/me48/{T}#j06' in c.get(f\"/form/{T}/06:00\").get_data(as_text=True))\n    ds = c.get(\"/\").get_data(as_text=True)",
"    check(\"?cetak=1 membuka dialog cetak\", \"window.print()\" in c.get(f\"/laporan/me48/{T}?cetak=1\").get_data(as_text=True))\n    print(\"== tombol pratinjau ME 48 ==\")\n    hh = c.get(f\"/laporan/me48/{T}\").get_data(as_text=True)\n    check(\"tombol kembali fleksibel (id=kembali, memakai halaman asal: Dashboard / Form jam / Laporan)\", 'id=\"kembali\"' in hh and \"me48_asal\" in hh and '\"Dashboard\"' in hh and '\"Form \"' in hh)\n    check(\"form: tombol di kotak tren menuju jam ini\", f'/laporan/me48/{T}#j06' in c.get(f\"/form/{T}/06:00\").get_data(as_text=True))\n    ds = c.get(\"/\").get_data(as_text=True)"
]
],
"web/me48.html": [
[
"<div class=\"me-bar\">\n <h1>LAPORAN ME 48</h1>\n <a class=\"tombol kecil\" href=\"/laporan\"><svg class=\"i\"><use href=\"#i-left\"/></svg>Laporan</a>\n <a class=\"tombol kecil\" href=\"/laporan/me48/{{ prev }}\" aria-label=\"Hari sebelumnya\"><svg class=\"i\"><use href=\"#i-left\"/></svg></a>\n <span class=\"tgl\">{{ tanggal_teks }}</span>",
"<div class=\"me-bar\">\n <h1>LAPORAN ME 48</h1>\n <a class=\"tombol kecil\" id=\"kembali\" href=\"/laporan\"><svg class=\"i\"><use href=\"#i-left\"/></svg><span>Laporan</span></a>\n <a class=\"tombol kecil\" href=\"/laporan/me48/{{ prev }}\" aria-label=\"Hari sebelumnya\"><svg class=\"i\"><use href=\"#i-left\"/></svg></a>\n <span class=\"tgl\">{{ tanggal_teks }}</span>"
],
[
"</div>\n<p class=\"me-info\">Hari UTC 00&ndash;23, tata letak mengikuti formulir ME 48. Diisi dari data tersimpan (observasi, AWS Digi, sandi terkirim). Kolom yang tidak tersimpan di sistem (derajat panas, koreksi QFF/QFE, radiasi, catatan, paraf) dibiarkan kosong.</p>\n{% include \"me48_tabel.html\" %}\n{% if cetak %}<script>addEventListener(\"load\",()=>setTimeout(()=>window.print(),400))</script>{% endif %}",
"</div>\n<p class=\"me-info\">Hari UTC 00&ndash;23, tata letak mengikuti formulir ME 48. Diisi dari data tersimpan (observasi, AWS Digi, sandi terkirim). Kolom yang tidak tersimpan di sistem (derajat panas, koreksi QFF/QFE, radiasi, catatan, paraf) dibiarkan kosong.</p>\n<script>\n/* [rev 50] tombol kembali mengikuti halaman asal (Dashboard / Form jam tertentu / Laporan); asal diingat per tab walau pindah hari di ME 48 */\n(function(){const K=\"me48_asal\";\n try{const u=new URL(document.referrer);if(u.origin===location.origin&&!u.pathname.startsWith(\"/laporan/me48\"))sessionStorage.setItem(K,u.pathname+u.search)}catch(e){}\n let a=\"/laporan\";try{a=sessionStorage.getItem(K)||a}catch(e){}\n const p=a.split(\"?\")[0],m=p.match(/^\\/form\\/[\\d-]+\\/(\\d\\d:\\d\\d)/);\n const t=p===\"/\"?\"Dashboard\":m?\"Form \"+m[1]+\" UTC\":p.startsWith(\"/laporan\")?\"Laporan\":\"Kembali\";\n const e=document.getElementById(\"kembali\");e.href=a;e.querySelector(\"span\").textContent=t})();\n</script>\n{% include \"me48_tabel.html\" %}\n{% if cetak %}<script>addEventListener(\"load\",()=>setTimeout(()=>window.print(),400))</script>{% endif %}"
]
]
}
BARU = {}


def baca(p):
    b = p.read_bytes().decode("utf-8")
    return b.replace("\r\n", "\n"), ("\r\n" if "\r\n" in b else "\n")


def tulis(p, s, nl):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s.replace("\n", nl).encode("utf-8"))


def terapkan(s, hunks):
    """Teks baru, atau None bila sudah terpasang. ValueError bila ada potongan yang tak dikenali (berkas tak disentuh)."""
    if all(n in s for _, n in hunks) and not any(s.count(o) == 1 and o != n and n not in s for o, n in hunks):
        return None
    for o, _ in hunks:
        if s.count(o) != 1:
            raise ValueError(o.strip().splitlines()[0][:60] if o.strip() else "?")
    for o, n in hunks:
        s = s.replace(o, n)
    return s


if __name__ == "__main__":
    gagal = 0
    if not Path("web/me48_tabel.html").exists():
        print("TIDAK ADA   web/me48_tabel.html - rev 49 belum terpasang / bukan folder proyek"); raise SystemExit(1)
    rencana = []
    for f, hk in EDIT.items():
        p = Path(f)
        if not p.exists():
            print("TIDAK ADA  ", f); gagal += 1; continue
        s, nl = baca(p)
        try:
            rencana.append((p, terapkan(s, hk), nl))
        except ValueError as e:
            print("GAGAL      ", f, "- teks tidak dikenali (%s); berkas lain TIDAK diubah" % e); gagal += 1
    if not gagal:
        for p, baru, nl in rencana:
            if baru is None:
                print("sudah      ", p); continue
            bak = p.with_name(p.name + ".rev50.bak")
            if not bak.exists():
                shutil.copy2(p, bak)
            tulis(p, baru, nl); print("DIPASANG   ", p)
        for f, isi in BARU.items():
            p = Path(f)
            if p.exists() and baca(p)[0] == isi:
                print("sudah      ", f)
            elif p.exists() and p.suffix == ".py" and f.startswith("tests/"):
                tulis(p, isi, "\n"); print("DIPERBARUI ", f)
            else:
                tulis(p, isi, "\n"); print("DIPASANG   ", f)
        H = Path("docs/SYNOP_UPGRADE_HANDOFF.txt")
        if H.exists():
            s, nl = baca(H)
            if "Rev 50" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>50", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-05", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
