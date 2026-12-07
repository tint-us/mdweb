# MarkItDown Web Converter

[Bahasa Indonesia](#bahasa-indonesia) · [English](#english)

---

## Bahasa Indonesia

Aplikasi web Dockerized untuk mengonversi berbagai format dokumen menjadi **Markdown** menggunakan [Microsoft MarkItDown](https://github.com/microsoft/markitdown). Dibangun dengan **Python FastAPI** dan antarmuka **Tailwind CSS** dark-mode yang minimalis.

Aplikasi ini mendukung dua mode operasi yang dikonfigurasi lewat `.env`:

- **Mode Dengan Login** (`AUTH_ENABLED=true`) — dilindungi halaman login berbasis session cookie.
- **Mode Tanpa Login** (`AUTH_ENABLED=false`) — cocok untuk jaringan internal/terpercaya, langsung membuka halaman konverter.

Antarmuka tersedia dalam **Bahasa Indonesia (ID)** dan **English (EN)** melalui tombol pilihan bahasa di pojok kanan atas.

Repository: `https://github.com/tint-us/mdweb` · Direktori deploy: `/opt/mdweb`

### Deskripsi & Fitur Utama

- Konversi dokumen ke Markdown langsung di antarmuka web.
- Drag-and-drop / file picker dengan validasi ukuran file (`MAX_UPLOAD_MB`) dan validasi format di sisi server.
- Output Markdown mentah dalam panel monospace.
- Tombol **Copy MD** (clipboard) dan **Download .md**.
- Opsi bahasa **ID/EN** di pojok kanan atas (preferensi disimpan di session).
- Autentikasi login opsional (session cookie, `SameSite=Lax`, dukungan `HTTPS_ONLY`).
- Mode tanpa login untuk jaringan internal (tombol Logout otomatis disembunyikan).
- Konfigurasi penuh via `.env` untuk migrasi Dev → Prod tanpa mengubah kode.
- Container Docker dengan `restart: unless-stopped`.

#### Format File yang Didukung

`.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.csv`, `.json`, `.xml`, `.html`, `.txt`, `.zip`, `.epub`, `.mp3`, `.wav`

> Dukungan format mengikuti kemampuan MarkItDown dengan ekstraksi `markitdown[all]` (PDF, DOCX, XLSX, PPTX, HTML, CSV, JSON, XML, ZIP, EPUB, audio, dan lainnya).

### Struktur Proyek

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

### Parameter Konfigurasi (`.env`)

Salin template terlebih dahulu:

```bash
cp .env.example .env
```

| Variabel        | Deskripsi                                                                                             | Nilai Default                  |
| --------------- | ----------------------------------------------------------------------------------------------------- | ------------------------------ |
| `APP_PORT`      | Port host yang dipublikasikan ke publik. Container tetap berjalan di port internal `8000`.            | `8086`                         |
| `AUTH_ENABLED`  | `true`/`false` — mengaktifkan atau menonaktifkan halaman login. Parsing case-insensitive.            | `true`                         |
| `APP_USERNAME`  | Username login. Hanya dipakai saat `AUTH_ENABLED=true`.                                                | `admin`                        |
| `APP_PASSWORD`  | Password login. Hanya dipakai saat `AUTH_ENABLED=true`. Gunakan password kuat untuk Prod.             | `GantiPasswordKuat123!`        |
| `SECRET_KEY`    | Kunci rahasia untuk menandatangani session cookie. **Wajib diganti di Prod.**                         | `ganti-dengan-random-hex-64…` |
| `MAX_UPLOAD_MB` | Batas maksimal ukuran file upload (dalam MB).                                                         | `50`                           |
| `HTTPS_ONLY`    | `true`/`false` — jika `true`, cookie hanya dikirim lewat HTTPS (di belakang reverse proxy/Tunnel).    | `false`                        |

#### Generate `SECRET_KEY`

```bash
openssl rand -hex 32
```

Salin hasilnya (64 karakter hex) ke `SECRET_KEY` di `.env`.

> **Catatan:** `.env` sudah terdaftar di `.gitignore` sehingga tidak ikut ter-commit. Jangan pernah membagikan `.env` berisi kredensial Prod.

### Panduan Instalasi & Deploy dari GitHub ke `/opt/mdweb`

#### 1. Clone repository

```bash
git clone https://github.com/tint-us/mdweb.git /opt/mdweb
```

#### 2. Masuk ke direktori & siapkan `.env`

```bash
cd /opt/mdweb
cp .env.example .env
openssl rand -hex 32   # salin hasilnya ke SECRET_KEY di .env
```

#### 3. Pilih mode konfigurasi

Mode Dengan Login (`AUTH_ENABLED=true`) — rekomendasi untuk akses publik:

```env
APP_PORT=8086
AUTH_ENABLED=true
APP_USERNAME=admin
APP_PASSWORD=GantiPasswordKuat123!
SECRET_KEY=<hasil openssl rand -hex 32>
MAX_UPLOAD_MB=50
HTTPS_ONLY=false
```

Mode Tanpa Login (`AUTH_ENABLED=false`) — jaringan internal / terpercaya:

```env
APP_PORT=8086
AUTH_ENABLED=false
APP_USERNAME=admin
APP_PASSWORD=GantiPasswordKuat123!
SECRET_KEY=<hasil openssl rand -hex 32>
MAX_UPLOAD_MB=50
HTTPS_ONLY=false
```

> Pada mode tanpa login, `APP_USERNAME`/`APP_PASSWORD` diabaikan, route `/login` & `/logout` otomatis redirect ke `/`, dan navbar menampilkan badge `Auth: Disabled`.

#### Mengubah port publish

Cukup ubah `APP_PORT` di `.env`, misalnya `APP_PORT=8090`, lalu recreate container. Container secara internal tetap di port `8000`.

#### 4. Jalankan container

```bash
docker compose up -d --build
```

Akses aplikasi di `http://localhost:8086` (sesuai `APP_PORT`).

Alternatif: override parameter langsung via CLI (tanpa edit `.env`):

```bash
APP_PORT=8090 AUTH_ENABLED=false docker compose up -d --build
```

> Override environment variabel seperti ini hanya berlaku selama perintah dijalankan; untuk konfigurasi permanen tetap update `.env`.

### Cara Update dari Repo & Operasional Harian

Update kode dari repository:

```bash
cd /opt/mdweb && git pull origin main && docker compose up -d --build
```

Operasional harian:

| Kebutuhan             | Perintah                                          |
| --------------------- | ------------------------------------------------- |
| Cek status container  | `docker compose ps`                               |
| Lihat log (real-time) | `docker compose logs -f`                          |
| Lihat log (50 baris)  | `docker compose logs --tail=50 markitdown-web`    |
| Restart service       | `docker compose restart markitdown-web`           |
| Hentikan container    | `docker compose down`                             |
| Hentikan + hapus volume | `docker compose down -v`                        |

#### Ganti Password / Kredensial

1. Edit `.env`, ubah `APP_PASSWORD` (dan/atau `APP_USERNAME`).
2. Terapkan ulang:

   ```bash
   docker compose up -d --force-recreate
   ```

3. Logout dari browser lalu login kembali dengan kredensial baru.

> Perubahan `SECRET_KEY` akan membatalkan semua session aktif; semua pengguna harus login ulang.

### Verifikasi Cepat

```bash
# Mode login (AUTH_ENABLED=true)
curl -I http://localhost:8086/        # mengharapkan 303 redirect ke /login

# Mode tanpa login (AUTH_ENABLED=false)
curl -I http://localhost:8086/        # mengharapkan 200 OK
```

### Lisensi

Proyek ini memanfaatkan pustaka open-source [Microsoft MarkItDown](https://github.com/microsoft/markitdown).

---

## English

A Dockerized web application that converts documents into **Markdown** using [Microsoft MarkItDown](https://github.com/microsoft/markitdown). Built with **Python FastAPI** and a minimalist dark-mode **Tailwind CSS** interface.

The application supports two operating modes configured via `.env`:

- **Login mode** (`AUTH_ENABLED=true`) — protected by a session-cookie-based login page.
- **No-login mode** (`AUTH_ENABLED=false`) — suitable for internal/trusted networks; opens the converter directly.

The interface is available in **Bahasa Indonesia (ID)** and **English (EN)** via the language selector in the top-right corner.

Repository: `https://github.com/tint-us/mdweb` · Deploy directory: `/opt/mdweb`

### Features

- Convert documents to Markdown directly in the web interface.
- Drag-and-drop / file picker with file-size validation (`MAX_UPLOAD_MB`) and server-side format validation.
- Raw Markdown output in a monospace panel.
- **Copy MD** (clipboard) and **Download .md** buttons.
- **ID/EN** language selector in the top-right corner (preference stored in the session).
- Optional login authentication (session cookie, `SameSite=Lax`, `HTTPS_ONLY` support).
- No-login mode for internal networks (Logout button hidden automatically).
- Full configuration via `.env` for Dev → Prod migration without code changes.
- Docker container with `restart: unless-stopped`.

#### Supported File Formats

`.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.csv`, `.json`, `.xml`, `.html`, `.txt`, `.zip`, `.epub`, `.mp3`, `.wav`

> Format support follows MarkItDown capabilities with `markitdown[all]` extraction (PDF, DOCX, XLSX, PPTX, HTML, CSV, JSON, XML, ZIP, EPUB, audio, and more).

### Project Structure

```
.
├── .env.example         # Configuration template
├── .env                 # Active configuration (do not commit)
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

### Configuration Parameters (`.env`)

Copy the template first:

```bash
cp .env.example .env
```

| Variable        | Description                                                                                           | Default                        |
| --------------- | ----------------------------------------------------------------------------------------------------- | ------------------------------ |
| `APP_PORT`      | Host port published publicly. The container still listens on internal port `8000`.                     | `8086`                         |
| `AUTH_ENABLED`  | `true`/`false` — enable or disable the login page. Case-insensitive parsing.                           | `true`                         |
| `APP_USERNAME`  | Login username. Only used when `AUTH_ENABLED=true`.                                                     | `admin`                        |
| `APP_PASSWORD`  | Login password. Only used when `AUTH_ENABLED=true`. Use a strong password in production.               | `GantiPasswordKuat123!`        |
| `SECRET_KEY`    | Secret used to sign the session cookie. **Must be changed in production.**                             | `ganti-dengan-random-hex-64…` |
| `MAX_UPLOAD_MB` | Maximum upload file size (in MB).                                                                       | `50`                           |
| `HTTPS_ONLY`    | `true`/`false` — when `true`, cookies are only sent over HTTPS (behind a reverse proxy/Tunnel).        | `false`                        |

#### Generate `SECRET_KEY`

```bash
openssl rand -hex 32
```

Copy the result (64 hex characters) into `SECRET_KEY` in `.env`.

> **Note:** `.env` is already listed in `.gitignore` and is never committed. Never share a `.env` containing production credentials.

### Installation & Deployment from GitHub to `/opt/mdweb`

#### 1. Clone the repository

```bash
git clone https://github.com/tint-us/mdweb.git /opt/mdweb
```

#### 2. Enter the directory & prepare `.env`

```bash
cd /opt/mdweb
cp .env.example .env
openssl rand -hex 32   # copy the result into SECRET_KEY in .env
```

#### 3. Choose the configuration mode

Login mode (`AUTH_ENABLED=true`) — recommended for public access:

```env
APP_PORT=8086
AUTH_ENABLED=true
APP_USERNAME=admin
APP_PASSWORD=GantiPasswordKuat123!
SECRET_KEY=<result of openssl rand -hex 32>
MAX_UPLOAD_MB=50
HTTPS_ONLY=false
```

No-login mode (`AUTH_ENABLED=false`) — internal / trusted network:

```env
APP_PORT=8086
AUTH_ENABLED=false
APP_USERNAME=admin
APP_PASSWORD=GantiPasswordKuat123!
SECRET_KEY=<result of openssl rand -hex 32>
MAX_UPLOAD_MB=50
HTTPS_ONLY=false
```

> In no-login mode, `APP_USERNAME`/`APP_PASSWORD` are ignored, `/login` & `/logout` redirect to `/`, and the navbar shows the `Auth: Disabled` badge.

#### Changing the published port

Simply change `APP_PORT` in `.env`, e.g. `APP_PORT=8090`, then recreate the container. The container still listens on internal port `8000`.

#### 4. Run the container

```bash
docker compose up -d --build
```

Open the app at `http://localhost:8086` (matching `APP_PORT`).

Alternative: override parameters directly via CLI (without editing `.env`):

```bash
APP_PORT=8090 AUTH_ENABLED=false docker compose up -d --build
```

> Environment variable overrides like this only apply while the command runs; for permanent configuration, update `.env`.

### Updating from the Repository & Daily Operations

Update code from the repository:

```bash
cd /opt/mdweb && git pull origin main && docker compose up -d --build
```

Daily operations:

| Task                  | Command                                          |
| --------------------- | ------------------------------------------------ |
| Check container status | `docker compose ps`                             |
| View logs (real-time) | `docker compose logs -f`                         |
| View logs (50 lines)  | `docker compose logs --tail=50 markitdown-web`   |
| Restart service       | `docker compose restart markitdown-web`          |
| Stop container        | `docker compose down`                            |
| Stop + remove volumes | `docker compose down -v`                         |

#### Change Password / Credentials

1. Edit `.env`, change `APP_PASSWORD` (and/or `APP_USERNAME`).
2. Re-apply:

   ```bash
   docker compose up -d --force-recreate
   ```

3. Log out in the browser, then log in again with the new credentials.

> Changing `SECRET_KEY` invalidates all active sessions; every user must log in again.

### Quick Verification

```bash
# Login mode (AUTH_ENABLED=true)
curl -I http://localhost:8086/        # expect 303 redirect to /login

# No-login mode (AUTH_ENABLED=false)
curl -I http://localhost:8086/        # expect 200 OK
```

### License

This project uses the open-source [Microsoft MarkItDown](https://github.com/microsoft/markitdown) library.
