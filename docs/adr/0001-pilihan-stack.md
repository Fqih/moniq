# ADR 0001 — Pilihan stack Moniq MVP

## Status

- **Keputusan stack:** Diterima. Panel menyepakati FastAPI, PostgreSQL, dan Next.js PWA API-first.
- **Berkas ADR ini:** Diterima dan dipertahankan (keputusan Faqih, 2026-12-21).
- **Tiga ADR kesepakatan panel:** no LLM di MVP, no auto-merge, dan saldo riil = snapshot manual. Ketiganya tertulis di `docs/adr/0002`–`0004` (TK-001b).
- **Sumber kebenaran teknis:** `docs/ARCHITECTURE.md`. Jika ADR ini berbeda dengannya, berhenti dan tanya Faqih.

## Konteks

Moniq (`moniq.example.com`) adalah personal finance tracker satu pengguna (Faqih). Akunnya: Livin' by Mandiri, DANA, dan tunai sebagai aset, serta SPayLater sebagai liabilitas. MVP dikerjakan dalam tiga minggu.

Batasan yang memengaruhi pilihan stack:

- Tidak ada API baca resmi untuk akun ritel. Scraping, accessibility service, dan akses mailbox (Gmail/IMAP) dilarang (`AGENTS.md`). Saldo riil berasal dari snapshot manual.
- Invarian ledger harus ditegakkan di database, bukan hanya di aplikasi (NFR-2):
  - Transaksi `confirmed` punya ≥2 posting dengan jumlah nol dan `finalized_at` terisi.
  - `needs_review` dan `rejected` tanpa posting.
  - `postings` append-only; koreksi lewat reversal.
  - Transaksi tidak pernah di-`DELETE`.
- Uang `BIGINT` rupiah tanpa float. Waktu `timestamptz`, tampil Asia/Jakarta (NFR-3).
- Median capture <15 detik dari home screen HP Faqih (NFR-1). Pemakaian ≥5 dari 7 hari.
- Akses data keuangan memerlukan sesi terautentikasi. Payload mentah terenkripsi dan tidak masuk log. Secret lewat environment. Backup terenkripsi (NFR-4).
- Tanpa LLM di MVP.

Dilema frontend dari rancangan awal: Next.js PWA dulu lalu Flutter, atau Flutter sejak hari pertama. Panel sepakat PWA dulu. Risikonya: PWA di iOS lemah untuk quick-capture (autofocus, install, keyboard). Platform HP Faqih (Android atau iOS) belum dijawab.

## Keputusan

### Stack yang disepakati panel

| Lapisan | Pilihan | Alasan | FR/NFR |
|---|---|---|---|
| API | FastAPI (Python) | Validasi pydantic: `StrictInt` >0 untuk `amount` transaksi. `real_amount` dan `expected_diff` tetap bilangan bulat tanpa batas >0 (`expected_diff` boleh negatif). OpenAPI otomatis. | semua, NFR-4 |
| Database | PostgreSQL | Ledger butuh constraint trigger `DEFERRABLE INITIALLY DEFERRED`, partial unique index, hak per role (`REVOKE`), `BIGINT`, `timestamptz`. Invarian ditulis sebagai SQL di migrasi. | FR-3, NFR-2, NFR-3 |
| Frontend | Next.js PWA (TypeScript), API-first | Klien tipis tanpa logika ledger: form capture, halaman akun, antrean review, unggah CSV (FR-3) dan struk (FR-7, bersyarat). Service worker hanya meng-cache aset statis; `/api/v1/*` tidak pernah di-cache. | FR-1–FR-5, FR-7, NFR-1, NFR-4 |
| Test | pytest dengan PostgreSQL asli | Trigger hanya teruji di PostgreSQL. `backend/tests/test_invariants.py` mencakup kriteria selesai. | NFR-2 |

Prinsip pendamping:

- **API-first.** Seluruh logika ledger ada di backend. Klien lain, termasuk Flutter bila uji PWA gagal, memakai kontrak `/api/v1`.
- **Hanya LedgerService yang menulis `postings`.**
- **Tanpa abstraksi tanpa kebutuhan.** Satu importer CSV konkret, bukan framework plugin.
- **Flutter bukan keputusan otomatis.** Median capture ≥15 detik → ukur hambatan (login, keyboard, jumlah tap), lalu Faqih memutuskan.
- **Fallback sampel.** Tanpa sampel CSV atau tanpa keputusan `income`, M4 tidak dikerjakan (Jalur B): rekonsiliasi tetap di M2, importer ditunda. Tanpa sampel struk, tanpa pilihan (c), atau tanpa M4 selesai, parser FR-7 dicoret.

