# Arsitektur — Moniq MVP

## Pertanyaan terbuka dan asumsi

**Pertanyaan terbuka** (penomoran mengikuti `RISKS.md`; belum diputuskan kecuali dinyatakan):

1. HP Faqih Android atau iOS? Menentukan hasil uji PWA (go/no-go PWA, NFR-1). Tidak memblokir W1 inti setelah rencana `TK-001` disetujui.
2. Ekspor CSV apa yang tersedia (5 baris disamarkan, header utuh)? Apakah ada kolom ID transaksi stabil? Nama modul importer, nilai `source`, mapping kolom, dan `source_ref` menunggu sampel.
3. Ada sampel struk nyata yang disamarkan? Tanpa sampel, tanpa pilihan (c), atau tanpa M4 selesai, parser FR-7 dicoret. Format unggahan dan field referensi struk menunggu sampel.
4. Bagaimana pola `income` (gaji, baris kredit CSV)? Sampai diputuskan, importer berada di Jalur B dan baris non-debit ditolak, tidak dijadikan pengeluaran (P-06).
5. Pembayaran SPayLater yang melebihi utang tercatat: belum diputuskan Faqih (USER_STORIES, RISKS P-05). Usulan pengaman sementara (AT-12): `409 conflict`. Bukan keputusan; cabang pembayaran ≤ utang tetap dikerjakan.
6. Mekanisme auth (A-1, A-12): disetujui Faqih (2026-12-21). Sesi terautentikasi wajib (NFR-4).
7. Hosting dan enkripsi disk (A-9): gate di VPS (`web` + `proxy`, tanpa data); backend dan DB di laptop (data sintetis). Host produksi dan enkripsi disk diputuskan di `TK-103b`.
8–11. Frekuensi backup, `MAX_UPLOAD_BYTES`, primitif enkripsi payload (usulan Fernet), dan metode enkripsi backup belum diputuskan. Asumsi di `TASKS.md`.

**Asumsi.** Ganti bila Faqih memutuskan lain. Kode A-1 sampai A-15 mengikuti `RISKS.md`. Kode AT-x mengikuti `TASKS.md`.

- **A-1 Auth.** Satu pengguna. Login password (hash di env) menghasilkan session cookie `HttpOnly; Secure; SameSite=Strict`. Tanpa registrasi dan tanpa multi-user.
- **A-2 Tipe akun.** `accounts.type`: `asset | liability | equity | expense`. Satu akun beban per kategori, ditambah `uncategorized`. Ini konsekuensi implementasi dari "akun beban" di user stories, bukan perubahan FR.
- **A-3 Kolom `transactions`.** Transaksi `needs_review` tanpa posting wajib menyimpan datanya sendiri: `kind`, `amount` (positif), `account_id`, `counter_account_id`. Sumber kebenaran saldo tetap `postings`.
- **A-4 Reversal.** Reversal = transaksi baru `kind='reversal'` dengan `reverses_txn_id`. `occurred_at` sama dengan transaksi asal, `recorded_at` = waktu koreksi. Satu transaksi hanya bisa dibalik sekali, dan reversal tidak bisa dibalik.
- **A-5 Impor.** `import_batches` menyimpan hash file untuk menolak impor ulang. Satu baris CSV = satu `raw_events`.
- **A-6 Pasangan review.** `review_candidates` menyimpan pasangan kandidat dan status resolusinya.
- **A-7 Multi-match.** Satu baris baru yang cocok fingerprint dengan beberapa transaksi lama membuat **satu pasangan per kecocokan**. Sistem tidak memilih pasangan sendiri.
- **A-8 Tanpa offline.** PWA hanya dapat dipasang dan dibuka dari home screen. Tidak ada antrean capture offline.
- **A-9 Deployment.** Docker Compose dengan reverse proxy. Gate PWA: `web` + `proxy` di VPS, tanpa data. Backend dan DB di laptop (data sintetis). Host produksi (`moniq.example.com`) dan enkripsi disk diputuskan di `TK-103b`.
- **A-10 ORM dan migrasi.** SQLAlchemy 2 + Alembic. Bila agent coding menemukan pilihan lebih sederhana, ajukan di rencana `TK-001` sebelum menulis kode.
- **A-11 Field capture.** Wajib: `amount`, `account_id`. Opsional: `merchant`, `note`, `category_id`, `occurred_at` (default sekarang). Di W1, kategori dipilih manual dari `GET/POST /categories`; kosong = `uncategorized`. Aturan `merchant_alias` aktif di W3 (FR-6).
- **A-12 Sesi dan login.** Masa berlaku sesi 30 hari. Batas login 5 percobaan gagal per 15 menit per IP, lalu `429`. Nilai lewat env.
- **A-13 Satu proses API.** Penghitung percobaan login cukup di memori. Naik ke tabel DB bila worker ditambah.
- **A-14 Aset likuid.** Semua akun asset MVP dihitung likuid.
- **A-15 Konvensi snapshot.** `balance_snapshots.real_amount` memakai konvensi tampilan. Untuk SPayLater, nilainya jumlah utang positif.
- **AT-4 `origin`.** Kolom `transactions.origin` (`manual` | `import`, `CHECK`, tidak berubah setelah insert) menjadi dasar metrik pemakaian.
- **AT-5 Normalisasi merchant.** Satu fungsi bersama untuk `name_norm` dan `alias_norm`. Aturannya diusulkan di `TK-001` dan dikunci di `TK-206`.
- **AT-6 Transfer.** Akun asal sama dengan tujuan ditolak `422`.
- **AT-8 Finalisasi.** Kolom `transactions.finalized_at` menggantikan perbandingan `recorded_at <> now()` (T-09).
- **AT-9 Sesi sisi server.** Tabel `sessions`, agar logout benar-benar mencabut sesi (S-08).

**Sinkronisasi dokumen.** `RISKS.md` (T-09, A-1..A-15) dan `TASKS.md` perlu menyesuaikan keputusan berikut. `TK-001` mengonfirmasi dan menyelesaikannya sebelum trigger ditulis:

- `origin`, `finalized_at`, `sessions`.
- `DELETE` pada `transactions` ditolak (trigger dan `REVOKE`).
- `category_id` ikut kolom ledger terkunci pada transaksi `confirmed`.
- Urutan penguncian dan penguncian akun oleh LedgerService.
- Field `account_id` pada `POST /imports` dan `POST /receipts`.
- Variabel env wajib kondisional.
- Kebijakan rollback.
- A-16 dihapus; pembayaran melebihi utang menjadi pertanyaan terbuka 5 dengan usulan pengaman sementara `409 conflict` (AT-12).

## Tujuan dan prinsip

MVP tiga minggu untuk satu pengguna. Tujuan: capture <15 detik (NFR-1), saldo tanpa menebak duplikat, dan saldo buku vs riil yang bisa diaudit.

Invarian yang ditegakkan di database, bukan hanya di aplikasi:

1. **Tidak ada transaksi sah hilang karena dedup.** Dua baris identik dalam satu CSV tetap dua transaksi. Ini aturan domain di aplikasi, dijaga `occurrence` dan tes, bukan constraint DB.
2. **Ledger append-only.** `postings` tidak boleh `UPDATE`/`DELETE`/`TRUNCATE`, dan tidak boleh ditambah ke transaksi yang sudah final (`finalized_at` terisi). `transactions` tidak pernah di-`DELETE` (status akhir `rejected` tetap tersimpan sebagai jejak audit). Koreksi = reversal (NFR-2).
3. **`needs_review` dan `rejected`: nol posting dan `finalized_at` null.** Keduanya tidak memengaruhi saldo. `confirmed`: ≥2 posting seimbang dan `finalized_at` terisi.
4. **Sum posting per transaksi = 0** (constraint trigger).
5. **Uang `BIGINT` rupiah tanpa float. Waktu `timestamptz`, tampil Asia/Jakarta** (NFR-3).

