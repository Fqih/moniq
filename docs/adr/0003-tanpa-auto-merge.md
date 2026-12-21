# ADR 0003 — Tanpa auto-merge

## Status

Diterima (kesepakatan panel, dicatat 2026-12-21). Sumber kebenaran teknis tetap `docs/ARCHITECTURE.md`; jika berbeda, berhenti dan tanya Faqih.

## Keputusan

Moniq tidak menggabungkan atau membuang transaksi secara otomatis berdasarkan kemiripan. Dedup otomatis hanya memakai ID sumber stabil (`UNIQUE(source, source_ref)`) dan hash file untuk menolak impor ulang file identik. Kemiripan nominal, waktu, atau merchant hanya membuat kandidat `needs_review` yang tidak memengaruhi saldo, dan Faqih yang memutuskan. Alasannya: dedup berbasis kemiripan bisa menghilangkan transaksi sah, sedangkan transaksi sah tidak boleh hilang.
