# TASKS — Moniq MVP

## Pertanyaan terbuka dan asumsi

**Pertanyaan terbuka.** Penomoran sama dengan `docs/RISKS.md`. Belum dijawab Faqih. Pertanyaan 1–3 tidak memblokir M0–M3, asalkan rencana TK-001 disetujui.

1. HP Faqih Android atau iOS? Dicatat di TK-008 (gate PWA).
2. Ekspor CSV apa yang tersedia (5 baris disamarkan, header utuh)? Ada kolom ID transaksi stabil? **Syarat mulai M4 (TK-202 sampai TK-212).**
3. Ada sampel struk nyata yang disamarkan? **Syarat TK-306 sampai TK-308**, bersama M4 (CSV dan antrean review) selesai. Tanpa salah satunya, task itu dicoret atau ditunda.
4. Pola `income` (gaji, baris kredit CSV)? **Gate TK-203 dan syarat M4.** Baris non-debit tidak boleh diklasifikasikan sebagai pengeluaran (P-06).
5. Pembayaran SPayLater yang melebihi utang tercatat: ditolak, dicatat sebagai kelebihan bayar, atau lainnya? Tanpa jawaban, `POST /liability-payments` menolak nominal di atas utang dengan `409 conflict` sebagai pengaman sementara (AT-12). Itu bukan keputusan bisnis. Perilaku ini ditetapkan di TK-107 sebelum endpoint dibuka.
6. Auth A-1/A-12 disetujui? (password hash di env, sesi sisi server, batas login) Disetujui (2026-12-21).
7. Hosting dan enkripsi disk (A-9)? Volume DB tanpa enkripsi disk butuh **persetujuan eksplisit Faqih sebelum data riil disimpan** (S-02). Keputusan 2026-12-21: gate di VPS (`web` + `proxy`, tanpa data); backend dan DB di laptop (sintetis); host produksi dan enkripsi disk diputuskan di TK-103b, persetujuan S-02 diminta saat itu.
8. Frekuensi backup?
9. Nilai `MAX_UPLOAD_BYTES`? Diputuskan sebelum TK-204a.
10. Primitif enkripsi payload (usulan default: Fernet)?
11. Metode enkripsi backup (kunci/penerima terpisah dari `PAYLOAD_ENC_KEY`)?
12. UI kelola `merchant_alias`? Di MVP API-only.
13. UI reversal manual? Di MVP API-only (TK-201).
14. ADR 0001: dipertahankan, status Diterima (2026-12-21). Tiga ADR kesepakatan panel ditulis di TK-001b.
15. Berapa hari kerja per minggu tersedia? Anggaran di bawah mengasumsikan 5 hari (AT-10). Asumsi disetujui; anggaran = estimasi batas atas tanpa buffer.

**Keputusan cakupan dan jadwal sebelum coding (TK-001).** Faqih memilih salah satu. Estimasi adalah batas atas (lihat Anggaran waktu):

- **(a) M0–M3 saja (Jalur B):** 16,0 hari (14,75 + TK-312 1,0 + TK-313 0,25). Melebihi 15 hari; muat hanya setelah potong (lihat Anggaran waktu). Importer dan antrean review ditunda.
- **(b) M0–M3 + M4 CSV dan review (Jalur A):** 21,5 hari. Melebihi 15 hari; Faqih menyetujui perpanjangan.
- **(c) (b) + struk:** 22,75 hari.

Keputusan Faqih (2026-12-21): (a).

**Asumsi khusus TASKS** (ganti bila Faqih memutuskan lain):

- **AT-1.** Disarankan ≥10 pengukuran untuk gate PWA, bukan syarat. Catat jumlah aktual.
- **AT-2.** Tabel dibuat lewat migrasi aditif sesuai kebutuhan milestone. `raw_events`, `import_batches`, `transaction_sources`, `review_candidates`, `balance_snapshots`, `merchant_alias`, dan `sessions` ditambah saat dipakai.
- **AT-3.** Gate PWA memakai prototipe form tanpa backend dan tanpa DB (AT-11), jadi tidak menyimpan data apa pun. Selama TK-101, TK-102a–c, dan TK-103a–b belum lulus, DB (dev atau host) hanya berisi data sintetis. **Tidak ada data keuangan riil sebelum ketiganya lulus.** Setelah lulus, DB sintetis di-reset (volume baru) sebelum data riil pertama. `ops/backup.sh` dijalankan sebelum tiap migrasi di host, kecuali pada DB sintetis. Gate PWA tidak memblokir backend (TK-004 sampai TK-006b, TK-101–108). Gate memblokir semua task UI (TK-007b, 109, 110a, 110b, 211, 212, 303, 308).
- **AT-4.** `transactions.origin` (`manual` | `import`, `CHECK`, tidak pernah berubah). `manual` untuk semua transaksi yang dibuat Faqih lewat API: capture, saldo awal, transfer, pembayaran SPayLater, penyesuaian, reversal (termasuk reversal dari **Gabungkan**). `import` untuk ImportService (CSV, struk). Metrik pemakaian (P-03) = `kind='expense'` dengan `origin='manual'`. **Gabungkan** tidak mengubah `origin`.
- **AT-5.** Satu fungsi normalisasi label merchant bersama (`name_norm`, `alias_norm`). Aturan konkretnya diusulkan di TK-001, dipakai sejak TK-006a, dan dikunci di TK-206 setelah ada sampel.
- **AT-6.** Transfer dengan akun asal = tujuan ditolak `422`.
- **AT-7.** Tes invarian ada di `backend/tests/test_invariants.py`. Tes parser CSV/struk berada di berkas terpisah per importer, ditulis setelah sampel ada. "Tes #n" merujuk daftar di `docs/ARCHITECTURE.md`, bagian Strategi testing.
- **AT-8.** Finalisasi memakai `transactions.finalized_at` (null sampai final), bukan perbandingan waktu (T-09). LedgerService membuat transaksi `confirmed` dengan `finalized_at` null, menambah semua posting, lalu mengisi `finalized_at` dalam satu DB transaction. Konfirmasi `needs_review`: ubah status, tambah posting, isi `finalized_at`. Posting hanya boleh ditambah ke transaksi `confirmed` dengan `finalized_at` null.
- **AT-9.** Sesi disimpan di sisi server (tabel `sessions`: `id`, `token_hash UNIQUE`, `created_at`, `expires_at`) agar logout benar-benar mencabut sesi (S-08). Prosedur "ganti password menghapus semua sesi" berupa langkah tertulis di README (hapus baris `sessions`), tanpa endpoint baru. Konfirmasi di TK-001.
- **AT-10.** Kapasitas 5 hari kerja per minggu, 15 hari untuk tiga minggu. Estimasi per task adalah batas atas (≤ ½ hari).
- **AT-11.** Gate PWA (TK-008) mengukur prototipe form (TK-007a): tanpa login, tanpa panggilan API, tanpa penyimpanan data. Yang diukur adalah hambatan keyboard, jumlah tap, dan pemasangan di home screen. Hambatan login dan latensi API tidak tercakup. Keduanya diukur ulang dengan form sungguhan di TK-311.
- **AT-12.** Pembayaran SPayLater melebihi utang ditolak `409 conflict` selama pertanyaan 5 belum dijawab. Ini sikap fail-closed (tidak ada yang tertulis), bukan keputusan bisnis. Jawaban Faqih menggantikannya, dengan tes yang diperbarui.
- **AT-13.** Urutan kerja: Must (FR-1, FR-2, FR-5) lebih dulu di M0–M2. Kategori aturan (FR-6, Should) di M3. Importer dan antrean review (FR-3, FR-4, Should) serta struk (FR-7, Could) di M4, setelah semuanya selesai. Rekonsiliasi tidak lagi menunggu M4.

**Konsistensi dokumen yang diverifikasi di TK-001.** `docs/ARCHITECTURE.md` dan `docs/RISKS.md` adalah rujukan. `AGENTS.md`, `README.md`, `docs/PRD.md`, `docs/BRD.md`, dan `docs/adr/0001-pilihan-stack.md` harus selaras. Butir yang perlu disinkronkan: Diselaraskan 2026-12-21; daftar dipertahankan sebagai catatan.

- `finalized_at` menggantikan `recorded_at <> now()`. Juga `origin` dan `sessions`.
- `DELETE`/`TRUNCATE` pada `transactions` ditolak untuk semua status.
- `category_id` terkunci pada transaksi `confirmed`.
- Urutan penguncian: transaksi → pasangan `review_candidates` terdampak → akun (lihat aturan penguncian review di M4).
- **Gabungkan:** transaksi yang sudah dibalik membuat pasangan `void` dan `409 conflict`, bukan reversal yang dilewati lalu merge lanjut. ARCHITECTURE bagian "Per aksi" masih menyebut reversal dilewati dan harus diselaraskan.
- Field `account_id` pada `POST /imports` dan `POST /receipts`.
- Variabel env wajib kondisional.
- Kebijakan rollback (T-10).
- A-16 dihapus. Pembayaran melebihi utang: pertanyaan 5, pengaman sementara `409 conflict` (AT-12). Teks "tidak ada default" di ARCHITECTURE, RISKS (P-05), USER_STORIES, dan AGENTS diganti.
- Gate PWA memakai prototipe tanpa DB dan ditargetkan hari 1–2 (AT-11). Estimasi "sekitar hari 4", "DB gate sintetis di-reset", dan "TK-008 mendeploy api" diganti.
- `TK-103` menjadi `TK-103a–b`. `TK-006` menjadi `TK-006a–b`.
- `/health` berada di luar prefiks `/api/v1`, tidak diteruskan proxy, dan hanya untuk healthcheck Compose. Kontrak "semua endpoint `/api/v1` kecuali login butuh sesi" tidak berubah.
- Roadmap PRD, BRD, dan README: rekonsiliasi (Must) di W2 untuk semua jalur. Importer dan review (Should) menyusul sebagai M4 (AT-13).
- Tiga ADR kesepakatan panel ditulis di TK-001b sebagai `docs/adr/0002`, `0003`, `0004`. Peta dokumen di AGENTS dan README diperbarui.

## Aturan umum

Berlaku untuk semua task. Tidak diulang per task.

**Larangan** (`AGENTS.md`): tanpa scraping, accessibility service, atau akses mailbox (Gmail/IMAP). Tanpa LLM. Tanpa auto-merge. Tanpa float untuk uang. Tanpa `UPDATE`/`DELETE`/`TRUNCATE` pada ledger. Tanpa importer generik dari asumsi format. Tanpa abstraksi tanpa kebutuhan.

**Definition of done umum** (templat per task; centang yang berlaku):

