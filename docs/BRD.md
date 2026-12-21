# BRD — Moniq MVP

## Pertanyaan terbuka

Penomoran mengikuti `docs/RISKS.md` (1–15).

1. HP Faqih Android atau iOS? Dicatat di gate PWA (`TK-008`).
2. Ekspor CSV apa yang tersedia? Kirim 5 baris disamarkan, header utuh. Ada ID transaksi stabil?
3. Ada sampel struk nyata yang disamarkan?
4. Bagaimana pola `income` (baris kredit atau pemasukan) ditangani?
5. Pembayaran SPayLater melebihi utang: belum diputuskan Faqih. Pengaman sementara `409 conflict` (AT-12) adalah usulan, bukan keputusan.

Jawaban 1–4 tidak memblokir W1 inti setelah Faqih menyetujui rencana (`TK-001`). Syarat impor dan struk berlaku sesuai cakupan.

## Latar belakang dan masalah

Moniq (`moniq.example.com`) adalah personal finance tracker satu pengguna. Pengeluaran tersebar di Livin' by Mandiri, DANA, dan tunai. Tanpa API baca resmi untuk akun ritel, saldo riil dicatat manual. Pencatatan lintas sumber bisa menggandakan transaksi; dedup berbasis kemiripan bisa menghilangkan transaksi sah. SPayLater dicatat sebagai liabilitas, bukan kas.

## Tujuan bisnis dan metrik sukses

| Tujuan | Metrik atau kriteria |
|---|---|
| Catat pengeluaran dengan cepat | Median <15 detik di HP Faqih, dari buka lewat home screen sampai tersimpan, diukur dengan form sungguhan di `TK-311` (NFR-1). |
| Bentuk kebiasaan mencatat | ≥5 hari berbeda dalam jendela 7 hari. Hitung tanggal Asia/Jakarta dari `transactions.created_at` untuk `kind='expense'` dan `origin='manual'` (AT-4). Transfer, saldo awal, penyesuaian, impor, dan reversal tidak dihitung. |
| Pahami selisih saldo | Pantau selisih belum terjelaskan per akun. Kriteria: selisih bisa ditelusuri atau disesuaikan dengan konfirmasi dan alasan (FR-5). |
| Jaga transaksi sah | Impor ulang file identik menambah nol transaksi. Dua baris identik dalam satu CSV tetap dua transaksi. Kandidat `needs_review` tidak memengaruhi saldo (FR-3, FR-4). |

## Pengguna dan stakeholder

**Faqih:** pengguna tunggal, penyedia sampel disamarkan, penguji PWA di HP sendiri, pengambil keputusan cakupan dan platform.

## Ruang lingkup

### Dalam MVP

- **W1 — FR-1, FR-2, FR-5:** quick-capture dengan nominal rupiah bulat positif dan akun wajib. Merchant/catatan, kategori manual, dan `occurred_at` opsional; waktu transaksi default sekarang. Saldo awal dicatat manual, termasuk liabilitas SPayLater. Transfer antarakun aset memakai dua posting berlawanan, bukan belanja. Pembayaran SPayLater mengurangi kas dan utang, bukan belanja kedua. Snapshot saldo riil manual; pengingat hanya di halaman akun jika snapshot belum ada atau berusia >7 hari.
- **W2 (M2) — FR-5, semua jalur:** reversal (API-only) dan rekonsiliasi lengkap. Tampilkan saldo riil terakhir, tanggal cek, saldo buku per `checked_at`, dan selisih. Cari transaksi hilang dulu. Penyesuaian lewat akun `adjustment`, dengan konfirmasi dan alasan; selisih tidak ditutup otomatis.
- **W3 (M3) — FR-6:** kategori deterministik via aturan dan `merchant_alias`. Backup terjadwal, uji restore, query metrik, verifikasi akhir (`TK-311`).
- **M4 (opsional, Should) — FR-3 dan FR-4:** impor satu format CSV jika sampel tersedia dan penanganan `income` sudah diputuskan. Kandidat tampil berdampingan. **Simpan keduanya** mengesahkan kandidat yang belum diposting tanpa mengubah posting lama. **Gabungkan** menautkan semua sumber ke transaksi yang dipertahankan:
  - Dua `confirmed`: Faqih memilih transaksi yang dipertahankan; reversal menetralkan posting duplikat.
  - Satu `confirmed` dan satu `needs_review`: pertahankan yang `confirmed`; tandai kandidat `rejected`, tanpa reversal.
  - Dua `needs_review`: Faqih memilih satu untuk dikonfirmasi dan diposting; tandai yang lain `rejected`.
  Syarat M4: sampel CSV disamarkan, keputusan `income`, dan persetujuan Faqih atas perpanjangan jadwal (pilihan b, AT-13). M4 tidak boleh mengorbankan Must.
