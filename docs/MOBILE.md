# Klien Flutter — spesifikasi

Status: **spesifikasi, belum diimplementasikan.** Keputusan: `docs/adr/0005-flutter-klien-tambahan.md`.

Implementasi menunggu dua hal: hasil gate HP PWA (`TK-007a`, `TK-008`) dan konfirmasi platform HP Faqih. Estimasi di dokumen ini **belum masuk jadwal MVP** (Jalur B 16,0 hari, `docs/TASKS.md`) tanpa keputusan Faqih.

Flutter adalah klien **tambahan**. PWA (`frontend/`) tetap didistribusikan dan tetap acuan NFR-1. Server tidak berubah untuk V1.

## Asumsi belum terkonfirmasi

| Kode | Asumsi | Catatan |
|---|---|---|
| M-A1 | **HP utama Faqih = Android.** | ASUMSI. Pertanyaan terbuka 1 (`docs/RISKS.md`) belum dijawab. Tabel gate di `docs/DECISIONS.md` menyebut perangkat uji `TK-007a` "poco-x6-pro-5g, Android", tetapi itu belum konfirmasi platform utama. |
| M-A2 | URL server yang dimasukkan di aplikasi sama persis dengan `APP_ORIGIN` server. | Syarat opsi A (cek `Origin`). Bila Faqih memakai lebih dari satu alamat (domain dan tailnet), hanya satu yang cocok. |
| M-A3 | Satu pengguna, satu server aktif per perangkat pada satu waktu. | Daftar server boleh lebih dari satu, kredensial terpisah per server. |
| M-A4 | Distribusi Android lewat APK di GitHub Releases, tanpa Play Store. | Butuh keystore signing di luar repo. |

## Cakupan V1

Masuk V1:

1. **Konfigurasi URL server.** Wajib `https://`. URL lain ditolak sebelum request apa pun. URL dinormalisasi: skema dan host huruf kecil, tanpa path, tanpa garis miring akhir, port hanya bila bukan 443.
2. **Login dan logout.** `POST /api/v1/auth/login` dengan password; `POST /api/v1/auth/logout` mencabut sesi di server.
3. **Quick-capture.** `POST /api/v1/transactions` (expense): `amount`, `account_id`, opsional `merchant`, `note`, `category_id`. Daftar akun asset dan kategori diambil dari `GET /accounts` dan `GET /categories`.
4. **Daftar saldo akun.** `GET /api/v1/accounts`: saldo tampilan, `cash_available`, total liabilitas, `snapshot_stale`. Hanya tampil, tanpa perhitungan di klien.

Tidak masuk V1:

- Offline capture atau antrean lokal (A-8, T-07). Tanpa jaringan → tampilkan error, tidak menyimpan transaksi.
- Integrasi Wagent.
- Flutter Web (ditolak di ADR 0005).
- Transfer, pembayaran SPayLater, snapshot, rekonsiliasi, kategori baru. Tetap lewat PWA.
- Cache data keuangan di perangkat (lihat Penyimpanan).

## Target platform (bertahap)

Setiap target punya prasyarat, pengujian, dan estimasi sendiri. Estimasi adalah batas atas kasar tanpa buffer, belum diverifikasi, dan **terpisah** dari jadwal MVP.

### 1. Android (pertama)

| Aspek | Isi |
|---|---|
| Prasyarat build | Flutter SDK stabil, Android SDK + build-tools, JDK sesuai Gradle. Bisa di laptop Linux. |
| Signing | Keystore rilis dibuat sekali, disimpan **di luar repo** (backup terenkripsi). Password keystore lewat env saat build. Kehilangan keystore = APK baru tidak bisa memperbarui instalasi lama. |
| Distribusi | APK bertanda tangan di GitHub Releases, dengan SHA-256 di catatan rilis. Install manual (sideload). |
| Pengujian | Uji wajib (bagian bawah) di emulator dan di HP fisik Android. |
| Estimasi | 4,0 hari: scaffold + konfigurasi server 0,5; auth + secure storage 1,0; capture 1,0; daftar saldo 0,5; uji wajib + build rilis + signing 1,0. |

### 2. iOS (bersyarat)

| Aspek | Isi |
|---|---|
| Prasyarat build | macOS dengan Xcode. Tidak bisa dibangun di Linux. |
| Signing | Akun Apple Developer berbayar untuk memasang di perangkat lebih dari masa provisioning gratis dan untuk TestFlight. |
| Distribusi | TestFlight atau ad-hoc. |
| Pengujian | Uji wajib di simulator dan perangkat iOS. |
| Estimasi | 1,5 hari setelah Android selesai (penyesuaian platform, signing, uji). Tidak termasuk pengadaan Mac atau akun. |
| Tanpa prasyarat | Tanpa Mac dan akun Apple Developer, iOS tetap memakai PWA. |