- [ ] Tes task hijau. Seluruh `test_invariants.py` tetap hijau.
- [ ] Migrasi aditif (tanpa drop/rename). `ops/backup.sh` dijalankan sebelum migrasi di host (kecuali DB sintetis, AT-3).
- [ ] Tabel baru: migrasi menyertakan `GRANT` minimum untuk role aplikasi (tanpa `UPDATE`/`DELETE` pada tabel ledger).
- [ ] Hanya `LedgerService` yang menulis `postings`. Ia mengunci akun asset/liability terkait (urut `id`) sebelum insert posting, dan memfinalisasi transaksi dalam DB transaction yang sama.
- [ ] Penguncian mengikuti urutan: transaksi (urut `id`) → pasangan `review_candidates` terdampak (urut `id`) → akun asset/liability (urut `id`).
- [ ] Tidak ada nominal, `real_amount`, atau payload di log, error, atau pesan tes. Tidak ada sampel asli di repo.
- [ ] Kontrak API sesuai ARCHITECTURE (kode error, `Cache-Control: no-store`).
- [ ] Task dicentang di `docs/TASKS.md` dalam commit yang sama.

**Format task:** tiap task ≤ ½ hari, dengan file, rujukan, tes, dan DoD. Bila membengkak, pecah sebelum lanjut.

## Anggaran waktu

Estimasi batas atas per task, dalam hari kerja (AT-10).

- **M0 (5,0):** TK-001 0,25 · TK-002b 0,25 · TK-007a 0,5 · TK-008 0,5 · TK-001b 0,25 · TK-002a 0,5 · TK-003 0,25 · TK-004 0,5 · TK-005 0,5 · TK-006a 0,5 · TK-006b 0,5 · TK-007b 0,5.
- **M1 (5,5):** TK-101 0,5 · TK-102a 0,5 · TK-102b 0,5 · TK-102c 0,5 · TK-103a 0,5 · TK-103b 0,5 · TK-104 0,25 · TK-105 0,25 · TK-106 0,25 · TK-107 0,25 · TK-108 0,5 · TK-109 0,5 · TK-110a 0,25 · TK-110b 0,25.
- **M2 (2,0):** TK-201 0,5 · TK-301 0,5 · TK-302 0,5 · TK-303 0,5.
- **M3 (3,5):** TK-304 0,5 · TK-305 0,25 · TK-309a 0,25 · TK-309b 0,25 · TK-309c 0,25 · TK-310 0,25 · TK-311 0,5 · TK-312 1,0 · TK-313 0,25.
- **M4 CSV dan review (5,5):** TK-202 0,5 · TK-203 0,5 · TK-204a 0,25 · TK-204b 0,5 · TK-205 0,25 · TK-206 0,5 · TK-207 0,5 · TK-208 0,5 · TK-209 0,5 · TK-210 0,5 · TK-211 0,25 · TK-212 0,5 · TK-311 ulang 0,25.
- **M4 struk (1,25):** TK-306 0,5 · TK-307 0,5 · TK-308 0,25.

| Tahap | Isi | Hari | Kumulatif |
|---|---|---|---|
| Gate PWA | TK-001, 002b, 007a, 008 | 1,5 | 1,5 |
| Sisa M0 | TK-001b, 002a, 003, 004, 005, 006a, 006b, 007b | 3,5 | 5,0 |
| M1 | integritas ledger dan sisa W1 | 5,5 | 10,5 |
| M2 | reversal dan rekonsiliasi | 2,0 | 12,5 |
| M3 | kategori aturan, backup, metrik, verifikasi, install.sh, opsi pengingat | 3,5 | 16,0 |
| M4 CSV dan review | hanya Jalur A | 5,5 | 21,5 |
| M4 struk | hanya jika sampel dan M4 selesai | 1,25 | 22,75 |

- **Jalur B (M0–M3) = 16,0 hari**, estimasi batas atas tanpa buffer (sebelumnya 14,75; TK-312 dan TK-313 menambah 1,25 setelah arah open source/self-hosted). Tidak muat di 15 hari tanpa potong. Urutan potong bila meleset atau kapasitas berkurang: (1) TK-304–305 (Should, 0,75) → 15,25; (2) TK-313 (dokumen opsi, 0,25) → 15,0; (3) persempit TK-312 (hanya `install` + `upgrade`; `backup`/`restore` memakai `ops/backup.sh` langsung). Pertahankan rekonsiliasi dan uji restore.
- **Jalur A tidak muat di 15 hari.** Menambah M4 menghasilkan 21,5 hari. Faqih memutuskan perpanjangan di TK-001. FR-3/FR-4 berstatus Should, jadi M4 tidak boleh mengorbankan Must.
- **Penamaan W1–W3 di dokumen lain berarti urutan, bukan batas minggu.** W1 (Must pencatatan) selesai pada hari 10,5 dan meluber ke minggu kedua. Seluruh isinya Must, jadi tidak dipotong diam-diam.
- Jawaban pertanyaan terbuka 15 menentukan.

---

## M0 — Fondasi dan gate PWA

Tujuan: jalur terpendek dari repo kosong sampai prototipe form bisa diukur di home screen HP Faqih (NFR-1). Jalur gate: TK-001 → TK-002b → TK-007a → TK-008 (1,5 hari, gate selesai di hari 2). Task lain M0 mengikuti dan tidak menunggu keputusan platform, kecuali TK-007b.

### TK-001 — Rencana dan konfirmasi asumsi

- [x] Tulis rencana: struktur folder, skema DB, urutan task, asumsi. Minta konfirmasi Faqih sebelum kode.
- [x] Konfirmasi dengan Faqih:
  - Keputusan cakupan dan jadwal (a/b/c, bagian Pertanyaan terbuka) dan pertanyaan 15.
  - A-10 (SQLAlchemy 2 + Alembic).
  - Primitif enkripsi payload (pertanyaan 10).
  - Metode enkripsi backup (pertanyaan 11).
  - Host HTTPS untuk gate (pertanyaan 7). Home screen butuh HTTPS.
  - Aturan normalisasi merchant (AT-5).
  - Penyimpanan sesi sisi server dan prosedur ganti password (AT-9).
  - Direktori kerja, cara memuat `MIGRATION_DATABASE_URL` ke Alembic, dan perintah frontend. Catat di README.
  - Pertanyaan 5 (pengaman sementara AT-12) dan 14 (ADR 0001).
- [x] Verifikasi `AGENTS.md`, `README.md`, PRD, BRD, dan ADR 0001 selaras dengan ARCHITECTURE dan RISKS (daftar di bagian Konsistensi dokumen). Selesaikan konflik lebih dulu, terutama `finalized_at` vs `recorded_at <> now()`.
- [x] Catat jawaban pertanyaan terbuka yang sudah ada.

**File:** tidak ada (rencana di PR/issue). `AGENTS.md`, `README.md`, `docs/PRD.md`, `docs/BRD.md`, `docs/adr/0001-pilihan-stack.md`, `docs/ARCHITECTURE.md`, `docs/RISKS.md` (hanya bila ada ketidakselarasan).
**Rujukan:** A-9, A-10; ADR 0001; AT-5, AT-8, AT-9, AT-11, AT-12, AT-13; S-02; P-08.
**Tes wajib:** tidak ada.
**DoD:** Faqih menyetujui rencana, cakupan, dan jadwal. Hal yang belum diputuskan tercatat sebagai asumsi. Tidak ada konflik dokumen yang belum diselesaikan.

### TK-002b — Scaffold root, frontend, proxy, README

- [x] Struktur folder root sesuai ARCHITECTURE. `AGENTS.md` ada di root.
- [x] `.gitignore` (`.env`, backup, sampel CSV/struk) dan `.env.example` berisi placeholder.
- [x] `frontend/package.json` (Next.js, TypeScript) dengan `scripts` install/dev/build. Service `web` di `docker-compose.yml`.
- [x] Service `proxy`: `/` → `web`, satu origin. Rute `/api/v1` → `api` ditambahkan di TK-002a.
- [x] README: cara menjalankan dan menguji, perintah frontend, dan placeholder "Hasil uji PWA", "Hasil verifikasi akhir", "Query metrik".

**File:** `frontend/package.json`, `docker-compose.yml`, `.gitignore`, `.env.example`, `ops/proxy/*`, `README.md`.
**Rujukan:** A-9; ADR 0001.
**Tes wajib:** cek manual: `/` melayani `web` lewat proxy.
**DoD:** `docker compose up` menjalankan `web` dan `proxy`. Tidak ada secret di repo. Tanpa CORS terbuka.

### TK-007a — Prototipe form capture (stub, tanpa backend)

