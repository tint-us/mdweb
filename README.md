# MarkItDown Web Converter

Aplikasi web Dockerized untuk mengonversi berbagai format dokumen menjadi **Markdown** menggunakan [Microsoft MarkItDown](https://github.com/microsoft/markitdown). Dibangun dengan **Python FastAPI** dan antarmuka **Tailwind CSS** dark-mode yang minimalis.

Aplikasi ini dilindungi halaman login berbasis session cookie, dikonfigurasi penuh melalui variabel `.env`, sehingga mudah dipindahkan dari mesin **Dev** ke **Prod**.

---

## Fitur

- Konversi dokumen ke Markdown langsung di antarmuka web.
- Drag-and-drop / file picker dengan validasi ukuran file.
- Output Markdown mentah dalam panel monospace.
- Tombol **Copy MD** (clipboard) dan **Download .md**.
- Autentikasi login (session cookie, `HttpOnly`, `SameSite=Lax`, dukungan `HTTPS_ONLY`).
- Konfigurasi via `.env` untuk migrasi Dev → Prod tanpa mengubah kode.
- Container Docker dengan `restart: unless-stopped`.

### Format File yang Didukung

`.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.csv`, `.json`, `.xml`, `.html`, `.txt`, `.zip`, `.epub`, `.mp3`, `.wav`

---

## Struktur Proyek

```
.
├── .env.example         # Template konfigurasi
├── .env                 # Konfigurasi aktif (jangan di-commit)
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
└── app
    ├── main.py
    └── templates
        ├── login.html
        └── index.html
```

---

## Konfigurasi `.env`

Salin template terlebih dahulu:

```bash
cp .env.example .env
```

| Variabel        | Deskripsi                                                                                  | Contoh                        |
| --------------- | ------------------------------------------------------------------------------------------ | ----------------------------- |
| `APP_PORT`      | Port host yang dipublikasikan. Container tetap berjalan di port internal `8000`.           | `8086`                        |
| `APP_USERNAME`  | Username untuk login halaman web.                                                          | `admin`                       |
| `APP_PASSWORD`  | Password untuk login. Gunakan password kuat untuk Prod.                                    | `GantiPasswordKuat123!`       |
| `SECRET_KEY`    | Kunci rahasia untuk menandatangani session cookie. **Ganti di Prod.**                      | `openssl rand -hex 32`        |
| `MAX_UPLOAD_MB` | Batas ukuran file yang dapat diunggah (dalam MB).                                          | `50`                          |
| `HTTPS_ONLY`    | Jika `true`, cookie hanya dikirim lewat HTTPS. Set `true` bila berada di balik HTTPS/Proxy. | `false`                       |

### Generate `SECRET_KEY`

```bash
openssl rand -hex 32
```

Salin hasilnya ke `SECRET_KEY` di `.env`. Nilai ini menghasilkan 64 karakter hex.

> **Catatan:** `.env` sudah terdaftar di `.gitignore` sehingga tidak akan ikut ter-commit. Jangan pernah membagikan `.env` berisi kredensial Prod.

---

## Deploy di Mesin Dev

1. **Masuk ke direktori proyek**

   ```bash
   cd /path/ke/markitdown-web
   ```

2. **Siapkan file `.env`** (jika belum ada)

   ```bash
   cp .env.example .env
   ```

3. **Build dan jalankan container**

   ```bash
   docker compose up -d --build
   ```

4. **Verifikasi container berjalan**

   ```bash
   docker compose ps
   docker compose logs -f markitdown-web
   ```

5. **Akses aplikasi** di `http://localhost:8086` (sesuai `APP_PORT`), lalu login dengan kredensial `APP_USERNAME` / `APP_PASSWORD`.

---

## Migrasi / Deploy Ulang ke Mesin Prod

Migrasi dapat dilakukan dengan dua cara. Keduanya berakhir pada langkah `docker compose up -d --build` yang sama.

### Cara A — Via Git (clone / pull)

Di mesin Prod:

```bash
# Pertama kali
git clone <URL_REPOSITORI> markitdown-web
cd markitdown-web

# Untuk update berikutnya
git pull
```

Karena `.env` tidak di-commit, buat `.env` baru di Prod (langkah konfigurasi di bawah).

### Cara B — Copy Direktori

Dari mesin Dev:

```bash
rsync -av --exclude '.env' --exclude '__pycache__' --exclude '.venv' \
  ./markitdown-web/ user@prod-host:/opt/markitdown-web/
```

Atau gunakan `scp`/`tar` sesuai kebutuhan. Pastikan `.env` **dibuat ulang** di Prod, bukan disalin dari Dev.

### Langkah Konfigurasi Prod (wajib)

1. **Buat `.env` di Prod**

   ```bash
   cp .env.example .env
   ```

2. **Sesuaikan nilai untuk Prod** — buka `.env` dan ubah:

   - `APP_PORT` → port publik yang diinginkan (mis. `80`/`443` bila di belakang reverse proxy, atau port lain).
   - `APP_USERNAME` / `APP_PASSWORD` → kredensial baru yang kuat.
   - `SECRET_KEY` → hasil `openssl rand -hex 32` **yang baru**.
   - `MAX_UPLOAD_MB` → sesuai kebijakan server Prod.
   - `HTTPS_ONLY=true` bila aplikasi diakses lewat HTTPS (disarankan untuk Prod).

3. **Build dan jalankan**

   ```bash
   docker compose up -d --build
   ```

4. **Verifikasi**

   ```bash
   docker compose ps
   docker compose logs --tail=50 markitdown-web
   curl -I http://localhost:<APP_PORT>/
   ```

   `GET /` seharusnya mengembalikan `303` redirect ke `/login`.

> **Penting:** Jika Prod menggunakan reverse proxy (Nginx/Caddy/Traefik) dengan HTTPS, set `HTTPS_ONLY=true`. Bila mengakses langsung via HTTP biasa (tanpa TLS), biarkan `HTTPS_ONLY=false` agar session cookie tetap berfungsi.

---

## Operasional Harian

| Kebutuhan                | Perintah                                              |
| ------------------------ | ----------------------------------------------------- |
| Cek status container     | `docker compose ps`                                   |
| Lihat log (real-time)    | `docker compose logs -f markitdown-web`               |
| Lihat log (50 baris)     | `docker compose logs --tail=50 markitdown-web`        |
| Restart aplikasi         | `docker compose restart markitdown-web`               |
| Hentikan container       | `docker compose down`                                 |
| Hentikan + hapus volume  | `docker compose down -v`                              |

### Update Kode

```bash
git pull                      # atau copy file terbaru
docker compose up -d --build  # rebuild image & recreate container
```

### Ganti Password / Kredensial

1. Edit `.env`, ubah `APP_PASSWORD` (dan/atau `APP_USERNAME`).
2. Terapkan ulang:

   ```bash
   docker compose up -d --force-recreate
   ```

3. Logout dari browser lalu login kembali dengan kredensial baru.

> Perubahan `SECRET_KEY` akan membatalkan semua session aktif; semua pengguna harus login ulang.

---

## Lisensi

Proyek ini memanfaatkan pustaka open-source [Microsoft MarkItDown](https://github.com/microsoft/markitdown).