Larangan arsitektural (lihat `AGENTS.md`):

- Tanpa scraping, accessibility service, atau akses mailbox (Gmail/IMAP).
- Tanpa LLM.
- Tanpa auto-merge.
- Tanpa importer generik dari asumsi format.
- Tanpa abstraksi tanpa kebutuhan: satu importer konkret, bukan framework plugin.

## Cakupan per jalur

| Jalur | Syarat | Komponen aktif |
|---|---|---|
| W1 (semua jalur) | Rencana `TK-001` disetujui | Capture, akun, kategori manual, saldo awal, transfer, SPayLater, snapshot, auth, LedgerService |
| M4 / Jalur A | Sampel CSV **dan** keputusan `income`, serta perpanjangan jadwal disetujui (pilihan b) | ImportService, ReviewService, enkripsi payload, tabel impor |
| Jalur B | Salah satu belum ada, atau pilihan (a) | M4 tidak dikerjakan. Kategori aturan (FR-6) dan backup berjalan tanpa tabel impor |
| W2 (M2, semua jalur) | — | Reversal dan ReconciliationService (Must) |
| W3 (M3, semua jalur) | — | `merchant_alias` dan CategorizationService (FR-6), backup, metrik |
| Struk (FR-7, opsi c) | Faqih memilih (c), sampel struk, **dan** M4 selesai | Parser struk, `POST /receipts` |

Migrasi bersifat aditif dan dibuat sesuai kebutuhan milestone (AT-2). Tabel `raw_events`, `import_batches`, `transaction_sources`, `review_candidates`, `balance_snapshots`, `merchant_alias`, dan `sessions` ditambah saat dipakai.

## Komponen dan aliran

```mermaid
flowchart LR
    U[Faqih HP / browser] -->|HTTPS| RP[Reverse proxy]
    RP -->|/| WEB[Next.js PWA]
    RP -->|/api/v1| API[FastAPI]

    subgraph Backend
        API --> R[Routers + auth + validasi]
        R --> L[LedgerService]
        R --> IM[ImportService - CSV, struk]
        R --> RV[ReviewService]
        R --> RC[ReconciliationService]
        R --> CT[CategorizationService - aturan + merchant_alias, W3]
        IM --> L
        IM --> CT
        RV --> L
        RC --> L
        R --> CT
    end

    L --> DB[(PostgreSQL)]
    IM --> DB
    RV --> DB
    RC --> DB
    CT --> DB
    BK[Backup job] -->|pg_dump + enkripsi| BS[(Penyimpanan backup terenkripsi)]
    DB --> BK
```

| Komponen | Tanggung jawab | FR/NFR |
|---|---|---|
| Next.js PWA | Form capture (rute `/`), halaman akun (saldo, snapshot, rekonsiliasi, pengingat, saldo awal, transfer, pembayaran SPayLater), antrean review, unggah CSV/struk. Tanpa logika ledger. | FR-1–FR-5, FR-7, NFR-1 |
| FastAPI | Kontrak HTTP, autentikasi, CSRF, validasi input, orkestrasi service. | semua |
| LedgerService | Satu-satunya pintu menulis `postings`: expense, transfer, saldo awal, pembayaran SPayLater, penyesuaian, konfirmasi `needs_review`, reversal. Mengunci akun, mengisi `finalized_at`. | FR-1, FR-2, FR-4, FR-5, NFR-2 |
| ImportService | Parse CSV (satu format), hash file, `raw_events`, dedup ID stabil, fingerprint lunak, membuat transaksi `confirmed` atau `needs_review` + pasangan review. Parser struk bila syarat terpenuhi. | FR-3, FR-7 |
| ReviewService | Resolusi **Gabungkan** / **Simpan keduanya** untuk tiga kombinasi status, dengan locking dan validasi ulang. | FR-4 |
| ReconciliationService | Snapshot, saldo buku per `checked_at`, selisih, penyesuaian dengan alasan. | FR-5 |
| CategorizationService | Aturan deterministik + `merchant_alias` (W3). Tanpa aturan = tidak menebak. | FR-6 |
| PostgreSQL | Penegak invarian (trigger, constraint, privilege). | NFR-2, NFR-3 |
| Backup job | Dump terjadwal terenkripsi. | NFR-4 |

Aturan dependensi: router → service → DB. Hanya LedgerService yang menulis `postings`. Service lain memanggil LedgerService.

## Stack dan alasan

| Lapisan | Pilihan | Alasan |
|---|---|---|
| API | FastAPI (Python) | Keputusan panel. Validasi lewat pydantic (`StrictInt` untuk nominal), OpenAPI otomatis. API-first, jadi klien lain tetap murah bila uji PWA gagal. |
| DB | PostgreSQL | Double-entry butuh constraint trigger tertunda, partial unique index, hak per role, `timestamptz`, `BIGINT`. |
| Frontend | Next.js PWA (TypeScript) | Satu basis kode, tanpa jalur toko aplikasi. Keputusan akhir bergantung uji home screen. Flutter bukan keputusan otomatis. |
| ORM/migrasi | SQLAlchemy 2 + Alembic (A-10) | Trigger dan index khusus ditulis sebagai SQL di migrasi. |
| Enkripsi payload | Library `cryptography`, kunci dari env | Primitif belum dipilih. Usulan default: Fernet (satu API dengan autentikasi bawaan). Konfirmasi di `TK-001`. |
| Test | pytest + PostgreSQL asli | Trigger hanya teruji di Postgres. |
| Tanpa | LLM, Redis/queue, framework plugin importer, KMS eksternal | Di luar MVP (ADR no LLM, no auto-merge). |

## Model data

### Diagram

```mermaid
erDiagram
    accounts ||--o{ postings : "dimiliki"
    transactions ||--o{ postings : "punya (hanya confirmed)"
    transactions ||--o{ transaction_sources : "ditautkan"
    raw_events ||--o{ transaction_sources : "ditautkan"
    import_batches ||--o{ raw_events : "berisi"
    merchants ||--o{ merchant_alias : "punya"
    merchants ||--o{ transactions : "dipakai"
    categories ||--o{ transactions : "dipakai"
    categories ||--o{ merchants : "default"
    categories ||--|| accounts : "akun beban"
    accounts ||--o{ balance_snapshots : "dicek"
    transactions ||--o{ review_candidates : "pasangan a"
    transactions ||--o{ review_candidates : "pasangan b"
    transactions ||--o| transactions : "reverses_txn_id"
```

### Tabel

Tipe lengkap ditulis di migrasi.

- **accounts**(`id`, `name`, `type` asset|liability|equity|expense, `created_at`). Seed: Livin' by Mandiri, DANA, Tunai (asset); SPayLater (liability); `opening_balance`, `adjustment` (equity); `uncategorized` (expense). Total 7 akun.
- **categories**(`id`, `name`, `expense_account_id`). Seed: `uncategorized`. `POST /categories` membuat kategori dan akun bebannya dalam satu DB transaction.
- **merchants**(`id`, `name`, `name_norm`, `default_category_id` null).
- **merchant_alias**(`alias_norm` PK, `merchant_id`). Dibuat di W3.
- **transactions**(`id`, `occurred_at timestamptz`, `kind`, `amount BIGINT` >0, `account_id`, `counter_account_id` null, `merchant_id` null, `category_id` null, `status` needs_review|confirmed|rejected, `origin` manual|import, `finalized_at timestamptz` null, `note`, `reverses_txn_id` null, `created_at`).
  - `kind`: `expense`, `transfer`, `opening_balance`, `liability_payment`, `adjustment`, `reversal`. `income` menunggu keputusan (pertanyaan terbuka 4).
  - `account_id` = akun sumber (aset). Untuk `transfer`, `counter_account_id` = akun tujuan. Untuk `liability_payment`, `account_id` = akun kas dan `counter_account_id` = SPayLater. Untuk `opening_balance` dan `adjustment`, `account_id` = akun yang disesuaikan.
  - `origin='manual'` untuk semua transaksi yang dibuat Faqih lewat API form, termasuk saldo awal, transfer, penyesuaian, dan reversal. `origin='import'` untuk ImportService (CSV, struk). Nilai tidak berubah, juga setelah **Gabungkan**.
