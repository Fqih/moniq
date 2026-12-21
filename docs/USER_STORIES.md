# User Stories — Moniq MVP

## Pertanyaan terbuka

Penomoran mengikuti `docs/RISKS.md` (1–15).

1. HP Faqih Android atau iOS?
2. Ekspor CSV apa yang tersedia? Kirim 5 baris disamarkan, header utuh. Ada ID transaksi stabil?
3. Ada sampel struk nyata yang disamarkan?
4. Bagaimana pola `income` (baris kredit atau pemasukan) ditangani?
5. Pembayaran SPayLater melebihi utang tercatat: belum diputuskan Faqih. Pengaman sementara `409 conflict` (AT-12) adalah usulan, bukan keputusan.

Pertanyaan 1–4 tidak memblokir W1 inti setelah rencana `TK-001` disetujui. Mekanisme autentikasi (A-1, A-12) disetujui Faqih; sesi terautentikasi wajib.

## W1 — Capture, akun, snapshot · Must

### Quick-capture — FR-1, NFR-1

Sebagai Faqih, saya ingin mencatat pengeluaran dari home screen HP, supaya pengeluaran harian tercatat cepat.

- **Given** form capture terbuka, **When** saya menyimpan nominal rupiah bulat positif dan memilih Livin' by Mandiri, DANA, atau tunai, **Then** transaksi menjadi `confirmed`: debit akun beban, kredit akun aset pilihan. Merchant/catatan, kategori, dan `occurred_at` opsional; waktu transaksi default sekarang. Tanpa kategori manual atau hasil FR-6, gunakan `uncategorized`.
- **Given** nominal kosong, bukan bilangan bulat, nol, atau negatif, atau akun belum dipilih, **When** saya mencoba menyimpan, **Then** tampil pesan validasi; tidak ada transaksi atau posting baru.
- **Given** kategori manual tersedia sejak W1, **When** saya membuat kategori dan memilihnya saat capture, **Then** pengeluaran diposting ke akun beban kategori tersebut (`GET/POST /categories`).
- **Given** prototipe form tanpa login, API, DB, atau penyimpanan data terpasang di home screen HP Faqih (gate PWA, `TK-008`), **When** durasi diukur dari buka lewat home screen sampai konfirmasi simulasi, **Then** catat median, jumlah pengukuran, dan platform. Median <15 detik: go PWA. Jika ≥15 detik, sajikan hambatan terukur (keyboard, jumlah tap, pemasangan); keputusan ada di Faqih. Flutter bukan keputusan otomatis.
- **Given** form sungguhan terhubung API (`TK-311`), **When** durasi diukur dari buka lewat home screen sampai tersimpan, termasuk login dan latensi API, **Then** median <15 detik memenuhi NFR-1.

Target gate hari 1–2. ≥10 pengukuran disarankan, bukan syarat.

### Saldo awal dan transfer — FR-1, NFR-2

Sebagai Faqih, saya ingin mencatat saldo awal dan transfer, supaya saldo tercatat tanpa menghitung perpindahan dana sebagai belanja.

- **Given** akun aset, **When** saya mencatat saldo awal dengan nominal rupiah bulat positif, **Then** ledger membuat dua posting berlawanan pada akun tersebut dan `opening_balance`, tanpa mengubah saldo langsung.
- **Given** akun bukan aset maupun SPayLater, atau nominal saldo awal kosong, bukan bilangan bulat, nol, atau negatif, **When** saya mencoba menyimpan, **Then** permintaan ditolak dengan pesan validasi; tidak ada transaksi atau posting baru.
- **Given** dua akun aset berbeda, **When** saya mencatat transfer, **Then** ledger mendebit akun tujuan dan mengkredit akun asal dengan nominal sama. Total kas tersedia tidak berubah; tidak ada belanja.
- **Given** akun asal dan tujuan sama atau salah satunya bukan aset, **When** saya mengirim transfer, **Then** transfer ditolak tanpa posting.

### SPayLater — FR-2

Sebagai Faqih, saya ingin mencatat utang dan pembayaran SPayLater, supaya utang terpisah dari kas dan pembayaran tidak dihitung sebagai belanja kedua.

