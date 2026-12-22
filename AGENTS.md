# AGENTS.md — Moniq MVP

Instruksi untuk agent coding (Claude Code, opencode). Baca penuh sebelum menyentuh kode.

## Ringkasan proyek

Moniq (`moniq.example.com`): personal finance tracker satu pengguna (Faqih). Akun awal: Livin' by Mandiri, DANA, Tunai (asset), SPayLater (liability). Tujuan:

- Catat pengeluaran <15 detik dari home screen HP (NFR-1).
- Pemakaian ≥5 dari 7 hari.
- Lihat saldo tanpa menebak transaksi ganda.
- Bandingkan saldo buku vs saldo riil (snapshot manual). Pantau selisih belum terjelaskan per akun.
- Tidak ada transaksi sah hilang karena dedup.

Stack: FastAPI (Python), PostgreSQL, Next.js PWA (TypeScript). API-first. MVP tiga minggu.

Prioritas (PRD): Must = FR-1, FR-2, FR-5. Should = FR-3, FR-4, FR-6. Could = FR-7.

**Bukan MVP:** offline capture, OVO/GoPay, impor SPayLater, Gmail/IMAP, PDF generik, LLM, agen cashflow/recurring, auto-merge, importer generik, UI reversal manual, UI alias merchant (keduanya API-only).

**Flutter:** klien tambahan (ADR 0005, `docs/MOBILE.md`), bukan pengganti PWA. Belum diimplementasikan; menunggu gate HP (TK-007a, TK-008). Platform: Android dulu; iOS dan desktop ditunda. Jangan menulis kode Flutter atau mengubah server untuk Flutter tanpa keputusan Faqih.

## Peta dokumen

| Berkas | Isi | Kapan dibaca |
|---|---|---|
| `docs/BRD.md` | Tujuan bisnis, metrik, ruang lingkup | Konteks |
| `docs/PRD.md` | FR-1..FR-7, NFR-1..NFR-5, MoSCoW | **Sumber kebenaran fitur** |
| `docs/USER_STORIES.md` | Given/When/Then per fitur | Sebelum menulis tes |
| `docs/ARCHITECTURE.md` | Skema, trigger, pola posting, locking, API, alur, keamanan, env | **Sumber kebenaran teknis** |
| `docs/RISKS.md` | Risiko T-/P-/S-, asumsi A-1..A-15 dan AT-x, pertanyaan terbuka 1–15 | Sebelum keputusan desain |
| `docs/TASKS.md` | Task TK-xxx, tes wajib, DoD, dependensi, anggaran | **Urutan kerja (menurut dependensi)** |
| `docs/DECISIONS.md` | Keputusan otonom yang bisa dibalik, override, dan log progres sesi | Awal sesi baru (lanjutkan dari sini) |
| `docs/adr/0001-pilihan-stack.md` | ADR stack. Diterima dan dipertahankan (Faqih, 2026-12-21) | Sebelum usul perubahan arah |
| `docs/adr/0002-tanpa-llm.md`, `0003-tanpa-auto-merge.md`, `0004-saldo-riil-snapshot-manual.md` | ADR kesepakatan panel | Sebelum usul LLM, auto-merge, atau sumber saldo lain |
| `docs/adr/0005-flutter-klien-tambahan.md`, `docs/MOBILE.md` | Flutter sebagai klien tambahan (memperluas ADR 0001) dan spesifikasinya | Sebelum menyentuh klien mobile |

Tiga ADR kesepakatan panel (no LLM, no auto-merge, saldo riil = snapshot manual) sudah ditulis di `adr/0002`–`0004` (TK-001b). Jangan mengarang isi ADR di luar kesepakatan panel dan dokumen yang ada.

**Konflik antar dokumen atau dokumen vs kode: berhenti dan tanya.** Jangan pilih diam-diam. Ketidakselarasan yang diketahui sudah diselesaikan di TK-001 (disetujui Faqih, 2026-12-21). Aturan yang berlaku:

- **Gabungkan** dengan transaksi yang sudah dibalik: pasangan `void` + `409 conflict`, tanpa reversal yang dilewati.
- **Pembayaran SPayLater melebihi utang:** `409 conflict` (AT-12) hanyalah **usulan pengaman sementara**, bukan keputusan Faqih (pertanyaan 5). Dokumen lain menyebutnya dengan kata yang sama.
- **Gate PWA:** prototipe tanpa DB dan API, target hari 1–2 (AT-11), diukur sampai konfirmasi simulasi. Uji end-to-end dengan form sungguhan di TK-311.
- **Roadmap:** rekonsiliasi (Must) di M2 untuk semua jalur. Importer dan review (Should) hanya sebagai M4 dengan perpanjangan jadwal yang disetujui Faqih (AT-13).
- **Penomoran pertanyaan terbuka** mengikuti `docs/RISKS.md` (1–15) di semua dokumen.

`finalized_at` (AT-8) sudah selaras di ARCHITECTURE dan RISKS. Jangan memakai `recorded_at <> now()`.

## Perintah

Bagian ini **belum final**. Blok di bawah adalah **contoh urutan**, bukan perintah siap jalan. Direktori kerja, cara memuat `.env` dan `MIGRATION_DATABASE_URL` ke Alembic, serta perintah build dan test ditetapkan di TK-001/TK-002b lalu dicatat di `README.md`. Jangan mengarang sebelum itu.

Tahap berbeda, jangan dicampur:

- **Gate PWA (prototipe):** hanya `web` + `proxy`. Tanpa `api`, tanpa DB, tanpa backup, tanpa migrasi.
- **Backend:** nyalakan `db` **sebelum** backup atau migrasi, lalu migrasi, lalu `api`, lalu tes.

```
# contoh urutan, bukan siap jalan
cp .env.example .env                      # setup: isi nilai. Variabel: docs/ARCHITECTURE.md bagian Konfigurasi

# tahap gate PWA (TK-002b, TK-007a, TK-008)
docker compose up web proxy               # nama service mengikuti docker-compose.yml aktual

# tahap backend (TK-002a dan seterusnya)
docker compose up -d db                   # DB harus hidup dulu
ops/backup.sh                             # sebelum tiap migrasi di host (kecuali DB sintetis, AT-3)
alembic upgrade head                      # role migrasi (MIGRATION_DATABASE_URL); Alembic = A-10, konfirmasi di TK-001
docker compose up                         # semua service
pytest backend/tests/test_invariants.py   # PostgreSQL asli dari Compose
```

- Frontend: TK-002b wajib mencatat perintah install/dev/build di `README.md` dan `scripts` di `frontend/package.json`. Ikuti keduanya.
- Backend: TK-001/TK-002a wajib mencatat di `README.md` direktori kerja, cara memuat env, dan perintah test. Ikuti catatan itu, bukan contoh di atas.
- Tes parser CSV/struk: `backend/tests/test_importer_<format>.py`, ditulis setelah sampel ada. Fixture disamarkan di `backend/tests/fixtures/`.
- Tes frontend: tanpa framework. Gate PWA = uji manual dari home screen HP Faqih.
- `api` gagal start bila variabel wajib W1 kosong: `DATABASE_URL`, `SESSION_SECRET`, `AUTH_PASSWORD_HASH`, `APP_ORIGIN`.
- Variabel kondisional tidak diperiksa saat start W1:
  - `PAYLOAD_ENC_KEY`, `MAX_UPLOAD_BYTES`: wajib setelah router `/imports`/`/receipts` didaftarkan (Jalur A).
  - `BACKUP_ENC_KEY`: dibaca `ops/backup.sh`, bukan `api`.
- `/health` di luar prefiks `/api/v1`, tidak diteruskan proxy, internal untuk healthcheck Compose. Aturan sesi hanya berlaku untuk `/api/v1`.

## Struktur folder