- **postings**(`id`, `txn_id`, `account_id`, `amount BIGINT` ≠0, `recorded_at timestamptz default now()`).
- **raw_events**(`id`, `source`, `source_ref` null, `content_hash`, `import_batch_id` null, `row_no` null, `occurrence` null, `payload_enc bytea`, `received_at`). Immutable.
  - **Namespace ID stabil:** `source` berbentuk `<format>:<account_id>`, sehingga `source_ref` yang sama dari akun atau format berbeda tidak bertabrakan. `account_id` berasal dari field request upload (lihat Kontrak API). Hanya kolom yang terbukti unik per transaksi di sampel boleh dijadikan `source_ref`. Tanpa bukti itu, `source_ref` = null dan baris lewat fingerprint.
- **import_batches**(`id`, `file_hash UNIQUE`, `filename`, `source`, `imported_at`). Dipakai juga oleh unggah struk. `file_hash` dihitung dari byte file dan unik **global** lintas impor CSV, struk, dan akun: file identik ditolak walau `account_id` berbeda.
- **transaction_sources**(`txn_id`, `raw_event_id`), PK gabungan, many-to-many.
- **balance_snapshots**(`id`, `account_id`, `real_amount BIGINT`, `checked_at timestamptz`, `note`). **Tanpa kolom saldo buku.** Hanya akun asset dan liability. Tidak pernah di-update.
- **review_candidates**(`id`, `txn_a_id`, `txn_b_id`, `status` open|merged|kept_both|void, `kept_txn_id` null, `created_at`, `resolved_at` null). `CHECK (txn_a_id < txn_b_id)`, `UNIQUE (txn_a_id, txn_b_id)`. `txn_a_id` dan `txn_b_id` tidak pernah diubah. `void` = pasangan tidak relevan lagi karena salah satu transaksi `rejected` atau sudah dibalik.
- **sessions**(`id`, `token_hash UNIQUE`, `created_at`, `expires_at`) (AT-9). Cookie memuat token acak yang ditandatangani `SESSION_SECRET`. Basis data hanya menyimpan hash token.

### Konvensi tanda

`postings.amount` bertanda: **positif = debit, negatif = kredit**. Sum per transaksi = 0.

- Saldo tampilan akun asset dan expense = `SUM(amount)`.
- Saldo tampilan akun liability dan equity = `-SUM(amount)`. Utang SPayLater tampil positif.
- `balance_snapshots.real_amount` memakai konvensi tampilan yang sama (A-15).
- Kas tersedia = jumlah saldo semua akun asset (A-14). Liabilitas ditampilkan terpisah.

### Pola posting per `kind`

| kind | Posting (debit +, kredit −) |
|---|---|
| `expense` | akun beban kategori `+amount`; akun sumber (asset) `−amount` |
| `transfer` | akun tujuan `+amount`; akun sumber `−amount`. Bukan belanja. |
| `opening_balance` (asset) | akun `+amount`; `opening_balance` `−amount` |
| `opening_balance` (SPayLater) | `opening_balance` `+amount`; SPayLater `−amount` |
| `liability_payment` | SPayLater `+amount`; akun kas `−amount`. Kas dan utang turun, tanpa akun beban. |
| `adjustment` | `d` = `real_amount` − saldo buku tampilan. Asset: akun `+d`, `adjustment` `−d`. Liability: SPayLater `−d`, `adjustment` `+d`. `occurred_at = checked_at`. `amount` transaksi = `abs(d)`. |
| `reversal` | negasi tiap posting transaksi yang dibalik |

### Constraint dan trigger (migrasi SQL)

1. **Komposisi dan sum = 0.** Constraint trigger `DEFERRABLE INITIALLY DEFERRED` pada `postings` dan `transactions` (INSERT/UPDATE).
   - `confirmed`: `finalized_at` terisi, ≥2 posting, `SUM(amount) = 0`.
   - `needs_review` dan `rejected`: `finalized_at` null dan nol posting.
2. **Append-only.** `BEFORE UPDATE OR DELETE` pada `postings` memunculkan exception. `TRUNCATE` ditolak lewat trigger statement-level.
3. **Immutable `raw_events`.** Trigger yang sama untuk `UPDATE`, `DELETE`, dan `TRUNCATE`.
4. **Posting hanya untuk transaksi yang belum final.** `BEFORE INSERT` pada `postings` menolak bila `transactions.status <> 'confirmed'` atau `transactions.finalized_at IS NOT NULL`. **Tanpa perbandingan waktu** (AT-8).
5. **Finalisasi dalam satu DB transaction.** LedgerService membuat transaksi `confirmed` dengan `finalized_at` null, menambah semua posting, lalu mengisi `finalized_at`. Konfirmasi `needs_review` menjalankan urutan: ubah status ke `confirmed`, tambah posting, isi `finalized_at`. Constraint #1 memeriksa hasilnya saat commit.
6. **Kolom ledger terkunci.** `BEFORE UPDATE` pada `transactions`:
   - Menolak perubahan `occurred_at`, `amount`, `account_id`, `counter_account_id`, `kind`, `reverses_txn_id`, `category_id` bila `confirmed`. Kategori ikut menentukan akun beban posting, jadi tidak boleh berubah sesudahnya.
   - Menolak perubahan `origin` kapan pun.
   - `finalized_at` hanya boleh berubah dari null ke terisi, sekali, dan hanya pada transaksi `confirmed`.
   - `merchant_id` dan `note` boleh berubah (tidak memengaruhi posting).
   - Transisi status yang sah hanya `needs_review → confirmed | rejected`. Saat transisi, `category_id` boleh diisi bersamaan.
7. **Reversal.**
   - `CHECK ((kind = 'reversal') = (reverses_txn_id IS NOT NULL))`.
   - `CREATE UNIQUE INDEX ON transactions (reverses_txn_id) WHERE reverses_txn_id IS NOT NULL`.
   - Trigger `BEFORE INSERT`: target harus `confirmed` dan `kind <> 'reversal'`; `occurred_at` reversal = `occurred_at` target.
8. **Idempotency.** `CREATE UNIQUE INDEX ON raw_events (source, source_ref) WHERE source_ref IS NOT NULL`. `UNIQUE (import_batch_id, row_no)`. `import_batches.file_hash UNIQUE`.
9. **Pasangan review.** `CHECK (txn_a_id < txn_b_id)` dan `UNIQUE (txn_a_id, txn_b_id)`.
10. **Tanpa `DELETE` transaksi.** `BEFORE DELETE` dan `TRUNCATE` pada `transactions` memunculkan exception untuk semua status. Transaksi tidak pernah dihapus; `rejected` tetap tersimpan sebagai jejak audit.
11. **Hak per role.** Role aplikasi tanpa `UPDATE`/`DELETE` pada `postings` dan `raw_events`, serta tanpa `DELETE` pada `transactions` (`REVOKE`). `UPDATE` pada `transactions` tetap diberikan untuk transisi status dan `finalized_at`, dibatasi trigger #5 dan #6. Role migrasi terpisah.
12. **Index.** `postings(account_id, txn_id)`, `transactions(occurred_at)`, `transactions(account_id, amount, occurred_at)` untuk fingerprint, `balance_snapshots(account_id, checked_at DESC)`.

