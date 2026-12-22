# RISKS — Moniq MVP

## Risiko Teknis

| ID | Risiko | Dampak | Kemungkinan | Konsekuensi | Mitigasi |
|---|---|---|---|---|---|
| T-01 | Sampel CSV atau keputusan pola `income` belum ada saat W2 mulai | Sedang | Tinggi | Importer FR-3 dan antrean review FR-4 tertunda; M4 tidak dikerjakan (Jalur B) | Jalur B eksplisit di BRD/PRD/TASKS: rekonsiliasi maju, importer ditunda. Importer hanya satu format konkret setelah 5 baris disamarkan dan keputusan `income` diterima. Tanpa importer generik. |
| T-02 | Quick-capture PWA median ≥15 detik di HP Faqih | Sedang | Sedang | NFR-1 gagal; arah platform tidak jelas | Gate PWA mengukur prototipe tanpa login, API, DB, atau penyimpanan data (AT-11), target hari 1–2, dari buka home screen sampai konfirmasi simulasi. Catat hambatan keyboard, jumlah tap, pemasangan. Login dan latensi API diukur ulang di `TK-311`. Flutter bukan keputusan otomatis. |
| T-03 | Trigger/constraint PostgreSQL salah tulis, termasuk finalisasi, append-only, tanpa `DELETE` transaksi | Tinggi | Sedang | Transaksi sah ditolak atau ledger korup | Semua invarian ditulis di migrasi SQL dan diuji `test_invariants.py` pada PostgreSQL asli. Role aplikasi tanpa `UPDATE`/`DELETE` pada `postings` dan `raw_events`, serta tanpa `DELETE` pada `transactions`. Dedup berbasis kemiripan bukan constraint DB; aturan domain dijaga di aplikasi. |
| T-04 | Kompleksitas append-only + reversal + kolom terkunci | Tinggi | Sedang | Merge/reversal membuat saldo tidak bisa diaudit atau deadlock | Urutan penguncian tetap: transaksi → review_candidates → akun. Unique `reverses_txn_id`. Validasi basi sesuai ARCHITECTURE: pasangan bukan `open`, atau memuat transaksi `rejected`/sudah dibalik → `void` + `409`, tanpa melanjutkan merge atau melewati reversal. Test tiga kombinasi Gabungkan + Simpan keduanya dan konkurensi. |
| T-05 | Perhitungan saldo buku per `checked_at`, tanda liabilitas, atau arah `adjustment` salah | Sedang | Sedang | Selisih rekonsiliasi keliru | Saldo buku memakai `occurred_at <= checked_at`, bukan `recorded_at`. Snapshot tidak menyimpan saldo buku. Diuji untuk reversal, SPayLater, dan adjustment pada PostgreSQL asli. |
| T-06 | Single host, single worker, tanpa HA | Tinggi | Sedang | Downtime atau kehilangan data | Diterima untuk MVP satu pengguna. Backup terenkripsi sebelum tiap migrasi, backup terjadwal, restore diuji sebelum akhir W3. Backup memulihkan data, bukan mencegah downtime. |
| T-07 | Tanpa offline capture | Sedang | Rendah–Sedang | Transaksi terlewat saat jaringan/host tidak tersedia | Diterima di MVP. Tidak ada antrean offline. Faqih mencatat manual setelah koneksi pulih. |
| T-08 | Format CSV berubah atau parsing ketat menolak file | Sedang | Rendah | Importer gagal; tidak ada transaksi | Parse ketat; file tidak cocok format → `422 parse_failed` tanpa transaksi. Tidak dibangun importer generik; importer diperbarui hanya setelah sampel baru. |
| T-09 | Finalisasi transaksi rapuh: false-reject atau posting ganda | Sedang | Rendah–Sedang | Transaksi sah ditolak atau saldo ganda | `finalized_at` menggantikan perbandingan waktu. Test insert transaksi + posting + finalisasi dalam satu DB transaction lolos, dan posting ke transaksi yang sudah final dari DB transaction yang sama maupun berbeda ditolak. |
| T-10 | Rollback aplikasi gagal karena skema migrasi aditif + constraint baru, mis. `finalized_at` | Tinggi | Sedang | Image lama tidak bisa rollback rutin | Sebelum rollback: jalankan `test_invariants.py` dan satu capture sintetis dengan image lama terhadap skema saat ini. Kalau gagal, roll-forward dengan perbaikan, bukan menurunkan versi. Restore hanya untuk korupsi data. |
| T-11 | Deadlock/cancel pada konkurensi impor, review, reversal | Sedang | Rendah–Sedang | Request gagal atau impor rollback | Urutan penguncian tetap sesuai `docs/ARCHITECTURE.md` bagian Urutan penguncian; PostgreSQL membatalkan salah satu DB transaction bila terjadi deadlock. Impor rollback total termasuk `import_batches`, aman diulang. Validasi basi review sesuai `void` + `409`; tidak ada skip reversal lalu lanjut merge. Test konkurensi pasangan review dan reversal. |

