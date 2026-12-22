# Klien Flutter — spesifikasi

Status: **spesifikasi, belum diimplementasikan.** Keputusan: `docs/adr/0005-flutter-klien-tambahan.md`.

Implementasi menunggu hasil gate HP PWA (`TK-007a`, `TK-008`). Platform HP sudah dikonfirmasi: Android (M-A1). Estimasi di dokumen ini **terpisah** dari jadwal MVP (Jalur B 16,0 hari, dari 14,75 + TK-312 1,0 + TK-313 0,25; lihat `docs/TASKS.md`) dan **belum masuk jadwal** tanpa keputusan Faqih.

Flutter adalah klien **tambahan**. PWA (`frontend/`) tetap didistribusikan dan tetap acuan NFR-1. Server dan auth tidak berubah untuk V1.

## Asumsi

| Kode | Asumsi | Catatan |
|---|---|---|
| M-A1 | **Android-first: HP utama Faqih = Android.** | **Terkonfirmasi** Faqih (2026-12-22): HP utama poco-x6-pro-5g, sama dengan perangkat uji `TK-007a`. Pertanyaan terbuka 1 terjawab. |
| M-A2 | Belum terkonfirmasi: URL server yang dimasukkan di aplikasi sama dengan `APP_ORIGIN` server. | Syarat praktis opsi A (server menolak `Origin` lain dengan `403`). Bila Faqih memakai lebih dari satu alamat (domain dan tailnet), hanya satu yang bisa dipakai klien. |
| M-A3 | Belum terkonfirmasi: satu pengguna. Daftar server boleh lebih dari satu, satu server aktif pada satu waktu. | Kredensial terpisah per server. |
| M-A4 | Belum terkonfirmasi: distribusi Android lewat APK di GitHub Releases, tanpa Play Store. | Butuh keystore signing di luar repo. |
| M-A5 | Mac dan akun Apple Developer: **tidak ada.** | **Terkonfirmasi** Faqih (2026-12-22). iOS ditunda sampai keduanya tersedia. |

## Cakupan V1

Masuk V1:

1. **Konfigurasi URL server.** Wajib `https://`. URL lain ditolak sebelum request apa pun. URL dinormalisasi menjadi origin: skema dan host huruf kecil, tanpa path, query, atau garis miring akhir, port hanya bila bukan 443.
2. **Login dan logout.** `POST /api/v1/auth/login` dengan password; `POST /api/v1/auth/logout` mencabut sesi di server.
3. **Quick-capture.** `POST /api/v1/transactions` (expense): `amount`, `account_id`, opsional `merchant`, `note`, `category_id`. Daftar akun asset dan kategori dari `GET /accounts` dan `GET /categories`.
4. **Daftar saldo akun.** `GET /api/v1/accounts`: saldo tampilan, `cash_available`, total liabilitas, `snapshot_stale`. Hanya tampil, tanpa perhitungan di klien.

Tidak masuk V1:

- Offline capture atau antrean lokal (A-8, T-07). Tanpa jaringan → tampilkan error, tidak menyimpan transaksi.
- Integrasi Wagent.
- Widget layar utama dan pintasan aplikasi (app shortcuts). Boleh dipertimbangkan sebagai arah setelah V1 terukur, lewat keputusan Faqih.
- Flutter Web. Ditolak di ADR 0005 karena menduplikasi PWA; disebut di sini hanya sebagai arah yang sudah dipertimbangkan.
- Transfer, pembayaran SPayLater, snapshot, rekonsiliasi, kategori baru. Tetap lewat PWA.
- Cache data keuangan di perangkat (lihat Penyimpanan).

## Target platform (bertahap)

Setiap target punya prasyarat, pengujian, dan estimasi sendiri. Estimasi adalah batas atas kasar tanpa buffer, belum diverifikasi.

### 1. Android (pertama, fokus V1)

