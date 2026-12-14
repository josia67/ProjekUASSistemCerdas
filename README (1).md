# REUSE-HUB: Model-Based Reflex Agent Penyaluran Buku Sumbangan (Kelompok K04)

Prototipe **Pertemuan 15 — Sistem Cerdas (DAIS21W)**, Program Studi Informatika, Universitas Sanata Dharma.

---

## 1. Ringkasan Tujuan & Arsitektur Sistem
**REUSE-HUB Agent** adalah sistem pendukung keputusan berbasis aturan (*Model-Based Reflex Agent*) dengan evaluasi prioritas berurutan (`R0-Guard` hingga `R5`) dan pengurutan deterministik untuk menyusun antrean rekomendasi penyaluran buku sumbangan kampus.

* **Tujuan:** Menyaring buku yang tidak layak atau datanya bermasalah ke daftar `REVIEW` secara konservatif, serta mengurutkan buku yang layak ke daftar `Rekomendasi` berdasarkan tingkat urgensi (`PRIORITAS` vs `BIASA`), urutan kedatangan (`arrival`), dan pemecah seri alfabetis (`id`).
* **Batas Kewenangan (Human Oversight):** Agen hanya menghasilkan rekomendasi keputusan simulasi dan *explanation trace*. Verifikasi fisik buku, perbaikan data invalid, penentuan penerima akhir, dan penyerahan fisik buku tetap menjadi wewenang petugas.

---

## 2. Struktur Berkas Pengumpulan (`K04_NamaKelompok_P15.zip`)
* `ReuseHubAgent.py` — Skrip utama prototipe agen (mencakup pembacaan CSV, validasi, *rule engine* `R0–R5`, *explanation trace*, pembaruan *state* & *audit log*, serta pengujian otomatis `T1–T9` + `REG`).
* `K04_REUSE_HUB.csv` — Dataset awal simulasi berisi 6 record buku (`A` s.d. `F`).
* `README.md` — Panduan instalasi, lingkungan eksekusi, reproduksibilitas, sumber data, dan log tim.
* `SYSTEM_CARD.pdf` — Ringkasan *System Card* (maksimum 1 halaman) yang memuat tujuan, input-output, kemampuan, batasan, risiko (`R-01` s.d. `R-04`), dan kontrol *human oversight*.
* `Laporan_P15_K04.pdf` — Dokumentasi lengkap Pertemuan 15 (bukti hasil normal, tabel 10 kasus uji, *fault injection & recovery*, revisi berbasis bukti & *mutation test*, serta evaluasi dampak).

---

## 3. Lingkungan Eksekusi, Dependensi & Reproducibility
* **Bahasa & Versi Python:** Python 3.10 atau lebih baru (diuji pada **Python 3.12.3**).
* **Dependensi Eksternal:** Tidak ada (**0 pustaka pihak ketiga**). Seluruh kode hanya menggunakan *Python Standard Library* (`argparse`, `csv`, `math`, `os`, `sys`).
* **Koneksi Internet / API Eksternal:** Tidak diperlukan; berjalan 100% *offline* di lokal.
* **Seed / Determinisme:** Tidak menggunakan bilangan acak (`seed = N/A`). Evaluasi aturan dan pengurutan menggunakan kunci deterministik `(grup, arrival, id)` sehingga masukan yang sama selalu menghasilkan keluaran identik.

---

## 4. Cara Menjalankan dari Kernel / Terminal Bersih
Pastikan berkas `ReuseHubAgent.py` dan `K04_REUSE_HUB.csv` berada pada direktori kerja yang sama, lalu jalankan perintah berikut dari terminal bersih:

1. **Menjalankan seluruh pengujian otomatis (`T1–T9` dan uji regresi `REG`):**
   ```bash
   python3 ReuseHubAgent.py --test
   ```
   *Keluaran yang diharapkan:* Seluruh 10 kasus uji berstatus `PASS` (`HASIL: 10/10 PASS`) dengan *exit code* `0`.

2. **Menjalankan evaluasi dataset normal satu kali (mode non-interaktif):**
   ```bash
   python3 ReuseHubAgent.py --csv K04_REUSE_HUB.csv --no-interactive
   ```
   *Keluaran yang diharapkan:*
   * `Rekomendasi: ['B', 'E', 'A', 'D']`
   * `Review     : ['C', 'F']`
   * Disertai tabel urutan awal, hasil pengurutan, dan *explanation trace* tiap record.