- **Given** akun SPayLater, **When** saya mencatat saldo awal manual dengan nominal rupiah bulat positif, **Then** ledger mendebit `opening_balance` dan mengkredit akun liabilitas SPayLater. Utang tampil terpisah; kas tersedia hanya menjumlahkan aset likuid.
- **Given** utang SPayLater, **When** saya mencatat pembayaran dari akun aset dengan nominal rupiah bulat positif yang tidak melebihi utang tercatat, **Then** kas dan utang turun tanpa posting ke akun beban.
- **Given** nominal pembayaran melebihi utang tercatat, **When** saya mencoba menyimpan, **Then** (usulan pengaman sementara, AT-12; bukan keputusan Faqih) permintaan ditolak `409 conflict` tanpa transaksi atau posting.
- **Given** sumber pembayaran bukan akun aset atau nominal kosong, bukan bilangan bulat, nol, atau negatif, **When** saya mencoba menyimpan pembayaran, **Then** permintaan ditolak dengan pesan validasi; tidak ada transaksi atau posting baru.

### Snapshot manual dan pengingat — FR-5

Sebagai Faqih, saya ingin mencatat saldo riil dan melihat pengingat di halaman akun, supaya saldo terpantau tanpa mengganggu capture.

- **Given** akun aset atau liabilitas, **When** saya mencatat saldo riil, **Then** snapshot menyimpan `real_amount` dan `checked_at`, tanpa saldo buku. Untuk SPayLater, masukkan jumlah utang, bukan nilai negatif. Snapshot akun ekuitas atau beban ditolak.
- **Given** snapshot belum ada atau berusia >7 hari, **When** saya membuka halaman akun, **Then** pengingat tampil di halaman akun, bukan di form capture. Pada usia tepat 7 hari, pengingat belum tampil.

## M4 (opsional) — impor dan review · Should

M4 CSV/review hanya dikerjakan bila sampel CSV dan keputusan penanganan `income` ada, dan Faqih menyetujui perpanjangan jadwal (pilihan b, AT-13). Tanpa salah satunya (Jalur B), impor dan review ditunda; rekonsiliasi tetap dikerjakan di W2 (M2).

### Impor CSV dan dedup — FR-3

Sebagai Faqih, saya ingin mengimpor mutasi dari satu format CSV teruji, supaya pencatatan lebih cepat tanpa kehilangan transaksi sah.

- **Given** CSV dalam format yang didukung, **When** saya mengimpornya, **Then** baris valid yang tidak dilewati karena ID stabil dan tidak memicu review menjadi `confirmed` dengan posting seimbang. Baris non-debit mengikuti keputusan `income`, bukan diklasifikasikan sebagai pengeluaran.
- **Given** CSV memuat baris non-debit yang belum didukung, **When** saya mengunggah file, **Then** impor ditolak dengan pesan yang menunjukkan baris tidak didukung; tidak ada transaksi atau posting baru. Baris tidak dilewati diam-diam.
- **Given** format CSV tidak cocok atau parsing gagal, **When** saya mengunggah file, **Then** tampil pesan gagal; tidak ada transaksi baru.
- **Given** file sudah diimpor, **When** saya mengunggah ulang file identik, **Then** hash file menolak impor ulang; nol transaksi baru.
- **Given** ID sumber terbukti stabil, **When** pasangan `(source, source_ref)` sudah tercatat, **Then** baris dilewati tanpa transaksi baru. `source` mencakup format dan akun; ID yang sama di namespace berbeda tidak dianggap duplikat.
- **Given** dua baris identik dalam satu CSV tanpa konflik ID stabil, **When** saya mengimpor file, **Then** keduanya tetap dua transaksi. Nomor kemunculan hanya membedakan baris dalam file, bukan identitas lintas impor.
- **Given** baris tidak dilewati karena ID stabil, **When** fingerprint menemukan kecocokan di luar batch berdasarkan akun, nominal, tanggal ±1 hari, dan merchant ternormalisasi, **Then** transaksi baru masuk `needs_review`, tanpa posting atau auto-merge. Aturan ini juga berlaku untuk ekspor tumpang tindih.

### Antrean review — FR-4, NFR-2

Sebagai Faqih, saya ingin membandingkan kandidat duplikat dan menentukan hasilnya, supaya transaksi sah tetap tercatat tanpa menghitung transaksi yang sama dua kali.