| Aspek | Isi |
|---|---|
| Prasyarat build | Flutter SDK stabil, Android SDK + build-tools, JDK sesuai Gradle. Bisa di laptop Linux. |
| Signing | Keystore rilis dibuat sekali, disimpan **di luar repo** (backup terenkripsi). Password keystore lewat env saat build. Kehilangan keystore = APK baru tidak bisa memperbarui instalasi lama. |
| Distribusi | APK bertanda tangan di GitHub Releases, dengan SHA-256 di catatan rilis. Pemasangan manual (sideload). |
| Pengujian | Uji wajib (bagian bawah) di emulator dan di HP fisik poco-x6-pro-5g, terhadap server sintetis. |
| Estimasi | 4,0 hari: scaffold + konfigurasi server 0,5; auth + secure storage 1,0; capture 1,0; daftar saldo 0,5; uji wajib + build rilis + signing 1,0. |

### 2. iOS (ditunda)

| Aspek | Isi |
|---|---|
| Status | **Ditunda.** Faqih belum punya Mac maupun akun Apple Developer (M-A5). Sampai tersedia, iOS memakai PWA. |
| Prasyarat build | macOS dengan Xcode. Tidak bisa dibangun di Linux. |
| Signing | Akun Apple Developer berbayar untuk pemasangan di perangkat di luar masa provisioning gratis dan untuk TestFlight. |
| Distribusi | TestFlight atau ad-hoc. |
| Pengujian | Uji wajib di simulator dan perangkat iOS. |
| Estimasi | 1,5 hari setelah Android selesai (penyesuaian platform, signing, uji). Tidak termasuk pengadaan Mac atau akun. |

### 3. Desktop (ditunda)

Tidak ada target konkret (Linux, Windows, atau macOS). PWA sudah berjalan di browser desktop. Tidak dikerjakan sampai Faqih menetapkan tujuan yang tidak dipenuhi PWA. Tanpa estimasi.

## Auth

Perilaku server saat ini (`backend/app/auth.py`, `backend/app/routers/auth.py`, `backend/app/main.py`):

- Login membalas `200 {"authenticated": true}` dan `Set-Cookie: moniq_session=<token>.<tanda tangan>; Max-Age=<30 hari>; HttpOnly; Secure; SameSite=Strict; Path=/`. Basis data menyimpan hash token (`sessions`).
- Setiap request non-`GET`/`HEAD` wajib membawa `Origin` yang **sama persis** dengan `APP_ORIGIN`, selain itu `403 forbidden_origin`. Cek ini berjalan sebelum auth, termasuk untuk login.
- Logout menghapus baris sesi dan membalas `Set-Cookie` penghapus; cookie lama → `401`.
- Batas login: gagal ke-`LOGIN_MAX_ATTEMPTS` dalam `LOGIN_WINDOW_SECONDS` per IP klien → `429 rate_limited`.

### Opsi A — reuse sesi cookie (default)

Klien memakai kontrak yang sama dengan PWA, tanpa perubahan server.

**`Origin` dari klien native bukan kontrol keamanan.** Klien native bebas mengirim header apa pun, jadi cek `Origin` dan `SameSite` tidak melindungi sesi Flutter. Klien mengirim `Origin` hanya agar lolos cek CSRF server yang ditujukan untuk browser. Cek itu tetap berlaku penuh bagi PWA dan tidak diubah. Perlindungan sesi Flutter datang dari aturan di bawah: secure storage, HTTPS wajib, dan pengiriman cookie hanya ke origin asalnya.

Aturan klien:

