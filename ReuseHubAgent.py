import csv
import os


# 1. Baca CSV
def baca_csv(nama_file):
    if not os.path.exists(nama_file):
        print("File tidak ditemukan.")
        return []
    data = []
    with open(nama_file, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            need = row["need_days"].strip()
            data.append({
                "id": row["id"].strip(),
                "arrival": int(row["arrival"]),
                "condition": row["condition"].strip(),
                "need_days": None if need in ("", "None") else float(need),
                "verified": int(row["verified"]),
            })
    return data


# 2. Rule Engine (R1 - R5)
def evaluasi(b):
    if b["condition"].upper() != "OK":
        b["keputusan"], b["alasan"], b["grup"] = "REVIEW", "R1: Kondisi != OK", 2
    elif b["verified"] != 1:
        b["keputusan"], b["alasan"], b["grup"] = "REVIEW", "R2: Belum verifikasi", 2
    elif b["need_days"] is None or b["need_days"] < 0:
        b["keputusan"], b["alasan"], b["grup"] = "REVIEW", "R3: need_days invalid", 2
    elif b["need_days"] <= 2:
        b["keputusan"], b["alasan"], b["grup"] = "PRIORITAS", "R4: need_days <= 2", 0
    else:
        b["keputusan"], b["alasan"], b["grup"] = "BIASA", "R5: need_days > 2", 1


# 3. Cetak 2 Tahap (Urutan Asli -> Setelah Di-sort)
def jalankan(buku):
    if not buku:
        print("Data kosong (0 record).")
        return

    for b in buku:
        evaluasi(b)

    print("\n1. URUTAN TABEL:")
    for b in buku:
        print(f"{b['id']} | {b['keputusan']} | {b['alasan']}")

    urut = sorted(buku, key=lambda b: (b["grup"], b["arrival"], b["id"]))
    print("\n2. SETELAH DI-SORT:")
    for b in urut:
        print(f"{b['id']} | {b['keputusan']} | {b['alasan']}")

    print("\nRekomendasi:", [b["id"] for b in urut if b["grup"] != 2])
    print("Review     :", [b["id"] for b in urut if b["grup"] == 2])


# ================= MAIN =================
file_csv = input("Nama file CSV (tekan Enter untuk pakai 'dataset_buku.csv'): ").strip() or "dataset_buku.csv"
buku = baca_csv(file_csv)
jalankan(buku)

# Program terus berputar mengingat state terbaru sampai user menekan Enter kosong
while buku:
    target = input("\nMasukkan ID buku yang diubah (atau tekan Enter untuk selesai): ").strip()
    if not target:
        print("Program selesai.")
        break

    for b in buku:
        if b["id"] == target:
            lama = b["keputusan"]
            print(f"\n-- Update Buku {b['id']} (tekan Enter jika nilai tidak diubah) --")
            print("Panduan Aturan:")
            print("  * Condition : OK (layak) | DAMAGED / selain OK -> REVIEW (R1)")
            print("  * Verified  : 1 (sah)    | 0 / selain 1         -> REVIEW (R2)")
            print("  * Need_days : <= 2 -> PRIORITAS (R4) | > 2 -> BIASA (R5) | < 0 / None -> REVIEW (R3)")

            cond = input(f"\nCondition [{b['condition']}] (OK / DAMAGED): ").strip()
            need = input(f"Need_days [{b['need_days']}] (angka / None): ").strip()
            verif = input(f"Verified  [{b['verified']}] (1 / 0): ").strip()

            if cond:
                b["condition"] = cond
            if need:
                b["need_days"] = None if need.lower() == "none" else float(need)
            if verif:
                b["verified"] = int(verif)

            evaluasi(b)
            print(f"\n[AUDIT] {b['id']}: {lama} -> {b['keputusan']} ({b['alasan']})")
            jalankan(buku)
            break
    else:
        print("ID tidak ditemukan.")