### Asumsi implementasi (belum diputuskan Faqih)

Bukan bagian kesepakatan panel. Faqih mengonfirmasinya di `TK-001`. Agent coding boleh mengajukan alternatif di rencana sebelum menulis kode.

| Kode | Asumsi | Catatan |
|---|---|---|
| A-9 | Satu host, Docker Compose (`proxy`, `web`, `api`, `db`), reverse proxy HTTPS di `moniq.example.com`. | `web` dan `api` satu origin, tanpa CORS terbuka. Gate: `web` + `proxy` di VPS tanpa data; backend dan DB di laptop. Host produksi dan enkripsi disk diputuskan di `TK-103b`. Default sementara: volume DB tanpa enkripsi disk, payload mentah tetap terenkripsi. **Default ini bukan izin menyimpan data riil.** Wajib persetujuan eksplisit Faqih sebelum data riil disimpan di volume tanpa enkripsi (S-02). |
| A-10 | SQLAlchemy 2 + Alembic. | Trigger dan index khusus ditulis sebagai SQL mentah di migrasi. |
| A-13 | API satu proses worker. | Penghitung batas login di memori memadai untuk satu pengguna; hilang saat restart (S-04). |
| — | Library `cryptography` untuk enkripsi payload, kunci dari env. | Primitif belum diputuskan. Usulan default: Fernet (satu API, autentikasi bawaan). |

Daftar sinkronisasi dokumen yang harus diselesaikan di `TK-001` ada di `docs/ARCHITECTURE.md`, bagian Pertanyaan terbuka dan asumsi.

### Namespace `source` dan dua jenis dedup

Ada dua mekanisme yang berbeda.

**1. Penolakan unggah ulang file identik.** `import_batches.file_hash` unik global, lintas akun dan lintas CSV/struk. File identik → `409 duplicate_file`, nol transaksi baru.

**2. Dedup transaksi.**
- Otomatis hanya lewat `UNIQUE(source, source_ref)` (partial, `source_ref` tidak null).
- Aturan ini aman hanya bila `source` memuat format dan akun sumber, berbentuk `<format>:<account_id>`. Untuk struk: `receipt:<template>:<account_id>`. Dengan begitu `source_ref` yang sama dari akun atau format berbeda tidak bertabrakan.
- Kolom hanya boleh menjadi `source_ref` bila terbukti unik per transaksi di sampel. Selain itu `source_ref` null.
- Baris tanpa ID stabil, **dan baris ber-ID stabil yang tidak konflik**, tetap melewati fingerprint lunak. Fingerprint hanya menandai `needs_review`, tanpa auto-merge.

## Alternatif yang ditolak

**1. Flutter sejak hari pertama.** Ditolak untuk MVP.
- Flutter menggantikan PWA, bukan menambah basis kode. Belum ada bukti PWA gagal; buktinya baru ada setelah uji home screen.
- Menambah toolchain build dan jalur distribusi sebelum capture teruji.
- Karena API-first, migrasi ke Flutter nanti murah. Penolakan tidak permanen.

**2. SQLite.** Ditolak. SQLite mendukung partial unique index, jadi bukan itu alasannya. Yang tidak cukup:
- Constraint trigger tertunda (`DEFERRABLE INITIALLY DEFERRED`) untuk memeriksa sum posting dan komposisi di akhir DB transaction.
- Pemisahan hak per role (`REVOKE UPDATE/DELETE` pada `postings` dan `raw_events`, `REVOKE DELETE` pada `transactions`).

**3. Invarian ledger hanya di aplikasi.** Ditolak. Append-only, sum = 0, dan `needs_review` tanpa posting harus tetap berlaku walau ada bug aplikasi atau akses langsung, jadi ditegakkan lewat trigger, constraint, dan `REVOKE`.

Aturan dedup berbeda sifatnya:
- `UNIQUE(source, source_ref)` dijaga DB, tetapi baru aman bila `source_ref` adalah ID stabil dalam namespace yang benar.
- Kemiripan tanpa ID stabil tidak bisa dijadikan constraint. Ia hanya memicu review, dijaga aplikasi dan tes.
- Aturan "dua baris identik dalam satu CSV tetap dua transaksi" juga aturan domain di aplikasi (`occurrence` dan tes), bukan constraint DB.

**4. Redis atau antrean tugas.** Ditolak. Impor berjalan sebagai satu DB transaction dan tidak butuh antrean. Tidak ada sinkronisasi inbox dan tidak ada LLM. Backup terjadwal cukup lewat cron host.

**5. Framework plugin importer.** Ditolak. Hanya satu format CSV, formatnya menunggu sampel. Importer generik dari asumsi format dilarang (`AGENTS.md`).