- **Given** fingerprint menemukan satu atau lebih kecocokan, **When** saya membuka antrean, **Then** ada satu pasangan per kecocokan. Kedua sisi tampil berdampingan dengan aksi **Gabungkan** dan **Simpan keduanya**. Kandidat `needs_review` tidak memengaruhi saldo.
- **Given** pasangan terbuka, **When** saya memilih **Simpan keduanya**, **Then** setiap kandidat `needs_review` menjadi `confirmed` dengan posting seimbang sesuai jenis transaksi. Pasangan menjadi `kept_both`; posting lama tetap utuh. Jika keduanya sudah `confirmed`, tidak ada posting baru.
- **Given** keduanya `confirmed`, **When** saya memilih **Gabungkan** dan menentukan transaksi yang dipertahankan, **Then** semua sumber ditautkan ke transaksi tersebut melalui `transaction_sources`. Duplikat tetap `confirmed`; reversal menetralkan dampaknya tanpa mengubah posting lama.
- **Given** satu `confirmed` dan satu `needs_review`, **When** saya memilih **Gabungkan**, **Then** transaksi `confirmed` dipertahankan dan menerima tautan semua sumber. Kandidat menjadi `rejected`, tanpa posting atau reversal.
- **Given** keduanya `needs_review`, **When** saya memilih **Gabungkan** dan menentukan transaksi yang dipertahankan, **Then** semua sumber ditautkan ke transaksi pilihan. Hanya transaksi itu menjadi `confirmed` dan mendapat posting; kandidat lain menjadi `rejected` tanpa posting.
- **Given** `kept_txn_id` bukan anggota pasangan, **When** permintaan **Gabungkan** dikirim, **Then** tolak dengan `422 validation_error`. Jika ID anggota pasangan tetapi tidak sah menurut status terkini, tolak dengan `409 conflict`. Tidak ada perubahan pada transaksi, posting, atau tautan sumber.
- **Given** pasangan sudah diselesaikan atau tidak lagi relevan, **When** saya mengirim ulang aksi review, **Then** aksi ditolak dengan `409 conflict`; tidak ada posting atau reversal tambahan.

## W2 (M2) — Rekonsiliasi · Must (semua jalur)

### Rekonsiliasi dan penyesuaian — FR-5, NFR-2

Sebagai Faqih, saya ingin membandingkan saldo riil dengan saldo buku pada waktu cek, supaya selisih per akun bisa ditelusuri atau disesuaikan secara eksplisit.

- **Given** akun memiliki snapshot, **When** saya membuka rekonsiliasi, **Then** tampil saldo riil terakhir, tanggal cek, saldo buku dari transaksi `confirmed` dengan `occurred_at <= checked_at`, dan selisih `real_amount − saldo buku`. Saldo buku SPayLater ditampilkan sebagai jumlah utang.
- **Given** ada selisih, **When** saya menelusuri daftar transaksi akun untuk mencari transaksi yang belum tercatat, **Then** sistem tidak menutup selisih otomatis. Tanpa alasan atau konfirmasi, tidak ada posting penyesuaian.
- **Given** selisih masih ada dan belum berubah sejak ditampilkan, **When** saya mengisi alasan dan mengonfirmasi penyesuaian, **Then** ledger membuat dua posting berlawanan pada akun terkait dan `adjustment`, dengan `occurred_at = checked_at`. Selisih positif mendebit aset atau mengkredit liabilitas; selisih negatif membalik arah. Saldo tidak diubah langsung.
- **Given** selisih sudah nol atau berubah sejak ditampilkan, **When** saya mengonfirmasi penyesuaian, **Then** permintaan ditolak tanpa posting baru.
- **Given** transaksi `confirmed` yang belum dibalik dan bukan reversal, **When** transaksi dikoreksi melalui reversal, **Then** posting baru menegasikan posting asal. `occurred_at` mengikuti transaksi asal; `recorded_at` mencatat waktu koreksi. Saldo buku per `checked_at` dihitung ulang tanpa mengubah snapshot atau posting asal. Koreksi manual tersedia lewat API, tanpa UI khusus.
- **Given** transaksi sudah dibalik atau merupakan reversal, **When** reversal diminta lewat API, **Then** tolak dengan `409 conflict`; tidak ada transaksi atau posting baru.

