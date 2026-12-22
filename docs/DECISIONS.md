# Keputusan otonom dan log progres

Berkas ini dipakai agent untuk mencatat keputusan yang bisa dibalik, override, dan progres supaya pekerjaan bisa dilanjutkan di sesi baru. `AGENTS.md` tetap menjadi sumber aturan.

## Arah (2026-12-21)

- Open source MIT (`LICENSE`), self-hosted, PWA yang bisa dipasang. Di luar cakupan: native/Flutter, impor CSV/struk, LLM.
- Cakupan kerja: M0–M3 (+ TK-312 `install.sh`, TK-313 dokumen opsi). Estimasi 16,0 hari batas atas; urutan potong TK-304–305 → TK-313 → persempit TK-312.
- Wagent: hanya dokumen opsi (`docs/opsi-pengingat-wagent.md`). Bukan dependensi.

## Override

- **UI dibangun sebelum "go PWA".** Override eksplisit Faqih atas aturan AGENTS.md "task UI menunggu go PWA". Task UI ditandai "belum diverifikasi HP". **Ini bukan go PWA.** Gate TK-008 dan keputusan go/no-go tetap milik Faqih.

## Gate yang sengaja dibiarkan TERBUKA (tidak boleh dipalsukan)

| Gate | Status | Yang dibutuhkan |
|---|---|---|
| TK-007a uji HP (poco-x6-pro-5g, Android) | Terbuka | Faqih menjalankan checklist README "Uji manual TK-007a" |
| TK-008 verifikasi HTTPS + ukur median | Terbuka | Faqih deploy gate dan mengukur |
| TK-103b host produksi, enkripsi disk, S-02 | Terbuka | Keputusan dan persetujuan Faqih |
| TK-311 ukur capture form sungguhan | Terbuka | Faqih mengukur di HP |

**Status MVP: Belum selesai** sampai semua gate di atas lulus. Tidak ada data keuangan riil sebelum TK-101, TK-102a–c, TK-103a–b lulus dan S-02 disetujui.

## Keputusan (bisa dibalik)

| # | Keputusan | Alasan |
|---|---|---|
| D-1 | Git: nama `Fqih` (dari `git config --global user.name`, dibaca saja), email pribadi dari `git config user.email` repo-lokal (tidak ditulis di dokumen), config repo-lokal, tanpa trailer `Co-Authored-By`. | Perintah Faqih + aturan global. Belum push; nama bisa dikoreksi via rebase. |
| D-2 | Pemegang hak cipta LICENSE: "Fqih", tahun 2026. | Nama git. |
| D-3 | Estimasi baru 16,0 hari (14,75 + TK-312 1,0 + TK-313 0,25). | Arah open source. |
| D-5 | Role DB: `moniq_migrator` = `POSTGRES_USER` bootstrap (superuser, hanya untuk migrasi dan tes), `moniq_app` = non-superuser tanpa hak ubah ledger (hak per tabel lewat migrasi). Dibuat `ops/db/init-roles.sh`. | Paling sederhana untuk image postgres resmi; pemisahan hak tetap ditegakkan REVOKE/GRANT. |
| D-6 | Tes jalan di container: `docker compose --profile test run --rm test` (Python 3.12, host laptop punya 3.15). Password DB hex agar aman di URL. | Perintah tes tunggal dan reprodusibel. |
| D-7 | Tanpa `models.py`/ORM: SQL mentah via SQLAlchemy Core + psycopg3; skema hidup di migrasi SQL (`backend/alembic/sql/`). Kolom/tabel hanya dari migrasi. | Trigger/constraint adalah sumber kebenaran; model ORM akan duplikasi (aturan lazy-dev). |
| D-8 | Normalisasi merchant (AT-5): NFKC, casefold, spasi berlebih jadi satu, trim. Satu fungsi di `app/services/merchants.py`. | Deterministik, tanpa fuzzy (ADR 0002/0003). |
| D-9 | Penguncian akun memakai `SELECT ... FOR UPDATE`; role aplikasi diberi `UPDATE (id)` pada `accounts` (kolom identity ALWAYS, tak bisa diubah) agar boleh mengunci tanpa hak ubah akun. Migrasi 0001 diedit (belum ada data/rilis) dan DB sintetis di-reset. | Hak minimum tetap, urutan kunci sesuai ARCHITECTURE. |
| D-10 | Akun beban kategori baru bernama `beban:<nama kategori>`; nama kategori unik tanpa membedakan huruf besar/kecil (409 conflict). `GET /transactions` memakai query `from`/`to` (datetime dengan offset), `limit` default 100. | Nama akun usulan TK-001 belum tertulis; ini default yang bisa dibalik. |
| D-4 | Tag `gate-prototipe` pada commit scaffold agar prototipe form bisa direproduksi setelah TK-007b mengganti stub. | Gate TK-008 memakai prototipe itu. |