1. **Header `Origin`.** Setiap request non-`GET`/`HEAD` mengirim `Origin: <origin server ternormalisasi>`.
2. **Parsing `Set-Cookie` manual.** Klien tidak memakai cookie jar otomatis. Dari respons login, ambil header `Set-Cookie` dengan nama `moniq_session` dan simpan hanya pasangan `nama=nilai`-nya. Atribut `Domain` dan `Path` tidak dipakai untuk memperluas cakupan. `Max-Age` boleh dipakai sebagai batas lokal, tetapi server tetap otoritas (`401` = sesi tidak berlaku). Respons tanpa `moniq_session` dianggap login gagal.
3. **Penyimpanan per server.** Nilai cookie disimpan di secure storage (Android Keystore; Keychain bila iOS kelak) dengan kunci = origin server ternormalisasi. Tidak pernah di penyimpanan biasa, log, atau laporan crash.
4. **Pengiriman hanya ke origin asal.** Header `Cookie` dikirim hanya bila skema, host, dan port tujuan request **sama persis** dengan origin tempat cookie diterima, dan skemanya `https`.
5. **Redirect.** Klien tidak mengikuti redirect secara otomatis. Respons `3xx` diperlakukan sebagai error. Bila kelak redirect diizinkan, cookie hanya boleh terbawa bila target redirect sama skema, host, dan port; selain itu cookie tidak dikirim dan redirect ditolak.
6. **Hapus saat logout atau ganti server.** Logout dan penghapusan server menghapus cookie server itu. Berpindah server aktif tidak pernah mengirim cookie server lain.
7. **`401` memicu login ulang.** Hapus cookie server itu, tampilkan layar login. Input capture yang belum terkirim tetap di form (memori), tidak ditulis ke disk.
8. **`409` dan `422` sesuai kontrak API** (tabel di bawah).
9. **Logout gagal jaringan.** Klien tetap menghapus sesi lokal, tetapi menampilkan bahwa pencabutan di server **belum terkonfirmasi** dan sesi di server masih berlaku sampai kedaluwarsa atau dicabut lewat PWA. Klien tidak mengklaim server sudah mencabut.
10. **Batas login per IP klien.** Percobaan gagal dari Flutter dan PWA dihitung bersama bila berasal dari IP yang sama (satu jaringan/NAT, atau `CF-Connecting-IP` yang sama di belakang Cloudflare). Penghitung di memori dan hilang saat restart (S-04). Klien tidak retry login otomatis; `429` ditampilkan apa adanya.

Kelebihan: tanpa perubahan server. Pencabutan sesi, TTL 30 hari, batas login, rotasi `SESSION_SECRET`, dan reset sesi saat ganti password berlaku sama seperti PWA.

Kekurangan: bergantung pada M-A2. Nilai cookie setara akses penuh selama 30 hari. Bila bocor dan perangkat tidak bisa logout, satu-satunya cara mencabutnya adalah mencabut semua sesi (rotasi `SESSION_SECRET` atau ganti password); server belum punya pencabutan per sesi dari perangkat lain.

### Opsi B — bearer token yang bisa dicabut

Endpoint baru menerbitkan token untuk klien native, dikirim lewat `Authorization: Bearer`, disimpan hash-nya di server, dicabut lewat logout.

Kelebihan: tidak bergantung pada `Origin` atau parsing cookie; bisa diberi TTL dan label perangkat sendiri.

Kekurangan: **perubahan server dan auth** (endpoint, migrasi atau kolom, jalur middleware kedua). Jalur kedua harus terbukti tidak membuka bypass CSRF bagi PWA, misalnya request browser yang membawa `Authorization` tidak boleh melewati cek `Origin`. Menambah permukaan serangan dan tes.

### Keputusan auth

- **Default: opsi A**, tanpa perubahan server.
- **Opsi B hanya** bila uji kompatibilitas atau keamanan opsi A gagal (mis. klien HTTP tidak bisa mengirim `Origin`, parsing `Set-Cookie` tidak andal, atau secure storage tidak tersedia), lewat keputusan Faqih dan ADR terpisah.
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
| `3xx` | Redirect | Ditolak sebagai error; cookie tidak ikut |
| `401 unauthenticated` | Tanpa sesi, sesi habis, dicabut, atau password salah saat login | Di luar login: hapus cookie server itu, ke layar login |
| `403 forbidden_origin` | `Origin` tidak sama dengan `APP_ORIGIN` | Tampilkan bahwa URL server tidak cocok dengan konfigurasi server (M-A2) |
| `409 conflict` (dan kode 409 lain) | Ditolak aturan server | Tampilkan `error.message`; jangan retry otomatis |
| `422 validation_error` | Input tidak valid | Tampilkan `error.fields` per field |
| `429 rate_limited` | Batas login | Tampilkan pesan, tanpa retry otomatis |
| Jaringan gagal / timeout | Tidak diketahui apakah tersimpan | Tampilkan "belum pasti tersimpan, cek daftar transaksi"; jangan kirim ulang otomatis (server tanpa idempotency key) |