- [ ] Rute `/`: form capture dengan field nominal, akun (Livin' by Mandiri, DANA, Tunai), merchant/catatan, kategori. Daftar akun dan kategori statis.
- [ ] Validasi klien (bilangan bulat > 0). Tombol simpan nonaktif sesaat; simpan hanya menampilkan konfirmasi. **Tidak ada panggilan API dan tidak ada penyimpanan data** di Cache Storage, localStorage, atau IndexedDB.
- [ ] `manifest` PWA dan service worker yang hanya meng-cache aset statis.

**File:** `frontend/src/app/*`, `frontend/public/manifest*`, `frontend/public/sw*`.
**Rujukan:** FR-1, NFR-1, NFR-4; S-06; A-8; AT-11.
**Tes wajib:** cek manual: validasi klien menolak input tidak sah. Prototipe terpasang dari home screen. DevTools: tidak ada data tersimpan di storage browser.
**DoD:** prototipe siap diukur. Tanpa logika ledger. Dasar form dipakai ulang di TK-007b.

### TK-008 — Deploy prototipe HTTPS dan uji gate PWA

- [ ] **Jalur HTTPS gate:** tailnet (`tailscale serve --https=<port bebas>` ke `127.0.0.1:8080`) bila HTTPS tailnet aktif (dicek 2026-12-21: aktif, sertifikat valid); selain itu Cloudflare Tunnel. Jalur tailnet: HP harus tersambung ke Tailscale, tanpa DNS atau hostname publik. Jalur Tunnel: cek dulu apakah Tunnel sudah ada dan siapa yang mengatur hostname; jangan membuat record DNS terpisah bila konfigurasi Tunnel sudah membuatnya; record DNS/hostname dibuat Faqih manual; token tidak masuk chat atau repo. Agent tidak menyentuh host atau DNS dan tidak SSH tanpa izin eksplisit; Faqih menjalankan perintah deploy dari checklist.
- [ ] Deploy `web` dan `proxy` ke VPS, dijalankan Faqih: image dibangun di laptop (`--platform` sesuai VPS) dan dikirim lewat `docker save | ssh ... docker load`, tanpa build di VPS. Tanpa `api`, DB, atau data. Verifikasi hanya HTTPS terlayani dan prototipe tanpa data. Cookie `Secure` dan `X-Forwarded-Proto` diuji di TK-103b, bukan di sini.
- [ ] Pasang ke home screen HP Faqih. Catat Android atau iOS.
- [ ] Ukur dari buka lewat home screen sampai tersimpan. Disarankan ≥10 kali (AT-1). Hitung median dan catat jumlah pengukuran.
- [ ] Median ≥15 detik: catat hambatan (keyboard, jumlah tap, pemasangan) tanpa mengusulkan Flutter.
- [ ] Catat hasil di README, bagian "Hasil uji PWA". Pencatatan hasil terpisah dari keputusan.

**File:** `docker-compose.yml`, `ops/proxy/*`, `README.md`.
**Rujukan:** NFR-1; T-02; ADR 0001 tindak lanjut; AT-1, AT-11.
**Tes wajib:** uji manual home screen sesuai di atas.
**DoD:** hasil tercatat (median, jumlah pengukuran, platform, hambatan bila ada). Pengukuran ini tidak mencakup login dan latensi API (AT-11).

**Keputusan Faqih setelah hasil tercatat** (bukan pekerjaan agent):

- **Go (median <15 detik):** task UI dibuka (TK-007b, 109, 110a, 110b, 211, 212, 303, 308).
- **No-go (median ≥15 detik):**
  - Backend lanjut: TK-002a sampai TK-006b dan seluruh M1 non-UI (TK-101–108). Semua task UI tertahan.
  - Agent menyajikan hambatan terukur. Faqih memilih (1) memperbaiki hambatan di PWA lalu mengulang TK-008, atau (2) mengevaluasi ulang platform. Flutter hanya bila Faqih memutuskannya.
  - Perubahan jadwal diputuskan Faqih. Backend tetap berlaku karena API-first.

### TK-001b — Tiga ADR kesepakatan panel

Dikerjakan setelah TK-008. Tidak menunggu keputusan platform.

- [x] Tulis satu paragraf per ADR, bersumber dari kesepakatan panel dan dokumen yang ada, tanpa fakta baru:
  - `docs/adr/0002-tanpa-llm.md`: tanpa LLM di MVP.
  - `docs/adr/0003-tanpa-auto-merge.md`: tanpa auto-merge. Kemiripan hanya memicu review.
  - `docs/adr/0004-saldo-riil-snapshot-manual.md`: saldo riil = snapshot manual.
- [x] Perbarui peta dokumen di `AGENTS.md` dan `README.md`. Hapus keterangan "belum ditulis".

**File:** `docs/adr/0002-tanpa-llm.md`, `docs/adr/0003-tanpa-auto-merge.md`, `docs/adr/0004-saldo-riil-snapshot-manual.md`, `AGENTS.md`, `README.md`.
**Rujukan:** ADR 0001; ARCHITECTURE; RISKS; pertanyaan 14.
**Tes wajib:** tidak ada. Cek manual: tiap ADR satu paragraf dan tidak bertentangan dengan ARCHITECTURE.
**DoD:** tiga berkas ada dan dirujuk. Jika Faqih menghapus ADR 0001, penomoran 0002–0004 tidak berubah.

### TK-002a — Scaffold backend, Compose, config

- [x] `backend/pyproject.toml`, `backend/app/{main,config,db}.py`.
- [x] `docker-compose.yml`: tambah `db` (volume data) dan `api` (satu worker). Rute proxy `/api/v1` → `api`.
- [x] `app/config.py` membaca env. `api` gagal start bila variabel wajib W1 kosong: `DATABASE_URL`, `SESSION_SECRET`, `AUTH_PASSWORD_HASH`, `APP_ORIGIN`. `MIGRATION_DATABASE_URL` dibaca Alembic.
- [x] Variabel kondisional (`PAYLOAD_ENC_KEY`, `MAX_UPLOAD_BYTES`, `BACKUP_ENC_KEY`) **tidak** diperiksa saat start W1 (lihat ARCHITECTURE, Konfigurasi).
- [x] `.env.example` diperbarui dengan variabel W1.
- [x] Endpoint `/health` di luar prefiks `/api/v1`, tidak diteruskan proxy, dipakai healthcheck Compose.

**File:** `docker-compose.yml`, `.env.example`, `ops/proxy/*`, `backend/pyproject.toml`, `backend/app/{main,config,db}.py`, `backend/tests/test_invariants.py`.
**Rujukan:** A-9, A-13; NFR-4.
**Tes wajib:** pytest: start dengan variabel wajib W1 kosong → gagal dengan pesan jelas. Start tanpa `PAYLOAD_ENC_KEY` dan `MAX_UPLOAD_BYTES` → berhasil. pytest dasar jalan di PostgreSQL asli dari Compose. Cek manual: `/health` tidak dapat diakses lewat proxy. Request ke `/api/v1/*` dijawab `api`, bukan halaman `web`.
**DoD:** `docker compose up` menjalankan `db`, `api`, `web`, `proxy`. Tidak ada secret di repo.

### TK-003 — Backup terenkripsi

Dikerjakan setelah TK-002a dan sebelum TK-101. Tidak menunggu TK-008.

- [x] `ops/backup.sh`: `pg_dump` lalu enkripsi sebelum keluar host. Kunci/penerima dari `BACKUP_ENC_KEY`, terpisah dari `PAYLOAD_ENC_KEY`. Metode sesuai konfirmasi TK-001.
- [x] Dokumentasikan perintah restore di README.

**File:** `ops/backup.sh`, `README.md`.
**Rujukan:** NFR-4; T-06; S-02, S-05.
**Tes wajib:** cek manual: dump → dekripsi → restore ke DB sementara berhasil. Tes otomatis #13 ada di TK-309b.
**DoD:** skrip bisa dijalankan sebelum migrasi. Tidak ada kunci di repo.

### TK-004 — Migrasi skema inti dan seed

- [x] Alembic baseline. Tabel: `accounts`, `categories`, `merchants`, `transactions`, `postings`. Kolom dan tipe sesuai ARCHITECTURE:
  - Uang `BIGINT`, waktu `timestamptz`.
  - `transactions`: `kind`, `amount` (CHECK > 0), `account_id`, `counter_account_id`, `merchant_id`, `category_id`, `status`, `origin` (CHECK `manual|import`), `finalized_at` null, `note`, `reverses_txn_id`, `created_at`.
  - `postings`: `amount` ≠ 0, `recorded_at default now()`.
- [x] Seed: Livin' by Mandiri, DANA, Tunai (asset); SPayLater (liability); `opening_balance`, `adjustment` (equity); `uncategorized` (expense). Kategori `uncategorized` menunjuk akun bebannya.
- [x] Setup pytest: `conftest.py` dengan PostgreSQL asli.

**File:** `backend/alembic/versions/*`, `backend/app/models.py`, `backend/tests/conftest.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-1, FR-2, NFR-3; A-2, A-3, A-4, A-14; AT-4, AT-8.
**Tes wajib:** `upgrade` pada DB kosong berhasil. Seed menghasilkan tepat 7 akun dengan tipe benar. Tipe kolom uang `BIGINT`, waktu `timestamptz`. `origin` menolak nilai di luar `manual|import`. `amount` ≤ 0 pada `transactions` ditolak.
**DoD:** skema naik bersih di DB kosong. Semua akun asset dianggap likuid.

### TK-005 — Auth: login, logout, sesi

- [x] Migrasi `sessions` (AT-9). Token acak ditandatangani `SESSION_SECRET`. DB hanya menyimpan hash token.
- [x] `POST /auth/login`: verifikasi password terhadap `AUTH_PASSWORD_HASH`, buat sesi di server, set cookie `HttpOnly; Secure; SameSite=Strict` dengan masa berlaku `SESSION_TTL_DAYS` (default 30).
- [x] `POST /auth/logout` menghapus baris sesi.
- [x] Dependensi sesi untuk semua router di bawah `/api/v1` selain login → `401 unauthenticated`.
- [x] Format error sesuai ARCHITECTURE.
- [x] README: prosedur ganti `AUTH_PASSWORD_HASH` atau `SESSION_SECRET` (hapus semua baris `sessions`).

**File:** `backend/alembic/versions/*`, `backend/app/auth.py`, `backend/app/main.py`, `backend/app/schemas.py`, `README.md`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-4; A-1, A-12; S-03, S-08; AT-9.
**Tes wajib:** bagian Tes #12:
- Login benar → cookie dengan atribut benar.
- Login salah → `401`.
- Request anonim ke endpoint data lewat proxy → `401` (membuktikan routing ke `api`).
- Setelah logout, cookie lama dipakai ulang → `401` (sesi dicabut di server).
- Sesi kedaluwarsa → `401`.

**DoD:** sesi dipakai semua endpoint berikutnya. Password hanya sebagai hash di env.

### TK-006a — LedgerService: normalisasi merchant dan expense

- [x] Fungsi normalisasi merchant bersama (AT-5, usulan dari TK-001). Label dinormalisasi lalu dicari atau dibuat di `merchants` (`name_norm`).
- [x] `LedgerService.create_expense`, satu DB transaction:
  1. Kunci akun sumber (`FOR UPDATE`).
  2. Buat transaksi `confirmed`, `origin='manual'`, `finalized_at` null.
  3. Buat dua posting: akun beban kategori `+amount`, akun sumber `−amount`.
  4. Isi `finalized_at`.
- [x] Akun sumber harus asset. `category_id` harus ada, kosong = `uncategorized`.

**File:** `backend/app/services/ledger.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-1, NFR-3; A-11; AT-4, AT-5, AT-8.
**Tes wajib:**
- Expense menghasilkan dua posting dengan sum 0, `origin='manual'`, `finalized_at` terisi, dan saldo akun sumber turun.
- Akun non-asset atau `category_id` tidak ada → ditolak, tanpa transaksi atau posting.
- Label merchant beda huruf besar/spasi → satu merchant.
- Dua capture bersamaan pada akun sama: keduanya sukses dan saldo benar.

**DoD:** sum=0 dijaga service; trigger menyusul di TK-101.

### TK-006b — API capture dan daftar akun dasar

- [x] `POST /transactions`: wajib `amount`, `account_id`. Opsional `merchant`, `note`, `category_id`, `occurred_at` (default sekarang). Validasi `StrictInt` > 0.
- [x] `GET /accounts` dasar: saldo tampilan akun asset dan `cash_available`. `GET /categories`.

**File:** `backend/app/routers/{transactions,accounts,categories}.py`, `backend/app/schemas.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-1, NFR-3; US Quick-capture; A-11.
**Tes wajib:** nominal kosong/string/pecahan/nol/negatif → `422 validation_error`, tanpa transaksi atau posting. Akun non-asset atau `category_id` tidak ada → `422`. Capture valid muncul di `GET /accounts`. Format error sesuai ARCHITECTURE.
**DoD:** capture lewat API berfungsi. Respons membawa `no-store` setelah TK-103a.

### TK-007b — PWA: login dan form capture terhubung API

Bergantung pada go PWA dari TK-008. **Dibangun lebih awal atas override Faqih (lihat `docs/DECISIONS.md`); belum diverifikasi HP; ini bukan go PWA.**

- [x] Halaman login. Rute `/` tetap form capture tanpa halaman antara; ganti stub dengan `POST /transactions`, `GET /accounts`, `GET /categories`.
- [x] Hapus kode stub. Tanpa optimasi default akun sebelum hasil gate dan TK-311.
- [x] Service worker tetap hanya meng-cache aset statis. `/api/v1/*` tidak pernah di-cache.
- [ ] Deploy ulang ke host HTTPS (`web`, `proxy`, `api`, `db`). DB masih sintetis (AT-3). **TERBUKA: dijalankan Faqih; agent tidak deploy.**

**File:** `frontend/src/app/*`, `docker-compose.yml`, `ops/proxy/*`.
**Rujukan:** FR-1, NFR-1, NFR-4; S-06; A-8.
**Tes wajib:** cek manual: validasi klien menolak input tidak sah. Nominal sah tersimpan dan muncul di `GET /accounts`. DevTools: respons `/api/v1/*` tidak masuk Cache Storage.
**DoD:** form bisa dipakai end-to-end di HP dengan data sintetis.

---

## M1 — Integritas ledger dan sisa W1

Data riil boleh masuk hanya setelah TK-101, TK-102a–c, dan TK-103a–b lulus (AT-3), dan setelah persetujuan Faqih untuk volume tanpa enkripsi disk bila belum ada enkripsi (S-02).

### TK-101 — Trigger komposisi, sum = 0, dan finalisasi

- [x] Jalankan `ops/backup.sh` bila di host. Migrasi SQL: constraint trigger `DEFERRABLE INITIALLY DEFERRED` pada `postings` dan `transactions` (INSERT/UPDATE):
  - `confirmed`: `finalized_at` terisi, ≥2 posting, `SUM(amount) = 0`.
  - `needs_review` dan `rejected`: `finalized_at` null dan nol posting.
- [x] `BEFORE INSERT` pada `postings`: tolak bila `transactions.status <> 'confirmed'` atau `transactions.finalized_at IS NOT NULL`. **Tanpa perbandingan waktu** (AT-8).
- [x] Petakan error DB ke `409 unbalanced_transaction`.
- [x] Index `postings(account_id, txn_id)`, `transactions(occurred_at)`.

**File:** `backend/alembic/versions/*`, `backend/app/db.py`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-2; T-03, T-09; AT-8.
**Tes wajib:**
- Tes #1: transaksi tidak seimbang ditolak. `confirmed` tanpa posting, <2 posting, atau tanpa `finalized_at` ditolak. `needs_review`/`rejected` dengan posting atau `finalized_at` ditolak.
- Tes #3: posting ke `needs_review` ditolak.
- Tes #2 (penambahan posting): posting ke transaksi yang sudah final ditolak, dari DB transaction yang sama maupun lain.
- Insert transaksi, posting, lalu finalisasi dalam satu DB transaction lolos tanpa false-reject.
- Urutan konfirmasi `needs_review → confirmed` + posting + finalisasi dalam satu DB transaction lolos (dites dengan SQL; LedgerService menyusul di TK-207).

**DoD:** migrasi naik di DB sintetis tanpa gagal. Transaksi hasil TK-006a tetap lolos.

### TK-102a — Trigger append-only, tanpa DELETE transaksi, kolom terkunci

- [x] `BEFORE UPDATE OR DELETE` pada `postings` → exception. Trigger statement-level menolak `TRUNCATE`.
- [x] `BEFORE DELETE` dan `TRUNCATE` pada `transactions` → exception untuk semua status.
- [x] `BEFORE UPDATE` pada `transactions`:
  - Tolak ubah `occurred_at`, `amount`, `account_id`, `counter_account_id`, `kind`, `reverses_txn_id`, `category_id` bila `confirmed`.
  - Tolak ubah `origin` kapan pun.
  - `finalized_at` hanya boleh berubah dari null ke terisi, sekali, hanya pada `confirmed`.
  - `merchant_id` dan `note` boleh berubah.
  - Transisi status sah hanya `needs_review → confirmed | rejected`. Saat transisi, `category_id` boleh diisi bersamaan.

**File:** `backend/alembic/versions/*`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-2; T-03; AT-8.
**Tes wajib:** Tes #2:
- `UPDATE`/`DELETE`/`TRUNCATE` pada `postings` ditolak.
- `DELETE`/`TRUNCATE` pada `transactions` ditolak untuk semua status.
- Ubah kolom ledger (termasuk `category_id`) pada transaksi `confirmed` ditolak. Ubah `note` diizinkan.
- `finalized_at` terisi tidak bisa diubah atau dikosongkan.
- Isi `category_id` saat transisi `needs_review → confirmed` diizinkan.

**DoD:** semua fitur M0 tetap jalan.

### TK-102b — Constraint reversal

- [x] `CHECK ((kind='reversal') = (reverses_txn_id IS NOT NULL))`.
- [x] Unique index parsial pada `reverses_txn_id`.
- [x] Trigger `BEFORE INSERT`: target `confirmed`, `kind <> 'reversal'`, `occurred_at` sama dengan target.

**File:** `backend/alembic/versions/*`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-2; T-04; A-4.
**Tes wajib:** Tes #9 sebagian: reversal kedua pada transaksi yang sama ditolak. Reversal atas `reversal` ditolak. Reversal atas transaksi non-`confirmed` ditolak. `occurred_at` berbeda dari target ditolak.
**DoD:** constraint aktif di DB, tidak hanya di service.

### TK-102c — Role database aplikasi dan migrasi

- [x] Role aplikasi dan role migrasi terpisah.
- [x] Role aplikasi: tanpa `UPDATE`/`DELETE`/`TRUNCATE` pada `postings`; tanpa `DELETE`/`TRUNCATE` pada `transactions` (`UPDATE` tetap, dibatasi trigger); hak penuh pada `sessions`. `REVOKE` pada `raw_events` menyusul di TK-202.
- [x] `DATABASE_URL` memakai role aplikasi. `MIGRATION_DATABASE_URL` memakai role migrasi.

**File:** `ops/db/init-roles.sql` (usulan, konfirmasi di TK-001), `docker-compose.yml`, `backend/app/config.py`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-2, NFR-4; T-03.
**Tes wajib:** Tes #2: `UPDATE`/`DELETE` pada `postings` dan `DELETE` pada `transactions` lewat role aplikasi ditolak karena hak, bukan hanya trigger.
**DoD:** seluruh fitur M0 tetap jalan memakai role aplikasi.

### TK-103a — Hardening: CSRF, no-store, log bersih

- [x] Semua request non-`GET`/`HEAD` wajib `Origin` = `APP_ORIGIN`, selain itu `403 forbidden_origin`.
- [x] `Cache-Control: no-store` pada semua respons `/api/v1`.
- [x] Logging hanya metadata (path, status, durasi, ID). Tidak ada body `/imports`/`/receipts`, nominal, atau `real_amount`.

**File:** `backend/app/auth.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-4; S-01, S-03.
**Tes wajib:**
- Tes #12 bagian: non-`GET` dengan `Origin` salah → `403`. Anonim ke setiap endpoint `/api/v1` kecuali login → `401`. `/health` di luar prefiks dan tidak diteruskan proxy.
- Header `no-store` ada di semua respons `/api/v1`.
- Capture sintetis: log tidak memuat nominal.

**DoD:** respons API membawa `no-store`. Log dicek bersih.

### TK-103b — Batas login dan gerbang data riil

- [x] Batas login `LOGIN_MAX_ATTEMPTS` per `LOGIN_WINDOW_SECONDS` per IP, di memori → `429 rate_limited`. IP klien dari `CF-Connecting-IP`, dan `X-Forwarded-Proto`, dipercaya hanya bila origin tidak terbuka langsung. Tanpa jalur tepercaya, abaikan header dan jangan anggap rate limit per IP berfungsi (catat di README).
- [ ] **TERBUKA (manual Faqih)** Produksi: origin bind 127.0.0.1 di belakang Cloudflare Tunnel. Uji cookie `Secure` di belakang Cloudflare di sini, bukan di TK-008.
- [ ] **TERBUKA (keputusan Faqih)** Putuskan host produksi dan enkripsi disk di sini.
- [ ] **TERBUKA** Setelah TK-101, TK-102a–c, TK-103a, dan TK-103b hijau: reset DB sintetis (volume baru) di host produksi.
- [ ] **TERBUKA (langkah eksplisit)** Produksi memakai volume DB baru dan kosong. Jangan membawa DB dev: ledger append-only, jadi transaksi sintetis di DB dev (mis. "Uji Restore" 1.234) tidak bisa dihapus atau dikoreksi lewat SQL dan tidak boleh ikut ke produksi. Pastikan `docker volume ls` host produksi tidak memuat volume dev sebelum data riil pertama.
- [ ] **TERBUKA (S-02)** Sebelum data riil pertama: minta persetujuan eksplisit Faqih bila volume tanpa enkripsi disk (S-02). Catat status persetujuan di README.

**File:** `backend/app/auth.py`, `backend/app/config.py`, `ops/proxy/*`, `README.md`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-4; S-02, S-04, S-09; A-12, A-13; AT-3.
**Tes wajib:** Tes #12 bagian: login melebihi batas → `429`. Cek manual: IP asli sampai ke API di belakang Tunnel. Origin tidak bisa diakses langsung. Cookie `Secure` bekerja di belakang Cloudflare.
**DoD:** DB sintetis sudah di-reset. Status persetujuan S-02 tercatat.

### TK-104 — Kategori dan daftar transaksi

- [x] `POST /categories`: buat kategori dan akun bebannya dalam satu DB transaction. Nama akun beban diusulkan di rencana TK-001.
- [x] `GET /transactions` dengan filter `account_id`, `status`, rentang tanggal.

**File:** `backend/app/routers/{categories,transactions}.py`, `backend/app/schemas.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-1; A-2, A-11.
**Tes wajib:** `POST /categories` atomik (gagal → tidak ada yang tersimpan). Capture dengan `category_id` memposting ke akun beban kategori itu. Filter daftar benar.
**DoD:** kategori tersedia sejak W1.

### TK-105 — Saldo awal (asset dan SPayLater)

- [x] `LedgerService.opening_balance`: asset → akun `+amount`, `opening_balance` `−amount`. SPayLater → `opening_balance` `+amount`, SPayLater `−amount`. `origin='manual'`.
- [x] `POST /accounts/{id}/opening-balance`. Hanya asset atau SPayLater, selain itu `422`. `amount` `StrictInt` > 0.
- [x] `GET /accounts`: liability tampil `−SUM` (utang positif), plus total liabilitas terpisah dari `cash_available`.

**File:** `backend/app/services/ledger.py`, `backend/app/routers/accounts.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-1, FR-2; US Saldo awal, SPayLater.
**Tes wajib:** pola posting kedua kasus benar dan sum 0. Saldo asset dan utang SPayLater tampil positif. Kas tersedia tidak menyertakan liabilitas. Akun equity/expense atau nominal tidak valid → `422`, tanpa posting.
**DoD:** saldo awal tercatat lewat posting, bukan ubah saldo langsung.

### TK-106 — Transfer antarakun aset

- [x] `LedgerService.transfer`: tujuan `+amount`, sumber `−amount`, `kind='transfer'`, `counter_account_id`. Kunci kedua akun urut `id`.
- [x] `POST /transfers` (`from_account_id`, `to_account_id`, `amount`). Kedua akun harus asset dan berbeda (AT-6), selain itu `422`.

**File:** `backend/app/services/ledger.py`, `backend/app/routers/transactions.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-1; US Saldo awal dan transfer.
**Tes wajib:** dua posting berlawanan, tidak menyentuh akun beban. Akun liability atau akun sama → `422`. Kas tersedia tidak berubah. Dua transfer berlawanan bersamaan tidak deadlock.
**DoD:** transfer tidak muncul sebagai pengeluaran.

### TK-107 — Pembayaran SPayLater

- [x] **Sebelum endpoint dibuka**, tetapkan perilaku nominal di atas utang tercatat. Tanya Faqih (pertanyaan 5). Tanpa jawaban berlaku AT-12: ditolak `409 conflict` dengan pesan "melebihi utang tercatat", tanpa transaksi atau posting. Catat di README bahwa ini pengaman sementara, bukan keputusan akhir.
- [x] `LedgerService.liability_payment`, satu DB transaction:
  1. Kunci akun kas dan SPayLater (urut `id`).
  2. Hitung utang tercatat **setelah kunci** (saldo tampilan SPayLater).
  3. Tolak bila `amount` > utang (perilaku di atas).
  4. Posting SPayLater `+amount`, akun kas `−amount`, `kind='liability_payment'`, `account_id` = akun kas, `counter_account_id` = SPayLater. `origin='manual'`.
- [x] `POST /liability-payments` (`from_account_id`, `amount`). Sumber harus asset.

**File:** `backend/app/services/ledger.py`, `backend/app/routers/transactions.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-2; US SPayLater; P-05; AT-12.
**Tes wajib:**
- Tes #11: kas dan utang turun, tanpa posting ke akun beban. Kas tersedia tidak menyertakan liabilitas.
- Nominal sama dengan utang → utang 0. Nominal di atas utang → `409`, tanpa transaksi. Utang 0 lalu bayar → `409`.
- Sumber non-asset atau nominal tidak valid → `422`.
- **Dua pembayaran serentak yang totalnya melebihi utang:** yang kedua ditolak `409` dan utang tidak pernah negatif. Dua pembayaran serentak yang totalnya ≤ utang: keduanya berhasil dan utang akhir benar.

**DoD:** utang dan kas konsisten di `GET /accounts`. Perilaku sementara tercatat di README.

### TK-108 — Snapshot saldo manual dan `snapshot_stale`

- [x] Migrasi `balance_snapshots` (`account_id`, `real_amount BIGINT`, `checked_at timestamptz`, `note`). **Tanpa kolom saldo buku.** Index `(account_id, checked_at DESC)`. Tanpa endpoint update atau delete.
- [x] `POST /accounts/{id}/snapshots`. Hanya asset atau liability, selain itu `422`. `real_amount` memakai konvensi tampilan (A-15): SPayLater = utang positif.
- [x] `GET /accounts` menyertakan snapshot terakhir dan `snapshot_stale` (true bila belum ada snapshot atau `checked_at` terakhir >7 hari; tepat 7 hari = false).

**File:** `backend/alembic/versions/*`, `backend/app/routers/accounts.py`, `backend/app/services/reconciliation.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-5; US Snapshot manual dan pengingat; A-15.
**Tes wajib:** snapshot tersimpan dengan `real_amount` dan `checked_at`. Tabel tidak punya kolom saldo buku. `snapshot_stale` benar untuk >7 hari, tepat 7 hari, <7 hari, dan tanpa snapshot. Akun equity/expense → `422`. Role aplikasi tidak bisa `UPDATE`/`DELETE` snapshot (hak minimum).
**DoD:** snapshot tidak pernah diubah.

### TK-109 — UI halaman akun, snapshot, pengingat

Bergantung pada go PWA dari TK-008. **Dibangun atas override Faqih; belum diverifikasi HP; bukan go PWA.**

- [x] Halaman akun: saldo per akun, kas tersedia, total utang SPayLater, form snapshot.
- [x] Pengingat `snapshot_stale` hanya di halaman akun, tidak di rute `/`.

**File:** `frontend/src/app/accounts/*`.
**Rujukan:** FR-5, NFR-1; US Snapshot manual dan pengingat; P-01.
**Tes wajib:** cek manual: pengingat tampil bila snapshot basi atau belum ada. Tidak muncul di rute `/`. Snapshot tersimpan dan terlihat.
**DoD:** alur capture tidak berubah dan tidak diselang pengingat.

### TK-110a — UI saldo awal dan buat kategori

Bergantung pada go PWA dari TK-008.

- [x] Form saldo awal per akun (asset dan SPayLater). Validasi klien sama dengan server. Tombol nonaktif saat request.
- [x] Form buat kategori (nama) di halaman akun. Kategori baru tersedia di form capture.

**File:** `frontend/src/app/accounts/*`.
**Rujukan:** FR-1, FR-2; US Quick-capture (kategori manual W1).
**Tes wajib:** cek manual: saldo awal mengubah saldo sesuai pola. Kategori baru muncul di form capture dan dipakai posting. Error server tampil.
**DoD:** saldo awal dan kategori bisa dicatat dari HP.

### TK-110b — UI transfer dan pembayaran SPayLater

Bergantung pada go PWA dari TK-008.

- [x] Form transfer dan pembayaran SPayLater. Validasi klien sama dengan server. Tombol nonaktif saat request.
- [x] Error server tampil, termasuk `409` pembayaran melebihi utang (TK-107).

**File:** `frontend/src/app/accounts/*`.
**Rujukan:** FR-1, FR-2.
**Tes wajib:** cek manual: kedua alur mengubah saldo sesuai pola. Pembayaran di atas utang menampilkan pesan penolakan. Error server tampil.
**DoD:** seluruh cakupan pencatatan W1 bisa dipakai dari HP. **Akhir M1.**

---

## M2 — W2: reversal dan rekonsiliasi (semua jalur)

Rekonsiliasi adalah Must (FR-5), jadi dikerjakan sebelum importer (AT-13).

### TK-201 — Reversal

API-only di MVP, tanpa UI (pertanyaan 13). Di UI, reversal terjadi lewat **Gabungkan** (M4).

- [x] `LedgerService.reverse`, satu DB transaction: kunci transaksi target, kunci akun terkait, lalu buat transaksi `kind='reversal'`, `reverses_txn_id`, `origin='manual'`, posting negasi, `occurred_at` = asal, `recorded_at` = waktu koreksi, difinalisasi (AT-8).
- [x] `POST /transactions/{id}/reverse`. Target `confirmed`, bukan `reversal`, belum dibalik; selain itu `409 conflict`.

**File:** `backend/app/services/ledger.py`, `backend/app/routers/transactions.py`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-2; A-4; T-04.
**Tes wajib:**
- Saldo akun kembali seperti sebelum transaksi asal. `occurred_at` reversal = asal.
- Reversal ganda, reversal atas reversal, dan reversal atas `needs_review` → `409`.
- Dua request bersamaan: tepat satu berhasil.

**DoD:** posting lama tidak tersentuh. Penanganan pasangan review (void, penguncian pasangan) ditambahkan di TK-210.

### TK-301 — Saldo buku per `checked_at` dan GET rekonsiliasi

- [x] `ReconciliationService.book_balance(account, checked_at)`: query dengan `occurred_at <= checked_at`, `status='confirmed'`, tanda liabilitas dibalik. Tanpa posting = 0.
- [x] `GET /accounts/{id}/reconciliation`: `snapshot_id`, saldo riil terakhir, `checked_at`, saldo buku, `selisih = real_amount − saldo_buku`.

**File:** `backend/app/services/reconciliation.py`, `backend/app/routers/reconciliation.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-5, NFR-2; T-05; US Rekonsiliasi dan penyesuaian.
**Tes wajib:** Tes #9: reversal tidak mengubah baris snapshot lama, dan saldo buku per `checked_at` ikut terkoreksi (reversal memakai `occurred_at` asal). Tes #10 bagian tanda: saldo buku SPayLater benar. Akun tanpa posting = 0.
**DoD:** `recorded_at` tidak dipakai di perhitungan saldo.

### TK-302 — Penyesuaian eksplisit

- [x] `POST /accounts/{id}/adjustments` (`snapshot_id`, `reason` wajib, `confirm: true`, `expected_diff`). `snapshot_id` harus milik akun di path, selain itu `422`. Tanpa `reason` atau `confirm` → `422`, tanpa posting.
- [x] Satu DB transaction: kunci baris akun, hitung ulang selisih setelah kunci.
  - Selisih 0 → `409 no_difference`.
  - Selisih ≠ `expected_diff` → `409 conflict`.
  - Selain itu buat transaksi `adjustment` sesuai pola posting (asset dan liability berbeda arah), `occurred_at = checked_at`, `amount = abs(d)`, `origin='manual'`, difinalisasi.

**File:** `backend/app/services/reconciliation.py`, `backend/app/services/ledger.py`, `backend/app/routers/reconciliation.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-5, NFR-2; US Rekonsiliasi dan penyesuaian.
**Tes wajib:** Tes #10:
- Utang naik → SPayLater dikredit.
- Penyesuaian tanpa konfirmasi atau alasan tidak membuat posting.
- `snapshot_id` milik akun lain → `422`.
- Diulang → `409 no_difference`.
- `expected_diff` basi → `409 conflict`.
- Penyesuaian bersamaan dengan reversal pada akun yang sama berurutan, dan `expected_diff` basi terdeteksi.
- Snapshot akun equity/expense → `422`.

**DoD:** selisih tidak pernah ditutup otomatis. Konkurensi dengan impor diuji di TK-210 (M4).

### TK-303 — UI rekonsiliasi

Bergantung pada go PWA dari TK-008. **Dibangun atas override Faqih; belum diverifikasi HP; bukan go PWA.**

- [x] Halaman akun: saldo riil terakhir, tanggal cek, saldo buku, selisih. Form penyesuaian dengan alasan, konfirmasi, dan `expected_diff` dari selisih yang terlihat.
- [x] Daftar transaksi akun (`GET /transactions?account_id=…`) untuk mencari transaksi hilang sebelum penyesuaian.

**File:** `frontend/src/app/accounts/*`.
**Rujukan:** FR-5; US Rekonsiliasi dan penyesuaian; P-01.
**Tes wajib:** cek manual: selisih tampil benar. `409` dari data basi tampil sebagai pesan. Penyesuaian tanpa alasan tidak bisa dikirim.
**DoD:** alur: lihat selisih → cari transaksi hilang → baru sesuaikan. **Akhir M2.**

---

## M3 — W3: kategori aturan, operasional, verifikasi

### TK-304 — Alias merchant dan CategorizationService

- [x] Migrasi `merchant_alias` (`alias_norm` PK, `merchant_id`). `GRANT` minimum.
- [x] `CategorizationService`: normalisasi label (AT-5), cari persis di `merchant_alias.alias_norm`, lalu `merchants.default_category_id`. Tidak cocok atau `default_category_id` null → tanpa tebakan.
- [x] `GET/POST /merchant-aliases`, `POST/PATCH /merchants` (atur `default_category_id`). API-only.

**File:** `backend/alembic/versions/*`, `backend/app/services/categorization.py`, `backend/app/routers/{merchants,merchant_aliases}.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-6; US Kategori berbasis aturan.
**Tes wajib:** alias cocok → kategori default merchant (deterministik, hasil sama untuk input sama). Tanpa aturan → tidak menebak. Tanpa kecocokan fuzzy.
**DoD:** tanpa LLM. Tidak bergantung pada tabel impor.

### TK-305 — Terapkan kategori aturan pada capture

- [x] Bila `category_id` kosong, `CategorizationService` menentukan kategori **sebelum posting dibuat**. `category_id` eksplisit tidak ditimpa. Tanpa aturan → `uncategorized`. Berlaku di `POST /transactions`.
- [x] Akun beban posting mengikuti kategori saat konfirmasi. `category_id` terkunci setelah `confirmed` (TK-102a).
- [ ] (M4, di luar cakupan (a); tidak dikerjakan) Titik panggil yang sama dipasang pada baris impor `confirmed` dan `confirm_pending` di M4 (TK-204b, TK-207, TK-209).

**File:** `backend/app/services/ledger.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-6; US Kategori berbasis aturan.
**Tes wajib:** capture tanpa `category_id` dengan merchant beralias → posting ke akun beban kategori benar. `category_id` eksplisit menang. Merchant tak dikenal → `uncategorized`. Tes berjalan tanpa tabel impor.
**DoD:** kecepatan capture tidak berubah (tidak ada field wajib baru).

### TK-309a — Backup terjadwal dan README operasional

- [ ] **TERBUKA (manual Faqih)** Jadwalkan `ops/backup.sh` lewat cron host (contoh: `ops/backup.cron.example`). Frekuensi diputuskan Faqih (pertanyaan 8).
- [x] README bagian Operasional: backup dan restore.

**File:** `ops/backup.sh`, `README.md`.
**Rujukan:** NFR-4; T-06; S-02.
**Tes wajib:** cek manual: cron menjalankan skrip dan hasil terenkripsi, tanpa kunci di repo.
**DoD:** backup terjadwal berjalan.

### TK-309b — Uji restore dan Tes #13

- [x] Restore ke database sementara sebelum akhir M3, dengan **salinan kunci terpisah dari kunci produksi** (S-05). Trigger masih ada. `SUM(postings)` per transaksi = 0.
- [x] Dekripsi payload hanya bila `raw_events` ada. Tanpa tabel impor, pemeriksaan dilewati dan dicatat. Bila M4 dikerjakan, ulangi di TK-202.
- [x] Catat hasil di README.

**File:** `README.md`, `backend/tests/test_invariants.py`.
**Rujukan:** NFR-4; T-06; S-05.
**Tes wajib:** Tes #13 (bagian payload bersyarat).
**DoD:** restore sekali berhasil dijalankan dan tercatat.

### TK-309c — Prosedur rollback

- [x] README bagian Operasional: prosedur rollback (T-10). Sebelum rollback, jalankan `test_invariants.py` dan satu capture sintetis dengan image lama terhadap skema saat ini. Bila gagal, roll-forward. Restore hanya untuk korupsi data.
- [x] Jalankan prosedur sekali pada lingkungan sintetis sebelum data riil.

**File:** `README.md`.
**Rujukan:** NFR-4; T-10.
**Tes wajib:** cek manual: smoke test image lama terhadap skema saat ini dijalankan sekali dan hasilnya dicatat.
**DoD:** prosedur terdokumentasi dan sekali terbukti jalan.

### TK-310 — Query metrik pemakaian

- [x] Query jumlah hari distinct (tanggal Asia/Jakarta) dari `transactions.created_at` untuk `kind='expense' AND origin='manual'` (AT-4), jendela 7 hari. Tanpa komponen analitik baru dan tanpa tabel impor.
- [x] Dokumentasikan di README. Selisih belum terjelaskan per akun diambil dari endpoint rekonsiliasi.

**File:** `README.md`, `ops/*` (skrip query bila perlu), `backend/tests/test_invariants.py`.
**Rujukan:** metrik MVP (BRD, PRD); P-03; AT-4.
**Tes wajib:** reversal, transfer, saldo awal, dan penyesuaian tidak dihitung. Capture manual dihitung. Bagian impor dan **Gabungkan** diuji di TK-208 dan TK-209 (M4).
**DoD:** Faqih bisa menjalankan query tanpa mengubah kode.

### TK-311 — Verifikasi akhir kriteria selesai

Dijalankan setelah M3 (Jalur B). Jalur A: dijalankan ulang setelah M4.

- [x] Jalankan seluruh `test_invariants.py` pada PostgreSQL asli (220 tes hijau, 2026-12-21).
- [ ] **TERBUKA (manual Faqih, HP)** Ukur ulang capture dengan form sungguhan di HP Faqih (termasuk login dan latensi API, AT-11): median <15 detik.
- [ ] **TERBUKA (DevTools HP)** Cek manual: respons `/api/v1/*` tidak masuk cache service worker. Request anonim ditolak. Cookie lama setelah logout ditolak. Log bersih dari nominal/payload.
- [x] Verifikasi urutan data riil: tidak ada data riil yang dicatat sebelum TK-101, TK-102a–c, dan TK-103a–b lulus (S-09). Persetujuan S-02 tercatat.
- [x] Isi README "Hasil verifikasi akhir". Centang tiap kriteria di bawah. Status akhir hanya dua:
  - **Selesai:** semua kriteria wajib untuk jalur yang diambil terpenuhi. Kriteria khusus jalur lain ditandai N/A beserta alasannya.
  - **Belum selesai:** daftar kriteria yang belum terpenuhi. Mencatatnya sebagai risiko terbuka tidak mengubah status menjadi selesai.

**File:** `README.md` (hasil verifikasi).
**Rujukan:** semua FR/NFR; T-02; S-06, S-08, S-09.
**Tes wajib:** seluruh Tes #1–#13 yang berlaku untuk jalur yang diambil.
**DoD:** status akhir tercatat sebagai Selesai atau Belum selesai beserta daftarnya. **Akhir Jalur B.**

### TK-312 — `install.sh` dan rilis self-hosted (NFR-5)

Moniq open source (MIT), self-hosted. Target: Ubuntu/Debian dengan Docker Compose. Skrip tidak mengurus domain atau sertifikat.

- [x] `install.sh` dengan subperintah eksplisit: `install`, `upgrade`, `backup`, `restore`.
- [x] Idempoten. Tidak menimpa `.env` atau volume yang ada. Tidak mencetak secret.
- [x] Generate `SESSION_SECRET` dan `AUTH_PASSWORD_HASH` di mesin target. Hash lewat container (argon2 di image `api`), bukan `pip` di host. Password dibaca interaktif tanpa echo atau dari berkas/stdin, tidak lewat argumen perintah.
- [x] Image rilis bertag tetap, tanpa build di VPS (`ops/release/docker-compose.yml`). Nama registry lewat variabel (`MONIQ_REGISTRY`, `MONIQ_VERSION`). **Publikasi image tertunda** (pekerjaan manual); jangan klaim siap publik sebelum image rilis ada.
- [x] Compose rilis bind `127.0.0.1`. HTTPS lewat reverse proxy milik pengguna (profil Caddy opsional atau `tailscale serve`), hanya didokumentasikan di `docs/DEPLOY.md`, tidak dijalankan skrip. Domain hanya lewat `APP_ORIGIN`.
- [x] `upgrade`: backup dulu, pull tag baru, migrasi (role migrasi), start. `restore`: ke DB sementara dulu bila diminta, tolak menimpa tanpa konfirmasi eksplisit.

**File:** `install.sh`, `ops/release/docker-compose.yml`, `docs/DEPLOY.md`, `ops/tests/itest_install.sh`.
**Rujukan:** NFR-5; S-01, S-03; AT-3.
**Tes wajib:** di laptop dengan image lokal dan direktori sementara: instal bersih → login berhasil; jalankan ulang → `.env` dan volume tidak berubah; tidak ada secret di stdout; `upgrade` mempertahankan data; `backup` lalu `restore` ke DB sementara cocok.
**DoD:** tes hijau di laptop. Uji di VPS bersih dan publikasi image tidak dicentang (manual).

### TK-313 — Opsi pengingat snapshot via Wagent (hanya dokumen)

- [ ] Tulis `docs/opsi-pengingat-wagent.md`: opsi pengingat snapshot basi memakai Wagent (proyek terpisah). **Tidak diimplementasikan**; Moniq wajib berjalan tanpa Wagent; bukan dependensi.
- [ ] Isi pengingat tanpa nominal dan tanpa DB bersama. Satu-satunya sinyal: flag `snapshot_stale` per akun (bukan umur dalam hari; Moniq tidak punya field itu), lewat endpoint Moniq terautentikasi atau dijadwalkan manual. Dokumen diperbaiki 2026-12-21. Manual = default; cron hanya usulan. Seluruh centang TK-313 dikosongkan sampai ditinjau Faqih.
- [ ] Hanya merujuk perilaku Wagent yang sudah dibaca saat review (kode dibaca 2026-12-21); tandai sebagai harus diverifikasi ulang terhadap versi Wagent yang dipakai.

**File:** `docs/opsi-pengingat-wagent.md`.
**Rujukan:** FR-5; NFR-4.
**Tes wajib:** tidak ada (dokumen). Periksa manual: tidak ada kode, endpoint, atau variabel env Wagent di repo.
**DoD:** dokumen ada; `grep -ri wagent backend frontend ops install.sh` kosong.

---

## M4 — Ekstensi Jalur A: impor CSV, review, struk (Should dan Could)

Dikerjakan setelah M0–M3 selesai, hanya bila sampel CSV **dan** keputusan `income` ada (pertanyaan 2 dan 4), dan Faqih menyetujui perpanjangan jadwal (keputusan b atau c). Tidak boleh mengorbankan Must.

**Aturan kode error review** (TK-207 sampai TK-210):
- `kept_txn_id` di luar pasangan → `422 validation_error`.
- `kept_txn_id` anggota pasangan tetapi tidak sah menurut status terkini di DB (mis. `needs_review` pada kasus satu `confirmed`, atau sudah dibalik) → `409 conflict`.
- Pasangan bukan `open`, atau salah satu transaksinya `rejected` atau **sudah dibalik** → pasangan menjadi `void` bila relevan dan `409 conflict`. Tidak ada merge dan tidak ada reversal yang dilewati. Berlaku untuk **Gabungkan** dan **Simpan keduanya**.
- Tidak ada kode "atau".

**Aturan penguncian review** (TK-206 sampai TK-210, dan perluasan reversal di TK-210). Urutan:
1. Baca `txn_a_id` dan `txn_b_id` pasangan target tanpa kunci (nilainya tidak pernah berubah). Kunci kedua transaksi (urut `id`).
2. Setelah kunci transaksi, ambil ulang **semua pasangan `open` yang memuat transaksi yang akan di-`rejected` atau dibalik**, termasuk pasangan target. Kunci semuanya (urut `id`).
3. Validasi ulang status terkini, lalu LedgerService mengunci akun asset/liability (urut `id`).

Resolusi pada pasangan berbeda yang berbagi transaksi saling berurutan pada langkah 1.

**Impor riil.** Sebelum TK-212 selesai dan go PWA ada, impor hanya memakai fixture sintetis. Data riil lewat importer baru boleh setelah antrean review (API dan UI) siap.

### TK-202 — Enkripsi payload, tabel impor, trigger raw_events

- [ ] `crypto.py` (primitif sesuai TK-001, kunci `PAYLOAD_ENC_KEY`).
- [ ] Migrasi tabel sesuai ARCHITECTURE:
  - `import_batches`(`id`, `file_hash UNIQUE` global, `filename`, `source`, `imported_at`).
  - `raw_events`(`id`, `source`, `source_ref` null, `content_hash`, `import_batch_id` null, `row_no` null, `occurrence` null, `payload_enc bytea`, `received_at`).
  - `transaction_sources`(`txn_id`, `raw_event_id`), PK gabungan.
- [ ] Unique parsial `(source, source_ref) WHERE source_ref IS NOT NULL`. `UNIQUE (import_batch_id, row_no)`.
- [ ] Trigger menolak `UPDATE`/`DELETE`/`TRUNCATE` pada `raw_events`. `REVOKE` untuk role aplikasi. `GRANT` minimum untuk tabel lain.
- [ ] `content_hash` dihitung dari konten ternormalisasi sebelum enkripsi.
- [ ] Ulangi pemeriksaan dekripsi payload dari TK-309b pada backup yang memuat `raw_events`.

**File:** `backend/app/crypto.py`, `backend/alembic/versions/*`, `backend/app/models.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-3, NFR-2, NFR-4; A-5; S-01, S-05.
**Tes wajib:**
- Tes #2 untuk `raw_events` (juga lewat role aplikasi).
- Enkripsi round-trip. `payload_enc` tidak memuat plaintext.
- Unique parsial menolak `(source, source_ref)` sama. Dua `source_ref` null lolos.
- `file_hash` duplikat ditolak.

**DoD:** payload tidak bisa diubah setelah disimpan dan tidak dikembalikan API.

### TK-203 — Parser CSV konkret

- [ ] **Syarat:** sampel CSV disamarkan diterima dan keputusan `income` ada (pertanyaan 2 dan 4).
- [ ] Satu modul parser untuk satu format (nama mengikuti sampel). Parse ketat. Mapping kolom.
- [ ] Baris non-debit mengikuti keputusan `income`. Jika keputusan menambah `kind='income'`, ubah ARCHITECTURE (kind dan pola posting) dan USER_STORIES di PR yang sama. Baris non-debit yang belum didukung → seluruh impor ditolak `422 parse_failed` dengan `fields.rows` berisi nomor baris tanpa isi payload. Jangan dilewati diam-diam.
- [ ] Tentukan kolom yang terbukti unik per transaksi untuk `source_ref`. Tanpa bukti, `source_ref` null.
- [ ] Simpan sampel disamarkan hanya sebagai fixture tes.

**File:** `backend/app/importers/<format>.py`, `backend/tests/fixtures/*`, `backend/tests/test_importer_<format>.py` (AT-7).
**Rujukan:** FR-3; T-01, T-08; P-06.
**Tes wajib:** sampel diparse ke baris yang benar. File tidak cocok format → `parse_failed`, tanpa transaksi. Baris non-debit tidak jadi `expense`; baris tidak didukung → seluruh impor ditolak dengan nomor baris.
**DoD:** tidak ada logika generik dari asumsi format.

### TK-204a — `POST /imports`: validasi, hash file, raw_events

Hanya fixture sintetis sampai TK-212 selesai.

- [ ] Putuskan `MAX_UPLOAD_BYTES` (pertanyaan 9). Daftarkan router `/imports`; `api` gagal start bila `PAYLOAD_ENC_KEY` atau `MAX_UPLOAD_BYTES` kosong.
- [ ] Multipart `file` + `account_id` (harus asset, selain itu `422`). `source` = `<format>:<account_id>`. Batasi tipe dan ukuran upload.
- [ ] Hitung `file_hash` dari byte file. Sudah ada di `import_batches` (global, lintas akun) → `409 duplicate_file`, nol transaksi.
- [ ] Satu baris = satu `raw_events` (payload terenkripsi). `occurrence` dihitung hanya dalam file ini. Batch dan baris dalam satu DB transaction.
- [ ] Pada tahap ini endpoint belum membuat transaksi (`confirmed: 0`).

**File:** `backend/app/routers/imports.py`, `backend/app/services/imports.py`, `backend/app/config.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-3; A-5; S-07.
**Tes wajib:**
- Tes #4: impor ulang file identik → `409`, tidak ada batch baru. Berlaku juga bila `account_id` berbeda.
- Dua baris identik → dua `raw_events` dengan `occurrence` berbeda.
- Upload melebihi batas atau tipe salah ditolak. `account_id` non-asset → `422`.
- Start `api` tanpa `PAYLOAD_ENC_KEY` atau `MAX_UPLOAD_BYTES` gagal setelah router terdaftar.

**DoD:** log tidak memuat body upload.

### TK-204b — Impor: transaksi `confirmed` dan respons

- [ ] Baris tanpa dedup apa pun (sementara, sampai TK-206) → transaksi `confirmed`, `origin='import'`, posting lewat LedgerService. Kategori lewat CategorizationService bila TK-304 ada, selain itu `uncategorized`.
- [ ] Seluruh impor, termasuk `import_batches`, satu DB transaction. Kegagalan di tengah = rollback total.
- [ ] Respons: `{ batch_id, rows_total, confirmed, needs_review, skipped_stable_id }`.

**File:** `backend/app/services/imports.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-3; US Impor CSV dan dedup; A-5; AT-4.
**Tes wajib:**
- Tes #5: dua baris identik dalam satu CSV → dua transaksi.
- Kegagalan di tengah impor → rollback total, tanpa `import_batches` tersisa.
- Transaksi hasil impor ber-`origin='import'`, `finalized_at` terisi, posting seimbang.

**DoD:** impor ulang file identik tetap 0 transaksi baru.

### TK-205 — Dedup otomatis dengan ID sumber stabil

- [ ] Baris ber-`source_ref`: `INSERT ... ON CONFLICT DO NOTHING` pada `(source, source_ref)`. Konflik → lewati dan hitung ke `skipped_stable_id`. Ini satu-satunya dedup otomatis.
- [ ] Baris ber-`source_ref` yang tidak konflik tetap diteruskan ke fingerprint (TK-206).

**File:** `backend/app/services/imports.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-3; US Impor CSV dan dedup.
**Tes wajib:** Tes #6: pasangan `(source, source_ref)` sama → tidak ada transaksi ganda. `source_ref` sama dengan akun berbeda → keduanya tersimpan.
**DoD:** dedup otomatis tidak memakai hash baris atau kemiripan.

### TK-206 — Fingerprint lunak dan pasangan review

- [ ] Kunci aturan normalisasi merchant (AT-5). Label baris dinormalisasi lalu dicari atau dibuat di `merchants`.
- [ ] Migrasi `review_candidates` (`txn_a_id`, `txn_b_id`, `status` open|merged|kept_both|void, `kept_txn_id`, `created_at`, `resolved_at`). `CHECK (txn_a_id < txn_b_id)`, `UNIQUE (txn_a_id, txn_b_id)`. `GRANT` minimum.
- [ ] Untuk baris yang tidak dilewati karena ID stabil (tanpa ID stabil, atau ID stabil tanpa konflik): cari fingerprint pada transaksi **di luar batch ini**:
  - Akun sama, nominal sama, `occurred_at` ±1 hari, `merchants.name_norm` sama.
  - Status `confirmed` atau `needs_review`, `kind <> 'reversal'`, belum dibalik.
  - Kunci kandidat (`FOR UPDATE`, urut `id`) dan periksa ulang statusnya sebelum membuat pasangan.
- [ ] ≥1 kecocokan → transaksi baru `needs_review`, `origin='import'`, tanpa posting dan tanpa `finalized_at` (menyimpan `kind`, `amount`, `account_id`, `counter_account_id`), plus satu pasangan per kecocokan. Tanpa kecocokan → `confirmed`.
- [ ] Baris identik dalam batch yang sama tidak dibandingkan lewat fingerprint.

**File:** `backend/alembic/versions/*`, `backend/app/services/imports.py`, `backend/app/models.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-3, FR-4; A-3, A-6, A-7; P-02, P-07.
**Tes wajib:**
- Tes #7: fingerprint → `needs_review`, tanpa auto-merge. Banyak kecocokan → satu pasangan per kecocokan. Pasangan duplikat ditolak constraint. Reversal dan transaksi yang sudah dibalik tidak jadi kandidat.
- Tes #6 (lanjutan): ID stabil tanpa konflik tetap menjalani fingerprint.
- Tes #3: kandidat tidak mengubah saldo.

**DoD:** tidak ada penggabungan atau penghapusan otomatis. Impor data riil belum boleh sampai TK-212 selesai (aturan Impor riil).

### TK-207 — ReviewService: Simpan keduanya dan daftar review

- [ ] `GET /review`: pasangan `open` dengan kedua sisi lengkap.
- [ ] `LedgerService.confirm_pending`: ubah status ke `confirmed`, isi kategori lewat CategorizationService bila `category_id` kosong dan TK-304 ada, tambah posting seimbang sesuai `kind`, isi `finalized_at`. Kunci akun terkait.
- [ ] `POST /review/{id}/keep-both`, satu DB transaction mengikuti aturan penguncian review:
  1. Kunci kedua transaksi, lalu pasangan terdampak.
  2. Validasi ulang sesuai aturan kode error review.
  3. Tiap kandidat `needs_review` → `confirmed` + posting + `finalized_at`. Posting lama tidak disentuh.
  4. Pasangan → `kept_both`.

**File:** `backend/app/services/review.py`, `backend/app/services/ledger.py`, `backend/app/routers/review.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-4; US Antrean review; T-04.
**Tes wajib:** Tes #8 bagian Simpan keduanya: status dan posting sesuai FR-4. Keduanya sudah `confirmed` → tanpa posting baru. Resolusi ulang → `409`. Pasangan basi (bukan `open`, atau memuat transaksi `rejected`/sudah dibalik) → `409`, dan `void` bila relevan.
**DoD:** posting lama utuh.

### TK-208 — Gabungkan: keduanya `confirmed`

- [ ] `POST /review/{id}/merge` dengan `kept_txn_id`. Di luar pasangan → `422 validation_error`. Urutan kunci dan validasi ulang sama dengan TK-207.
- [ ] **Salah satu transaksi pasangan sudah dibalik** (oleh pasangan lain atau reversal manual) → pasangan `void` dan `409 conflict`. Tidak ada reversal yang dilewati dan tidak ada merge.
- [ ] Keduanya `confirmed` dan belum dibalik:
  - Reversal berpasangan pada duplikat lewat LedgerService.
  - Duplikat tetap `confirmed`.
  - Tambah `transaction_sources` semua sumber ke transaksi yang dipertahankan.
  - Pasangan → `merged`.

**File:** `backend/app/services/review.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-4, NFR-2; T-04.
**Tes wajib:**
- Tes #8: duplikat dinetralkan reversal. Posting lama tak berubah. Sumber tertaut ke transaksi yang dipertahankan.
- `kept_txn_id` di luar pasangan → `422`.
- Salah satu transaksi sudah dibalik → `409`, pasangan `void`, tidak ada reversal baru.
- Metrik (TK-310): capture manual yang ditautkan ke transaksi impor lewat **Gabungkan** tetap dihitung, baik dipertahankan maupun dibalik. Transaksi impor yang dipertahankan tidak menjadikan harinya terhitung.

**DoD:** dampak duplikat netral lewat reversal.

### TK-209 — Gabungkan: satu `confirmed` dan dua `needs_review`

- [ ] Satu `confirmed` + satu `needs_review`:
  - `kept_txn_id` harus transaksi `confirmed`. Memilih yang `needs_review` → `409 conflict`.
  - Kandidat → `rejected`, tanpa posting atau reversal.
  - Sumber kandidat ditautkan ke yang dipertahankan.
- [ ] Dua `needs_review`:
  - Hanya yang dipertahankan → `confirmed` + posting + `finalized_at` (kategori lewat CategorizationService bila ada).
  - Yang lain → `rejected`, tanpa posting.
  - Semua sumber ditautkan.
- [ ] Kasus ditentukan dari status terkini di DB setelah kunci, bukan dari klien.

**File:** `backend/app/services/review.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-4; US Antrean review.
**Tes wajib:** Tes #8 untuk kedua kombinasi. `kept_txn_id` `needs_review` pada kasus satu `confirmed` → `409`. Di luar pasangan → `422`. Metrik TK-310 bagian **Gabungkan** untuk kasus ini.
**DoD:** tiga kombinasi Gabungkan lulus.

### TK-210 — Review: void, penguncian, reversal, konkurensi

- [ ] Setelah resolusi, pasangan `open` lain yang memuat transaksi `rejected` atau yang sudah dibalik → `void`, dalam DB transaction yang sama.
- [ ] Perluas `LedgerService.reverse` (TK-201) agar mengikuti aturan penguncian review: kunci transaksi target, kunci semua pasangan `open` yang memuatnya, lalu akun. Pasangan itu menjadi `void` dalam DB transaction yang sama.
- [ ] Verifikasi penguncian (tanpa deadlock) dengan impor yang berjalan bersamaan.

**File:** `backend/app/services/review.py`, `backend/app/services/ledger.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-4; A-7; T-04, T-11.
**Tes wajib:**
- Tes #8: pasangan lain berubah `void`. Dua resolusi bersamaan pada pasangan yang sama: tepat satu berhasil. Dua resolusi bersamaan pada pasangan berbeda yang berbagi transaksi: tanpa deadlock, tanpa reversal ganda, tanpa resolusi atas pasangan basi. Klik ganda tidak membuat reversal ganda.
- Tes #9 (dipindah dari TK-201): reversal manual atas transaksi yang ada di pasangan `open` → pasangan `void`. Reversal manual bersamaan dengan resolusi review atas transaksi yang sama: tepat satu berhasil.
- Tes #10 (dari TK-302): penyesuaian bersamaan dengan impor pada akun yang sama berurutan, dan `expected_diff` basi terdeteksi.

**DoD:** tidak ada pasangan `open` yang memuat transaksi `rejected` atau yang sudah dibalik.

### TK-211 — UI unggah CSV

Bergantung pada go PWA dari TK-008.

- [ ] Halaman impor: pilih akun asset, unggah file, tampil ringkasan (`rows_total`, `confirmed`, `needs_review`, `skipped_stable_id`). `409 duplicate_file` dan `422 parse_failed` (termasuk nomor baris tidak didukung) tampil sebagai pesan jelas.

**File:** `frontend/src/app/import/*`.
**Rujukan:** FR-3; US Impor CSV dan dedup.
**Tes wajib:** cek manual dengan fixture disamarkan: impor sukses, impor ulang ditolak, file salah format ditolak.
**DoD:** tanpa menyimpan data keuangan di storage browser.

### TK-212 — UI antrean review

Bergantung pada go PWA dari TK-008.

- [ ] Halaman review: dua kandidat berdampingan, aksi **Gabungkan** (pilih transaksi yang dipertahankan) dan **Simpan keduanya**. Tampil pesan bila `409`.

**File:** `frontend/src/app/review/*`.
**Rujukan:** FR-4; US Antrean review.
**Tes wajib:** cek manual untuk tiga kombinasi Gabungkan dan Simpan keduanya. Kandidat `needs_review` tidak mengubah saldo di halaman akun.
**DoD:** tidak ada auto-merge di UI. Impor data riil kini boleh dilakukan. **Akhir M4 CSV dan review.** Jalankan ulang TK-311.

### TK-306 — Parser struk deterministik (bersyarat)

- [ ] **Syarat:** sampel struk nyata disamarkan tersedia **dan M4 CSV dan review selesai** (TK-202, TK-204a–TK-210, TK-212). Tanpa salah satunya, **coret atau tunda TK-306 sampai TK-308**.
- [ ] Satu template. Parse ketat tanpa LLM. `source` = `receipt:<template>:<account_id>`. `source_ref` = nomor referensi struk hanya bila terbukti unik di sampel, selain itu null.

**File:** `backend/app/importers/receipt_<template>.py`, `backend/tests/fixtures/*`, `backend/tests/test_importer_receipt_<template>.py`.
**Rujukan:** FR-7 (Could); US Unggah struk.
**Tes wajib:** sampel diparse benar. Struk tak cocok template → `parse_failed`, tidak ada transaksi.
**DoD:** tanpa akses inbox.

### TK-307 — `POST /receipts` dan dedup

- [ ] Multipart `file` + `account_id` (harus asset). Batas tipe dan `MAX_UPLOAD_BYTES`. Hash file di `import_batches` (global): identik → `409 duplicate_file`.
- [ ] Dedup mengikuti FR-3, termasuk filter kandidat dan penguncian fingerprint:
  - `source_ref` konflik → tidak ada transaksi baru. Respons `200 { batch_id, txn_id: null, status: "skipped_stable_id" }`. `import_batches` tetap tercatat, jadi file identik berikutnya → `409`.
  - ID stabil tanpa konflik, atau tanpa ID stabil → fingerprint. Ada kecocokan → `needs_review` + pasangan review. Tanpa kecocokan → `confirmed` + posting. `origin='import'`.
- [ ] Sukses membuat transaksi: `201 { batch_id, txn_id, status }` (`confirmed` atau `needs_review`). Gagal parse → `422 parse_failed`.

**File:** `backend/app/routers/receipts.py`, `backend/app/services/imports.py`, `backend/tests/test_invariants.py`.
**Rujukan:** FR-7, FR-3; US Unggah struk.
**Tes wajib:** file identik ditolak. Kandidat duplikat → `needs_review`, tanpa posting dan tanpa pengaruh saldo. `source_ref` bentrok → `200` dengan `skipped_stable_id`. Gagal parse → tidak ada transaksi.
**DoD:** antrean review (TK-212) sudah ada sebelum task ini aktif (P-02).

### TK-308 — UI unggah struk

Bergantung pada go PWA dari TK-008.

- [ ] Form unggah struk (pilih akun asset). Pesan jelas untuk `409`, `422`, dan `skipped_stable_id`. Faqih dapat mencatat manual dari form capture.

**File:** `frontend/src/app/import/*`.
**Rujukan:** FR-7; US Unggah struk.
**Tes wajib:** cek manual: sukses, duplikat, gagal parse, ID stabil bentrok.
**DoD:** hasil `needs_review` muncul di antrean review. Jalankan ulang TK-311.

---

## Kriteria selesai MVP

MVP "Selesai" hanya jika semua kriteria wajib di bawah terpenuhi untuk jalur yang diambil. Risiko terbuka tidak menggantikan kriteria wajib.

- [ ] **TERBUKA (manual Faqih)** Median capture <15 detik di HP Faqih dengan form sungguhan (NFR-1).
- [x] Transaksi tidak seimbang ditolak trigger. `UPDATE`/`DELETE` pada `postings` dan `DELETE` pada `transactions` ditolak. Posting ke transaksi yang sudah final ditolak (NFR-2).
- [ ] N/A Jalur B (importer ditunda, tidak dikerjakan). Jalur A: impor ulang file identik → 0 transaksi baru. Dua baris identik dalam satu CSV → dua transaksi. Kandidat lintas sumber tidak mengubah saldo sebelum review. Ekspor tumpang tindih masuk review. Jalur B: N/A, importer ditunda.
- [x] Reversal tidak mengubah baris snapshot lama. Saldo buku per `checked_at` ikut terkoreksi.
- [x] Selisih saldo per akun bisa dijelaskan atau disesuaikan eksplisit dengan konfirmasi dan alasan.
- [x] Pembayaran SPayLater mengurangi kas dan utang tanpa belanja kedua. Kas tersedia tidak menyertakan liabilitas. Nominal di atas utang: sesuai keputusan Faqih, atau ditolak `409` sementara (AT-12) dan dicatat menunggu keputusan.
- [x] Akses data tanpa sesi ditolak. Sesi lama ditolak setelah logout. Payload mentah (Jalur A) dan backup terenkripsi. Payload tidak masuk log.
- [ ] **TERBUKA** (TK-103b dan S-02 belum lulus; memang belum ada data riil) Tidak ada data keuangan riil yang dicatat sebelum TK-101, TK-102a–c, dan TK-103a–b lulus, dan persetujuan S-02 tercatat.
- [x] Restore backup teruji sebelum akhir M3.
- [x] Instalasi bersih lewat `install.sh` teruji di Docker lokal dengan image lokal dan direktori sementara (TK-312, NFR-5). Publikasi image rilis dan uji di VPS bersih = pekerjaan manual, belum dicentang.
- [x] Tiga ADR kesepakatan panel tertulis (TK-001b).

## Pemetaan FR/NFR ke task

| Kode | Task |
|---|---|
| FR-1 | TK-004, 006a, 006b, 007a, 007b, 104, 105, 106, 109, 110a, 110b |
| FR-2 | TK-105, 107, 110a, 110b |
| FR-3 | TK-202 sampai 206, 211 |
| FR-4 | TK-206 sampai 210, 212 |
| FR-5 | TK-108, 109, 301, 302, 303 |
| FR-6 | TK-304, 305 |
| FR-7 | TK-306, 307, 308 |
| NFR-1 | TK-007a, 007b, 008, 311 |
| NFR-2 | TK-101, 102a, 102b, 102c, 201, 301, 302, 210 |
| NFR-3 | TK-004, 006a, 006b |
| NFR-4 | TK-002a, 003, 005, 102c, 103a, 103b, 202, 309a, 309b, 311 |
| NFR-5 | TK-312, 313 |

## Tidak dikerjakan di MVP

- Flutter, kecuali Faqih memutuskannya setelah hasil gate atau TK-311.
- Sinkronisasi inbox (Gmail/IMAP), parsing PDF generik, dan LLM.
- Agen cashflow/recurring.
- Auto-merge berbasis kemiripan.
- Importer generik.
- OVO/GoPay dan impor SPayLater.
- Antrean offline capture.
- UI reversal manual dan UI alias merchant (API-only, pertanyaan terbuka 12 dan 13).