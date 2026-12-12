import csv

def baca_dataset_csv(nama_file):
    daftar_buku = []
    with open(nama_file, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            teks_need = row["need_days"].strip()
            if teks_need == "" or teks_need.lower() == "none":
                need_days = None
            else:
                need_days = float(teks_need)

            buku = {
                "id": row["id"].strip(),
                "arrival": int(row["arrival"].strip()),
                "condition": row["condition"].strip(),
                "need_days": need_days,
                "verified": int(row["verified"].strip()),
            }
            daftar_buku.append(buku)
    return daftar_buku