**6. KMS atau secret manager eksternal.** Ditolak untuk MVP. Satu pengguna, satu host. Kunci dan secret lewat environment, di luar repo.

Keputusan panel yang tidak diulang di sini: no LLM, no auto-merge, dan saldo riil = snapshot manual (lihat Status). Gmail API dan IMAP dicoret dari MVP; struk masuk lewat unggah manual.

## Konsekuensi

**Positif**
- Invarian ledger dijaga database. Bug aplikasi tidak bisa mengubah atau menghapus `postings`.
- Backend dan frontend terpisah lewat API, jadi klien bisa diganti tanpa menyentuh ledger.
- Komponen sedikit, ringan dioperasikan satu orang.
- Data keuangan tidak dikirim ke penyedia AI (tanpa LLM). Klaim privasi terbatas pada hal ini.

**Negatif dan risiko**
- Dua bahasa (Python dan TypeScript), dua toolchain.
- Logika penting hidup di SQL migrasi. Salah tulis bisa menolak transaksi sah atau membiarkan ledger korup. Mitigasi: `test_invariants.py` pada PostgreSQL asli (T-03, T-09).
- PWA bisa gagal memenuhi NFR-1 di HP Faqih, terutama bila iOS (T-02).
- Single host, single worker, tanpa HA (T-06). Backup memulihkan data, bukan mencegah downtime.
- Tanpa offline capture (T-07). Transaksi bisa terlewat saat jaringan atau host tidak tersedia.
- Migrasi aditif tidak menjamin image lama tetap jalan di skema baru. Contoh: image yang tidak mengisi `finalized_at` ditolak constraint trigger saat commit (T-10). Sebelum rollback aplikasi, jalankan `test_invariants.py` dan satu capture sintetis dengan image lama terhadap skema saat ini. Bila gagal, roll-forward.
- Tanpa framework test frontend. Gate PWA adalah uji manual.
- Risiko jadwal: lihat P-08 di `docs/RISKS.md`.

## Tindak lanjut

- **Sebelum kode (`TK-001`):** Faqih mengonfirmasi asumsi implementasi di atas (A-9, A-10, primitif enkripsi) dan agent coding mengajukan alternatif bila ada. `docs/ARCHITECTURE.md` dan `docs/RISKS.md` diselaraskan sesuai daftar sinkronisasi di `docs/ARCHITECTURE.md`.
- **Gate PWA (`TK-008`):** deploy prototipe form (`web` + `proxy`, tanpa `api`, DB, atau data) di VPS. Ukur dari buka lewat home screen sampai konfirmasi simulasi, di HP Faqih.
  - Target hari 1–2. Catat median, jumlah pengukuran (≥10 disarankan, bukan syarat), dan platform.
  - Median <15 detik: go PWA. Median ≥15 detik: catat hambatan (keyboard, jumlah tap, pemasangan), lalu Faqih memutuskan. Ini go/no-go PWA, bukan keputusan otomatis ke Flutter.
  - Hambatan login dan latensi API tidak tercakup; diukur ulang dengan form sungguhan di `TK-311`.
  - Gate memblokir task UI: `TK-007b`, `TK-109`, `TK-110a`, `TK-110b`, `TK-211`, `TK-212`, `TK-303`, `TK-308`. Backend tidak diblokir.
- **Data riil:** hanya setelah `TK-101`, `TK-102a–c`, dan `TK-103a–b` lulus, dan setelah Faqih menyetujui eksplisit penyimpanan di volume tanpa enkripsi disk (bila belum ada enkripsi). DB sintetis di-reset (volume baru) sebelum itu.
- **Backup:** `ops/backup.sh` sebelum setiap migrasi di host, kecuali DB sintetis.

## Pertanyaan terbuka

- **HP Faqih Android atau iOS?** Menentukan risiko PWA. Tidak memblokir W1 inti setelah rencana `TK-001` disetujui.
- **Kapan tiga ADR kesepakatan panel ditulis di `docs/adr/`?** Di `TK-001b`, setelah gate PWA.
- **Primitif enkripsi payload** (AES-GCM atau Fernet) belum diputuskan. Usulan default: Fernet.
- **Host produksi dan enkripsi disk** (A-9) diputuskan di `TK-103b`. Persetujuan eksplisit Faqih diperlukan sebelum data riil di volume tanpa enkripsi.
- **Frekuensi backup dan `MAX_UPLOAD_BYTES`** belum diputuskan.
- **Auth** (A-1, A-12) disetujui Faqih (2026-12-21). Tidak mengubah pilihan stack.