### Saldo buku per `checked_at`

```sql
SELECT CASE WHEN a.type IN ('liability','equity') THEN -SUM(p.amount)
            ELSE SUM(p.amount) END AS book_balance
FROM postings p
JOIN transactions t ON t.id = p.txn_id
JOIN accounts a ON a.id = p.account_id
WHERE p.account_id = :acc
  AND t.status = 'confirmed'
  AND t.occurred_at <= :checked_at
GROUP BY a.type;
```

Tanpa baris (akun belum punya posting) = 0. Reversal memakai `occurred_at` transaksi asal, jadi asal dan reversal jatuh pada tanggal yang sama. Saldo historis terkoreksi tanpa menulis ulang snapshot. `recorded_at` tidak dipakai di perhitungan saldo, hanya jejak audit.

### Kategori

**W1 (FR-1):** kategori dipilih manual dari `GET/POST /categories`. Kosong = `uncategorized`. Tanpa `merchant_alias`.

**W3 (FR-6):** aturan deterministik berlaku saat transaksi dikonfirmasi dan `category_id` kosong:

1. Normalisasi label merchant (fungsi bersama, AT-5), lalu cari persis di `merchant_alias.alias_norm`.
2. Cocok → `merchants.default_category_id`.
3. Tidak cocok, atau `default_category_id` null → tanpa tebakan. Pakai kategori manual bila diisi, selain itu `uncategorized`.

`category_id` eksplisit tidak pernah ditimpa. Kategori ditetapkan sebelum posting dibuat, dan akun beban posting mengikuti kategori itu. Tanpa LLM dan tanpa kecocokan fuzzy.

## Alur kunci

### Urutan penguncian dan konkurensi

Semua penulisan yang menyentuh ledger memakai satu urutan kunci, agar tidak ada deadlock dan cek status tidak basi. Isolasi default PostgreSQL (`READ COMMITTED`); setiap pembacaan sesudah kunci melihat data terbaru yang sudah commit.

1. Baris `transactions` yang disentuh, `SELECT ... FOR UPDATE` urut `id`.
2. Baris `review_candidates`, urut `id`.
3. Baris `accounts` bertipe asset dan liability yang akan diposting, urut `id`. Dikerjakan LedgerService sebelum insert posting apa pun, sehingga **semua** penulisan ledger (capture, impor, reversal, konfirmasi review, penyesuaian) saling berurutan per akun. Akun expense dan equity tidak dikunci.

Konsekuensi per alur:

- **Resolusi review:** baca pasangan tanpa kunci untuk mendapat `txn_a_id` dan `txn_b_id` (tidak pernah berubah). Kunci kedua transaksi urut `id`, kunci pasangan, validasi ulang status, lalu LedgerService mengunci akun.
- **Reversal manual:** kunci transaksi target, kunci semua pasangan `open` yang memuatnya (urut `id`), lalu kunci akun.
- **Penyesuaian:** kunci akun (level 3), hitung ulang selisih setelah kunci. Impor atau reversal bersamaan menunggu, jadi cek `expected_diff` tidak berlomba.
- **Impor:** kandidat fingerprint dikunci (`FOR UPDATE`, urut `id`) sebelum pasangan dibuat, dan statusnya diperiksa ulang setelah kunci. Bila deadlock tetap terjadi antarbaris, PostgreSQL membatalkan salah satu DB transaction. Impor rollback total, termasuk `import_batches`, jadi aman diulang.

### Impor dan dedup (FR-3)

Request wajib memuat `file` dan `account_id` (akun sumber, harus asset). `source` = `<format>:<account_id>`. Fingerprint memakai akun ini.

1. Hitung `file_hash` dari byte file. Sudah ada di `import_batches` (global, lintas akun) → `409 duplicate_file`, nol transaksi baru.
2. Batasi tipe dan ukuran upload (`MAX_UPLOAD_BYTES`). Parse ketat. File tidak cocok format → `422 parse_failed`, tanpa transaksi.
3. Baris non-debit yang belum didukung (pertanyaan terbuka 4) → seluruh impor ditolak `422 parse_failed`, dengan `fields.rows` berisi nomor baris tanpa isi payload. Baris tidak dilewati diam-diam.
4. Hitung `occurrence` = urutan kemunculan baris identik (akun, tanggal, nominal, deskripsi ternormalisasi) **dalam file ini saja**. Baris identik tetap dua `raw_events` dan dua transaksi.
5. Untuk tiap baris:
   - Ada `source_ref` stabil: `INSERT ... ON CONFLICT DO NOTHING` pada `(source, source_ref)`. Konflik → lewati dan hitung ke `skipped_stable_id`. Ini satu-satunya dedup otomatis.
   - Tidak ada ID stabil, **atau ID stabil ada tetapi tidak konflik**: cari fingerprint lunak pada transaksi **di luar batch ini**: akun sama, nominal sama, `occurred_at` ±1 hari, `merchants.name_norm` sama. Kandidat hanya transaksi berstatus `confirmed` atau `needs_review` dengan `kind <> 'reversal'` dan **belum dibalik** (tidak ada reversal yang menunjuk `id`-nya). Kandidat dikunci sebelum dipakai (lihat Urutan penguncian).
     - ≥1 kecocokan → transaksi baru `needs_review` tanpa posting, plus **satu `review_candidates` per kecocokan** (A-7). Tidak ada pilihan otomatis.
     - Tanpa kecocokan → `confirmed`, `origin='import'`, posting lewat LedgerService. Kategori mengikuti aturan bagian Kategori.
6. Baris identik dalam batch yang sama tidak saling dibandingkan lewat fingerprint.
7. Seluruh impor satu DB transaction. Kegagalan di tengah = rollback total.

Fingerprint tidak pernah menggabung atau menghapus otomatis.

Pasangan dua-`confirmed` muncul secara alami, bukan dari importer langsung. Baris baru dengan banyak kecocokan punya beberapa pasangan. Setelah Faqih memilih **Simpan keduanya** pada satu pasangan, transaksi baru menjadi `confirmed`. Pasangan lain yang masih `open` lalu berisi dua transaksi `confirmed`.

### Resolusi review (FR-4)

```mermaid
sequenceDiagram
    participant UI as PWA
    participant API as FastAPI
    participant RV as ReviewService
    participant L as LedgerService
    participant DB as PostgreSQL

    UI->>API: POST /review/{id}/merge {kept_txn_id}
    API->>RV: resolve(merge)
    RV->>DB: BEGIN; baca txn_a_id, txn_b_id pasangan
    RV->>DB: kunci kedua transaksi (FOR UPDATE, urut id)
    RV->>DB: kunci pasangan (FOR UPDATE)
    RV->>DB: validasi ulang: pasangan open, tidak ada rejected/dibalik
    alt keduanya confirmed
        RV->>L: reverse(duplikat)
        L->>DB: kunci akun; txn reversal + postings negasi
    else satu confirmed, satu needs_review
        RV->>DB: kandidat needs_review -> rejected
    else keduanya needs_review
        RV->>L: confirm(kept) -> postings + finalized_at
        RV->>DB: kandidat lain -> rejected
    end
    RV->>DB: tautkan transaction_sources ke transaksi dipertahankan
    RV->>DB: pasangan = merged; pasangan open lain yang memuat transaksi rejected/dibalik = void
    RV->>DB: COMMIT
    API-->>UI: 200
```

Aturan umum:

- Kasus (dua `confirmed` / satu `confirmed` / dua `needs_review`) ditentukan dari **status terkini di DB** setelah kunci, bukan dari tampilan klien.
- Validasi basi berlaku untuk **kedua aksi** (**Gabungkan** dan **Simpan keduanya**):
  - Pasangan bukan `open` → `409 conflict`.
  - Salah satu transaksi `rejected` atau sudah dibalik → pasangan jadi `void` dan `409 conflict`, tanpa perubahan lain.
- `kept_txn_id` bukan anggota pasangan → `422 validation_error`. Anggota pasangan tetapi tidak sah menurut status terkini (misalnya `needs_review` pada kasus satu `confirmed`, atau sudah dibalik) → `409 conflict`. Tidak ada perubahan apa pun pada kedua kasus.
- Setiap resolusi satu DB transaction dengan urutan kunci di atas. Klik ganda atau dua request bersamaan tidak membuat reversal ganda (dijaga juga oleh unique `reverses_txn_id`). Dua resolusi pada pasangan berbeda yang berbagi transaksi saling berurutan karena kunci transaksi diambil lebih dulu.

Per aksi:

- **Simpan keduanya:**
  - Tiap kandidat `needs_review` → `confirmed`, mendapat posting seimbang sesuai `kind`, lalu `finalized_at`.
  - Posting lama tidak disentuh. Jika keduanya sudah `confirmed`, tidak ada posting baru.
  - Pasangan → `kept_both`.
- **Gabungkan, keduanya `confirmed`:**
  - Faqih memilih transaksi yang dipertahankan.
  - Duplikat tetap `confirmed` dan dinetralkan reversal berpasangan.
  - Salah satu transaksi sudah dibalik (lewat pasangan lain atau reversal manual) → pasangan `void` dan `409 conflict`, tanpa reversal yang dilewati dan tanpa merge.
  - Semua sumber ditautkan ke transaksi yang dipertahankan.
- **Gabungkan, satu `confirmed`:**
  - `kept_txn_id` harus transaksi `confirmed`. Memilih `needs_review` → `409 conflict`.
  - Kandidat → `rejected`, tanpa posting atau reversal.
  - Semua sumber kandidat ditautkan ke yang dipertahankan.
- **Gabungkan, keduanya `needs_review`:**
  - Faqih memilih yang dipertahankan. Hanya itu `confirmed` dan berposting. Yang lain `rejected` tanpa posting.
  - Semua sumber ditautkan ke yang dipertahankan.

### Rekonsiliasi (FR-5)

1. `POST` snapshot menyimpan `real_amount` dan `checked_at`. Akun selain asset dan liability → `422`.
2. `GET` rekonsiliasi menghitung saldo buku per `checked_at` (query di atas, tanda liabilitas sudah dibalik), lalu `selisih = real_amount − saldo_buku`. Untuk mencari transaksi hilang, UI menampilkan `GET /transactions?account_id=…`.
3. Tidak ada penutupan selisih otomatis. Penyesuaian hanya lewat endpoint eksplisit yang mewajibkan `snapshot_id`, `reason`, `confirm=true`, dan `expected_diff` (selisih yang dilihat Faqih). Tanpa `reason` atau `confirm`, atau `snapshot_id` bukan milik akun di path → `422 validation_error`, tanpa posting. Server, dalam satu DB transaction, mengunci baris akun (`SELECT ... FOR UPDATE`; lihat Urutan penguncian), lalu:
   - menghitung ulang selisih setelah kunci;
   - selisih 0 → `409 no_difference`. Request ulang atau klik ganda tidak menggandakan posting, karena `adjustment` dengan `occurred_at = checked_at` sudah masuk saldo buku;
   - selisih ≠ `expected_diff` → `409 conflict`. Impor atau reversal yang berjalan bersamaan sudah tuntas atau menunggu kunci, jadi perubahan data terdeteksi di sini;
   - selain itu membuat transaksi `adjustment` sesuai pola posting (`origin='manual'`).
4. `snapshot_stale` di `GET /accounts` bernilai true bila snapshot terakhir belum ada atau `checked_at` berusia >7 hari. Pada usia tepat 7 hari bernilai false. Pengingat hanya ditampilkan di halaman akun, tidak di rute capture.
5. Reversal manual lewat `POST /transactions/{id}/reverse` (API-only, tanpa UI). Efeknya terlihat pada saldo buku historis, bukan pada baris snapshot. Pasangan review `open` yang memuat transaksi target menjadi `void` dalam DB transaction yang sama.

### Quick-capture (FR-1)

Rute utama PWA `/` adalah form capture, tanpa halaman antara.

- Field mengikuti A-11. Validasi di klien dan server: nominal bilangan bulat >0.
- Label `merchant` dinormalisasi lalu dicari atau dibuat di `merchants` (`name_norm`).
- Kategori: W1 = eksplisit atau `uncategorized`. Dari W3 = eksplisit, lalu aturan CategorizationService, lalu `uncategorized`.
- Hasil: transaksi `confirmed`, `origin='manual'`, dua posting, `finalized_at` terisi, semuanya dalam satu DB transaction.
- Tombol simpan nonaktif selama request berjalan.
- Optimasi lanjutan (misalnya akun terakhir dipakai sebagai default) hanya diusulkan setelah ukur gate PWA menunjukkan hambatan jumlah tap.

### Pembayaran SPayLater (FR-2)

`POST /liability-payments` mengambil akun kas (harus asset) dan `amount`.

- Posting: SPayLater `+amount`, akun kas `−amount`.
- Tidak ada posting ke akun beban.
- Nominal yang melebihi utang tercatat: belum diputuskan Faqih (pertanyaan terbuka 5). Usulan pengaman sementara (AT-12): `409 conflict` tanpa transaksi atau posting. Ini bukan keputusan; pembayaran ≤ utang tidak terpengaruh.

### Unggah struk (FR-7, bersyarat)

Hanya jika sampel nyata tersedia **dan** Jalur A selesai (importer CSV dan antrean review sudah ada).

- `POST /receipts`, multipart, field `file` dan `account_id` (akun sumber, harus asset). Tipe konten dan ukuran dibatasi. Tipe menunggu sampel.
- Hash file dicek di `import_batches` (global, lihat tabel): identik → `409 duplicate_file`.
- `source` = `receipt:<template>:<account_id>`. `source_ref` = nomor referensi struk bila stabil dan terbukti unik di sampel, selain itu null.
- Dedup mengikuti FR-3, termasuk filter kandidat fingerprint dan penguncian:
  - `source_ref` konflik → tidak ada transaksi baru. Respons `200 { batch_id, txn_id: null, status: "skipped_stable_id" }`. `import_batches` tetap tercatat, jadi file identik berikutnya → `409 duplicate_file`.
  - ID stabil tidak konflik, atau tanpa ID stabil → fingerprint. Ada kecocokan → `needs_review` + pasangan review. Tanpa kecocokan → `confirmed` + posting. `origin='import'`.
- Sukses membuat transaksi: `201 { batch_id, txn_id, status }` dengan `status` = `confirmed` atau `needs_review`. Struk tak cocok template atau gagal parse → `422 parse_failed`, tanpa transaksi atau posting.

## Kontrak API

Prefiks `/api/v1`. JSON, UTF-8.

