# Improvement: Gambar Tetap Terbawa ke Markdown

Status: **BELUM diimplementasi** — catatan desain untuk dikerjakan lain waktu.

## Latar Belakang

Saat ini konverter memakai `MarkItDown(enable_plugins=False).convert_local(tmp_path)` yang
**tidak** mengembalikan gambar ke Markdown:

| Format   | Perlakuan MarkItDown terhadap gambar                          |
|----------|---------------------------------------------------------------|
| PDF      | Gambar dibuang, hanya teks + layout.                          |
| DOCX     | Hanya alt-text placeholder (via `mammoth`), file image hilang.|
| PPTX     | Gambar dibuang, hanya teks slide.                             |
| HTML     | `<img>` jadi `![alt](src)` tetapi `src` tetap URL/path asli.  |
| Lainnya  | Tidak relevan.                                                |

Akibatnya gambar tidak "terbawa" saat diunduh sebagai `.md`. Perlu lapisan ekstraksi
gambar **sendiri** di aplikasi, bukan sekadar opsi MarkItDown.

## Tiga Opsi Desain

### Opsi A — Inline base64 (selalu satu file .md)

Ekstrak gambar, encode base64, sisipkan `![gambar N](data:image/png;base64,...)`.

- **Kelebihan:** satu file `.md` mandiri, gambar benar-benar terbawa, bisa dibuka di mana saja.
- **Kekurangan:** ukuran `.md` membengkak (bisa puluhan MB untuk dokumen banyak gambar).

### Opsi B — Ekstrak ke folder + ZIP

Simpan gambar ke `assets/`, Markdown pakai path relatif `![](assets/img1.png)`,
endpoint mengembalikan `.zip` (`output.md` + folder `assets/`).

- **Kelebihan:** ramping, rapi, MD mudah dibaca.
- **Kekurangan:** bukan lagi satu file `.md`; user harus unzip.

### Opsi C — Hybrid (REKOMENDASI)

- Total gambar **< ambang (mis. 5 MB)** → **inline base64** (Opsi A).
- Total gambar **≥ ambang** → otomatis **ZIP** (Opsi B).
- Frontend menyesuaikan: tombol berubah jadi "Download .zip" saat response ZIP.

Paling seimbang antara "gambar terbawa" dan tidak membengkakkan file.

## Rencana Implementasi (Opsi C)

### 1. Ekstraksi gambar per format

- **DOCX / PPTX / XLSX** (semua Office = ZIP):
  buka dengan `zipfile`, ambil entri `word/media/*`, `ppt/media/*`, `xl/media/*`.
  Tanpa library tambahan, cepat, andal.
- **PDF**: pakai `pypdfium2` (sudah tersedia via pdfplumber).
  Pendekatan sederhana: render tiap halaman jadi PNG (bagus untuk dokumen scan).
  Catatan: hasilnya gambar full-page, bukan objek gambar asli.
- **HTML**: gambar eksternal (`http(s)`) diambil via `requests` (sudah ada) lalu encode;
  gambar `data:` di-skip (sudah inline).

### 2. Penyisipan gambar ke Markdown

- **DOCX/PPTX/XLSX**: tambahkan bagian **"Lampiran Gambar"** di akhir dokumen.
  (Memetakan gambar ke paragraf persisnya butuh parsing lanjut — ditunda.)
- **PDF**: gambar halaman disisipkan setelah teks halaman terkait (jika render per halaman).
- **HTML**: ganti `src` eksternal dengan data URI base64.

### 3. Batas ukuran & fallback

- Hitung total byte gambar setelah encode.
- `< GAMBAR_INLINE_MAX_MB` (default 5) → inline base64 di JSON `{ filename, markdown }`.
- `>= ambang` → bangun ZIP di memori (`io.BytesIO`) berisi `output.md` + `assets/`,
  kembalikan sebagai respons `application/zip`.
- Tambah variabel `.env` opsional: `GAMBAR_INLINE_MAX_MB=5`.

### 4. Frontend (`app/templates/index.html`)

- Deteksi `Content-Type` respons:
  - `application/json` → tampilkan markdown di textarea + tombol Copy/Download `.md` (seperti sekarang).
  - `application/zip` → sembunyikan textarea (atau tampilkan ringkasan), tombol jadi **Download `.zip`**.
- Tetap pertahankan JavaScript murni tanpa build step.

### 5. Berkas yang disentuh

- `app/main.py` — util `extract_images()`, `insert_images()`, `build_zip()`, cabang di `/api/convert`.
- `app/templates/index.html` — penanganan respons JSON vs ZIP.
- `.env.example` + `.env` — tambah `GAMBAR_INLINE_MAX_MB=5`.
- `docker-compose.yml` — teruskan env baru.
- `README.md` — dokumentasi perilaku gambar, batas inline, dan fallback ZIP.

### 6. Verifikasi

- Siapkan file uji: DOCX ber-gambar, PDF ber-gambar, HTML dengan `<img>` eksternal.
- Smoke test: login → convert → pastikan gambar muncul (`data:` untuk inline / ada di ZIP).
- Uji file besar untuk memicu jalur fallback ZIP.

## Keterbatasan yang Diketahui

- **PDF**: render halaman jadi PNG, bukan ekstraksi objek gambar asli (butuh OCR/library berat untuk yang lebih presisi).
- **Penempatan**: gambar DOCX/PPTX umumnya di akhir ("Lampiran Gambar"), bukan persis di posisi semula.
- **Ukuran**: dokumen banyak gambar besar bisa menghasilkan `.md`/ZIP besar — karena itu ambang + fallback wajib.

## Langkah Cepat Saat Mau Dikerjakan

1. Implement Opsi C di `app/main.py` (mulai dari ekstraksi Office via zipfile — paling mudah).
2. Tambah `GAMBAR_INLINE_MAX_MB` ke env & compose.
3. Update frontend + README.
4. `docker compose up -d --build` lalu smoke test dengan file ber-gambar.