## Log progres

Format: tanggal · task · hasil. Centang di TASKS hanya bila tes benar-benar lulus.

- 2026-12-21 · docs: sinkronisasi TK-001 (3588f7e), TK-001 dicentang.
- 2026-12-21 · scaffold gate PWA (b91e60e, tag `gate-prototipe`), TK-002b dicentang; TK-007a TERBUKA.
- 2026-12-21 · LICENSE MIT.
- 2026-12-21 · TK-001b: ADR 0002–0004 ditulis, peta dokumen diperbarui, dicentang.
- 2026-12-21 · TK-002a: backend scaffold, compose db+api+test, /health, config; 11 tes hijau di Postgres asli; dicentang.
- 2026-12-21 · TK-003: ops/backup.sh + restore.sh (gpg simetris), itest_backup.sh hijau; dicentang. Uji restore otomatis penuh (Tes #13) ulang di TK-309b dengan skema nyata.
- 2026-12-21 · TK-004: migrasi 0001 (5 tabel + seed 7 akun + hak minimum), template-DB fixture pytest, service compose `migrate`; 23 tes hijau; dicentang.
- 2026-12-21 · TK-005: sessions (migrasi 0002), login/logout, require_session, format error; 34 tes hijau; dicentang. Catatan: `POST /auth/login` membalas 200 (bukan 201); sesi bukan sumber daya yang dikembalikan.
- 2026-12-21 · TK-006a: LedgerService.create_expense + normalisasi merchant + concurrency; 50 tes hijau; dicentang.
- 2026-12-21 · TK-006b: POST /transactions, GET /accounts (asset), GET /categories; 72 tes hijau; anonim lewat proxy = 401; dicentang. `no-store` sudah ada di middleware (lebih awal dari TK-103a).
- 2026-12-21 · TK-007b (parsial): UI login + capture terhubung API, stub dihapus, tes validator `npm test` + tsc hijau, alur login→capture→accounts diuji via curl lewat proxy. **Belum diverifikasi HP**; item deploy dan DoD HP TERBUKA (manual).
- 2026-12-21 · TK-101: migrasi 0003 (constraint trigger komposisi/sum, guard posting, index), kode error MQ001/MQ003 -> 409 unbalanced_transaction; 86 tes hijau; dicentang. Temuan: dependency yield FastAPI default commit SETELAH respons terkirim; diperbaiki dengan `Depends(get_conn, scope="function")` (alias `auth.Conn`).
- 2026-12-21 · TK-102a: migrasi 0004 (append-only, tanpa DELETE/TRUNCATE transaksi, kolom terkunci, id/created_at/origin immutable, transisi status); 102 tes hijau; dicentang.
- 2026-12-21 · TK-102b: migrasi 0005 (CHECK reversal, UNIQUE reverses_txn_id [setara indeks parsial, NULL tak bentrok], guard BEFORE INSERT, pemeriksaan posting = negasi tepat target); 110 tes hijau; dicentang.
- 2026-12-21 · TK-102c: tes hak role (42501 untuk UPDATE/DELETE/TRUNCATE postings, DELETE/TRUNCATE transactions, DDL); role dibuat `ops/db/init-roles.sh` (bukan .sql, butuh variabel password); 114 tes hijau; dicentang.
- 2026-12-21 · TK-103a: cek Origin non-GET/HEAD (403 forbidden_origin) sebelum auth, no-store di semua respons, log akses metadata saja (`--no-access-log` uvicorn diganti log sendiri), `hide_parameters` SQLAlchemy; 131 tes hijau; dicentang.
- 2026-12-21 · TK-103b (parsial): LoginLimiter di memori + `TRUSTED_PROXY_HEADERS`; 136 tes hijau. Item host produksi/enkripsi disk/Tunnel/reset DB/S-02 TERBUKA (manual Faqih), tidak dicentang.
- 2026-12-21 · TK-104: POST /categories atomik, GET /transactions + filter; 146 tes hijau; dicentang.
- 2026-12-21 · TK-105: opening_balance (asset/SPayLater), GET /accounts memuat liability (utang positif) + liabilities_total, UI hanya menampilkan akun asset; 157 tes hijau; dicentang.
- 2026-12-21 · TK-106: POST /transfers, LedgerService.transfer (kunci urut id, tanpa deadlock); 160 tes hijau; dicentang.
- 2026-12-21 · TK-107: POST /liability-payments (409 bila > utang, AT-12 sementara, dicatat di README), uji konkurensi; 169 tes hijau; dicentang.
- 2026-12-21 · TK-108: migrasi 0006 balance_snapshots, POST snapshots, last_snapshot + snapshot_stale (batas 7 hari tepat = tidak basi, diuji fungsi murni); checked_at masa depan >5 menit ditolak (default saya); 182 tes hijau; dicentang.
- 2026-12-21 · TK-109: halaman /accounts (saldo, kas tersedia, utang, snapshot form, pengingat stale hanya di sini), Gate bersama untuk login; tsc + validator hijau; **belum diverifikasi HP**; dicentang (implementasi).
- 2026-12-21 · TK-110a: form saldo awal + kategori di /accounts (kategori baru muncul di form capture lewat reload); tsc hijau; **belum diverifikasi HP**; dicentang (implementasi).
- 2026-12-21 · TK-110b: form transfer + bayar SPayLater (pesan 409 dari server tampil); build web ok; **belum diverifikasi HP**; dicentang (implementasi). Akhir M1 (kecuali item TERBUKA TK-103b).
- 2026-12-21 · TK-201: LedgerService.reverse + POST /transactions/{id}/reverse (API-only), 4 request serentak = tepat satu sukses; 187 tes hijau; dicentang. Penanganan pasangan review menyusul di M4 (di luar cakupan).
- 2026-12-21 · TK-301: book_balance per checked_at + GET /accounts/{id}/reconciliation (404 bila belum ada snapshot); Tes #9 dan tanda SPayLater; 193 tes hijau; dicentang.
- 2026-12-21 · TK-302: POST /accounts/{id}/adjustments (kunci akun, hitung ulang selisih, no_difference/conflict), alasan disimpan di transactions.note; 205 tes hijau; dicentang.
- 2026-12-21 · TK-303: panel rekonsiliasi per akun di /accounts (selisih, cari transaksi, form sesuaikan dengan alasan+konfirmasi, expected_diff dari selisih terlihat, muat ulang saat 409); tsc + build ok; **belum diverifikasi HP**. Akhir M2.
- 2026-12-21 · TK-304: migrasi 0007 merchant_alias, CategorizationService.by_alias (persis, tanpa fuzzy), API merchants + aliases; 210 tes hijau; dicentang.
- 2026-12-21 · TK-305: capture memakai by_alias (merchant dari alias, kategori default), eksplisit menang, fallback uncategorized; 215 tes hijau; dicentang kecuali butir M4.
- 2026-12-21 · TK-309a (parsial): retensi BACKUP_KEEP, contoh cron, README Operasional; cron TIDAK dipasang (manual Faqih). TK-309b: itest_restore.sh lulus dengan skema penuh + salinan kunci terpisah. TK-309c: prosedur rollback + smoke image lama dijalankan sekali; dicentang.
- 2026-12-21 · TK-310: ops/metrics/usage-days.sql + 6 tes (jendela 7 hari Jakarta); 220 tes hijau; dicentang.
- 2026-12-21 · TK-312: install.sh (install/upgrade/backup/restore), ops/release/docker-compose.yml (image rilis, tanpa build), release.env dikelola skrip, .env tak pernah ditimpa; ops/tests/itest_install.sh lulus di laptop (image lokal, dir sementara, port dinamis). Publikasi image dan uji VPS bersih: manual. Tes ditaruh di ops/tests (bukan backend/tests). TK-313: dokumen opsi Wagent sudah ada; grep wagent di kode kosong; dicentang.
- 2026-12-21 · TK-311 (parsial): suite penuh hijau (220 pytest, 3 node, tsc, 3 itest); README Hasil verifikasi diisi; status MVP **Belum selesai**; butir capture HP/DevTools TERBUKA, TK-311 tidak dicentang penuh.
- 2026-12-21 · revisi dokumen: NFR-5, TK-312, TK-313, estimasi 16,0 hari, DEPLOY, opsi Wagent, README checklist publikasi.

## Hasil pindai publikasi (2026-12-21)

- `gitleaks git`: 0 temuan di 37 commit.
- `gitleaks dir`: 15 temuan, semua di file yang di-ignore dan tidak
  pernah ter-track: `.env` (secret sintetis dev) dan `frontend/.next/`
  (artefak build, false positive `generic-api-key`).
- File env ter-track hanya `.env.example` (placeholder).
- Hostname tailnet dan `agent-vps`: hanya placeholder atau kata pada
  checklist; tidak ada nilai nyata di dokumen maupun riwayat.
- Email pribadi: hanya sebagai metadata author commit, dan sempat
  tertulis di teks D-1 (sudah diganti placeholder; masih ada di
  riwayat commit yang menambahkannya, belum dipush sehingga bisa
  ditulis ulang bila diinginkan).
- Ulangi pindai sebelum push pertama.

## Tahap A: isolasi tes (2026-12-21)

- `itest_restore.sh` dan `itest_install.sh` kini membuat resource unik per run (container, volume, jaringan, image/tag) dan membersihkan hanya miliknya, juga saat gagal atau diinterupsi. Sebelumnya `itest_restore.sh` menulis pengeluaran 1.234 "Uji Restore" ke DB dev, dan `itest_install.sh` menimpa tag `moniq-local/*:itest`.
- DB dev sudah terkena "Uji Restore" 1.234 sebanyak 2 transaksi sebelum perbaikan. Tidak dihapus lewat SQL (ledger append-only); diperlakukan sebagai data sintetis.
- `itest_backup.sh` masih memakai DB Compose dev (membuat lalu menghapus tabel `_bk_probe`, tanpa menyentuh ledger). Belum diisolasi.
- TK-313: dokumen Wagent diverifikasi ulang terhadap kode Wagent (commit `9da9922`). Asumsi "umur snapshot dalam hari" tidak sesuai kode Moniq (hanya flag `snapshot_stale`); dokumen diperbaiki dan satu butir TK-313 dicabut centangnya sampai ditinjau.

## A2: isolasi itest_backup (2026-12-21)

- `itest_backup.sh` kini memakai container Postgres, volume, dan jaringan milik run (nama unik, kredensial sintetis acak), tanpa membaca `.env`/`DATABASE_URL`; pembungkus menolak target bukan milik run. Tidak ada image yang dibuat (tes hanya memakai tabel probe).
- Bukti: snapshot DB dev (saldo per akun, jumlah transaksi/posting, digest `moniq-local/moniq-api:itest` dan `moniq-web:itest`, daftar container/volume/jaringan) identik sebelum dan sesudah satu run normal serta dua run yang diinterupsi (2 dan 5 detik); 0 sisa container/volume/jaringan `itest`. Digest api `sha256:e613de12...`, web `sha256:51b5bcb4...`.
- Saldo dev tak berubah: Livin' -2.469, DANA -18.000, uncategorized 20.469; 4 transaksi. Transaksi "Uji Restore" 1.234 (2 buah) dibiarkan: ledger append-only, tanpa SQL koreksi. Produksi wajib volume baru (langkah eksplisit di TK-103b).
- TK-313: manual = default; cron tetap usulan. Dari kode Wagent (`9da9922`): `due_at` ISO 8601 (tanpa offset = zona waktu pemilik), token bearer TTL 12 jam, token hanya berisi `exp` tanpa scope, jadi tidak ada opsi token berhak sempit. Dokumen menyatakan kredensial admin Wagent harus di luar repo dan izin 600 saja tidak cukup. Semua centang TK-313 dikosongkan.

## Repo kerja (2026-12-21)

- `Fqih/moniq` (sebelumnya `Fqih/moniq-public`, di-rename 2026-12-22) adalah repo kerja untuk semua pengembangan lanjutan.
- Arsip privat `Fqih/moniq-private-archive` (sebelumnya `Fqih/moniq`) hanya menyimpan riwayat pengembangan lama dan tidak diubah lagi. Riwayat itu tidak dipublikasikan.
- Repo publik adalah snapshot satu commit; identitas commit di sini memakai email noreply GitHub.