- Semua endpoint kecuali `POST /auth/login` memerlukan sesi (NFR-4). Tanpa sesi, atau sesi sudah dicabut → `401 unauthenticated`.
- Nominal transaksi (`amount`) adalah `StrictInt` >0 (rupiah bulat). Tolak string, pecahan, nol, dan negatif dengan `422`.
- `real_amount` dan `expected_diff` adalah bilangan bulat tanpa pecahan. Batas >0 tidak berlaku, dan `expected_diff` bisa negatif.
- Timestamp ISO 8601 dengan offset. Server menyimpan `timestamptz`, UI menampilkan Asia/Jakarta.
- **Respons sukses:** `POST` yang membuat sumber daya → `201` dengan objek yang dibuat. `GET` dan aksi lain → `200`. Pengecualian: struk dengan ID stabil bentrok → `200` (lihat Unggah struk).
- Semua respons `/api/v1` membawa `Cache-Control: no-store`.
- Payload mentah tidak pernah dikembalikan.

| Method + path | Fungsi | FR |
|---|---|---|
| `POST /auth/login`, `POST /auth/logout` | Buat sesi / cabut sesi di server | NFR-4 |
| `GET /accounts` | Daftar akun asset dan liability: saldo tampilan, snapshot terakhir, `snapshot_stale`. Respons juga memuat `cash_available` dan total liabilitas | FR-1, FR-2, FR-5 |
| `POST /transactions` | Quick-capture `expense`. Wajib `amount`, `account_id`. Opsional `merchant`, `note`, `category_id`, `occurred_at` | FR-1 |
| `GET /transactions` | Daftar. Filter `account_id`, `status`, rentang tanggal | FR-1 |
| `POST /transfers` | `from_account_id`, `to_account_id`, `amount`. Keduanya asset dan berbeda | FR-1 |
| `POST /accounts/{id}/opening-balance` | Saldo awal. Hanya asset atau SPayLater | FR-1, FR-2 |
| `POST /liability-payments` | `from_account_id` (asset), `amount` | FR-2 |
| `POST /transactions/{id}/reverse` | Reversal transaksi `confirmed` yang bukan `reversal` dan belum dibalik, selain itu `409 conflict`. API-only | NFR-2 |
| `POST /accounts/{id}/snapshots` | `real_amount`, `checked_at`, `note` | FR-5 |
| `GET /accounts/{id}/reconciliation` | `snapshot_id`, saldo riil terakhir, `checked_at`, saldo buku, selisih | FR-5 |
| `POST /accounts/{id}/adjustments` | `snapshot_id` (harus milik akun), `reason`, `confirm: true`, `expected_diff` | FR-5 |
| `GET/POST /categories` | Daftar dan buat kategori (sejak W1) | FR-1, FR-6 |
| `GET/POST /merchant-aliases`, `POST/PATCH /merchants` | Alias → merchant, `default_category_id`. API-only (W3) | FR-6 |
| `POST /imports` | multipart `file` + `account_id` (Jalur A) | FR-3 |
| `GET /review` | Pasangan `open`, kedua sisi lengkap | FR-4 |
| `POST /review/{id}/merge` | Body `kept_txn_id` | FR-4 |
| `POST /review/{id}/keep-both` | Tanpa body | FR-4 |
| `POST /receipts` | multipart `file` + `account_id` (bersyarat) | FR-7 |

**Respons impor:** `{ batch_id, rows_total, confirmed, needs_review, skipped_stable_id }`. Impor ulang file identik → `409 duplicate_file` tanpa efek.

**Contoh capture:**

```json
POST /api/v1/transactions
{ "amount": 18000, "account_id": 2, "merchant": "Kopi X", "note": null, "category_id": null, "occurred_at": null }
```

**Format error:**

```json
{ "error": { "code": "validation_error", "message": "…", "fields": { "amount": "harus bilangan bulat > 0" } } }
```

| Kode | HTTP | Penyebab |
|---|---|---|
| `validation_error` | 422 | input tidak valid, termasuk `kept_txn_id` di luar pasangan dan `snapshot_id` bukan milik akun |
| `unauthenticated` | 401 | tanpa sesi atau sesi dicabut |
| `forbidden_origin` | 403 | `Origin` salah pada request non-`GET`/`HEAD` |
| `not_found` | 404 | sumber daya tidak ada |
| `rate_limited` | 429 | batas login terlampaui |
| `duplicate_file` | 409 | file identik sudah diimpor |
| `conflict` | 409 | pasangan sudah diselesaikan atau `void`, `kept_txn_id` tidak sah menurut status DB, reversal tidak sah atau ganda, `expected_diff` tidak cocok |
| `no_difference` | 409 | penyesuaian saat selisih 0 |
| `unbalanced_transaction` | 409 | ditolak trigger sum=0 atau komposisi |
| `parse_failed` | 422 | CSV atau struk tak cocok template, baris tidak didukung. Tidak ada transaksi dibuat |

Pesan error tidak memuat isi payload mentah.

## Struktur folder

```
moniq/
├── AGENTS.md
├── README.md
├── docs/                      # BRD, PRD, USER_STORIES, ARCHITECTURE, RISKS, TASKS, adr/
├── docker-compose.yml
├── .env.example               # placeholder saja
├── .gitignore                 # .env, backup, sampel CSV/struk asli
├── backend/
│   ├── pyproject.toml
│   ├── alembic/
│   │   └── versions/          # skema + trigger/constraint SQL
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py          # baca env
│   │   ├── auth.py            # sesi, CSRF, batas login
│   │   ├── db.py
│   │   ├── models.py
│   │   ├── schemas.py         # pydantic
│   │   ├── routers/           # accounts, transactions, imports, review, reconciliation, ...
│   │   ├── services/          # ledger, review, reconciliation, categorization, imports
│   │   ├── importers/         # satu modul CSV konkret (nama menunggu sampel); struk bila syarat terpenuhi
│   │   └── crypto.py          # enkripsi payload
│   └── tests/
│       ├── test_invariants.py
│       ├── fixtures/          # hanya sampel disamarkan
│       └── test_importer_<format>.py   # setelah sampel ada
├── frontend/
│   ├── package.json
│   └── src/app/               # rute: capture (/), accounts, review, import
└── ops/
    ├── backup.sh              # dump + enkripsi
    ├── db/init-roles.sql      # usulan, konfirmasi di TK-001
    └── proxy/                 # konfigurasi reverse proxy
```

Jangan membuat berkas atau lapisan baru tanpa kebutuhan task.

## Keamanan

