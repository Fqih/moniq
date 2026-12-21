# ADR 0002 — Tanpa LLM di MVP

## Status

Diterima (kesepakatan panel, dicatat 2026-12-21). Sumber kebenaran teknis tetap `docs/ARCHITECTURE.md`; jika berbeda, berhenti dan tanya Faqih.

## Keputusan

Moniq tidak memakai LLM di MVP: tidak untuk kategorisasi, parsing, deteksi duplikat, maupun ringkasan. Kategori memakai aturan deterministik dan `merchant_alias` (FR-6); parsing hanya deterministik per format yang sampelnya ada. Alasannya: data keuangan tidak boleh keluar ke layanan pihak ketiga, hasil harus bisa diuji dan diulang, dan kesalahan tebakan akan merusak ledger yang append-only. Perubahan keputusan ini memerlukan ADR baru yang menggantikan, bukan penambahan diam-diam.
