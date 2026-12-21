# Opsi: pengingat snapshot basi via Wagent

**Status: hanya dokumen. Tidak diimplementasikan (TK-313).** Moniq wajib berjalan penuh tanpa Wagent. Wagent bukan dependensi; tidak ada kode, endpoint, atau variabel env Wagent di repo ini.

## Tujuan

Pengingat di luar PWA ketika snapshot saldo riil suatu akun belum ada atau berusia lebih dari 7 hari (FR-5). Pengingat bawaan Moniq tetap halaman akun.

## Batasan

- Isi pengingat **tanpa nominal**. Contoh: "Snapshot akun DANA sudah basi."
- **Tanpa DB bersama.** Wagent tidak membaca database Moniq. Moniq tidak menulis ke database Wagent.
- Satu-satunya sinyal yang keluar dari Moniq: nama akun yang basi (flag `snapshot_stale`). Tanpa saldo, tanpa `real_amount`, tanpa tanggal cek.
- Tanpa payload, merchant, atau saldo di pesan, log, maupun jadwal.

## Dasar: yang dibaca dari Wagent (2026-12-21)

Review read-only terhadap kode Wagent (commit `9da9922`). **Verifikasi ulang terhadap versi Wagent yang dipakai sebelum membangun apa pun.** Jangan mengandalkan daftar ini sebagai kontrak.

- `POST /api/login` menghasilkan token bearer (admin).
- Router `/api/schedule` dilindungi `require_admin`.
- `POST /api/schedule/reminders` menerima `text`, `due_at`, `repeat` (dibaca dari `api_schedule.py`).
- `DELETE /api/schedule/reminders/{id}` membatalkan; `POST .../{id}/resend` mengirim ulang yang ambigu atau gagal.
- `repeat` hanya `daily`, `weekly`, atau `monthly`; `due_at` yang sudah lewat ditolak.
- Pembuatan pengingat lewat API butuh nomor pemilik yang sudah diizinkan di Wagent (jika belum: `400`).
- `due_at` diurai `fmt.parse_when`: ISO 8601 (`Z` diterima). Tanpa offset berarti zona waktu pemilik di Wagent.
- Token bearer berlaku 12 jam (`TOKEN_TTL`). Isinya hanya `exp`: **tidak ada scope atau peran**. Satu-satunya jenis token adalah token admin, yang juga membuka rute admin lain (mis. ganti password, whitelist, backup). **Tidak ada opsi token berhak sempit** di versi yang dibaca.
- Endpoint internal webhook hanya untuk gateway; tidak dipakai di sini.

Tidak dibaca dan tidak diasumsikan: cara Wagent dijalankan berdampingan dengan Moniq dan jaringan antar-container.

## Pilihan integrasi

1. **Manual (default, tanpa kode).** Faqih membuat satu pengingat berulang di Wagent: "Cek snapshot saldo Moniq." Tidak ada hubungan teknis antar sistem.
2. **Skrip cron milik pengguna (di luar repo). Hanya usulan; bukan default.** Cron baru layak dipertimbangkan bila Wagent punya token berhak sempit (tidak ada di versi yang dibaca). Selama itu skrip harus memegang kredensial admin Wagent penuh. Dibaca dari kode Moniq (bukan asumsi):
   - Login: `POST /api/v1/auth/login` dengan `{"password": ...}` dan header `Origin` sama dengan `APP_ORIGIN`; sesi lewat cookie `moniq_session` (HttpOnly, Secure). Batas login 5 kali per 15 menit per IP.
   - `GET /api/v1/accounts` mengembalikan per akun `snapshot_stale` (boolean), `last_snapshot`, **dan juga saldo serta `real_amount`**. Skrip wajib membuang semuanya kecuali `name` dan `snapshot_stale`, dan tidak boleh menulis respons ke log.
   - Jika ada akun dengan `snapshot_stale` true, skrip memanggil Wagent (login, lalu `POST /api/schedule/reminders` dengan `text` tanpa nominal). Tidak dikirim bila tidak ada akun basi.
   - Kredensial Moniq dan **kredensial admin Wagent** disimpan di luar repo. Izin berkas 600 saja tidak cukup: siapa pun atau proses apa pun yang berjalan sebagai pengguna itu bisa membacanya, dan kredensial admin Wagent membuka seluruh API admin, bukan hanya jadwal. Minimal: simpan di secret store atau credential service OS, jangan di crontab atau riwayat shell, dan pakai akun layanan terpisah. Bila tidak bisa, pakai opsi 1.

## Bila diimplementasikan nanti

- Moniq saat ini hanya punya flag `snapshot_stale`, bukan umur dalam hari. Bila umur dalam hari diperlukan, tambahkan field itu ke respons akun; tidak ada endpoint khusus Wagent.
- Kegagalan Wagent tidak boleh memengaruhi Moniq (tanpa retry sinkron, tanpa ketergantungan startup).
- Uji: pengingat tidak memuat angka rupiah; Moniq lulus semua tes dengan Wagent mati.
