# ADR 0005 — Flutter sebagai klien tambahan

## Status

- **Diterima** (keputusan Faqih, 2026-12-22): Flutter disetujui sebagai klien **tambahan** Moniq.
- **Belum diimplementasikan.** Implementasi menunggu hasil gate HP (`TK-007a`, `TK-008`). Platform dikonfirmasi Faqih (2026-12-22): Android. Spesifikasi: `docs/MOBILE.md`.
- **ADR 0001 tidak diganti, hanya diperluas.** Stack FastAPI, PostgreSQL, dan Next.js PWA API-first tetap berlaku. ADR ini menambah satu klien di atas kontrak `/api/v1` yang sama.

## Konteks

ADR 0001 menolak "Flutter sejak hari pertama" karena Flutter saat itu dibayangkan **menggantikan** PWA, dan belum ada bukti PWA gagal. ADR 0001 juga mencatat bahwa karena API-first, klien lain dapat memakai kontrak `/api/v1` tanpa menyentuh ledger.

Keputusan ini berbeda: Flutter **ditambahkan**, bukan pengganti. Alasannya bukan hasil gate PWA (gate belum dijalankan), melainkan keinginan Faqih punya klien native di HP. Keputusan ini tidak boleh dibaca sebagai "PWA gagal".

**Terus terang soal manfaat.** Tanpa offline capture (A-8, T-07), V1 belum punya fitur yang **hanya** bisa dibuat native: login, capture, dan saldo sudah ada di PWA. Alasan memilih klien native untuk Android adalah:

- **Penyimpanan sesi di secure storage** (Android Keystore), bukan cookie browser.
- **Peluncuran cepat dari launcher** tanpa bergantung pada perilaku pemasangan PWA dan browser di HP.

Kedua alasan ini belum diukur. Bila gate PWA menunjukkan PWA sudah memenuhi NFR-1 dengan nyaman, nilai tambah Flutter V1 kecil, dan Faqih dapat menunda implementasinya.

Batasan yang tetap berlaku:

- Semua logika ledger ada di backend. Klien tidak menghitung saldo dan tidak menulis posting.
- NFR-4: akses data keuangan memerlukan sesi terautentikasi, HTTPS, tanpa cache data keuangan di klien.
- A-8 / T-07: tanpa offline capture.
- Server dan auth tidak diubah oleh keputusan ini (lihat `docs/MOBILE.md`, bagian Auth).

## Keputusan

1. **Flutter menjadi klien tambahan** untuk HP, di folder terpisah (`mobile/`), memakai kontrak `/api/v1` tanpa endpoint khusus.
2. **PWA tetap didistribusikan** dan tetap acuan NFR-1.
3. **Gate PWA tidak digantikan.** `TK-007a` dan `TK-008` tetap terbuka dan tetap harus dijalankan. Hasil pengukuran Flutter dicatat terpisah dan tidak boleh dipakai untuk menutup gate PWA.
4. **Platform:**
   - **Android-first, terkonfirmasi.** Faqih (2026-12-22): HP utama Android (poco-x6-pro-5g). Pertanyaan terbuka 1 terjawab.
   - **iOS ditunda.** Faqih (2026-12-22) belum punya Mac maupun akun Apple Developer berbayar. iOS tetap memakai PWA sampai keduanya tersedia.
   - **Desktop ditunda.** Tidak ada target konkret; PWA sudah berjalan di browser desktop.
5. **Auth default tanpa perubahan server:** klien memakai sesi cookie yang sudah ada (opsi A di `docs/MOBILE.md`). Bearer token hanya bila uji opsi A gagal, lewat keputusan dan ADR terpisah. CSRF dan cek `Origin` untuk PWA tidak dilonggarkan.
6. **Jadwal:** estimasi Flutter dicatat terpisah dan **belum masuk jadwal MVP** (Jalur B 16,0 hari di `docs/TASKS.md`) tanpa keputusan Faqih.

## Alternatif yang ditolak

**1. Flutter menggantikan PWA.** Ditolak. Belum ada bukti PWA gagal (gate belum dijalankan), dan PWA tetap jalur tanpa toko aplikasi untuk semua platform.

**2. Flutter Web.** Ditolak. Menduplikasi PWA yang sudah ada di `frontend/`: dua klien web untuk fungsi yang sama, dua jalur cache dan service worker yang harus memenuhi NFR-4.

**3. Membungkus PWA (TWA/Capacitor).** Tidak dipilih. Faqih memilih klien Flutter. Opsi ini tetap tersedia bila Flutter dibatalkan.

## Konsekuensi

**Positif**
- Klien native di HP tanpa mengubah backend, auth, atau ledger.
- PWA dan gate-nya tidak terganggu.

**Negatif dan risiko**
- Bahasa dan toolchain ketiga (Dart/Flutter), plus jalur build, signing, dan distribusi APK.
- Dua klien HP yang harus mengikuti kontrak API yang sama. Perubahan `/api/v1` kini berdampak ke dua klien.
- Bagi klien native, header `Origin` dan `SameSite` bukan kontrol keamanan (klien bebas mengirim header apa pun). Perlindungan sesi bergantung pada secure storage, HTTPS wajib, dan aturan pengiriman cookie di `docs/MOBILE.md`.
- Manfaat V1 di atas PWA belum terbukti (lihat Konteks).
- Beban jadwal di luar MVP; harus diputuskan Faqih sebelum masuk jadwal.

## Dokumen yang masih menyebut Flutter di luar cakupan

`README.md` dan `AGENTS.md` diselaraskan bersama ADR ini. Dokumen berikut masih memuat kalimat lama ("Flutter di luar cakupan" / "bukan MVP") dan dibaca bersama ADR ini untuk hal Flutter: `docs/BRD.md`, `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/RISKS.md`, `docs/TASKS.md`, `docs/USER_STORIES.md`, `docs/DECISIONS.md` (bagian Arah). Kalimat "Flutter bukan keputusan otomatis" pada gate PWA tetap benar: hasil gate tidak otomatis memicu atau menggantikan apa pun.
