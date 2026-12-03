# -*- coding: utf-8 -*-
"""Rev 44: cegah pengisian melambat ekstrem (lalu gagal di Jenis Awan Rendah) akibat jendela Chrome tersembunyi/diminimalkan.
Jalankan dari folder proyek:   python terapkan_rev44.py        (aman diulang, tahan CRLF)
Yang diubah HANYA V7SATU.py (cadangan: V7SATU.py.rev44.bak, dibuat sekali) + satu entri di docs/SYNOP_UPGRADE_HANDOFF.txt.
PERHATIAN: V7SATU.py dikemas ke SynopWorker.exe -> setelah skrip ini jalankan build_exe.bat lalu ganti folder aplikasi (data & .env jangan ditimpa).
Prasyarat: rev 40 sudah terpasang (fungsi pra_pilih_tanggal ada)."""
import re
import shutil
from pathlib import Path

TARGET = "V7SATU.py"
MARK = "def pastikan_jendela_tampak"
CAT = ("  [2026-11-26] Rev 44 - V7SATU.py: kegagalan 'Jenis Awan Rendah' (log 17:59 UTC 11:00; selalu di langkah ini) dianalisis. BUKTI pada log+snapshot: (1) di percobaan 1 langkah 'Cuaca, visibilitas, tutupan total'\n"
       "               memakan 66,9 dtk (normal 7,5) dan 'Awan rendah' 272 dtk (normal 2,5) -> total sekitar 5,5 menit, kelipatan ~60 dtk; sesudah itu langkah yang sama kembali 1,8 dtk; percobaan 2 (halaman\n"
       "               dimuat ulang) 14 dtk total tanpa masalah; (2) screenshot memperlihatkan SEMUA menu dropdown lama (jam, observer, ww, w1, w2, CL, NCL) masih tergambar terbuka padahal DOM di HTML snapshot\n"
       "               menyatakan semuanya display:none -> mesin gambar/timer Chrome terhenti, bukan elemen web yang salah. Pola ini = halaman TERSEMBUNYI (jendela diminimalkan / tab lain aktif): Chrome membatasi\n"
       "               timer halaman tersembunyi hingga 1x per MENIT (IntensiveWakeUpThrottling, berlaku sesudah tersembunyi >5 menit). Flag rev 29 (CalculateNativeWinOcclusion dsb.) hanya menangani jendela yang\n"
       "               TERTUTUP jendela lain, bukan yang diminimalkan. Setiap klik/menunggu 3-5 dtk (verifikasi opsi, buka menu) lewat batas -> TimeoutException di langkah pertama yang bergantung timer web (Jenis).\n"
       "               Kemungkinan jendela bot kembali normal begitu pengguna menyentuh Chrome (sekitar 18:04). KESIMPULAN: sama seperti hipotesis pengguna soal jendela, tetapi yang mengena langkah ISI, bukan hanya tanggal.\n"
       "               Perbaikan: (a) flag IntensiveWakeUpThrottling ikut dimatikan (di bawah chrome.anti_throttle); (b) pastikan_jendela_tampak(): bila document.visibilityState != 'visible', jendela dipulihkan\n"
       "               (Browser.setWindowBounds normal->maximized + Page.bringToFront; hanya bila tersembunyi, jadi tidak merebut fokus bila jendela sudah tampak) dipanggil pada pemeriksaan -180 dtk dan tepat sebelum\n"
       "               'Eksekusi dimulai'; (c) config chrome.pulihkan_jendela: false mematikan (b). Tidak menyentuh logika pemilihan dropdown. BELUM teruji di Chrome asli.\n"
       "               Uji: minimalkan Chrome bot saat menunggu; di log harus muncul 'Jendela Chrome tersembunyi ... dipulihkan' lalu pengisian 8-14 dtk. Bila kegagalan masih terjadi dengan jendela tampak, kirim\n"
       "               baris '📶 Latensi' + snapshot; langkah berikut: tunggu popup lama tertutup + cek elementFromPoint sebelum klik Jenis.\n"
       "               Berikutnya: build_exe.bat ulang (V7SATU ada di SynopWorker.exe).\n")

LAMA_FITUR = '''fitur = "PasswordLeakDetection,PasswordCheck" + (",CalculateNativeWinOcclusion" if anti else "")'''
BARU_FITUR = '''fitur = "PasswordLeakDetection,PasswordCheck" + (",CalculateNativeWinOcclusion,IntensiveWakeUpThrottling" if anti else "")   # [rev 44] + IntensiveWakeUpThrottling'''

