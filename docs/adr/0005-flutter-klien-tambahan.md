# ADR 0005 — Flutter sebagai klien tambahan

## Status

- **Diterima** (keputusan Faqih, 2026-12-22): Flutter disetujui sebagai klien **tambahan** Moniq.
- **Belum diimplementasikan.** Implementasi menunggu hasil gate HP (`TK-007a`, `TK-008`) dan konfirmasi platform HP. Spesifikasi: `docs/MOBILE.md`.
- **ADR 0001 tidak diganti, hanya diperluas.** Stack FastAPI, PostgreSQL, dan Next.js PWA API-first tetap berlaku. ADR ini menambah satu klien di atas kontrak `/api/v1` yang sama.

## Konteks

ADR 0001 menolak "Flutter sejak hari pertama" karena Flutter saat itu dibayangkan **menggantikan** PWA, dan belum ada bukti PWA gagal. ADR 0001 juga mencatat bahwa karena API-first, klien lain dapat memakai kontrak `/api/v1` tanpa menyentuh ledger.

Keputusan ini berbeda: Flutter **ditambahkan**, bukan pengganti. Alasannya bukan hasil gate PWA (gate belum dijalankan), melainkan keinginan Faqih punya klien native untuk HP. Karena itu keputusan ini tidak boleh dibaca sebagai "PWA gagal".

Batasan yang tetap berlaku:

- Semua logika ledger ada di backend. Klien tidak menghitung saldo dan tidak menulis posting.
- NFR-4: akses data keuangan memerlukan sesi terautentikasi, HTTPS, tanpa cache data keuangan di klien.
- A-8 / T-07: tanpa offline capture.
- Perubahan server tidak termasuk keputusan ini (lihat `docs/MOBILE.md`, bagian Auth).

## Keputusan

1. **Flutter menjadi klien tambahan** untuk HP, di folder terpisah (`mobile/`), memakai kontrak `/api/v1` tanpa endpoint khusus.
2. **PWA tetap didistribusikan.** PWA tetap klien utama dan acuan NFR-1.
3. **Gate PWA tidak digantikan.** `TK-007a` dan `TK-008` tetap terbuka dan tetap harus dijalankan. Hasil pengukuran Flutter dicatat terpisah dan tidak boleh dipakai untuk menutup gate PWA.
4. **Target bertahap:** Android dulu, iOS bersyarat, desktop belum diputuskan (rincian di `docs/MOBILE.md`).
5. **Auth default tanpa perubahan server:** klien memakai sesi cookie yang sudah ada (opsi A di `docs/MOBILE.md`). Bearer token hanya bila uji opsi A gagal, lewat keputusan terpisah. CSRF dan cek `Origin` untuk PWA tidak dilonggarkan.
6. **Jadwal:** estimasi Flutter dicatat terpisah dan **belum masuk jadwal MVP** (Jalur B 16,0 hari di `docs/TASKS.md`) tanpa keputusan Faqih.

## Alternatif yang ditolak

**1. Flutter menggantikan PWA.** Ditolak. Belum ada bukti PWA gagal (gate belum dijalankan), dan PWA tetap jalur tanpa toko aplikasi untuk semua platform.

**2. Flutter Web.** Ditolak. Menduplikasi PWA yang sudah ada di `frontend/`: dua klien web untuk fungsi yang sama, dua jalur cache dan service worker yang harus memenuhi NFR-4.

**3. Membungkus PWA (TWA/Capacitor).** Tidak dipilih. Faqih memilih klien Flutter. Opsi ini tetap tersedia bila Flutter dibatalkan.

## Konsekuensi

**Positif**
- Klien native untuk HP tanpa mengubah backend atau ledger.
- PWA dan gate-nya tidak terganggu.

**Negatif dan risiko**
- Bahasa dan toolchain ketiga (Dart/Flutter), plus jalur build, signing, dan distribusi APK.
- Dua klien HP yang harus dijaga sesuai kontrak API yang sama. Perubahan kontrak `/api/v1` kini berdampak ke dua klien.
- Klien non-browser tidak dilindungi `SameSite` dan cek `Origin` seperti browser; perlindungannya bergantung pada penyimpanan kredensial di secure storage dan HTTPS wajib (lihat `docs/MOBILE.md`).
- Beban jadwal di luar MVP; harus diputuskan Faqih sebelum masuk jadwal.

## Dokumen yang masih menyebut Flutter di luar cakupan

`README.md` dan `AGENTS.md` diselaraskan bersama ADR ini. Dokumen berikut masih memuat kalimat lama ("Flutter di luar cakupan" / "bukan MVP") dan dibaca dengan ADR ini sebagai pengganti untuk hal Flutter: `docs/BRD.md`, `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/RISKS.md`, `docs/TASKS.md`, `docs/USER_STORIES.md`, `docs/DECISIONS.md` (bagian Arah). Kalimat "Flutter bukan keputusan otomatis" pada gate PWA tetap benar: hasil gate tidak otomatis memicu atau menggantikan apa pun.
