# -*- coding: utf-8 -*-
"""Rev 51: halaman penuh ME 48: (1) dibuka dengan #jHH -> jam target di DASAR layar (jam sebelumnya terlihat), seluruh blok disorot; (2) bilah alat (Kembali, tanggal, Cetak) menempel di bawah header.
Jalankan dari folder proyek:   python terapkan_rev51.py        (aman diulang, tahan CRLF; prasyarat: rev 50 terpasang)
Yang diubah: web/me48.html, web/static/me48.css, tests/test_rev49.py (cadangan *.rev51.bak, sekali) + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt. V7SATU.py TIDAK diubah.
PERHATIAN: core/, web/, app.py dikemas ke .exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa)."""
import re
import shutil
from pathlib import Path

MARK = "[rev 51]"
CAT = '  [2026-12-05] Rev 51 - ME 48 HALAMAN PENUH: POSISI JAM TARGET & BILAH ALAT MENEMPEL. (1) Dibuka dari form/dashboard dengan #jHH: sebelumnya browser menempelkan jam itu di ujung atas (tertutup header, jam-jam sebelumnya tak terlihat).\n               Kini jam target diletakkan di DASAR layar (JS: baris sandi blok jam itu sejajar dasar viewport, sisa 16 px) sehingga jam-jam sebelumnya (tren) terlihat di atasnya; SELURUH blok (4 baris + sandi) disorot kuning (kelas tgt,\n               sebelumnya hanya sel rowspan yang kuning). Tanpa #jHH (dari tab Laporan) tetap dari atas. (2) Bilah alat (Kembali, < tanggal >, Cetak) menempel di bawah header saat di-scroll (position:sticky; top = tinggi header, dihitung JS\n               --atas-h), jadi tombol kembali selalu terjangkau tanpa scroll ke atas; gaya kartu translucent + blur, z-index di bawah header. Diuji Chromium desktop 1280 & HP 390 (blok target di dasar, tombol kembali tetap di y=71 setelah scroll jauh).\n'
EDIT = {
"tests/test_rev49.py": [
[
"    hh = c.get(f\"/laporan/me48/{T}\").get_data(as_text=True)\n    check(\"tombol kembali fleksibel (id=kembali, memakai halaman asal: Dashboard / Form jam / Laporan)\", 'id=\"kembali\"' in hh and \"me48_asal\" in hh and '\"Dashboard\"' in hh and '\"Form \"' in hh)\n    check(\"form: tombol di kotak tren menuju jam ini\", f'/laporan/me48/{T}#j06' in c.get(f\"/form/{T}/06:00\").get_data(as_text=True))\n    ds = c.get(\"/\").get_data(as_text=True)",
"    hh = c.get(f\"/laporan/me48/{T}\").get_data(as_text=True)\n    check(\"tombol kembali fleksibel (id=kembali, memakai halaman asal: Dashboard / Form jam / Laporan)\", 'id=\"kembali\"' in hh and \"me48_asal\" in hh and '\"Dashboard\"' in hh and '\"Form \"' in hh)\n    check(\"ME 48 penuh: bilah alat menempel (sticky) & jam target (#jHH) diletakkan di dasar layar, seluruh blok disorot\", \"position:sticky\" in hh and \"var(--atas-h\" in hh and \"tgt\" in hh and \"innerHeight\" in hh and \"tr.tgt td\" in open(ROOT / \"web\" / \"static\" / \"me48.css\", encoding=\"utf-8\").read())\n    check(\"form: tombol di kotak tren menuju jam ini\", f'/laporan/me48/{T}#j06' in c.get(f\"/form/{T}/06:00\").get_data(as_text=True))\n    ds = c.get(\"/\").get_data(as_text=True)"
]
],
"web/me48.html": [
[
"<style>\nmain{max-width:none;padding-left:20px;padding-right:20px}\n.me-bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:14px}.me-bar h1{margin:0 8px 0 0;font-size:20px}.me-bar .tgl{font-weight:600;min-width:150px;text-align:center}\n.me-info{color:var(--redup);font-size:13px;margin:0 0 14px}\n@media print{@page{size:A3 landscape;margin:8mm}header,nav,.me-bar,.me-info,footer,.toast{display:none!important}main{padding:0}.me-kertas{border:0;padding:0;overflow:visible}}",
"<style>\nmain{max-width:none;padding-left:20px;padding-right:20px}\n/* rev51: bilah alat menempel di bawah header saat di-scroll, jadi tombol kembali selalu terjangkau */\n.me-bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;position:sticky;top:var(--atas-h,58px);z-index:25;margin:0 -10px 14px;padding:10px 14px;border:1px solid var(--garis);border-radius:var(--r-s);background:color-mix(in srgb,var(--kartu) 94%,transparent);backdrop-filter:blur(8px);box-shadow:0 4px 14px rgba(15,30,60,.08)}.me-bar h1{margin:0 8px 0 0;font-size:20px}.me-bar .tgl{font-weight:600;min-width:150px;text-align:center}\n.me-info{color:var(--redup);font-size:13px;margin:0 0 14px}\n@media print{@page{size:A3 landscape;margin:8mm}header,nav,.me-bar,.me-info,footer,.toast{display:none!important}main{padding:0}.me-kertas{border:0;padding:0;overflow:visible}}"
],
[
"</script>\n{% include \"me48_tabel.html\" %}\n{% if cetak %}<script>addEventListener(\"load\",()=>setTimeout(()=>window.print(),400))</script>{% endif %}\n{% endblock %}",
"</script>\n{% include \"me48_tabel.html\" %}\n<script>\n/* [rev 51] tinggi header -> posisi bilah menempel; bila dibuka dengan #jHH: jam itu disorot dan diletakkan di DASAR layar (jam-jam sebelumnya terlihat di atasnya) */\n(function(){const H=document.querySelector(\".atas\"),R=document.documentElement,set=()=>R.style.setProperty(\"--atas-h\",(H?H.offsetHeight:58)+\"px\");set();addEventListener(\"resize\",set);\n const m=location.hash.match(/^#j(\\d\\d)$/),r=m&&document.getElementById(\"j\"+m[1]);if(!r)return;\n const baris=[r];for(let x=r,i=0;i<4&&x.nextElementSibling;i++){x=x.nextElementSibling;baris.push(x)}   // 4 baris jam + baris sandi\n baris.forEach(t=>t.classList.add(\"tgt\"));\n const geser=()=>scrollTo(0,Math.max(0,baris[baris.length-1].getBoundingClientRect().bottom+scrollY-innerHeight+16));\n addEventListener(\"load\",()=>{geser();setTimeout(geser,200)})})();\n</script>\n{% if cetak %}<script>addEventListener(\"load\",()=>setTimeout(()=>window.print(),400))</script>{% endif %}\n{% endblock %}"
]
],
"web/static/me48.css": [
[
".me td.k-w1,.me td.k-w2,.me td.k-ww{background:rgba(214,230,251,.35)}.me tr.zb td.k-w1,.me tr.zb td.k-w2,.me tr.zb td.k-ww{background:rgba(214,230,251,.55)}\n.me tr.sandi td{text-align:left;font:11.5px ui-monospace,Consolas,monospace;color:#1d2a38;background:#f4f1e6;white-space:normal;word-break:break-all;border-top:0;padding:4px 8px}\n.me tr:target td,.me tr:target+tr+tr+tr+tr td{outline:0}.me tr.b1:target td{background:#fff3b0!important}\n@media print{.me,.me *{-webkit-print-color-adjust:exact;print-color-adjust:exact}}\n",
".me td.k-w1,.me td.k-w2,.me td.k-ww{background:rgba(214,230,251,.35)}.me tr.zb td.k-w1,.me tr.zb td.k-w2,.me tr.zb td.k-ww{background:rgba(214,230,251,.55)}\n.me tr.sandi td{text-align:left;font:11.5px ui-monospace,Consolas,monospace;color:#1d2a38;background:#f4f1e6;white-space:normal;word-break:break-all;border-top:0;padding:4px 8px}\n.me tr.tgt td{background:#fff3b0!important}   /* [rev 51] seluruh blok jam target (4 baris + sandi) */\n@media print{.me,.me *{-webkit-print-color-adjust:exact;print-color-adjust:exact}}\n"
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
        print("TIDAK ADA   web/me48_tabel.html - rev 50 belum terpasang / bukan folder proyek"); raise SystemExit(1)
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
            bak = p.with_name(p.name + ".rev51.bak")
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
            if "Rev 51" in s:
                print("sudah       handoff")
            else:
                k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
                s = (s[:k].rstrip("\n") + "\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n" + CAT
                s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>51", s, count=1)
                s = re.sub(r"(Terakhir diperbarui\s*:\s*)[\d-]+", r"\g<1>2026-12-05", s, count=1)
                tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