- **M4 opsi (c), Could — FR-7:** unggah manual dan parsing deterministik satu template struk. Syarat: Faqih memilih (c), sampel struk nyata yang disamarkan tersedia, dan M4 CSV/review selesai. Selain itu dicoret atau ditunda.
- W1–W3 berarti urutan pengerjaan, bukan batas minggu kalender (W1 selesai pada hari 10,5).

### Di luar MVP

Flutter, offline capture, OVO/GoPay, impor SPayLater, importer generik, parsing PDF generik. Scraping, accessibility service, akses atau sinkronisasi Gmail/IMAP. LLM, agen cashflow/recurring, auto-merge berbasis kemiripan. UI reversal manual dan UI pengelolaan alias merchant; keduanya API-only.

## Asumsi dan keputusan

- Saldo riil berasal dari snapshot manual Faqih. Kas tersedia hanya mencakup aset likuid.
- Gate PWA (`TK-008`) mengukur prototipe form tanpa login, API, DB, atau penyimpanan data (AT-11). Target hari 1–2. Ukur dari buka lewat home screen sampai konfirmasi simulasi. ≥10 pengukuran disarankan, bukan syarat; catat median, jumlah, dan platform. Median <15 detik: go PWA. Median ≥15 detik: sajikan hambatan terukur (keyboard, jumlah tap, pemasangan); keputusan ada di Faqih, Flutter bukan pilihan otomatis. Hambatan login dan latensi API tidak tercakup; diukur ulang dengan form sungguhan di `TK-311` (median <15 detik).
- Target tiga minggu, lima hari kerja per minggu (15 hari). Estimasi adalah batas atas tanpa buffer: (a) M0–M3 16,0 hari (termasuk `install.sh` TK-312 dan dokumen opsi TK-313); (b) + M4 CSV/review 21,5 hari; (c) + struk 22,75 hari. Keputusan Faqih: (a). Bila jadwal meleset, potong `TK-304`–`TK-305` lebih dulu, lalu `TK-313`, lalu persempit `TK-312`; pertahankan rekonsiliasi dan uji restore. Perubahan cakupan atau jadwal memerlukan keputusan Faqih.

## Batasan dan aturan

- **NFR-1:** stack API-first: FastAPI, PostgreSQL, Next.js PWA.
- **NFR-2:** ledger double-entry; jumlah posting per transaksi harus nol. Posting bersifat append-only; koreksi lewat reversal. `needs_review` dan `rejected` tidak memiliki posting. Snapshot tidak menyimpan saldo buku dan tidak ditulis ulang; saldo buku dihitung dari ledger dengan `occurred_at <= checked_at`.
- **Dedup:** tidak ada transaksi sah yang hilang karena dedup. Hash file hanya menolak impor ulang file identik. Dedup transaksi otomatis hanya memakai ID sumber stabil dalam namespace format dan akun: `UNIQUE(source, source_ref)` jika `source_ref` ada. Nomor kemunculan membedakan baris identik dalam satu CSV, bukan identitas lintas impor. Kemiripan hanya memicu review.
- **NFR-3:** uang `BIGINT` rupiah, tanpa float. Timestamp `timestamptz`, ditampilkan dalam Asia/Jakarta.
- **Distribusi:** open source (MIT), self-hosted, PWA yang bisa dipasang. Native/Flutter, impor CSV/struk, dan LLM di luar cakupan.
- **NFR-5:** pengguna lain bisa memasang Moniq lewat `install.sh` di Ubuntu/Debian dengan Docker Compose (idempoten, tanpa build di host, tanpa mencetak secret).
- **NFR-4:** akses data keuangan melalui PWA dan API memerlukan sesi terautentikasi. Secret lewat environment, di luar repo. Payload mentah dan backup terenkripsi; payload mentah tidak masuk log.
- **Data riil:** hanya boleh dicatat setelah `TK-101`, `TK-102a–c`, dan `TK-103a–b` lulus, dan persetujuan S-02 tercatat.