- Format error: `{ "error": { "code", "message", "fields"? } }`. Klien membaca `code`, bukan teks pesan.
- Semua respons `/api/v1` membawa `Cache-Control: no-store`. Klien tidak menyimpan respons `/api/v1` di cache HTTP atau disk.

## Penyimpanan di perangkat

- **Secure storage**: cookie sesi per server, kunci = origin ternormalisasi.
- **Penyimpanan biasa**: daftar origin server dan server aktif. Tanpa password.
- **Tidak disimpan**: password, nominal, merchant, saldo, respons API.

## Uji wajib

1. **Logout mencabut sesi di server.** Setelah logout, nilai cookie yang sama dikirim langsung ke `GET /accounts` → `401`.
2. **Sesi kedaluwarsa.** Baris sesi kedaluwarsa di DB sintetis (atau `SESSION_TTL_DAYS` uji) → klien menerima `401` dan kembali ke login.
3. **Ganti server tidak membawa kredensial lama.** Login ke server X, tambah dan aktifkan server Y: request ke Y tidak memuat cookie X (diperiksa lewat server uji yang mencatat header).
4. **Redirect lintas origin tidak membawa cookie.** Server uji membalas `302` ke origin lain (host, port, atau skema berbeda): klien tidak mengikuti redirect dan server tujuan tidak menerima header `Cookie`.
5. **URL non-HTTPS ditolak.** `http://...` dan URL tanpa skema ditolak sebelum ada request jaringan.

Uji tambahan yang disarankan: `401` saat aplikasi terbuka memicu login ulang tanpa kehilangan isi form; logout saat offline menampilkan "pencabutan belum terkonfirmasi"; tidak ada nominal atau merchant di penyimpanan biasa setelah capture.

Semua uji memakai server dan DB sintetis. Tanpa data keuangan riil (NFR-4, aturan data di `AGENTS.md`).

## Metrik

- **Capture median <15 detik**, diukur dari membuka aplikasi (ikon launcher) sampai respons `201`.
- Dicatat **per platform**: median, jumlah pengukuran (≥10 disarankan), perangkat, apakah sesi sudah aktif.
- **Terpisah dari gate PWA** (`TK-008`, `TK-311`). Hasil Flutter tidak menutup, menggantikan, atau mengubah gate PWA.

## Struktur folder (usulan, belum dibuat)

```
mobile/
├── pubspec.yaml
├── lib/
│   ├── main.dart
│   ├── api/          # klien HTTP /api/v1: Origin, cookie per origin, tanpa redirect otomatis, pemetaan error
│   ├── auth/         # login, logout, parsing Set-Cookie, secure storage per server
│   ├── servers/      # daftar server, normalisasi origin, HTTPS wajib
│   ├── capture/      # quick-capture
│   └── accounts/     # daftar saldo
├── test/             # uji unit (normalisasi URL, parsing Set-Cookie, aturan pengiriman cookie)
└── integration_test/ # uji terhadap server sintetis (uji wajib 1–5)
```

Folder ini belum ada. CI untuk `mobile/` ditambahkan saat implementasi dimulai.

## Prasyarat mulai implementasi

1. Gate HP PWA (`TK-007a`, `TK-008`) dijalankan dan hasilnya dicatat. Hasil apa pun tidak menutup gate otomatis.
2. ~~Platform HP utama dikonfirmasi (M-A1).~~ Selesai 2026-12-22: Android.
3. Faqih memasukkan estimasi Flutter ke jadwal atau menetapkan jadwal terpisah.
4. Untuk iOS: Mac dan akun Apple Developer tersedia (M-A5; saat ini tidak ada).