## Risiko Produk

| ID | Risiko | Dampak | Kemungkinan | Konsekuensi | Mitigasi |
|---|---|---|---|---|---|
| P-01 | Kelelahan snapshot saldo manual | Sedang | Tinggi | Saldo riil basi; selisih tidak dipercaya | Pengingat hanya di halaman akun jika snapshot belum ada atau berusia >7 hari, tanpa menyela capture. Saldo riil hanya snapshot manual sesuai ADR. |
| P-02 | Deduplikasi tidak sempurna, termasuk ejaan merchant berbeda lolos fingerprint | Sedang | Sedang | Duplikat lolos atau kandidat menumpuk; saldo dobel diam-diam atau belum lengkap | Dedup otomatis hanya ID sumber stabil dalam namespace `<format>:<account_id>`. Fingerprint lunak sempit: akun, nominal, tanggal ±1 hari, merchant ternormalisasi. Tanpa auto-merge. Antrean review tersedia sebelum parser struk aktif. Selisih rekonsiliasi dipakai menelusuri duplikat yang lolos. |
| P-03 | Pemakaian harian <5/7 hari atau metrik salah hitung | Sedang | Sedang | Data tidak lengkap; metrik MVP gagal | Fokus W1 kecepatan capture. Field wajib hanya nominal + akun. Rute utama `/` form capture. Hari pemakaian dihitung dari transaksi `kind='expense'` dan `origin='manual'`; impor, transfer, saldo awal, penyesuaian, dan reversal tidak dihitung. Capture manual tetap dihitung setelah Gabungkan, termasuk bila dibalik. |
| P-04 | Kategori manual atau aturan terlalu sedikit | Rendah | Sedang | Kategori tidak konsisten; laporan kurang berguna | Kategori opsional saat capture; default `uncategorized`. FR-6 memakai aturan deterministik + `merchant_alias`. Tanpa aturan yang cocok, sistem tidak menebak. |
| P-05 | SPayLater tidak tercatat otomatis atau perilaku pembayaran melebihi utang belum diputuskan | Sedang | Sedang | Liabilitas salah; kas tersedia meleset | Saldo awal SPayLater dicatat manual. Pembayaran memakai `POST /liability-payments` agar kas dan utang turun tanpa belanja kedua. Kas tersedia = sum akun asset. Utang basi tidak langsung mengubah kas tersedia; pembayaran yang belum tercatat bisa menyebabkan selisih, jadi telusuri transaksi hilang dulu sebelum penyesuaian. Cabang pembayaran melebihi utang belum diputuskan Faqih; `409 conflict` (AT-12) hanya usulan pengaman sementara, dicatat di README. |
| P-06 | Baris kredit atau pemasukan di CSV tidak didukung | Sedang | Sedang | Baris kredit diklasifikasikan sebagai pengeluaran atau impor ditolak | Baris non-debit yang belum didukung membuat seluruh impor ditolak `422 parse_failed`, dengan nomor baris tanpa isi payload; tidak dilewati diam-diam. Keputusan pola `income` wajib sebelum importer Jalur A. |
| P-07 | Satu baris baru dengan banyak kecocokan membuat banyak pasangan review | Rendah | Sedang | Antrean review membebani UX | Satu pasangan per kecocokan; sistem tidak memilih sendiri. Faqih memutuskan per pasangan. Beban UX dipantau. |
| P-08 | Jadwal Jalur A 21,5 hari (dengan struk 22,75) melebihi kapasitas 15 hari kerja | Tinggi | Tinggi | MVP tidak selesai tepat waktu sesuai Asumsi AT-10 | Keputusan Faqih (2026-12-21): (a) Jalur B, M0–M3, 16,0 hari = batas atas tanpa buffer (termasuk TK-312/313). Bila meleset, potong `TK-304`–`TK-305` lebih dulu, lalu `TK-313`, lalu persempit `TK-312`; pertahankan rekonsiliasi dan uji restore. M4 hanya dengan perpanjangan jadwal yang disetujui; bila perlu, TK-306–308 dicoret lebih dulu. |

