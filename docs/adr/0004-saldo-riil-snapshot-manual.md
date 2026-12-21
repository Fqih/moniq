# ADR 0004 — Saldo riil adalah snapshot manual

## Status

Diterima (kesepakatan panel, dicatat 2026-12-21). Sumber kebenaran teknis tetap `docs/ARCHITECTURE.md`; jika berbeda, berhenti dan tanya Faqih.

## Keputusan

Tanpa API baca resmi untuk akun ritel dan tanpa scraping, saldo riil berasal dari snapshot yang dimasukkan Faqih secara manual (`balance_snapshots`, `real_amount`). Snapshot tidak menyimpan saldo buku dan tidak pernah ditulis ulang; saldo buku dihitung dari ledger dengan `occurred_at <= checked_at`, sehingga reversal ikut mengoreksi perbandingan historis. Selisih ditelusuri atau disesuaikan lewat akun `adjustment` dengan konfirmasi dan alasan, tidak pernah ditutup otomatis.