```
moniq/
├── AGENTS.md  README.md  docker-compose.yml  .env.example  .gitignore
├── docs/                  # dokumen + adr/
├── backend/
│   ├── pyproject.toml
│   ├── alembic/versions/  # skema + trigger/constraint SQL
│   ├── app/
│   │   ├── main.py config.py auth.py db.py models.py schemas.py crypto.py
│   │   ├── routers/       # accounts, transactions, imports, review, reconciliation, ...
│   │   ├── services/      # ledger, review, reconciliation, categorization, imports
│   │   └── importers/     # satu modul konkret per format (nama menunggu sampel)
│   └── tests/             # test_invariants.py, fixtures/, test_importer_<format>.py
├── frontend/src/app/      # rute: capture (/), accounts, review, import
└── ops/                   # backup.sh, proxy/, db/init-roles.sql (usulan)
```

Fewest files. Jangan buat berkas atau lapisan baru tanpa kebutuhan task.

## Aturan wajib

1. **Rencana dulu (TK-001).** Tulis rencana (folder, skema, urutan task, asumsi). Minta konfirmasi Faqih: cakupan/jadwal (a/b/c), asumsi implementasi, host HTTPS gate. Tanpa persetujuan, jangan menulis kode.
2. **Kerjakan `docs/TASKS.md` menurut dependensi, bukan nomor.** Urutan M0: TK-001 → TK-002b → TK-007a → TK-008 (gate) → TK-001b → TK-002a → TK-003 → TK-004 → TK-005 → TK-006a → TK-006b → TK-007b. Task selesai (DoD terpenuhi) sebelum task yang bergantung padanya. Task >½ hari: pecah dulu.
   - **TK-007b dan semua task UI bukan syarat masuk M1.** Tanpa go PWA dari Faqih, lewati task UI dan lanjutkan backend (TK-002a–006b, M1 non-UI, M2 non-UI, M3 non-UI).
   - Task UI yang tertahan dikerjakan setelah go.
3. **Cakupan dan jalur.**
   - Keputusan Faqih (2026-12-21): (a) M0–M3, Jalur B, 16,0 hari (termasuk TK-312 install.sh dan TK-313 dokumen opsi) = estimasi batas atas tanpa buffer. Bila meleset, potong TK-304–305 dulu, lalu TK-313, lalu persempit TK-312; pertahankan rekonsiliasi dan uji restore. Must lebih dulu: pencatatan, ledger, rekonsiliasi (M0–M2). Kategori aturan FR-6 di M3.
   - M4 (importer CSV, review) hanya bila Faqih memilih (b) atau (c) dan menyetujui perpanjangan jadwal. Jalur A melebihi 15 hari.
   - Prasyarat M4: sampel CSV disamarkan **dan** keputusan `income` (pertanyaan 2 dan 4). Tanpa salah satunya: M4 tidak jalan.
   - Struk (TK-306–308) adalah **opsi (c)**, bukan otomatis setelah CSV/review selesai. Syaratnya: Faqih memilih (c), sampel struk tersedia, dan M4 CSV/review selesai. Selain itu coret atau tunda.
   - M4 tidak boleh mengorbankan Must. Jangan tulis importer generik dari asumsi format.
