import argparse
import csv
import math
import os
import sys

#set default untuk kolom, kondisi yang dikenal, token kosong, dan dataset
KOLOM = ("id", "arrival", "condition", "need_days", "verified")
KONDISI_DIKENAL = {"OK", "DAMAGED"}
TOKEN_KOSONG = {"", "none", "null", "na", "n/a", "unknown", "?"}
DATASET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "K04_REUSE_HUB.csv")


# 1. Baca CSV (None = gagal dibaca)
def baca_csv(nama_file):
    if not os.path.exists(nama_file):
        print(f"[BERHENTI AMAN] File '{nama_file}' tidak ditemukan.")
        return None
    with open(nama_file, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            print("[BERHENTI AMAN] Header CSV kosong atau file tidak valid.")
            return None
        kurang = [k for k in KOLOM if k not in reader.fieldnames]
        if kurang:
            print(f"[BERHENTI AMAN] Kolom wajib tidak ditemukan di CSV: {', '.join(kurang)}")
            return None
        return [dict(row) for row in reader]


# 2. Validasi (data bermasalah dicatat, tidak dipaksa jadi benar)
def kosong(nilai):
    return nilai is None or str(nilai).strip().lower() in TOKEN_KOSONG


def ke_angka(nilai, tipe):#fungsi untuk mengubah nilai menjadi angka (int atau float) dan memeriksa apakah valid
    if isinstance(nilai, bool):
        return None
    try:
        angka = tipe(nilai.strip())
    except ValueError:
        return None
    if isinstance(angka, float) and not math.isfinite(angka):
        return None
    return angka


def validasi(raw):
    errors = []
    # Minimisasi data (R-03 Privacy): hanya 5 kolom yang dipakai
    diabaikan = sorted(k for k in raw if k is not None and k not in KOLOM)
    if None in raw:#cek apakah ada kolom yang tidak memiliki header
        errors.append("jumlah kolom baris melebihi header")

    book_id = (raw["id"] or "").strip()
    if not book_id:#cek apakah ada nilai kosong pada kolom id
        errors.append("id kosong/missing")

    arrival = None
    if kosong(raw["arrival"]):#cek apakah ada nilai kosong pada kolom arrival
        errors.append("arrival missing/unknown")
    else:
        arrival = ke_angka(raw["arrival"], int)
        if arrival is None or arrival < 0:
            errors.append(f"arrival invalid ({raw['arrival']!r})")
            arrival = None

    cond = None
    if kosong(raw["condition"]):#cek apakah ada nilai kosong pada kolom condition
        errors.append("condition missing/unknown")
    else:
        cond = raw["condition"].strip().upper()
        if cond not in KONDISI_DIKENAL:#cek jika ada kondisi yang tidak dikenal
            errors.append(f"condition tidak dikenal ({raw['condition']!r})")

    verified = None
    if kosong(raw["verified"]):#cek apakah ada nilai kosong pada kolom verified
        errors.append("verified missing/unknown")
    else:
        verified = ke_angka(raw["verified"], int)
        if verified not in (0, 1):#cek jika nilai verified bukan 0 atau 1
            errors.append(f"verified invalid ({raw['verified']!r}, harus 0 atau 1)")
            verified = None

    need = None
    if kosong(raw["need_days"]):#cek apakah ada nilai kosong pada kolom need_days
        errors.append("need_days missing/unknown")
    else:
        need = ke_angka(raw["need_days"], float)
        if need is None:#validasi untuk memastikan need_days adalah angka finite
            errors.append(f"need_days invalid ({raw['need_days']!r}, bukan angka finite)")
        elif need < 0:#validasi untuk memastikan need_days tidak negatif
            errors.append(f"need_days negatif ({need})")

    return {#return dictionary yang berisi data yang sudah divalidasi
        "id": book_id or "<INVALID_ID>",
        "arrival": arrival,
        "condition": cond,
        "need_days": need,
        "verified": verified,
        "errors": errors,
        "diabaikan": diabaikan,
        "baris_rusak": None in raw,
    }


# 3. Rule Engine (R1 - R5 + R0-Guard)
def putuskan(b, keputusan, rule, alasan, constraint, jejak=None):
    grup = {"PRIORITAS": 0, "BIASA": 1, "REVIEW": 2}[keputusan]#untuk menentukan grup berdasarkan keputusan
    b.update(keputusan=keputusan, rule=rule, alasan=alasan, grup=grup, constraint=constraint)
    b["checks"].append(f"{rule if rule != 'R0' else 'R0-Guard'} COCOK ({jejak or alasan})")


def evaluasi(b, id_duplikat=False):#cek berdasarkan rule yang sudah ditetapkan
    cond, verified, need = b["condition"], b["verified"], b["need_days"]
    cek = b["checks"] = []

    # ID duplikat mengalahkan semua aturan lain
    if id_duplikat:
        putuskan(b, "REVIEW", "R0", f"R0-Guard: ID duplikat '{b['id']}' -> eskalasi REVIEW",
                 "Safety Guard: ID duplikat tidak boleh masuk rekomendasi otomatis", "id duplikat")
        return

    # Baris bergeser (mis. desimal ditulis "2,1") tidak boleh ditebak
    if b["baris_rusak"]:
        putuskan(b, "REVIEW", "R0", "R0-Guard: Baris CSV rusak (kolom berlebih) -> eskalasi REVIEW",
                 "Safety Guard: Data bergeser tidak boleh lolos rekomendasi", "kolom berlebih")
        return

    if cond != "OK":
        if cond is None:
            alasan = "R1: Kondisi missing/unknown (!= OK)"
        elif cond not in KONDISI_DIKENAL:
            alasan = f"R1: Kondisi tidak dikenal '{cond}' (!= OK)"
        else:
            alasan = f"R1: Kondisi {cond} != OK"
        putuskan(b, "REVIEW", "R1", alasan, "Constraint 1: Buku dengan condition != OK harus REVIEW")
        return
    cek.append("R1 tidak (condition == OK)")

    if verified != 1:
        alasan = ("R2: Belum verifikasi (verified != 1)" if verified == 0
                  else "R2: Status verified missing/invalid (!= 1)")
        putuskan(b, "REVIEW", "R2", alasan, "Constraint 1: Buku belum terverifikasi/invalid harus REVIEW")
        return
    cek.append("R2 tidak (verified == 1)")

    if need is None or need < 0:
        alasan = ("R3: need_days hilang/tidak valid" if need is None
                  else f"R3: need_days negatif ({need:g})")
        putuskan(b, "REVIEW", "R3", alasan, "Constraint 1: need_days hilang/negatif/invalid harus REVIEW")
        return
    cek.append(f"R3 tidak (need_days = {need:g} >= 0)")

    if b["id"] == "<INVALID_ID>" or b["arrival"] is None:
        putuskan(b, "REVIEW", "R0", "R0-Guard: Integritas id/arrival invalid -> eskalasi REVIEW",
                 "Safety Guard: Data korup/sensor tidak terbaca tidak boleh lolos rekomendasi",
                 "; ".join(b["errors"]))
    elif need <= 2:
        putuskan(b, "PRIORITAS", "R4", f"R4: Layak dan need_days ({need:g}) <= 2",
                 "Constraint 2: Item PRIORITAS didahulukan sebelum BIASA", f"{need:g} <= 2")
    else:
        cek.append(f"R4 tidak ({need:g} > 2)")
        putuskan(b, "BIASA", "R5", f"R5: Layak dan need_days ({need:g}) > 2",
                 "Constraint 2 & 3: Klasifikasi deterministik tanpa identitas manusia", f"{need:g} > 2")


def penjelasan(b):
    status = f"INVALID ({'; '.join(b['errors'])})" if b["errors"] else "VALID"
    teks = (
        f"[{b['id']}] Validasi={status} | "
        f"Keputusan={b['keputusan']} (grup={b['grup']}, rule={b['rule']}) | "
        f"Trace: {' -> '.join(b['checks'])} | {b['constraint']}"
    )
    if b["diabaikan"]:
        teks += f" | Note: Atribut di luar skema diabaikan (R-03 Privacy): {', '.join(b['diabaikan'])}"
    return teks


def evaluasi_semua(data):
    buku, sudah_ada = [], set()
    for raw in data:
        b = validasi(raw)
        duplikat = b["id"] != "<INVALID_ID>" and b["id"] in sudah_ada
        if duplikat:
            b["errors"].append(f"id duplikat ({b['id']})")
        sudah_ada.add(b["id"])
        evaluasi(b, duplikat)
        buku.append(b)
    return buku


def urutkan(buku):
    # Kunci urut (grup, arrival, id); arrival invalid ditaruh paling akhir
    urut = sorted(buku, key=lambda b: (b["grup"], b["arrival"] is None, b["arrival"] or 0, b["id"]))
    rekomendasi = [b["id"] for b in urut if b["grup"] != 2]
    review = [b["id"] for b in urut if b["grup"] == 2]
    return urut, rekomendasi, review


# 4. Update State (RECOMPUTE + Audit Log)
def update_state(data, i, ubah, audit_log):
    buku_lama = evaluasi_semua(data)
    data[i].update(ubah)
    buku_baru = evaluasi_semua(data)
    lama, baru = buku_lama[i], buku_baru[i]
    audit_log.append({
        "id": baru["id"],
        "perubahan": dict(ubah),
        "sebelum": f"{lama['keputusan']} ({lama['alasan']})",
        "sesudah": f"{baru['keputusan']} ({baru['alasan']})",
        "rekomendasi_sebelum": urutkan(buku_lama)[1],
        "rekomendasi_sesudah": urutkan(buku_baru)[1],
    })
    return baru


def cetak_audit(a):
    print(f"\n[SEBELUM] {a['id']}: {a['sebelum']} | Rekomendasi: {a['rekomendasi_sebelum']}")
    print(f"[EVENT]   Data diubah: {a['perubahan']}")
    print("[AKSI]    RECOMPUTE (klasifikasi ulang + urut ulang)")
    print(f"[SESUDAH] {a['id']}: {a['sesudah']} | Rekomendasi: {a['rekomendasi_sesudah']}")


# 5. Cetak 3 Tahap (Urutan Asli -> Setelah Di-sort -> Explanation Trace)
def jalankan(data):
    if not data:
        print("Data kosong (0 record).")
        return [], []

    buku = evaluasi_semua(data)

    print("\n1. URUTAN TABEL:")
    for b in buku:
        print(f"{b['id']} | {b['keputusan']} | {b['alasan']}")

    urut, rekomendasi, review = urutkan(buku)
    print("\n2. SETELAH DI-SORT:")
    for b in urut:
        print(f"{b['id']} (arrival={b['arrival']}) | {b['keputusan']} | {b['alasan']}")

    print("\nRekomendasi:", rekomendasi)
    print("Review     :", review)

    print("\n3. EXPLANATION TRACE:")
    for b in buku:
        print(" -", penjelasan(b))

    return buku, rekomendasi


# 6. Pengujian T1-T9 (sesuai rencana uji P14) + REG (uji ulang revisi)
def buat(id="X", arrival="1", condition="OK", need_days="1", verified="1"):
    return {"id": id, "arrival": arrival, "condition": condition,
            "need_days": need_days, "verified": verified}


def hasil_satu(**isi):
    b = evaluasi_semua([buat(**isi)])[0]
    return b["keputusan"], b["rule"]


def hasil_daftar(data):
    return urutkan(evaluasi_semua(data))[1:]


def uji_gangguan():
    data, log = baca_csv(DATASET), []
    update_state(data, 4, {"need_days": "5"}, log)
    a = log[0]
    return a["rekomendasi_sesudah"], a["sebelum"].split()[0], a["sesudah"].split()[0], len(log)


def uji():
    rusak = buat(need_days="2", verified="1")
    rusak[None] = ["1"]  # meniru baris CSV dengan satu kolom berlebih
    kasus = [
        ("T1", "Normal", "Dataset A-F", lambda: hasil_daftar(baca_csv(DATASET)),
         (["B", "E", "A", "D"], ["C", "F"])),
        ("T2", "Boundary", "need_days=2", lambda: hasil_satu(need_days="2"), ("PRIORITAS", "R4")),
        ("T3", "Boundary", "need_days=2.1", lambda: hasil_satu(need_days="2.1"), ("BIASA", "R5")),
        ("T4", "Invalid", "need_days=-1", lambda: hasil_satu(need_days="-1"), ("REVIEW", "R3")),
        ("T5", "Missing", "need_days=None", lambda: hasil_satu(need_days="None"), ("REVIEW", "R3")),
        ("T6", "Konflik", "DAMAGED, verified=0, need=1",
         lambda: hasil_satu(condition="DAMAGED", verified="0"), ("REVIEW", "R1")),
        ("T7", "Gangguan", "need_days E: 2 -> 5", uji_gangguan,
         (["B", "A", "D", "E"], "PRIORITAS", "BIASA", 1)),
        ("T8", "Tie-break", "Z dan M, arrival sama",
         lambda: hasil_daftar([buat(id="Z"), buat(id="M")]), (["M", "Z"], [])),
        ("T9", "Data kosong", "0 record", lambda: hasil_daftar([]), ([], [])),
        ("REG", "Revisi", "baris kolom berlebih",
         lambda: (evaluasi_semua([rusak])[0]["keputusan"],), ("REVIEW",)),
    ]

    lulus = 0
    for kode, kategori, masukan, fungsi, expected in kasus:
        actual = fungsi()
        ok = actual == expected and fungsi() == actual  # dijalankan 2x: deterministik
        lulus += ok
        print(f"\n{kode} [{kategori}] {'PASS' if ok else 'FAIL'}")
        print(f"  Input   : {masukan}")
        print(f"  Expected: {expected}")
        print(f"  Actual  : {actual}")
    print(f"\nHASIL: {lulus}/{len(kasus)} PASS")
    return lulus == len(kasus)


# ================= MAIN =================
parser = argparse.ArgumentParser(
    description="REUSE-HUB: Model-Based Reflex Agent Penyaluran Buku Sumbangan"
)
parser.add_argument("--csv", help="Path file CSV input (default: prompt interaktif / K04_REUSE_HUB.csv)")
parser.add_argument("--no-interactive", action="store_true",
                    help="Jalankan evaluasi sekali tanpa loop input interaktif")
parser.add_argument("--test", action="store_true", help="Jalankan pengujian T1-T9")
args = parser.parse_args()

if args.test:
    sys.exit(0 if uji() else 1)

file_csv = args.csv
if file_csv is None:
    file_csv = input("Nama file CSV (tekan Enter untuk pakai 'K04_REUSE_HUB.csv'): ").strip() or DATASET

data = baca_csv(file_csv)
buku, rekomendasi = jalankan(data) if data is not None else ([], [])
audit_log = []

# Program terus berputar mengingat state terbaru sampai user menekan Enter kosong
while buku and not args.no_interactive:
    target = input("\nMasukkan ID buku yang diubah (atau tekan Enter untuk selesai): ").strip()
    if not target:
        if audit_log:
            print("\nAUDIT LOG:")
            for a in audit_log:
                print(f" - {a['id']}: {a['sebelum']} -> {a['sesudah']}")
        print("Program selesai.")
        break

    for i, b in enumerate(buku):
        if b["id"] == target:
            print(f"\n-- Update Buku {b['id']} (tekan Enter jika nilai tidak diubah) --")
            print("Panduan Aturan:")
            print("  * Condition : OK (layak) | DAMAGED / selain OK -> REVIEW (R1)")
            print("  * Verified  : 1 (sah)    | 0 / selain 1         -> REVIEW (R2)")
            print("  * Need_days : <= 2 -> PRIORITAS (R4) | > 2 -> BIASA (R5) | < 0 / None -> REVIEW (R3)")

            cond = input(f"\nCondition [{b['condition']}] (OK / DAMAGED): ").strip()
            need = input(f"Need_days [{b['need_days']}] (angka / None): ").strip()
            verif = input(f"Verified  [{b['verified']}] (1 / 0): ").strip()

            ubah = {k: v for k, v in
                    (("condition", cond), ("need_days", need), ("verified", verif)) if v}
            if not ubah:
                print("[INFO] Tidak ada perubahan nilai.")
                break

            baru = update_state(data, i, ubah, audit_log)
            cetak_audit(audit_log[-1])
            if baru["errors"]:
                print(f"[ESKALASI AMAN] Input invalid/unknown terdeteksi: {baru['errors']}")
            if baru["keputusan"] == "REVIEW":
                print("[ESKALASI] Tidak direkomendasikan, perlu ditinjau petugas.")
            buku, _ = jalankan(data)
            break
    else:
        print(f"[INFO] ID '{target}' tidak ditemukan. State tetap aman.")