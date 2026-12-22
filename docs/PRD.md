# PRD — Moniq MVP

## Pertanyaan terbuka

Penomoran mengikuti `docs/RISKS.md` (1–15).

1. HP Faqih Android atau iOS? Dijawab Faqih (2026-12-22): Android, HP utama poco-x6-pro-5g. Belum punya Mac maupun akun Apple Developer.
2. Ekspor CSV apa yang tersedia? Kirim 5 baris disamarkan, header utuh. Ada ID transaksi stabil?
3. Ada sampel struk nyata yang disamarkan?
4. Bagaimana pola `income` (baris kredit atau pemasukan) ditangani?
5. Pembayaran SPayLater melebihi utang: belum diputuskan Faqih. Pengaman sementara `409 conflict` (AT-12) adalah usulan, bukan keputusan.

Jawaban 1–4 tidak memblokir W1 inti setelah rencana `TK-001` disetujui. Mekanisme autentikasi (A-1, A-12) disetujui Faqih; sesi terautentikasi wajib. Asumsi teknis mengacu ke `docs/ARCHITECTURE.md` dan `docs/TASKS.md`.

## Persona dan tujuan

**Faqih:** pengguna tunggal, penyedia sampel, penguji PWA di HP sendiri, pengambil keputusan cakupan dan platform. Moniq (`moniq.example.com`) membantu Faqih mencatat pengeluaran lintas akun, meninjau duplikat tanpa kehilangan transaksi sah, dan membandingkan saldo buku dengan saldo riil.

**Metrik:**
- Median capture **<15 detik**, dari buka lewat home screen sampai tersimpan.
- Capture pengeluaran manual pada **≥5 hari berbeda dalam jendela 7 hari**. Hitung tanggal Asia/Jakarta dari `transactions.created_at` untuk `kind='expense'` dan `origin='manual'` (AT-4, `docs/TASKS.md`). Impor, transfer, saldo awal, penyesuaian, dan reversal tidak dihitung. Capture manual tetap dihitung setelah **Gabungkan**, termasuk jika dibalik.
- Pantau selisih belum terjelaskan per akun. Selisih harus bisa ditelusuri atau disesuaikan dengan konfirmasi dan alasan.

## Prioritas MVP — MoSCoW

| Prioritas | Fitur |
|---|---|
| Must | Quick-capture, akun awal, saldo awal, transfer, liabilitas dan pembayaran SPayLater, snapshot manual, pengingat, rekonsiliasi (FR-1, FR-2, FR-5). |
| Should | Impor satu format CSV dan antrean review (FR-3, FR-4); kategori deterministik berbasis aturan dan `merchant_alias` (FR-6). |
| Could | Unggah manual dan parsing deterministik satu template struk (FR-7). |
| Won’t | Lihat **Di luar cakupan**. |

**Roadmap (urutan pengerjaan, bukan batas minggu kalender):**
- **W1 (M0+M1):** quick-capture, akun awal, saldo awal, transfer, SPayLater, snapshot manual, pengingat.
- **W2 (M2), semua jalur:** reversal dan rekonsiliasi lengkap (Must).
- **W3 (M3):** kategori deterministik (FR-6), backup terjadwal, uji restore, query metrik, verifikasi akhir.
- **M4 (opsional, Should; perpanjangan jadwal disetujui Faqih, AT-13):** impor CSV dan antrean review (FR-3, FR-4) bila sampel tersedia dan penanganan `income` sudah diputuskan (Jalur A). Tanpa salah satunya, Jalur B: hanya M0–M3.
- **Struk (opsi c, Could):** hanya jika Faqih memilih (c), sampel nyata yang disamarkan tersedia, dan M4 selesai, termasuk importer dan antrean review.

## Alur utama