4. **Tes dulu.** Task dengan tes otomatis di "Tes wajib": tulis tes, lihat gagal, baru implementasi. Task dengan cek manual (UI, deploy, gate): lakukan cek sesuai daftar task. Seluruh `test_invariants.py` tetap hijau di setiap task. "Tes #n" merujuk daftar di ARCHITECTURE bagian Strategi testing.
5. **Jangan tambah fitur di luar PRD.** Tidak ada kolom, endpoint, UI, atau abstraksi yang tidak diminta FR/NFR/task. Ide baru: catat sebagai usul, jangan kerjakan.
6. **Centang task di `docs/TASKS.md`** dalam commit yang sama dengan penyelesaiannya.
7. **Tanya kalau ambigu.** Dokumen diam = pertanyaan terbuka, bukan izin menebak. Tulis sebagai asumsi, tanyakan Faqih.
8. **Sinkronkan dokumen.** Ubah keputusan teknis → perbarui ARCHITECTURE/RISKS di PR yang sama.
9. **Gate PWA (TK-008).**
   - Prototipe form (TK-007a): tanpa login, tanpa API, tanpa penyimpanan data. Tombol simpan hanya menampilkan konfirmasi simulasi. Deploy hanya `web` + `proxy`. Target hari 1–2.
   - Ukur dari buka lewat home screen sampai **konfirmasi simulasi** (prototipe tidak menyimpan). ≥10 pengukuran disarankan, bukan syarat. Catat median, jumlah, platform, hambatan.
   - Pengukuran ini tidak mencakup login, latensi API, dan penyimpanan. Uji end-to-end dengan form sungguhan dilakukan di TK-311 (AT-11).
   - Keputusan go/no-go ada di Faqih, bukan agent. Median ≥15 detik: sajikan hambatan terukur (keyboard, jumlah tap, pemasangan). **Jangan usul Flutter sebagai jalan keluar gate.** Klien Flutter (ADR 0005) tidak menutup atau menggantikan gate ini.
   - Gate memblokir task UI: TK-007b, 109, 110a, 110b, 211, 212, 303, 308. Backend tidak diblokir.
10. **Pertanyaan terbuka 1–3 tidak memblokir W1 inti**, asalkan rencana TK-001 disetujui.
11. **Data riil.** Tidak ada data keuangan riil sebelum TK-101, TK-102a–c, dan TK-103a–b lulus. Setelah lulus: reset DB sintetis (volume baru). Bila volume DB tanpa enkripsi disk, minta persetujuan eksplisit Faqih dulu (S-02) dan catat di README. Host produksi dan enkripsi disk diputuskan di TK-103b; persetujuan S-02 diminta saat itu, bukan sebelumnya. Impor CSV/struk riil baru boleh setelah antrean review (API dan UI, TK-212) siap. Sebelumnya hanya fixture sintetis.
12. **Pembayaran SPayLater melebihi utang (TK-107).** Belum diputuskan Faqih (pertanyaan 5). Selama belum dijawab, `409 conflict` tanpa transaksi atau posting dipakai sebagai pengaman sementara (AT-12) dan dicatat di README sebagai usulan, bukan keputusan. Cabang pembayaran ≤ utang tetap dikerjakan.

## Larangan keras

- Tanpa scraping, accessibility service, atau akses mailbox (Gmail/IMAP).
- Tanpa LLM. Parsing dan kategori deterministik, tanpa kecocokan fuzzy.
- Tanpa auto-merge. Kemiripan hanya menandai `needs_review`.
- Tanpa float untuk uang.
- Tanpa `UPDATE`/`DELETE`/`TRUNCATE` pada `postings` dan `raw_events`. Tanpa `DELETE`/`TRUNCATE` pada `transactions` (semua status). Koreksi = reversal.
- Tanpa importer generik dari asumsi format. Satu importer konkret per format bersampel, bukan framework plugin.
- Tanpa abstraksi tanpa kebutuhan (interface satu implementasi, config untuk nilai tetap).
- Tanpa sampel CSV/struk asli, secret, atau `.env` di repo. Hanya fixture disamarkan.
- Tanpa nominal, `real_amount`, atau payload di log, error, atau pesan tes.
- Tanpa migrasi destruktif (drop/rename). Migrasi aditif.
- Tanpa baris non-debit CSV yang diklasifikasikan sebagai pengeluaran. Tanpa baris dilewati diam-diam.

## Invarian

**Ditegakkan di DB (trigger, constraint, `REVOKE`), bukan hanya aplikasi:**