3. **Menjalankan mode interaktif (simulasi *fault injection* & pembaruan *state*):**
   ```bash
   python3 ReuseHubAgent.py --csv K04_REUSE_HUB.csv
   ```
   *(Atau jalankan `python3 ReuseHubAgent.py` lalu tekan `Enter` untuk memuat `K04_REUSE_HUB.csv` secara otomatis).* Masukkan ID buku yang ingin diubah (misalnya `E` atau `B`) untuk melihat proses `SEBELUM -> EVENT -> AKSI (RECOMPUTE) -> SESUDAH` dan catatan *audit log*, lalu tekan `Enter` kosong untuk mengakhiri sesi.

---

## 5. Arsitektur Modular Kode (`ReuseHubAgent.py`)
| Komponen | Fungsi | Tanggung Jawab |
| :--- | :--- | :--- |
| **Input** | `baca_csv()` | Membaca CSV (`utf-8-sig`) dan berhenti aman jika berkas, header, atau kolom wajib hilang. |
| **Validasi** | `kosong()`, `ke_angka()`, `validasi()` | Memeriksa tipe, rentang $\ge 0$, kode dikenal (`OK`/`DAMAGED`, `0`/`1`), token kosong, serta menyaring 5 kolom skema (`R-03 Privacy`). |
| **Keputusan & Urut** | `putuskan()`, `evaluasi()`, `evaluasi_semua()`, `urutkan()` | Mengevaluasi aturan prioritas `R0-Guard` hingga `R5` tanpa *hard-code* ID dan mengurutkan berdasarkan `(grup, arrival, id)`. |
| **Penjelasan** | `penjelasan()` | Menyusun *explanation trace* aturan yang lolos/gagal beserta *constraint* yang berlaku. |
| **State & Feedback** | `update_state()`, `cetak_audit()` | Menghitung ulang keputusan (`RECOMPUTE`) saat fakta berubah dan mencatat *audit log*. |
| **Output & Uji** | `jalankan()`, `uji()` | Mencetak 3 tahap evaluasi dan menjalankan 10 kasus pengujian otomatis. |

---

## 6. Sumber Data, Risiko & Log Penggunaan AI
* **Data & Sumber:** Dataset `K04_REUSE_HUB.csv` merupakan data sintetis internal yang dirancang oleh Kelompok K04 sesuai rancangan Pertemuan 14. Dataset tidak memuat data pribadi (tanpa nama, NIM, maupun kontak pemohon) dan hanya memakai 5 atribut teknis (`id`, `arrival`, `condition`, `need_days`, `verified`).
* **Ringkasan Risiko & Batasan:**
  * `R-01` (*Fairness & Transparansi*): Klasifikasi deterministik berbasis kondisi & urgensi tanpa atribut identitas, dilengkapi *explanation trace*.
  * `R-02` (*Safety & Human Oversight*): Nilai kosong, invalid, atau tidak dikenal dialihkan ke `REVIEW`; keputusan akhir tetap di tangan petugas.
  * `R-03` (*Privasi*): Kolom tambahan di luar 5 skema wajib otomatis diabaikan dan tidak memengaruhi keputusan.
  * `R-04` (*Keandalan*): Proteksi baris CSV rusak/duplikat lewat `R0-Guard`, berhenti aman saat skema tidak lengkap, serta pencatatan *audit log*.
* **Log Penggunaan AI & Sumber Referensi:**
  * *Sumber Utama:* Proposal & *Expected Result* Pertemuan 14 Kelompok K04, serta Modul Pertemuan 15 Sistem Cerdas (DAIS21W), Universitas Sanata Dharma.
  * *Penggunaan AI:* Asisten AI dimanfaatkan untuk membantu peninjauan struktur modular kode Python, pengecekan *edge case* validasi input, dan penyusunan draf dokumentasi. Seluruh logika aturan, skenario uji, eksekusi program, dan verifikasi hasil dilakukan serta diperiksa langsung oleh anggota kelompok.

---

## 7. Pembagian Peran & Kontribusi Anggota Kelompok K04
* **Anggota A (Memimpin Tes):** Nama Lengkap / NIM — Menyusun dan memverifikasi 10 kasus uji (`T1–T9` + `REG`), pengujian determinisme, serta *mutation test*.
* **Anggota B (Integrasi Kode):** Nama Lengkap / NIM — Mengintegrasikan modul validasi, *rule engine* `R0–R5`, *audit log*, dan antarmuka CLI pada `ReuseHubAgent.py`.
* **Anggota C (Penjelasan & Dampak):** Nama Lengkap / NIM — Menyusun *explanation trace*, skenario *fault injection & recovery*, evaluasi dampak terhadap baseline FIFO, serta *System Card*.