1. **Capture:** buka PWA dari home screen. Isi nominal dan akun. Tambahkan merchant/catatan atau kategori bila perlu, lalu simpan.
2. **Saldo awal dan transfer:** catat saldo awal akun secara manual. Untuk transfer, pilih dua akun aset berbeda dan isi nominal. Transfer tidak dihitung sebagai belanja.
3. **Pembayaran SPayLater:** pilih akun kas dan catat pembayaran. Kas dan utang turun, tanpa belanja kedua.
4. **Impor dan review:** unggah CSV. File identik ditolak. Bandingkan kandidat berdampingan, lalu pilih **Gabungkan** atau **Simpan keduanya**. Kandidat `needs_review` tidak memengaruhi saldo.
5. **Rekonsiliasi:** catat saldo riil di halaman akun. Bandingkan dengan saldo buku pada waktu cek. Cari transaksi hilang dahulu. Jika perlu penyesuaian, isi alasan dan konfirmasi.

## Kebutuhan fungsional

- **FR-1 — Capture dan akun.** Akun aset awal: Livin' by Mandiri, DANA, tunai. Nominal rupiah bulat positif dan akun wajib. Merchant/catatan, kategori, dan `occurred_at` opsional; waktu default sekarang. Sejak W1, Faqih bisa membuat dan memilih kategori manual (`GET/POST /categories`). Jika kategori kosong dan FR-6 tidak menentukan kategori, gunakan `uncategorized`. Tolak nominal tidak valid tanpa membuat transaksi atau posting. Capture valid menjadi `confirmed`: debit akun beban, kredit akun aset. Saldo awal memakai dua posting berlawanan pada akun terkait dan `opening_balance`, bukan perubahan saldo langsung. Transfer antara dua akun aset berbeda memakai dua posting berlawanan, bukan belanja.
- **FR-2 — SPayLater.** Catat saldo awal manual sebagai liabilitas dengan akun lawan `opening_balance`. Tampilkan utang terpisah dari kas tersedia, yaitu jumlah saldo aset likuid. Pembayaran dari akun kas mengurangi kas dan utang, bukan belanja kedua.
- **FR-3 — Impor dan dedup.** Terima satu format CSV teruji. Jangan klasifikasikan baris non-debit sebagai pengeluaran. Hash file hanya menolak impor ulang file identik: nol transaksi baru. Dedup transaksi otomatis hanya memakai ID sumber stabil: `UNIQUE(source, source_ref)` jika `source_ref` ada, dalam namespace format dan akun. Nomor kemunculan membedakan baris identik dalam satu CSV, bukan identitas lintas impor; dua baris identik tetap dua transaksi. Untuk baris yang tidak dilewati karena ID stabil, fingerprint lunak lintas batch membandingkan akun, nominal, tanggal ±1 hari, dan merchant ternormalisasi. Kecocokan, termasuk pada ekspor tumpang tindih, hanya memicu `needs_review`, tanpa auto-merge. Baris valid tanpa kecocokan menjadi `confirmed` dengan posting seimbang. Tidak ada transaksi sah yang hilang karena dedup.
- **FR-4 — Review.** Tampilkan satu pasangan per kecocokan, berdampingan. **Simpan keduanya:** ubah setiap kandidat `needs_review` menjadi `confirmed` dan buat posting seimbang; posting lama tetap utuh. **Gabungkan:** tautkan semua sumber melalui `transaction_sources` ke transaksi yang dipertahankan:
  - **Dua `confirmed`:** Faqih memilih yang dipertahankan. Duplikat tetap `confirmed`; reversal menetralkan dampaknya tanpa mengubah posting lama.
  - **Satu `confirmed`, satu `needs_review`:** pertahankan yang `confirmed`. Kandidat menjadi `rejected`, tanpa posting atau reversal.
  - **Dua `needs_review`:** Faqih memilih satu untuk dikonfirmasi dan diposting. Kandidat lain menjadi `rejected`, tanpa posting.