### 3. Desktop

**Belum diputuskan.** Tidak ada target konkret (Linux, Windows, atau macOS). PWA sudah bisa dipakai di browser desktop. Tidak dikerjakan sampai Faqih menetapkan tujuan yang tidak dipenuhi PWA.

## Auth

Server saat ini (`backend/app/auth.py`, `backend/app/main.py`):

- Login membalas `200 {"authenticated": true}` dan `Set-Cookie: moniq_session=<token>.<tanda tangan>` (`HttpOnly`, `Secure`, `SameSite=Strict`, 30 hari). Basis data menyimpan hash token (`sessions`).
- Setiap request non-`GET`/`HEAD` wajib membawa header `Origin` yang **sama persis** dengan `APP_ORIGIN`, selain itu `403 forbidden_origin`. Cek ini berjalan sebelum auth, termasuk untuk login.
- Logout menghapus baris sesi; cookie lama → `401`.

### Opsi A — reuse sesi cookie (default)

Klien bertindak seperti browser terhadap kontrak yang sama:

- Setiap request non-`GET`/`HEAD` mengirim `Origin: <URL server ternormalisasi>`.
- Nilai cookie `moniq_session` diambil dari `Set-Cookie` respons login, disimpan di secure storage (Android Keystore / iOS Keychain) dengan kunci per server, lalu dikirim sebagai header `Cookie` hanya ke server itu dan hanya lewat HTTPS.
- Logout memanggil `POST /auth/logout`, lalu menghapus cookie lokal walau server gagal dijangkau (dan menampilkan bahwa pencabutan di server belum terkonfirmasi).

Kelebihan: **tanpa perubahan server**; pencabutan sesi, TTL 30 hari, batas login, dan rotasi `SESSION_SECRET` berlaku sama seperti PWA.

Kekurangan dan risiko:
- `SameSite` dan cek `Origin` tidak memberi perlindungan berarti bagi klien non-browser (klien bebas mengirim header apa pun). Ini bukan regresi: keduanya pertahanan CSRF untuk browser, dan tetap berlaku penuh bagi PWA.
- Bergantung pada M-A2: URL di aplikasi harus sama dengan `APP_ORIGIN`.
- Cookie berisi token sesi yang setara password selama 30 hari. Perlindungannya sepenuhnya pada secure storage dan HTTPS.

### Opsi B — bearer token yang bisa dicabut

Endpoint baru menerbitkan token untuk klien native, dikirim lewat `Authorization: Bearer`, disimpan hash-nya di server, dicabut lewat logout.

Kelebihan: tidak bergantung pada `Origin`; bisa diberi TTL dan label perangkat sendiri.

Kekurangan: **perubahan server dan auth** (endpoint, migrasi atau kolom, jalur middleware kedua). Jalur kedua harus terbukti tidak membuka bypass CSRF bagi PWA: misalnya request browser yang membawa `Authorization` tidak boleh melewati cek `Origin`. Menambah permukaan serangan dan tes.

### Keputusan auth

- **Default: opsi A**, tanpa perubahan server.
- **Opsi B hanya** bila uji kompatibilitas atau keamanan opsi A gagal (mis. klien HTTP tidak bisa mengirim `Origin`, atau secure storage tidak tersedia di target), lewat keputusan Faqih dan ADR terpisah.
- **Tidak boleh**: melonggarkan cek `Origin`, menambah pengecualian CSRF, membuka CORS, atau mengubah atribut cookie untuk PWA demi klien Flutter.

### Dampak ke NFR-4

| Butir NFR-4 | Opsi A | Opsi B |
|---|---|---|
| Sesi terautentikasi | Sama dengan PWA | Jalur token baru, perlu tes setara #12 |
| HTTPS | Klien menolak URL non-HTTPS | Sama |
| Tanpa cache data keuangan | Klien tidak menyimpan respons di disk | Sama |
| CSRF PWA | Tidak berubah | Harus dibuktikan tidak berubah |
| Pencabutan sesi | Logout, rotasi `SESSION_SECRET`, ganti password | Perlu mekanisme pencabutan token sendiri |

## Kontrak API yang dipakai klien

Sumber kebenaran: `docs/ARCHITECTURE.md`, bagian Kontrak API. Klien tidak menambah endpoint.