## Risiko Keamanan

| ID | Risiko | Dampak | Kemungkinan | Konsekuensi | Mitigasi |
|---|---|---|---|---|---|
| S-01 | Payload mentah bocor lewat log/error | Tinggi | Rendah | PII dan data keuangan tersingkap | `raw_events.payload_enc` dienkripsi sebelum insert. Log hanya metadata: path, status, durasi, ID. Tidak mencatat body `/imports`/`/receipts`, nominal, `real_amount`, atau isi payload. Error tidak memuat payload. |
| S-02 | Backup atau disk at-rest bocor | Tinggi | Sedang | Data keuangan tersingkap | Backup dienkripsi sebelum keluar host. Kunci/penerima backup terpisah dari `PAYLOAD_ENC_KEY`. Default eksplisit: disk/volume DB tidak dienkripsi at-rest; payload mentah tetap terenkripsi. **Minta persetujuan eksplisit Faqih sebelum menyimpan data riil pada volume tanpa enkripsi disk.** Host produksi dan status enkripsi disk diputuskan di `TK-103b`; persetujuan diminta saat itu, bukan sebelumnya. Aktifkan enkripsi disk bila hosting menyediakan. |
| S-03 | Session/CSRF lemah | Tinggi | Rendah | Akun diakses pihak lain | Cookie `HttpOnly; Secure; SameSite=Strict`. Sesi disimpan sisi server. Logout menghapus baris sesi, sehingga cookie lama → `401`. Cek `Origin` untuk semua request selain `GET`/`HEAD`. API `Cache-Control: no-store`. |
| S-04 | Batas login in-memory hilang saat restart atau IP asli tidak diteruskan proxy | Sedang | Rendah | Brute force tidak terbendung | A-13 menerima satu worker untuk MVP. IP klien (`CF-Connecting-IP`) dan `X-Forwarded-Proto` dipercaya hanya bila origin tidak terbuka langsung (bind 127.0.0.1 di belakang Cloudflare Tunnel). Tanpa jalur tepercaya, header diabaikan dan batas login per IP tidak dianggap berfungsi. Diverifikasi di `TK-103b`. Catat keterbatasan satu worker saat restart. `AUTH_PASSWORD_HASH` di env. |
| S-05 | Kunci payload/backup hilang atau bocor | Tinggi | Rendah | Data tidak bisa diakses atau tersingkap | Kunci hanya lewat environment, di luar repo. `.env` di `.gitignore`. Restore backup diuji, termasuk dekripsi payload bila `raw_events` ada. **Uji pemulihan memakai salinan kunci terpisah dari kunci produksi.** |
| S-06 | Service worker meng-cache data API atau data keuangan tersimpan di browser | Sedang | Rendah | Data keuangan tersimpan di perangkat | Service worker hanya meng-cache aset statis. Server mengirim `Cache-Control: no-store` untuk `/api/v1/*`. Tidak ada data keuangan di Cache Storage, localStorage, atau IndexedDB. Dicek manual. |
| S-07 | Upload tidak dibatasi | Sedang | Rendah | Resource exhaustion atau file berbahaya | Batasi tipe konten dan `MAX_UPLOAD_BYTES`; nilainya belum diputuskan. Parse CSV/struk ketat; file tidak dieksekusi. |
| S-08 | HP hilang/dicuri saat sesi 30 hari masih berlaku | Tinggi | Rendah–Sedang | Akses tidak sah ke data keuangan | Sesi sisi server memungkinkan logout mencabut sesi. Rotasi `SESSION_SECRET` membatalkan semua sesi. Penggantian password menghapus semua `sessions`. Token sesi tidak disimpan di localStorage. |
| S-09 | Data keuangan riil masuk sebelum `TK-101`, `TK-102a–c`, `TK-103a–b` lulus | Tinggi | Sedang | Data riil tersimpan sebelum invarian ledger dan keamanan teruji; bisa korup atau bocor | DB dev/host hanya data sintetis; volume di-reset sebelum data riil pertama. `AGENTS.md` melarang data riil sebelum ketiga task lulus. Cek `TK-311`. |