- **FR-5 — Snapshot dan rekonsiliasi.** Catat snapshot manual (`real_amount`, `checked_at`) hanya untuk akun aset dan liabilitas; tolak akun ekuitas dan beban. Untuk SPayLater, `real_amount` menyatakan jumlah utang, bukan nilai negatif. Tampilkan saldo riil terakhir, tanggal cek, saldo buku per `checked_at` dengan konvensi tanda yang sama, dan selisih (`real_amount` dikurangi saldo buku). Hitung saldo buku dari ledger dengan `occurred_at <= checked_at`; jangan simpan saldo buku di snapshot. Tampilkan pengingat hanya di halaman akun jika snapshot belum ada atau berusia >7 hari. Jangan tutup selisih otomatis. Telusuri transaksi hilang dahulu; penyesuaian memerlukan konfirmasi dan alasan. Buat dua posting berlawanan pada akun terkait dan `adjustment`, dengan `occurred_at = checked_at`. Untuk selisih positif, debit akun aset atau kredit akun liabilitas; untuk selisih negatif, balik arahnya. Jangan ubah saldo langsung.
- **FR-6 — Kategori.** Gunakan aturan deterministik dan `merchant_alias`. Jangan timpa kategori eksplisit. Jika tidak ada aturan yang cocok, jangan menebak; kategori bisa diisi manual, dengan default `uncategorized`.
- **FR-7 — Struk.** Unggah manual dan parse satu template secara deterministik hanya jika Faqih memilih opsi (c), sampel nyata yang disamarkan tersedia, dan M4 selesai, termasuk importer CSV dan antrean review. Ikuti aturan dedup dan review FR-3 dan FR-4. Jika struk tidak cocok atau gagal diparsing, tampilkan pesan gagal tanpa membuat transaksi atau posting. Capture manual tetap tersedia.

## Kebutuhan non-fungsional

- **NFR-1 — Kinerja dan platform.** Stack API-first: FastAPI, PostgreSQL, Next.js PWA. Target akhir: median capture <15 detik di HP Faqih dengan form sungguhan, termasuk login dan latensi API (diukur di `TK-311`). Gate PWA (`TK-008`, target hari 1–2) mengukur prototipe tanpa login, API, DB, atau penyimpanan data, dari buka lewat home screen sampai konfirmasi simulasi (AT-11). Median <15 detik: go PWA. Median ≥15 detik: sajikan hambatan terukur (keyboard, jumlah tap, pemasangan); keputusan ada di Faqih. Flutter bukan keputusan otomatis.
- **NFR-2 — Integritas ledger.** Database menegakkan double-entry: transaksi `confirmed` punya sedikitnya dua posting dengan jumlah nol; `needs_review` dan `rejected` tidak punya posting dan tidak memengaruhi saldo. `postings` append-only: tolak `UPDATE`/`DELETE` dan penambahan posting setelah finalisasi. Koreksi lewat reversal: `occurred_at` mengikuti transaksi asal, `recorded_at` mencatat waktu koreksi. Hitung ulang saldo buku historis tanpa menulis ulang snapshot. Verifikasi invarian dengan pytest pada PostgreSQL asli.
- **NFR-3 — Representasi data.** Uang `BIGINT` rupiah, tanpa float. Timestamp `timestamptz`, tampil Asia/Jakarta.
- **NFR-4 — Keamanan data.** Akses data keuangan lewat PWA dan API memerlukan sesi Faqih yang terautentikasi. Gunakan HTTPS; jangan cache data keuangan di PWA. Secret lewat environment, di luar repo. Payload mentah dan backup terenkripsi; payload mentah serta nominal tidak masuk log. Uji restore sebelum akhir W3. Jangan gunakan data keuangan riil sebelum pengujian invarian ledger dan penguatan keamanan lulus.
- **NFR-5 — Instalasi self-hosted.** Moniq dilisensikan MIT dan dipasang lewat `install.sh` (Ubuntu/Debian + Docker Compose): idempoten, tidak menimpa `.env` atau volume, tidak mencetak secret, secret dibuat di mesin target, memakai image rilis bertag tetap tanpa build di host, bind `127.0.0.1`. HTTPS lewat reverse proxy pengguna; skrip tidak mengurus domain atau sertifikat. Upgrade, backup, dan restore adalah subperintah eksplisit.

## Di luar cakupan

- Flutter, offline capture, OVO/GoPay, impor SPayLater, importer generik, parsing PDF generik.
- Scraping, accessibility service, akses atau sinkronisasi inbox Gmail/IMAP.
- LLM, agen cashflow/recurring, auto-merge berbasis kemiripan.
- UI reversal manual dan UI pengelolaan alias merchant; keduanya API-only.
- Aplikasi native, impor CSV/struk di luar M4 opsional, dan LLM untuk distribusi open source ini.
- Integrasi Wagent: hanya opsi dokumen (TK-313), bukan dependensi.