- **Autentikasi (NFR-4).** Semua endpoint data keuangan memerlukan sesi (A-1). Cookie `HttpOnly`, `Secure`, `SameSite=Strict`, masa berlaku `SESSION_TTL_DAYS`. Sesi disimpan di sisi server (AT-9). `POST /auth/logout` menghapus baris sesi, sehingga cookie lama → `401`.
- **Pencabutan sesi.** Rotasi `SESSION_SECRET` membatalkan semua sesi. Penggantian password menghapus semua baris `sessions`. Token sesi tidak disimpan di localStorage. Ini mitigasi HP hilang saat sesi 30 hari (S-08).
- **Batas login.** Lebih dari `LOGIN_MAX_ATTEMPTS` percobaan gagal dalam `LOGIN_WINDOW_SECONDS` per IP → `429 rate_limited`. Penghitung di memori (A-13) dan hilang saat restart (S-04). IP klien (`CF-Connecting-IP`) dan `X-Forwarded-Proto` dipercaya hanya bila origin tidak terbuka langsung (bind 127.0.0.1 di belakang Cloudflare Tunnel). Tanpa jalur tepercaya, header diabaikan dan batas login per IP tidak dianggap berfungsi. Diverifikasi di `TK-103b`.
- **CSRF.** Lapis 1: `SameSite=Strict`. Lapis 2: semua request non-`GET`/`HEAD` wajib membawa `Origin` yang sama dengan `APP_ORIGIN`, selain itu `403 forbidden_origin`. `GET` tanpa efek samping. PWA dan API satu origin lewat reverse proxy, tanpa CORS terbuka.
- **Cache PWA.** Service worker hanya meng-cache aset statis. `/api/v1/*` tidak pernah di-cache. Data keuangan tidak disimpan di Cache Storage, localStorage, atau IndexedDB.
- **Transport.** HTTPS wajib di `moniq.example.com`. HTTP dialihkan. Di belakang Cloudflare, TLS berhenti di edge dan origin menerima HTTP; cookie `Secure` dan `X-Forwarded-Proto` diuji di `TK-103b`, bukan di gate.
- **Payload mentah.** `raw_events.payload_enc` dienkripsi di aplikasi sebelum insert dengan kunci dari env. `content_hash` dihitung dari konten ternormalisasi sebelum enkripsi. Payload tidak dikembalikan oleh API dan tidak masuk log.
- **Logging.** Hanya metadata: path, status, durasi, ID. Tidak mencatat body `/imports` dan `/receipts`, isi payload, nominal, `real_amount`, atau pesan tes yang memuat nominal.
- **Secret.** Hanya lewat environment, di luar repo. `.env` masuk `.gitignore`. Repo hanya memuat `.env.example` berisi placeholder.
- **Backup.** Dump dienkripsi sebelum keluar dari host. Kunci atau penerima backup terpisah dari `PAYLOAD_ENC_KEY`. Uji restore dilakukan sekali sebelum akhir W3, termasuk dekripsi payload bila `raw_events` ada.
- **Validasi di batas kepercayaan.**
  - Nominal `StrictInt` >0. Transfer akun asal = tujuan ditolak (AT-6).
  - `account_id` upload harus akun asset.
  - Upload dibatasi tipe konten dan `MAX_UPLOAD_BYTES`.
  - Parse CSV ketat. File tidak cocok format ditolak.
  - Semua SQL terparameterisasi.
- **Integritas.** Trigger dan `REVOKE` pada `postings`, `raw_events`, dan `DELETE` pada `transactions`. Tidak ada jalur aplikasi yang mengubah ledger secara langsung.
- **Tanpa LLM.** Tidak ada data keuangan yang meninggalkan sistem ke penyedia AI, sehingga sanitasi PII untuk LLM tidak diperlukan di MVP. Klaim privasi terbatas pada hal ini.
- **Data uji.** Sampel CSV/struk asli tidak boleh di-commit. Hanya versi disamarkan sebagai fixture.
- **Data riil.** Tidak ada data keuangan riil sebelum `TK-101`, `TK-102a–c`, dan `TK-103a–b` lulus, dan persetujuan S-02 tercatat. Gate PWA tanpa DB. DB dev/host hanya berisi data sintetis dan di-reset (volume baru) sebelum data riil pertama.
- **Diputuskan di `TK-103b`:** enkripsi disk atau volume DB (A-9). Default sementara: tanpa enkripsi disk, payload tetap terenkripsi, dan diaktifkan bila hosting menyediakannya (S-02).

## Konfigurasi dan environment

Nama variabel adalah usulan. Semua dibaca di `app/config.py`. Aplikasi gagal start bila variabel wajib **W1** kosong. Variabel wajib kondisional hanya diperiksa saat fiturnya ada: router `/imports` dan `/receipts` baru didaftarkan, dengan pemeriksaan variabelnya saat start, setelah Jalur A dikerjakan (`TK-202`–`TK-204`). Dengan begitu W1 dan Jalur B tetap bisa start tanpa variabel upload.

| Variabel | Fungsi | Wajib |
|---|---|---|
| `DATABASE_URL` | Koneksi role aplikasi (tanpa hak ubah/hapus `postings`, `raw_events`, tanpa `DELETE` `transactions`) | ya (W1) |
| `MIGRATION_DATABASE_URL` | Koneksi role migrasi | ya (W1, CI/deploy) |
| `SESSION_SECRET` | Penandatangan session cookie | ya (W1) |
| `AUTH_PASSWORD_HASH` | Hash password Faqih (A-1) | ya (W1) |
| `APP_ORIGIN` | Origin resmi untuk cek CSRF, misalnya `https://moniq.example.com` | ya (W1) |
| `SESSION_TTL_DAYS` | Masa berlaku sesi (default 30, A-12) | tidak |
| `LOGIN_MAX_ATTEMPTS`, `LOGIN_WINDOW_SECONDS` | Batas login (default 5 dan 900, A-12) | tidak |
| `PAYLOAD_ENC_KEY` | Kunci enkripsi payload mentah | kondisional: Jalur A |
| `MAX_UPLOAD_BYTES` | Batas upload, nilai belum diputuskan | kondisional: Jalur A |
| `BACKUP_ENC_KEY` / penerima | Enkripsi backup | kondisional: dibaca `ops/backup.sh`, bukan `api`. Wajib sebelum backup pertama (`TK-003`) |
| `DISPLAY_TZ` | Default `Asia/Jakarta` | tidak |
| `APP_ENV` | `dev` / `prod` | tidak |
| `LOG_LEVEL` | Level log | tidak |

## Deployment

Berdasarkan A-9:

- Docker Compose dengan service `proxy`, `web` (Next.js), `api` (FastAPI, satu worker, A-13), `db` (PostgreSQL), dan volume data DB.
- Reverse proxy: `/` → `web`, `/api/v1` → `api`, terminasi TLS untuk `moniq.example.com`.
- Role DB aplikasi dan migrasi terpisah. Migrasi Alembic berjalan dengan role migrasi sebelum `api` start. Trigger dan `REVOKE` ada di migrasi, bukan manual.
- `ops/backup.sh` dijalankan sebelum setiap migrasi di host, kecuali pada DB sintetis (AT-3).
- Backup terjadwal lewat cron host. Frekuensi belum diputuskan. Restore ke database sementara diuji sekali sebelum akhir W3.
- Gate PWA (`TK-008`): hanya `web` + `proxy` di VPS, tanpa `api`, DB, atau data. Target hari 1–2. Backend dan DB berjalan di laptop dengan data sintetis.
- Produksi (`TK-103b`): host dan enkripsi disk diputuskan di sini. Origin bind 127.0.0.1 di belakang Cloudflare Tunnel.
- Distribusi self-hosted (NFR-5, TK-312): `install.sh` memakai `ops/release/docker-compose.yml` (image rilis bertag tetap dari `MONIQ_REGISTRY`/`MONIQ_VERSION`, tanpa build di host, bind `127.0.0.1`). HTTPS lewat reverse proxy pengguna (Caddy opsional atau `tailscale serve`), lihat `docs/DEPLOY.md`.
- Tanpa staging terpisah. Satu lingkungan prod plus dev lokal dengan Compose yang sama.
- **Rollback.**
  - Migrasi dibuat aditif (tanpa drop atau rename), tetapi itu **tidak menjamin** image lama tetap jalan di skema baru. Contoh: image yang tidak mengisi `finalized_at` ditolak constraint trigger #1 saat commit.
  - Sebelum rollback aplikasi, jalankan `test_invariants.py` dan satu capture sintetis dengan image lama terhadap skema saat ini. Image yang gagal dilarang dipakai untuk rollback. Pilihannya: roll-forward dengan perbaikan, bukan menurunkan versi.
  - Restore dari backup hanya untuk korupsi data, karena transaksi sesudah titik backup hilang. Ini jalan terakhir, bukan rollback rutin.
  - Backup memulihkan data, bukan mencegah downtime (T-06).
  - Ledger append-only: tidak ada skrip koreksi langsung ke `postings`, dan tidak ada `DELETE` transaksi. Koreksi = reversal.

## Strategi testing

Satu berkas `backend/tests/test_invariants.py` (pytest, PostgreSQL asli dari Compose) mencakup kriteria selesai. Nomor mengacu ke `TASKS.md`.