## W3 (M3) — Kategori · struk = M4 opsi (c)

### Kategori berbasis aturan — FR-6 · Should

Sebagai Faqih, saya ingin kategori ditentukan otomatis dari alias merchant yang dikenal, supaya pengeluaran sejenis dikategorikan konsisten tanpa menambah field wajib.

- **Given** kategori belum dipilih dan label ternormalisasi cocok dengan `merchant_alias` untuk merchant yang punya kategori default, **When** transaksi dikonfirmasi, **Then** aturan menentukan kategori tersebut secara deterministik sebelum posting, tanpa LLM.
- **Given** kategori dipilih secara eksplisit, **When** transaksi dikategorikan, **Then** pilihan manual tidak ditimpa.
- **Given** tidak ada alias yang cocok atau merchant tidak punya kategori default, **When** transaksi dikategorikan, **Then** sistem tidak menebak; gunakan kategori manual jika diisi, atau `uncategorized`. Pengelolaan alias tersedia lewat API, tanpa UI khusus.

### Unggah struk — FR-7, FR-3, FR-4 · Could

Sebagai Faqih, saya ingin mengunggah struk terpilih, supaya pengeluaran bisa dicatat tanpa memberikan akses inbox.

- **Given** Faqih memilih opsi (c), sampel struk nyata yang disamarkan tersedia, dan M4 selesai, termasuk importer CSV dan antrean review, **When** saya mengunggah struk yang cocok dengan satu template teruji, **Then** parser bekerja deterministik tanpa LLM atau akses inbox. Aturan FR-3 dan FR-4 berlaku: file identik ditolak, konflik ID stabil dilewati, kecocokan fingerprint masuk `needs_review` tanpa posting, dan transaksi valid tanpa kecocokan menjadi `confirmed` dengan posting seimbang.
- **Given** struk tidak cocok dengan template atau gagal diparsing, **When** saya mengunggahnya, **Then** tampil pesan gagal tanpa transaksi atau posting baru. Capture manual tetap tersedia.

Tanpa pilihan (c), tanpa sampel, atau tanpa M4 selesai, parser tidak dikerjakan.

## Kriteria lintas fitur

- **FR-1–FR-5, FR-7 · NFR-2:** **Given** transaksi `confirmed` dengan <2 posting atau jumlah posting bukan nol, atau transaksi `needs_review`/`rejected` dengan posting, **When** perubahan dicatat, **Then** constraint database menolaknya. Database juga menolak perubahan atau penghapusan posting yang sudah tercatat serta penambahan posting ke transaksi final. Verifikasi dengan pytest pada PostgreSQL asli.
- **FR-1–FR-7 · NFR-3:** Simpan uang sebagai `BIGINT` rupiah tanpa float. Simpan waktu sebagai `timestamptz`; tampilkan dalam Asia/Jakarta.
- **FR-1–FR-7 · NFR-4:** Tolak akses data keuangan lewat PWA atau API tanpa sesi Faqih yang terautentikasi, termasuk sesi yang sudah dicabut saat logout. Gunakan HTTPS. Jangan cache data keuangan di PWA. Secret lewat environment, di luar repo. Payload mentah dan backup terenkripsi; payload mentah serta nominal tidak masuk log. Uji restore sebelum akhir W3.
- **FR-1–FR-7 · NFR-2, NFR-4:** Gunakan hanya data sintetis sampai `TK-101`, `TK-102a–c`, dan `TK-103a–b` lulus. Jangan catat data keuangan riil sebelum itu.

## Metrik MVP

- **Capture:** median <15 detik di HP Faqih, dari buka lewat home screen sampai tersimpan (FR-1, NFR-1).
- **Pemakaian:** ≥5 hari berbeda dalam jendela 7 hari. Hitung tanggal Asia/Jakarta dari `transactions.created_at` untuk `kind='expense'` dan `origin='manual'` (FR-1, AT-4). Capture manual tetap dihitung setelah **Gabungkan**, termasuk jika dibalik. Impor, transfer, saldo awal, penyesuaian, dan reversal tidak dihitung.
- **Rekonsiliasi:** pantau selisih belum terjelaskan per akun (FR-5).