| Respons | Arti untuk klien | Perilaku klien |
|---|---|---|
| `200` / `201` | Sukses. Capture → `201` dengan objek transaksi | Capture: tampil konfirmasi, kosongkan form |
| `401 unauthenticated` | Tanpa sesi, sesi habis, atau dicabut | Hapus cookie server itu, ke layar login. Input capture yang belum terkirim tetap di form (di memori), tidak disimpan ke disk |
| `403 forbidden_origin` | `Origin` tidak sama dengan `APP_ORIGIN` | Tampilkan bahwa URL server tidak cocok dengan konfigurasi server (M-A2) |
| `409 conflict` (dan kode 409 lain) | Ditolak aturan server | Tampilkan `error.message`; jangan retry otomatis |
| `422 validation_error` | Input tidak valid | Tampilkan `error.fields` per field |
| `429 rate_limited` | Batas login | Tampilkan pesan, tanpa retry otomatis |
| Jaringan gagal / timeout | Tidak diketahui apakah tersimpan | Tampilkan "belum pasti tersimpan, cek daftar transaksi"; jangan kirim ulang otomatis (tanpa idempotency key di server) |

- Format error: `{ "error": { "code", "message", "fields"? } }`. Klien membaca `code`, bukan teks pesan.
- Semua respons `/api/v1` membawa `Cache-Control: no-store`. Klien menghormatinya: tidak ada cache HTTP di disk untuk `/api/v1`.

## Penyimpanan di perangkat

- **Secure storage** (Keystore/Keychain): cookie sesi per server, dikunci dengan URL server ternormalisasi.
- **Penyimpanan biasa**: daftar URL server dan server aktif. Tanpa password.
- **Tidak disimpan**: password, nominal, merchant, saldo, respons API.
- **Ganti server**: kredensial server lama tidak pernah dikirim ke server baru; tiap server punya entri sendiri. Menghapus server menghapus cookienya.

## Uji wajib

1. **Logout mencabut sesi di server.** Setelah logout, cookie yang sama dipakai langsung ke `GET /accounts` → `401`.
2. **Sesi kedaluwarsa.** Server dengan `SESSION_TTL_DAYS` pendek atau baris sesi kedaluwarsa (DB sintetis) → klien menerima `401` dan kembali ke login.
3. **Ganti server tidak membawa kredensial lama.** Login ke server X, tambah server Y: request ke Y tidak memuat cookie X (diperiksa lewat log akses Y atau server uji yang mencatat header).
4. **401 memicu login ulang.** Cabut sesi dari sisi server saat aplikasi terbuka; aksi berikutnya → layar login, form capture tidak hilang dari memori.
5. **URL non-HTTPS ditolak.** `http://...` dan URL tanpa skema ditolak sebelum ada request jaringan.
6. **Origin.** Capture dengan URL yang sama dengan `APP_ORIGIN` → `201`; dengan alamat lain ke server yang sama → `403 forbidden_origin` dan pesan yang jelas.
7. **Tidak ada data keuangan di disk.** Setelah capture dan melihat saldo, penyimpanan aplikasi (kecuali secure storage) tidak memuat nominal atau merchant.

Semua uji memakai server dan DB sintetis. Tanpa data keuangan riil (NFR-4, aturan data di `AGENTS.md`).

## Metrik

- **Capture median <15 detik**, diukur dari membuka aplikasi (ikon launcher) sampai respons `201`.
- Dicatat **per platform** (Android, iOS bila ada): median, jumlah pengukuran (≥10 disarankan), perangkat, apakah sesi sudah aktif.
- **Terpisah dari pengukuran PWA** (`TK-008`, `TK-311`). Hasil Flutter tidak menutup, menggantikan, atau mengubah gate PWA.

## Struktur folder (usulan, belum dibuat)

```
mobile/
├── pubspec.yaml
├── lib/
│   ├── main.dart
│   ├── api/          # klien HTTP /api/v1, Origin, cookie, pemetaan error
│   ├── auth/         # login, logout, secure storage per server
│   ├── servers/      # konfigurasi dan normalisasi URL (HTTPS wajib)
│   ├── capture/      # quick-capture
│   └── accounts/     # daftar saldo
├── test/             # uji unit dan widget (uji wajib 3, 5, 7)
└── integration_test/ # uji terhadap server sintetis (uji wajib 1, 2, 4, 6)
```

Folder ini belum ada. CI untuk `mobile/` ditambahkan saat implementasi dimulai.

## Prasyarat mulai implementasi

1. Gate HP PWA (`TK-007a`, `TK-008`) dijalankan dan hasilnya dicatat. Hasil apa pun tidak menutup gate otomatis.
2. Platform HP utama dikonfirmasi (M-A1).
3. Faqih memasukkan estimasi Flutter ke jadwal (atau menetapkan jadwal terpisah).
4. Untuk iOS: Mac dan akun Apple Developer tersedia.
