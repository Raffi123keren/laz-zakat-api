# REST API Tata Kelola Penerimaan Zakat dan Infak

Proyek UAS Praktek Mata Kuliah **Integrasi Sistem (System Integration)** — Program Studi Teknologi Informasi, Universitas Muhammadiyah Gombong.

Dibangun menggunakan **Python FastAPI**, **SQLAlchemy**, **Pydantic v2**, dan **SQLite** dengan dokumentasi interaktif otomatis (**Swagger / OpenAPI**).

## Fitur & Endpoint

### 1. Kelola Data Muzakki / Donatur
- `POST /api/donatur` — Menambahkan donatur baru (`nama`, `nomor_hp`, `email`, `alamat`).
- `GET /api/donatur` — Menampilkan seluruh daftar donatur.
- `GET /api/donatur/{id}` — Menampilkan detail donatur beserta riwayat transaksinya.

### 2. Kelola Penerimaan Zakat & Infak
- `POST /api/penerimaan` — Mencatat transaksi baru dengan validasi:
  - `id_donatur`: harus mengacu ke donatur yang terdaftar.
  - `jenis_dana`: `ZAKAT_FITRAH`, `ZAKAT_MAAL`, `INFAK_TERIKAT`, atau `INFAK_TIDAK_TERIKAT`.
  - `metode_pembayaran`: `TUNAI`, `TRANSFER_BANK`, atau `QRIS`.
  - `no_rekening` & `nama_bank`: **wajib diisi** jika `metode_pembayaran` adalah `TRANSFER_BANK`.
  - `nominal`: wajib lebih besar dari `0`.
  - `ref_number`: di-generate otomatis oleh sistem (`LAZ-YYYYMMDD-XXXXXX`).
- `GET /api/penerimaan` — Menampilkan daftar transaksi dengan dukungan query filter:
  - `jenis_dana`
  - `tgl_mulai` (`YYYY-MM-DD`)
  - `tgl_akhir` (`YYYY-MM-DD`)
  - `status` (`MENUNGGU_VERIFIKASI`, `TERVERIFIKASI`, `DIBATALKAN`)
- `GET /api/penerimaan/{id_or_ref}` — Menampilkan detail transaksi berdasarkan `id` atau `ref_number`.
- `PUT /api/penerimaan/{id}` — Mengubah/mengoreksi data transaksi sebelum diverifikasi.
- `DELETE /api/penerimaan/{id}` — Membatalkan transaksi (*soft delete*: status berubah menjadi `DIBATALKAN`).

### 3. Ringkasan & Laporan Penerimaan
- `GET /api/laporan/ringkasan` — Menampilkan total penerimaan per `jenis_dana` dan total keseluruhan dana terkumpul (transaksi `DIBATALKAN` tidak dihitung). Mendukung filter opsional `tgl_mulai` dan `tgl_akhir`.

## Struktur Repositori

```text
laz-zakat-api/
├── app/
│   ├── __init__.py
│   ├── main.py              # Entry point FastAPI & exception handlers
│   ├── config.py            # Konfigurasi environment (.env)
│   ├── database.py          # Koneksi SQLAlchemy & SQLite
│   ├── models.py            # Model tabel Donatur & Penerimaan
│   ├── schemas.py           # Skema validasi Pydantic v2
│   └── routers/
│       ├── __init__.py
│       ├── donatur.py       # Endpoint /api/donatur
│       ├── penerimaan.py    # Endpoint /api/penerimaan
│       └── laporan.py       # Endpoint /api/laporan/ringkasan
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Cara Menjalankan Secara Lokal

1. **Clone repositori** dan masuk ke foldernya:
   ```bash
   git clone https://github.com/<username>/<nama-repositori>.git
   cd <nama-repositori>
   ```

2. **Buat dan aktifkan virtual environment**:
   - Windows (PowerShell/CMD):
     ```bash
     python -m venv venv
     venv\Scripts\activate
     ```
   - Linux / macOS:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Salin file konfigurasi environment**:
   - Windows:
     ```bash
     copy .env.example .env
     ```
   - Linux / macOS:
     ```bash
     cp .env.example .env
     ```

5. **Jalankan server**:
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Buka dokumentasi interaktif (Swagger UI)** di browser:
   - Swagger UI: `http://127.0.0.1:8000/docs`
   - ReDoc: `http://127.0.0.1:8000/redoc`

Database SQLite (`zakat_laz.db`) akan dibuat secara otomatis saat server pertama kali dijalankan.

## Contoh Payload Pengujian

### 1. Tambah Donatur (`POST /api/donatur`)
```json
{
  "nama": "Ahmad Fauzi",
  "nomor_hp": "081234567890",
  "email": "ahmad.fauzi@email.com",
  "alamat": "Jl. Pemuda No. 12, Gombong"
}
```

### 2. Catat Penerimaan (`POST /api/penerimaan`)
```json
{
  "id_donatur": 1,
  "jenis_dana": "ZAKAT_MAAL",
  "metode_pembayaran": "TRANSFER_BANK",
  "no_rekening": "1234567890",
  "nama_bank": "BSI",
  "nominal": 500000,
  "tgl_transaksi": "2026-12-29",
  "keterangan": "Zakat maal tahunan"
}
```