## Asumsi yang Belum Divalidasi

A-2, A-3, A-4, A-5, dan A-6 adalah konsekuensi skema/implementasi, bukan keputusan bisnis; tetap dicantumkan agar agent coding tidak menebak.

| Kode | Asumsi | Risiko utama |
|---|---|---|
| A-1 | Autentikasi satu pengguna: password hash di env, session cookie `HttpOnly; Secure; SameSite=Strict` | Disetujui Faqih (2026-12-21) |
| A-2 | `accounts.type` mencakup `asset \| liability \| equity \| expense`; satu akun beban per kategori | Skema dan pembuatan kategori bergantung pada ini |
| A-3 | `transactions` menyimpan `kind`, `amount` positif, `account_id`, `counter_account_id` | Kandidat `needs_review` harus bisa disimpan tanpa posting |
| A-4 | Reversal = transaksi `kind='reversal'` dengan `reverses_txn_id`; satu kali dan tidak bisa dibalik | Model append-only bergantung pada ini |
| A-5 | `import_batches.file_hash` menolak impor ulang file identik, unik global lintas akun | Dedup file bergantung pada ini |
| A-6 | `review_candidates` menyimpan pasangan kandidat dan status resolusi | Antrean review bergantung pada ini |
| A-7 | Satu baris baru dengan banyak kecocokan membuat satu pasangan per kecocokan | Bisa membuat banyak pasangan; beban UX belum diuji |
| A-8 | Tanpa offline capture | Transaksi bisa terlewat saat offline |
| A-9 | Docker Compose. Gate PWA: `web` + `proxy` di VPS, tanpa data. Backend dan DB di laptop (data sintetis). Host produksi dan enkripsi disk diputuskan di `TK-103b`; default sementara: disk tidak dienkripsi at-rest | Keamanan at-rest dan ketersediaan belum final |
| A-10 | SQLAlchemy 2 + Alembic | Bisa diganti bila ada opsi lebih sederhana; konfirmasi di `TK-001` |
| A-11 | Capture wajib hanya `amount` dan `account_id`; kategori opsional | Kecepatan capture bergantung pada ini |
| A-12 | Sesi 30 hari; batas login 5 percobaan/15 menit per IP | Trade-off keamanan vs kecepatan capture |
| A-13 | API satu worker; penghitung percobaan login di memori | Batas login hilang saat restart; belum anti multi-worker |
| A-14 | Semua akun asset MVP dihitung likuid | `cash_available` bisa salah bila nanti ada aset non-likuid |
| A-15 | `balance_snapshots.real_amount` liabilitas memakai konvensi utang positif | Salah baca atau salah hitung selisih SPayLater |
| AT-1 | Gate PWA disarankan ≥10 pengukuran, bukan syarat; jumlah aktual dicatat | Median kurang representatif bila jumlah pengukuran sedikit |
| AT-2 | Tabel dibuat lewat migrasi aditif sesuai kebutuhan milestone, bukan semuanya di awal | Migrasi bertahap menambah risiko inkonsistensi bila tidak diuji tiap tahap |
| AT-3 | Gate PWA memakai prototipe tanpa DB dan tanpa API (AT-11). DB dev/host hanya data sintetis sampai `TK-101`, `TK-102a–c`, `TK-103a–b` lulus; reset volume sebelum data riil | Data riil bisa masuk tanpa trigger bila tidak disiplin; mitigasi S-09 |
| AT-4 | `transactions.origin` (`manual` \| `import`) menjadi dasar metrik pemakaian dan tidak berubah setelah insert | Metrik bisa salah bila aturan tidak dipatuhi |
| AT-5 | Normalisasi merchant memakai satu fungsi bersama; aturan diusulkan `TK-001`, dikunci `TK-206` | Perubahan aturan setelah impor bisa memengaruhi categorizer/dedup |
| AT-6 | Transfer dengan akun asal = tujuan ditolak `422` | Mencegah transfer tidak berarti |
| AT-8 | `transactions.finalized_at` menggantikan perbandingan `recorded_at <> now()`; posting hanya ke transaksi `confirmed` yang belum final | Perubahan mekanisme finalisasi memengaruhi trigger |
| AT-9 | Sesi disimpan sisi server di tabel `sessions` agar logout mencabut sesi | Perlu tabel dan logika sesi server-side |
| AT-10 | Kapasitas dihitung 5 hari kerja per minggu; estimasi batas atas tanpa buffer: Jalur B 16,0 hari, Jalur A 21,5 hari, dengan struk 22,75 hari | Jadwal bisa meleset bila kapasitas berbeda |