1. `postings` append-only. Posting tidak ditambah ke transaksi final (`finalized_at` terisi). Tanpa perbandingan waktu (AT-8).
2. `needs_review` dan `rejected`: nol posting, `finalized_at` null, tidak memengaruhi saldo. `confirmed`: ≥2 posting, `SUM(amount)=0`, `finalized_at` terisi.
3. Sum posting per transaksi = 0 (constraint trigger `DEFERRABLE INITIALLY DEFERRED`).
4. Uang `BIGINT` rupiah. Waktu `timestamptz`, tampil Asia/Jakarta.
5. `raw_events` immutable. Dedup ID stabil: unique parsial `(source, source_ref)` jika `source_ref` ada. `import_batches.file_hash` unik global. Pasangan review: `CHECK (txn_a_id < txn_b_id)` dan `UNIQUE (txn_a_id, txn_b_id)`.
6. `transactions` tidak pernah dihapus. Kolom ledger terkunci bila `confirmed`: `occurred_at`, `amount`, `account_id`, `counter_account_id`, `kind`, `reverses_txn_id`, `category_id`. `origin` tidak pernah berubah. `merchant_id` dan `note` boleh berubah.
7. Reversal: `CHECK ((kind='reversal') = (reverses_txn_id IS NOT NULL))`, unique parsial `reverses_txn_id`, target `confirmed` dan bukan `reversal`, `occurred_at` = asal.

Role aplikasi: tanpa `UPDATE`/`DELETE`/`TRUNCATE` pada `postings` dan `raw_events`, tanpa `DELETE`/`TRUNCATE` pada `transactions`. Role migrasi terpisah. Tabel baru: migrasi menyertakan `GRANT` minimum.

**Aturan domain di aplikasi (bukan constraint DB):**