FUNGSI = '''def pastikan_jendela_tampak(drv=None, konteks=""):
    """[rev 44] Halaman Chrome yang TERSEMBUNYI (jendela diminimalkan / tab lain aktif) dibatasi Chrome: timer web hanya jalan ~1x per menit,
    sehingga pengisian melambat ekstrem (66 dtk, 272 dtk) dan klik/menunggu 3-5 dtk gagal (Jenis Awan Rendah). Bila tersembunyi, jendela dipulihkan.
    Tidak melakukan apa pun bila halaman sudah tampak (tidak merebut fokus). Tak pernah melempar galat. config: chrome.pulihkan_jendela."""
    drv = drv or driver
    if not bool((CFG.get("chrome", {}) or {}).get("pulihkan_jendela", True)):
        return True
    try:
        if drv.execute_script("return document.visibilityState") == "visible":
            return True
    except Exception:
        return True   # tak terbaca: biarkan alur normal/pemulihan sesi menanganinya
    print(f"\\n⚠️ Jendela Chrome tersembunyi/diminimalkan{(' (' + konteks + ')') if konteks else ''}; ditampilkan kembali agar halaman tidak diperlambat Chrome")
    try:
        wid = drv.execute_cdp_cmd("Browser.getWindowForTarget", {})["windowId"]
        drv.execute_cdp_cmd("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}})
        drv.execute_cdp_cmd("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "maximized"}})
    except Exception:
        try:
            drv.maximize_window()
        except Exception:
            pass
    try:
        drv.execute_cdp_cmd("Page.bringToFront", {})
    except Exception:
        pass
    akhir = time.time() + 3
    while time.time() < akhir:
        try:
            if drv.execute_script("return document.visibilityState") == "visible":
                print("✅ Jendela Chrome dipulihkan (halaman tampak)")
                return True
        except Exception:
            break
        time.sleep(0.2)
    print("⚠️ Halaman masih tersembunyi setelah dipulihkan; pengisian tetap dilanjutkan")
    return False


'''
JANGKAR_FUNGSI = "def pra_pilih_tanggal(tanggal, aktif):"

LAMA_PRACEK = '''                    sesi_dicek = True
                    print()
                    _ok_s, _muat = pastikan_sesi(notifier, slot0)
'''
BARU_PRACEK = '''                    sesi_dicek = True
                    print()
                    pastikan_jendela_tampak(driver, "pemeriksaan sesi")   # [rev 44]
                    _ok_s, _muat = pastikan_sesi(notifier, slot0)
'''
LAMA_MULAI = '''            print("\\n🚀 Eksekusi dimulai...")
'''
BARU_MULAI = '''            pastikan_jendela_tampak(driver, "sebelum eksekusi")   # [rev 44] jendela bisa diminimalkan lagi sesudah pemeriksaan sesi
            print("\\n🚀 Eksekusi dimulai...")
'''


def terapkan(s):
    """Teks baru, atau None bila sudah terpasang. ValueError bila teks tak dikenali (berkas tidak disentuh)."""
    if MARK in s:
        return None
    for lama in (LAMA_FITUR, JANGKAR_FUNGSI, LAMA_PRACEK, LAMA_MULAI):
        if s.count(lama) != 1:
            raise ValueError(lama.strip()[:50])
    s = s.replace(LAMA_FITUR, BARU_FITUR).replace(JANGKAR_FUNGSI, FUNGSI + JANGKAR_FUNGSI)
    return s.replace(LAMA_PRACEK, BARU_PRACEK).replace(LAMA_MULAI, BARU_MULAI)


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
            print("GAGAL      ", TARGET, "- teks tidak dikenali (%s; rev 40 sudah terpasang?); berkas TIDAK diubah" % e); gagal += 1; baru = None
        if baru is None and not gagal:
            print("sudah      ", TARGET)
        elif baru is not None:
            bak = p.with_name(p.name + ".rev44.bak")
            if not bak.exists():
                shutil.copy2(p, bak)
            tulis(p, baru, nl); print("DIPASANG   ", TARGET, "- cadangan:", bak.name)
    H = Path("docs/SYNOP_UPGRADE_HANDOFF.txt")
    if H.exists() and not gagal:
        s, nl = baca(H)
        if "Rev 44" in s:
            print("sudah       handoff")
        else:
            k = s.rfind("\n" + "#" * 80 + "\n#  AKHIR FILE")
            s = (s[:k].rstrip("\n") + "\n" + CAT + s[k:]) if k >= 0 else s.rstrip("\n") + "\n" + CAT
            s = re.sub(r"(Revisi catatan\s*:\s*)\d+", r"\g<1>44", s, count=1)
            tulis(H, s, nl); print("DIPASANG    handoff")
    print("\nSELESAI - jalankan build_exe.bat (V7SATU ada di SynopWorker.exe), lalu ganti folder aplikasi tanpa menimpa data/.env" if not gagal else "\n%d berkas GAGAL" % gagal)