1. **#1 Komposisi dan sum.** Transaksi tidak seimbang ditolak. `confirmed` tanpa posting, dengan <2 posting, atau tanpa `finalized_at` ditolak. `needs_review` dan `rejected` dengan posting atau `finalized_at` ditolak.
2. **#2 Append-only.** `UPDATE`/`DELETE`/`TRUNCATE` pada `postings` dan `raw_events` ditolak, juga lewat role aplikasi karena hak. `DELETE` dan `TRUNCATE` pada `transactions` ditolak untuk semua status, juga lewat role aplikasi. Posting ke transaksi yang sudah final ditolak, dari DB transaction yang sama maupun lain. Insert, posting, dan finalisasi dalam satu DB transaction lolos tanpa false-reject. Kolom ledger transaksi `confirmed` (termasuk `category_id`) tidak bisa diubah, `note` bisa. `finalized_at` tidak bisa diubah atau dikosongkan.
3. **#3 Saldo.** Posting ke transaksi `needs_review` ditolak. Kandidat lintas sumber tidak mengubah saldo sebelum review.
4. **#4 Impor ulang.** Impor ulang file identik → `409 duplicate_file`, nol transaksi baru. Berlaku juga bila `account_id` berbeda.
5. **#5 Duplikat internal.** Dua baris identik dalam satu CSV → dua transaksi.
6. **#6 ID stabil.** Pasangan `(source, source_ref)` sama → tidak ada transaksi ganda. `source_ref` sama dengan akun berbeda → keduanya tersimpan. ID stabil tanpa konflik tetap menjalani fingerprint.
7. **#7 Fingerprint.** Tanpa ID stabil → `needs_review`, tanpa auto-merge. Banyak kecocokan → satu pasangan per kecocokan. Pasangan duplikat ditolak constraint. Reversal dan transaksi yang sudah dibalik tidak muncul sebagai kandidat.
8. **#8 Review.** Tiga kombinasi **Gabungkan** dan **Simpan keduanya** menghasilkan status dan posting sesuai FR-4. `kept_txn_id` di luar pasangan → `422`. `kept_txn_id` tidak sah menurut status DB → `409`. Resolusi ulang ditolak. **Simpan keduanya** pada pasangan basi (pasangan bukan `open`, atau memuat transaksi `rejected` atau sudah dibalik) → `409` dan pasangan `void` bila relevan. Pasangan lain yang memuat transaksi `rejected` atau yang sudah dibalik menjadi `void`. Dua resolusi bersamaan pada pasangan yang sama: tepat satu berhasil. Dua resolusi bersamaan pada pasangan berbeda yang berbagi transaksi: tanpa deadlock, tanpa reversal ganda, tanpa resolusi atas pasangan basi.
9. **#9 Reversal.** Tidak mengubah baris snapshot lama, dan saldo buku per `checked_at` ikut terkoreksi. Reversal kedua, reversal atas `reversal`, dan reversal atas transaksi non-`confirmed` ditolak. Dua request bersamaan: tepat satu berhasil. Reversal manual bersamaan dengan resolusi review atas transaksi yang sama: tepat satu berhasil, pasangan terkait `void`.
10. **#10 Rekonsiliasi SPayLater.** Tanda saldo buku dan arah posting `adjustment` benar (utang naik → SPayLater dikredit). Penyesuaian tanpa konfirmasi atau alasan tidak membuat posting. `snapshot_id` milik akun lain → `422`. Diulang → `409 no_difference`. `expected_diff` basi → `409 conflict`. Penyesuaian bersamaan dengan reversal atau impor pada akun yang sama: berurutan, `expected_diff` basi terdeteksi. Snapshot akun equity atau expense → `422`.
11. **#11 Pembayaran SPayLater.** Kas dan utang turun tanpa belanja kedua. Kas tersedia tidak menyertakan liabilitas. Sumber non-asset → `422`. Nominal di atas utang → `409 conflict` (usulan pengaman sementara AT-12, bukan keputusan); tes diperbarui setelah Faqih memutuskan (pertanyaan terbuka 5).
12. **#12 Auth dan CSRF.** Request anonim ke setiap endpoint (kecuali login) → `401`. Setelah logout, cookie lama → `401`. Non-`GET` dengan `Origin` salah → `403`. Percobaan login melebihi batas → `429`.
13. **#13 Restore.** Dump dipulihkan ke database sementara. Trigger masih ada dan `SUM(postings)` per transaksi = 0. Dekripsi payload diperiksa hanya bila `raw_events` ada (Jalur A).

Tambahan:

- Tes tipe kolom (`BIGINT`, `timestamptz`) dan seed 7 akun ada di `TK-004`.
- Tes importer CSV/struk ada di berkas terpisah per importer, ditulis setelah sampel ada, memakai data disamarkan. Termasuk respons struk saat ID stabil bentrok (`200`, `skipped_stable_id`).
- Start `api` tanpa `PAYLOAD_ENC_KEY` dan `MAX_UPLOAD_BYTES` berhasil sebelum Jalur A dikerjakan.
- Sebelum rollback aplikasi: smoke test image lama terhadap skema saat ini (lihat Deployment).
- **Frontend:** tanpa framework test. Gate PWA adalah uji manual prototipe tanpa data dari home screen HP Faqih. Hasil dicatat: median, jumlah pengukuran (≥10 disarankan, bukan syarat), platform, hambatan bila ≥15 detik. Cek manual: respons API tidak masuk cache service worker.
- **Metrik pemakaian:** "≥5 dari 7 hari" dihitung dari `transactions.created_at` (hari distinct, tanggal Asia/Jakarta) untuk `kind='expense' AND origin='manual'`, tanpa komponen analitik baru dan tanpa tabel impor. Impor, transfer, saldo awal, penyesuaian, dan reversal tidak dihitung. Capture manual yang kemudian ditautkan ke transaksi impor lewat **Gabungkan** tetap dihitung, termasuk bila dibalik.
- Selisih belum terjelaskan per akun berasal dari endpoint rekonsiliasi.

## Pemetaan FR/NFR ke komponen

| Kode | Komponen utama |
|---|---|
| FR-1 Capture dan akun | PWA capture, `POST /transactions`, `/transfers`, `/opening-balance`, `/categories`, LedgerService |
| FR-2 SPayLater | akun liability, `POST /liability-payments`, `/opening-balance`, LedgerService |
| FR-3 Impor dan dedup | ImportService, `import_batches`, `raw_events`, partial unique index, `review_candidates` |
| FR-4 Review | ReviewService (locking + validasi ulang), `review_candidates`, antrean review PWA |
| FR-5 Snapshot dan rekonsiliasi | ReconciliationService, `balance_snapshots`, halaman akun, `adjustment` |
| FR-6 Kategori | CategorizationService, `categories`, `merchants.default_category_id`, `merchant_alias` (W3) |
| FR-7 Struk | `POST /receipts`, parser deterministik (bersyarat sampel dan Jalur A) |
| NFR-1 Kinerja dan platform | PWA, uji home screen (gate) |
| NFR-2 Integritas ledger | trigger komposisi, sum=0, append-only, `finalized_at`, kolom terkunci, reversal unik, tanpa `DELETE` transaksi, penguncian berurutan, `REVOKE` |
| NFR-3 Representasi data | `BIGINT`, `timestamptz`, tampil Asia/Jakarta |
| NFR-5 Instalasi self-hosted | `install.sh`, `ops/release/docker-compose.yml`, `docs/DEPLOY.md` |
| NFR-4 Keamanan data | sesi server-side, CSRF, batas login, no-store, enkripsi payload, log bersih, secret env, backup terenkripsi |