- Tidak ada transaksi sah hilang karena dedup. Dua baris identik dalam satu CSV tetap dua transaksi (dijaga `occurrence` dan tes).
- Kemiripan tanpa ID stabil hanya menandai `needs_review` (fingerprint lunak di ImportService). Resolusi **Gabungkan**/**Simpan keduanya** di ReviewService.
- Fingerprint juga berlaku untuk baris ber-ID stabil yang tidak konflik. Kandidat: `confirmed`/`needs_review`, `kind <> 'reversal'`, belum dibalik.

## Konvensi kode

**Ledger**
- Hanya `LedgerService` yang menulis `postings`. Service lain memanggilnya. Dependensi: router → service → DB.
- Satu DB transaction per penulisan: buat transaksi `confirmed` dengan `finalized_at` null, tambah semua posting, isi `finalized_at`. Konfirmasi `needs_review`: ubah status, tambah posting, isi `finalized_at`.
- `postings.amount` bertanda: **positif = debit, negatif = kredit**. Saldo asset/expense = `SUM`. Liability/equity = `-SUM` (utang SPayLater tampil positif).
- Kas tersedia = jumlah saldo semua akun asset (A-14). Liabilitas terpisah.
- Pola posting per `kind`: ikuti tabel di ARCHITECTURE. Transfer dan pembayaran SPayLater bukan belanja.
- Saldo buku per `checked_at`: `occurred_at <= checked_at`, `status='confirmed'`. **Jangan pakai `recorded_at`.** `balance_snapshots` tanpa kolom saldo buku dan tidak pernah di-update.
- Reversal: transaksi baru `kind='reversal'`, `reverses_txn_id`, `occurred_at` = asal, satu kali, tidak bisa dibalik.
- Kategori: eksplisit → aturan `merchant_alias` (W3) → `uncategorized`. Ditetapkan sebelum posting dibuat. Tidak pernah menimpa pilihan eksplisit.
- `transactions.origin`: `manual` untuk semua transaksi buatan Faqih lewat API (capture, saldo awal, transfer, pembayaran, penyesuaian, reversal termasuk dari **Gabungkan**). `import` untuk ImportService. Tidak berubah setelah insert.
- Metrik pemakaian = hari distinct (Asia/Jakarta) dari `created_at`, `kind='expense' AND origin='manual'`.
- Normalisasi merchant: satu fungsi bersama (AT-5).

**Urutan penguncian** (semua penulisan ledger)
1. Transaksi disentuh, `FOR UPDATE` urut `id`.
2. Pasangan `review_candidates` terdampak (termasuk semua pasangan `open` yang memuat transaksi yang akan `rejected` atau dibalik), urut `id`.
3. Akun asset/liability yang diposting, urut `id` (dikerjakan LedgerService sebelum insert posting). Akun expense dan equity tidak dikunci.

Status dibaca ulang setelah kunci. Kasus review ditentukan dari status DB, bukan klien. Penyesuaian menghitung ulang selisih setelah kunci akun.

**Dedup dan review**
- Otomatis hanya lewat `UNIQUE(source, source_ref)` (partial). Namespace `source` memuat format dan akun sumber:
  - CSV: `<format>:<account_id>`.
  - Struk: `receipt:<template>:<account_id>`.
- `source_ref` hanya kolom yang terbukti unik per transaksi di sampel, selain itu null.
- Hash file hanya menolak unggah ulang file identik (`409 duplicate_file`, lintas akun dan lintas CSV/struk). `occurrence` hanya untuk baris identik dalam satu file.
- Fingerprint lunak (akun, nominal, `occurred_at` ±1 hari, `name_norm`) pada transaksi di luar batch → `needs_review` + satu pasangan per kecocokan.
- Review: **Gabungkan** / **Simpan keduanya**.
- Pasangan bukan `open`, atau salah satu transaksi `rejected`/sudah dibalik → pasangan `void` bila relevan + `409 conflict`. Berlaku untuk kedua aksi. Tanpa reversal yang dilewati lalu merge lanjut.
- Gabungkan, dua `confirmed`: reversal berpasangan pada duplikat, duplikat tetap `confirmed`, semua sumber ditautkan ke yang dipertahankan.
- Gabungkan, satu `confirmed`: `kept_txn_id` harus yang `confirmed`. Kandidat `rejected`, tanpa posting atau reversal.
- Gabungkan, dua `needs_review`: hanya yang dipertahankan `confirmed` + posting. Lain `rejected`.
- Simpan keduanya: tiap `needs_review` → `confirmed` + posting. Posting lama utuh. Pasangan `kept_both`.

**API**
- Prefiks `/api/v1`. Semua endpoint di bawah `/api/v1` kecuali `POST /auth/login` butuh sesi → `401`. Sesi disimpan di server (tabel `sessions`, AT-9). Logout mencabut sesi. `/health` di luar prefiks dan tidak tercakup aturan ini.
- `CF-Connecting-IP` dan `X-Forwarded-Proto` dipercaya hanya bila origin tidak terbuka langsung (bind 127.0.0.1 di belakang Cloudflare Tunnel). Tanpa jalur tepercaya, abaikan header dan jangan anggap rate limit per IP berfungsi (TK-103b).
- Request non-`GET`/`HEAD` wajib `Origin` = `APP_ORIGIN`, selain itu `403 forbidden_origin`.
- `Cache-Control: no-store` di semua respons `/api/v1`. Payload mentah tidak pernah dikembalikan.
- `amount` transaksi (capture, transfer, pembayaran, saldo awal): `StrictInt` > 0. Tolak string, pecahan, nol, negatif → `422`.
- `real_amount` dan `expected_diff`: bilangan bulat tanpa pecahan, batas > 0 **tidak** berlaku. `expected_diff` bisa negatif. Konvensi tampilan (A-15).
- Respons sukses: `POST` yang membuat sumber daya → `201`. `GET` dan aksi lain → `200`. Pengecualian: `POST /receipts` dengan ID stabil bentrok → `200 { batch_id, txn_id: null, status: "skipped_stable_id" }`.
- Upload (`/imports`, `/receipts`): field `file` + `account_id` (harus asset).
- Format error: `{ "error": { "code", "message", "fields" } }`. Kode:

| Kode | HTTP |
|---|---|
| `validation_error` | 422 |
| `unauthenticated` | 401 |
| `forbidden_origin` | 403 |
| `not_found` | 404 |
| `rate_limited` | 429 |
| `duplicate_file` | 409 |
| `conflict` | 409 |
| `no_difference` | 409 |
| `unbalanced_transaction` | 409 |
| `parse_failed` | 422 |

- `kept_txn_id` di luar pasangan → `422`. Anggota pasangan tapi tidak sah menurut status DB → `409`. `snapshot_id` bukan milik akun → `422`.
- Pesan error tanpa isi payload.

**Gaya**
- SQL terparameterisasi. Trigger dan index khusus: SQL mentah di migrasi Alembic.
- Frontend tipis, tanpa logika ledger. Same-origin lewat proxy.
- Service worker hanya cache aset statis. `/api/v1/*` tidak pernah di-cache. Tidak ada data keuangan di Cache Storage/localStorage/IndexedDB.
- Pengingat `snapshot_stale` hanya di halaman akun, tidak di rute capture `/`. Tidak menyela capture.
- Tombol simpan nonaktif selama request.
- Identifier kode: bahasa Inggris (ikuti ARCHITECTURE). Dokumen dan pesan UI: Bahasa Indonesia. Istilah teknis tetap Inggris.

## Definition of done umum

Templat per task, bukan status global. Centang hanya butir yang berlaku.

- [ ] Tes task hijau (otomatis atau manual sesuai task). `test_invariants.py` penuh hijau.
- [ ] Migrasi aditif. `ops/backup.sh` dijalankan sebelum migrasi di host, **kecuali DB sintetis (AT-3)**.
- [ ] Tabel baru: `GRANT` minimum untuk role aplikasi.
- [ ] Hanya `LedgerService` menulis `postings`. Ia mengunci akun (urut `id`) sebelum insert posting dan memfinalisasi dalam DB transaction yang sama.
- [ ] Penguncian mengikuti urutan transaksi → pasangan review → akun.
- [ ] Log, error, dan pesan tes bersih dari nominal/payload. Tidak ada sampel asli di repo.
- [ ] Kontrak API sesuai ARCHITECTURE.
- [ ] Task dicentang di `docs/TASKS.md` dalam commit yang sama.

Penutup MVP: TK-311, termasuk uji end-to-end dengan form sungguhan. Status akhir hanya **Selesai** atau **Belum selesai**. Risiko terbuka tidak mengubah status.

## Pertanyaan terbuka (jangan tebak)

Penomoran sama dengan `docs/RISKS.md`. Belum dijawab Faqih. Tanyakan saat relevan.

1. HP Android atau iOS? Dijawab (2026-12-22): Android (poco-x6-pro-5g); belum punya Mac/akun Apple Developer.
2. Contoh CSV (5 baris disamarkan, header utuh). Ada ID transaksi stabil? (syarat M4)
3. Sampel struk disamarkan? (syarat TK-306–308, hanya bila memilih opsi (c))
4. Pola `income` (gaji, baris kredit). Gate TK-203 dan penentu Jalur A.
5. Pembayaran SPayLater melebihi utang. `409` (AT-12) hanya usulan sementara. Tanya sebelum TK-107.
6. Auth A-1/A-12: disetujui (2026-12-21).
7. Hosting dan enkripsi disk (A-9). Gate di VPS (`web` + `proxy`, tanpa data); backend dan DB di laptop. Host produksi dan enkripsi disk diputuskan di TK-103b, persetujuan S-02 diminta saat itu.
8. Frekuensi backup.
9. `MAX_UPLOAD_BYTES`. Diputuskan sebelum TK-204a.
10. Primitif enkripsi payload (usulan default: Fernet).
11. Metode enkripsi backup (kunci/penerima terpisah dari `PAYLOAD_ENC_KEY`).
12. UI alias merchant: perlu? (API-only di MVP)
13. UI reversal manual: perlu? (API-only di MVP)
14. ADR 0001: dipertahankan, status Diterima (2026-12-21).
15. Hari kerja per minggu: asumsi 5 hari disetujui. Anggaran TASKS (batas atas tanpa buffer): Jalur B 16,0 hari, Jalur A 21,5 hari, plus struk 22,75 hari.

Tambahan di TK-001: keputusan cakupan/jadwal (a) M0–M3, (b) + M4 CSV/review, (c) + struk. Keputusan Faqih (2026-12-21): (a).

Sebelum mulai, tanyakan pertanyaan 1–3 di awal. Tanpa jawaban, lanjut W1 setelah rencana TK-001 disetujui. Fallback di TASKS berlaku.