## Pertanyaan Terbuka untuk Faqih

Jawaban pertanyaan 1–3 tidak memblokir W1 inti setelah rencana `TK-001` disetujui.

1. **HP Android atau iOS?** Dijawab Faqih (2026-12-22): Android, HP utama poco-x6-pro-5g. Belum punya Mac maupun akun Apple Developer. Target gate hari 1–2. Jumlah pengukuran disarankan ≥10, bukan syarat.
2. **Ekspor CSV apa yang tersedia?** Kirim 5 baris disamarkan, header utuh. **Apakah ada kolom ID transaksi stabil?**
3. **Ada sampel struk nyata yang disamarkan?** Tanpa sampel, atau tanpa Jalur A selesai, parser FR-7 dicoret.
4. **Bagaimana pola `income` ditangani?** Gaji, baris kredit, atau mutasi non-debit di CSV. Baris non-debit tidak boleh diklasifikasikan sebagai pengeluaran. Keputusan ini gate `TK-203` dan menentukan Jalur A/B.
5. **Bagaimana menangani pembayaran SPayLater yang melebihi utang tercatat?** Belum diputuskan Faqih. `409 conflict` (AT-12) dipakai hanya sebagai usulan pengaman sementara, bukan keputusan.
6. **Mekanisme autentikasi A-1/A-12 disetujui?** Disetujui Faqih (2026-12-21): password hash di env, sesi sisi server, batas login.
7. **Hosting dan enkripsi disk?** Di mana `moniq.example.com` dijalankan, dan apakah volume DB dienkripsi at-rest? Default sementara: tanpa enkripsi disk. Keputusan 2026-12-21: gate di VPS (`web` + `proxy`, tanpa data); backend dan DB di laptop dengan data sintetis; host produksi dan enkripsi disk diputuskan di `TK-103b`, persetujuan S-02 diminta saat itu.
8. **Frekuensi backup?** Belum diputuskan; memengaruhi restore.
9. **Nilai `MAX_UPLOAD_BYTES`?** Belum diputuskan; menentukan batas upload.
10. **Primitif enkripsi payload?** Usulan default: Fernet. Agent coding mengonfirmasi di `TK-001`.
11. **Metode enkripsi backup?** Kunci/penerima backup terpisah dari `PAYLOAD_ENC_KEY`.
12. **UI pengelolaan `merchant_alias` perlu?** Di MVP API-only, tanpa UI khusus.
13. **UI reversal manual perlu?** Di MVP API-only, tanpa UI khusus.
14. **ADR 0001 dipertahankan atau dihapus?** Dipertahankan (2026-12-21), status Diterima. Tiga ADR kesepakatan panel (no LLM, no auto-merge, snapshot manual) ditulis di `TK-001b` sebagai `adr/0002`–`0004`.
15. **Berapa hari kerja per minggu tersedia?** Asumsi 5 hari disetujui (2026-12-21); anggaran TASKS = estimasi batas atas tanpa buffer. Jalur A melampaui kapasitas 15 hari; perubahan cakupan/jadwal memerlukan keputusan Faqih.