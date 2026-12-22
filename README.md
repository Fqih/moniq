<p align="center"><img src="frontend/public/icons/icon-192.png" alt="Logo Moniq" width="96" height="96"></p>

**Pre-alpha, hanya data sintetis. Jangan masukkan data keuangan riil.**

# Moniq (pre-alpha)

> **Pre-alpha. Belum siap dipakai untuk data keuangan nyata.**
>
> - UI belum diuji di HP (TK-007a, TK-008, dan ukur capture TK-311 masih terbuka).
> - `install.sh` baru diuji secara lokal, belum di VPS bersih.
> - Image alpha `ghcr.io/fqih/moniq-api:v0.1.0-alpha.1` dan `ghcr.io/fqih/moniq-web:v0.1.0-alpha.1` **sudah terbit**, tetapi belum stabil. Digest di GHCR cocok dengan artifact build run rilis `51000093223` (`source_sha` `23aa5e7`): `moniq-api` `sha256:fa024bb4ad879cdc54830d616866907a4d0b3906f92badb8514bd7326b125244`, `moniq-web` `sha256:eedd191bb296ae182b555b28fa164cb2694d1c0b1536fb66363234e41f7d8718`. Instalasi anonim **belum teruji**: paket berstatus publik dan manifest bisa dibaca tanpa login, tetapi `docker pull` tanpa login dari VM bersih belum dijalankan dan `install.sh` belum diuji di VM bersih. Workflow rilis (`.github/workflows/release.yml`, manual) sudah ada; temuan HIGH hasil scan dicatat sebagai utang keamanan (dampak dan mitigasi ditinjau tiap rilis).
> - Host produksi (TK-103b) dan persetujuan S-02 masih terbuka.
> - Integrasi Wagent hanya dokumen opsi manual (`docs/opsi-pengingat-wagent.md`), tidak diimplementasikan.
>
> Repositori ini berisi snapshot satu commit. Catatan dan rujukan "riwayat pengembangan internal" di dokumen merujuk riwayat yang tidak dipublikasikan.

## Ringkasan

Moniq (`moniq.example.com`) = personal finance tracker satu pengguna (Faqih).  
Catat pengeluaran lintas Livin' by Mandiri, DANA, tunai. SPayLater = liabilitas, bukan kas.  
Tujuan:

- Median capture **<15 detik**, diukur dari buka lewat home screen sampai transaksi tersimpan.
- Capture pengeluaran manual pada **≥5 hari berbeda dalam jendela 7 hari** (Asia/Jakarta).
- Bandingkan saldo buku vs saldo riil; pantau selisih belum terjelaskan per akun.
- Tidak ada transaksi sah hilang karena dedup.

Stack: FastAPI (Python), PostgreSQL, Next.js PWA (TypeScript). API-first.

## Status

Open source (MIT, lihat `LICENSE`), self-hosted, PWA yang bisa dipasang. Di luar cakupan: impor CSV/struk (M4 opsional), LLM. Flutter: klien tambahan (ADR 0005, `docs/MOBILE.md`), belum diimplementasikan, menunggu gate HP; PWA tetap didistribusikan. **Status MVP: Belum selesai** (gate manual TK-007a, TK-008, TK-103b, dan ukur capture TK-311 masih terbuka). Jangan anggap siap publik sebelum instalasi anonim dari VM bersih teruji.

Dokumen perencanaan dan tiga ADR kesepakatan panel (`docs/adr/0002`–`0004`) tersedia. Kode dikerjakan bertahap sesuai `docs/TASKS.md`; progres di `docs/DECISIONS.md`.

Langkah pertama agent coding: **TK-001** — rencana + konfirmasi asumsi. Jangan tulis kode sebelum rencana disetujui Faqih. TK-001 wajib mengonfirmasi keputusan cakupan/jadwal, menyelaraskan `origin`, `finalized_at`, dan `sessions` ke `docs/ARCHITECTURE.md` dan `docs/RISKS.md`, serta menyelesaikan konflik dokumen yang diketahui sebelum coding.

Aturan data: tidak ada data keuangan riil sebelum `TK-101`, `TK-102a–c`, dan `TK-103a–b` lulus. Setelah itu, DB sintetis di-reset (volume baru). Bila volume DB tanpa enkripsi disk, minta persetujuan eksplisit Faqih dulu (S-02). Gate PWA memakai prototipe tanpa API, tanpa DB, dan tanpa penyimpanan data apa pun.

## Pertanyaan terbuka

Penomoran mengikuti `docs/RISKS.md` (1–15). Hanya yang relevan di sini; sisanya di `AGENTS.md` dan `docs/RISKS.md`.

1. HP Faqih Android atau iOS? Dijawab (2026-12-22): Android (poco-x6-pro-5g).
2. Contoh CSV 5 baris disamarkan, header utuh? Ada kolom ID transaksi stabil? Syarat mulai importer M4 (`TK-203`), bersama pertanyaan 4.
3. Sampel struk disamarkan? Syarat parser struk (`TK-306`), hanya bila memilih opsi (c) dan M4 selesai.
4. Pola `income` (baris kredit atau gaji)? Syarat M4. Tanpa keputusan ini, M4 tidak jalan (Jalur B).
5. Pembayaran SPayLater melebihi utang tercatat: belum diputuskan Faqih. `409 conflict` (AT-12) hanya usulan pengaman sementara, bukan keputusan.
7. Host produksi dan enkripsi disk: diputuskan di `TK-103b`. Persetujuan eksplisit sebelum data riil di volume tanpa enkripsi.

Daftar lengkap pertanyaan terbuka ada di `AGENTS.md` dan `docs/RISKS.md`. Tanpa jawaban 1–4, W1 tetap jalan setelah rencana `TK-001` disetujui. Fallback ada di `docs/TASKS.md`.

## Keputusan Faqih (2026-12-21)

- Cakupan: (a) M0–M3, Jalur B. Importer CSV, antrean review, dan struk tidak dikerjakan kecuali Faqih memilih (b) atau (c) dan menyetujui perpanjangan jadwal.
- Auth A-1/A-12 disetujui: password hash di env, sesi sisi server 30 hari, batas login 5 gagal per 15 menit per IP.
- Hosting: gate PWA di VPS, hanya `web` + `proxy`, tanpa data. Backend dan DB di laptop dengan data sintetis. Host produksi dan enkripsi disk diputuskan di `TK-103b`; persetujuan S-02 diminta saat itu. HTTPS gate: tailnet (`tailscale serve`) karena HTTPS tailnet aktif (dicek 2026-12-21); Cloudflare Tunnel hanya bila tailnet tidak dipakai.
- Pembayaran SPayLater melebihi utang: `409 conflict` (AT-12) sebagai **usulan pengaman sementara**, bukan keputusan.
- `docs/adr/0001-pilihan-stack.md` dipertahankan, status Diterima.
- Asumsi tidak memblokir disetujui: Python 3.12 di container, npm, proxy nginx, SQLAlchemy 2 + Alembic, Fernet, `gpg --symmetric` untuk backup, aturan normalisasi merchant (AT-5), 5 hari kerja per minggu.

## Roadmap ringkas

W1–W3 berarti urutan pengerjaan, bukan batas minggu kalender. Must (pencatatan, ledger, rekonsiliasi) lebih dulu.

- **W1 (M0+M1):** quick-capture, saldo awal, transfer, pembayaran SPayLater, pengingat snapshot, snapshot saldo manual. Gate PWA hari 1–2 target: prototipe tanpa login/API/DB.
- **W2 (M2):** reversal dan rekonsiliasi lengkap (Must, semua jalur).
- **W3 (M3):** kategori aturan, backup terjadwal, metrik pemakaian, verifikasi akhir.
- **M4 (Jalur A, Should):** impor CSV + antrean review, hanya bila sampel CSV dan keputusan `income` ada, serta Faqih menyetujui perpanjangan jadwal.
- **Struk (opsi c, Could):** hanya bila Faqih memilih (c), sampel struk tersedia, dan M4 selesai.

Keputusan cakupan/jadwal di TK-001: (a) M0–M3 saja (Jalur B, 16,0 hari = estimasi batas atas tanpa buffer, termasuk `install.sh` dan dokumen opsi; tidak muat di 15 hari tanpa potong), (b) + M4 CSV/review (21,5 hari), (c) + struk (22,75 hari). Keputusan Faqih: (a). Bila jadwal meleset, potong `TK-304`–`TK-305` dulu, lalu `TK-313`, lalu persempit `TK-312`; pertahankan rekonsiliasi dan uji restore.

## Checklist publikasi

Belum dicentang = pekerjaan manual atau menunggu keputusan.

- [x] `LICENSE` MIT.
- [x] Pindai riwayat git dan seluruh dokumen (secret, hostname tailnet, `agent-vps`, email pribadi); hasil di `docs/DECISIONS.md`.
- [x] `.env.example` hanya placeholder.
- [x] Publikasikan image rilis bertag tetap: `ghcr.io/fqih/moniq-api` dan `ghcr.io/fqih/moniq-web`, tag `v0.1.0-alpha.1`.
- [ ] Tarik kedua image tanpa login dari VM bersih dan cocokkan digest dengan ringkasan rilis.
- [ ] Uji `install.sh` di VPS bersih (Ubuntu/Debian).
- [ ] Buat repo GitHub dan push (tidak dilakukan agent).
- [ ] Gate manual terbuka: TK-007a (HP), TK-008, TK-103b (S-02), TK-311 ukur capture.
- [ ] Ganti identitas penulis commit bila perlu (rebase sebelum push pertama).

## Cara mulai dengan agent coding

Ganti `<url-repo>` dengan URL aktual sebelum menjalankan perintah.

```bash
git clone <url-repo> moniq
cd moniq
```

Buka folder `moniq/` di Claude Code atau opencode, lalu minta:

> Baca `AGENTS.md` dan `docs/TASKS.md`. Tanyakan pertanyaan 1–3 di awal. Kerjakan `TK-001`: tulis rencana struktur folder, skema DB, urutan task, asumsi. Minta konfirmasi Faqih untuk cakupan/jadwal (a/b/c). Jangan tulis kode sebelum disetujui. Kerjakan task menurut dependensi, bukan nomor: M0 urutannya TK-001 → TK-002b → TK-007a → TK-008 (gate prototipe) → TK-001b → TK-002a → TK-003 → TK-004…. TK-003 bergantung pada TK-002a. Task UI menunggu go PWA dari Faqih; backend (TK-002a–006b, M1–M3 non-UI) jalan terus.

## Instalasi self-hosted (NFR-5, TK-312)

> **Belum siap dicoba publik:** `install.sh` baru siap dicoba publik setelah penarikan image tanpa login terbukti (paket GHCR publik, tarik dari VM bersih, digest cocok dengan ringkasan rilis). Perintah di bawah memakai variabel registry; uji lokal memakai image lokal (`ops/tests/itest_install.sh`, `ops/tests/itest_install_isolated.sh`). Tetap pre-alpha, hanya data sintetis.

Ubuntu/Debian dengan Docker + plugin Compose, `openssl`, dan `gpg`. Jalankan dari checkout tag rilis:

```sh
MONIQ_REGISTRY=registry.example.com/moniq MONIQ_VERSION=0.1.0 APP_ORIGIN=https://moniq.example.com ./install.sh install     # password login diminta tanpa echo
./install.sh backup
./install.sh restore <berkas.sql.gpg> [db_sementara]
MONIQ_VERSION=0.1.1 ./install.sh upgrade                      # backup otomatis dulu
```

- Idempoten: menjalankan ulang tidak menimpa `.env`, `backup.key`, atau volume. Tag harus tetap (bukan `latest`).
- Secret (`SESSION_SECRET`, password DB, hash argon2) dibuat di mesin ini; hash lewat container, tanpa `pip` di host; tidak ada yang dicetak.
- Tanpa build di host. Port hanya `127.0.0.1`. HTTPS lewat reverse proxy Anda: `docs/DEPLOY.md` (skrip tidak menjalankannya dan tidak mengurus domain/sertifikat).
- Simpan `backup.key` di tempat terpisah dari server; tanpa kunci ini backup tidak bisa dipulihkan.

## Utang keamanan: HIGH runtime pada image (hasil scan Trivy)

Scan rilis (`.github/workflows/release.yml`) memisahkan HIGH menjadi "runtime" (paket pip/node dan paket OS yang ikut memproses request) dan "OS lainnya". Tidak ada HIGH pada paket pip atau node. Pada dry-run CI (base image terbaru) HIGH runtime = 0; `moniq-api` punya 51 HIGH OS lainnya dan `moniq-web` 3 (tanpa fix atau tidak memproses request). Pada build lokal dengan base image `python:3.12-slim` yang basi, `moniq-api` sempat punya 10 baris HIGH runtime (paket OS, semuanya sudah ada fix di Debian). Tabel di bawah menjelaskan dampak bila base image basi terpakai; rilis harus dibangun dari base image terbaru. Hanya CRITICAL yang punya fix memblokir rilis; CRITICAL tanpa fix butuh pengecualian terdokumentasi di `ops/release/trivy-exceptions.txt`. Penilaian dampak di bawah adalah penilaian penulis, bukan hasil uji eksploitasi.

| CVE | Paket | Dampak pada Moniq | Mitigasi |
|---|---|---|---|
| CVE-2026-107494, CVE-2026-124709 | libssl3t64, openssl, openssl-provider-legacy | DoS lewat QUIC. API melayani HTTP/TCP lewat uvicorn dan TLS tidak diakhiri di container, jadi jalur QUIC tidak dipakai | bind loopback; perbarui base image |
| CVE-2026-136270 | libc6, libc-bin | Eskalasi pada program setuid (`AT_SECURE`) dengan `OUTPUT_CHARSET`. Container jalan sebagai user non-root dan tidak menjalankan program setuid | perbarui base image |
| CVE-2026-124851 | libzstd1 | Kebocoran memori tak terinisialisasi saat dekompresi zstd. Aplikasi tidak mendekompresi zstd dari input pengguna | perbarui base image |
| CVE-2026-85091 | zlib1g | Heap overflow pada API `gz*`. Aplikasi tidak memakai API `gz*` pada input tak tepercaya | perbarui base image |

Langkah perbaikan: bangun ulang dari base image terbaru sebelum rilis stabil. Status tetap pre-alpha, hanya data sintetis.

## Setup dan perintah

Direktori kerja: root repo (`moniq/`). `backend/` memakai Python 3.12 di container (Python sistem 3.15 terlalu baru), `frontend/` memakai Node 22 dan npm. Perintah backend (Alembic dengan `MIGRATION_DATABASE_URL`, pytest di PostgreSQL Compose) ditetapkan dan dicatat di sini di `TK-002a`/`TK-004`. Backup/restore menunggu `TK-003`.

Gate PWA (hanya `web` + `proxy`, tanpa `api` dan DB):

```bash
cp .env.example .env              # isi PROXY_PORT bila perlu (default 8080)
docker compose up -d --build      # web + proxy; buka http://127.0.0.1:8080
docker compose down
```

Frontend langsung (tanpa Docker): `cd frontend && npm install && npm run dev` (dev), `npm run build` (build). Origin proxy hanya bind ke 127.0.0.1; akses publik dan TLS lewat Cloudflare Tunnel (lihat `TK-008`, `TK-103b`).

## Uji di HP: wajib HTTPS

Cookie sesi bertanda `Secure`. Klien biasa tidak mengirimnya lewat `http://` (browser hanya melonggarkannya untuk `localhost`), jadi login dari HP lewat `http://<ip-laptop>:8080` tidak akan bertahan. Uji di HP selalu lewat URL HTTPS (lihat `docs/DEPLOY.md`).

Dua pengukuran berbeda, jangan dicampur:

| Task | Yang diukur | Form | Selesai saat |
|---|---|---|---|
| `TK-008` | Gate PWA: hambatan keyboard, jumlah tap, pemasangan di home screen | Prototipe tanpa login dan tanpa API | Konfirmasi simulasi muncul (tidak ada yang tersimpan) |
| `TK-311` | Capture sungguhan, termasuk login dan latensi API | Form asli ke API dan DB | Transaksi tersimpan dan tampil (respons `201`) |

Median <15 detik berlaku pada keduanya; hanya `TK-311` yang membuktikan capture tersimpan.

## Deploy gate PWA (TK-008)

Dijalankan Faqih. Hanya `web` + `proxy`, tanpa `api`, DB, atau data. VPS `x86_64`, laptop `x86_64`. HTTPS lewat tailnet (`tailscale serve`).

1. VPS: `free -m`, catat hasilnya sebelum deploy.
2. Laptop (sudah dibangun, ulangi bila `frontend/` berubah): `docker build --platform linux/amd64 -t moniq-web:gate ./frontend`
3. Kirim image (sekitar 105 MB terkompresi): `docker save moniq-web:gate nginx:1.27-alpine | gzip | ssh <vps> 'gunzip | sudo docker load'`
4. Salin compose: `ssh <vps> 'mkdir -p ~/moniq-gate' && scp ops/gate/docker-compose.yml <vps>:~/moniq-gate/`
5. VPS: `cd ~/moniq-gate && sudo docker compose up -d`, lalu `curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/` (harapan 200) dan `sudo docker stats --no-stream`.
6. Pra-cek serve di VPS (baca saja, tempel hasilnya ke agent sebelum lanjut): `tailscale version`, `tailscale serve --help`, `tailscale serve status`, `tailscale funnel status`, `ss -ltn`. Port 8444 harus tidak muncul di `ss -ltn` maupun di serve/funnel status. Funnel tidak dipakai; gate hanya privat di tailnet (`*.ts.net`).
7. Setelah langkah 5 dan 6 lulus dan Faqih memberi izin jalur HTTPS: `sudo tailscale serve --bg --https=8444 http://127.0.0.1:8080`. Sintaks diverifikasi terhadap `tailscale serve --help` di VPS. Bila 8444 ditolak, laporkan pesan error; jangan pindah port dan jangan `tailscale serve reset`.
8. Verifikasi HTTPS: `curl -sI https://<host>.<tailnet>.ts.net:8444/` dari laptop (200, sertifikat valid), lalu dari HP uji yang sudah tersambung Tailscale dan bisa membuka URL tailnet.
9. Rollback, hanya entri Moniq: `sudo tailscale serve --https=8444 off` (sintaks diverifikasi di `--help` VPS), lalu `sudo docker compose -f ~/moniq-gate/docker-compose.yml down`. Jangan `serve reset`; entri serve lain (443, 8443, 48723) tidak disentuh.

Cookie `Secure` dan `X-Forwarded-Proto` tidak diuji di gate (TK-103b).

## Uji manual TK-007a (HP)

Pasang dari home screen, buka dari ikon, lalu:

1. Nominal kosong, akun kosong, Simpan: muncul "Nominal harus bilangan bulat lebih dari 0" dan "Pilih akun"; tidak ada konfirmasi.
2. Nominal `0`, `007`, `12,5`, `12.5`, `-5`, `abc` (dengan akun terpilih): semuanya ditolak.
3. Nominal valid, akun belum dipilih: hanya "Pilih akun".
4. Nominal `18000`, akun terpilih: tombol "Menyimpan..." sesaat, lalu "Tersimpan (simulasi): Rp 18.000. Tidak ada data yang disimpan."; form kembali kosong.
5. Keyboard numerik muncul di kolom nominal.
6. Storage (DevTools desktop, atau `chrome://inspect` ke HP): `localStorage`, `sessionStorage`, dan IndexedDB tidak memuat nominal atau merchant. Cache Storage hanya `moniq-static-v1` dengan `/_next/static/*` dan `/icons/*`, tanpa HTML halaman atau `/api`. Service worker hanya aktif pada build produksi (image Docker), bukan `npm run dev`.

## Daftar dokumen

| Dokumen | Isi |
|---|---|
| `AGENTS.md` | Instruksi agent coding, larangan keras, invarian, pertanyaan terbuka |
| `docs/BRD.md` | Tujuan bisnis, metrik, ruang lingkup, asumsi |
| `docs/PRD.md` | `FR-1..FR-7`, `NFR-1..NFR-5`, prioritas MoSCoW |
| `docs/USER_STORIES.md` | Given/When/Then per fitur |
| `docs/ARCHITECTURE.md` | Skema, trigger, pola posting, API, alur, keamanan |
| `docs/RISKS.md` | Risiko `T-*`, `P-*`, `S-*`, asumsi `A-1..A-15`, pertanyaan terbuka |
| `docs/TASKS.md` | Task `TK-xxx`, dependensi, tes wajib, definition of done |
| `docs/DECISIONS.md` | Keputusan otonom, override, log progres sesi |
| `docs/DEPLOY.md` | Panduan HTTPS (Caddy/`tailscale serve`), hanya dokumentasi |
| `docs/gate-hp.md` | Checklist gate HP lewat HTTPS tailnet (TK-008 dan TK-311), belum dijalankan |
| `docs/opsi-pengingat-wagent.md` | Opsi pengingat snapshot via Wagent (tidak diimplementasikan) |
| `docs/adr/0001-pilihan-stack.md` | ADR stack; Diterima dan dipertahankan |
| `docs/adr/0002-tanpa-llm.md`, `0003-tanpa-auto-merge.md`, `0004-saldo-riil-snapshot-manual.md` | ADR kesepakatan panel |
| `docs/adr/0005-flutter-klien-tambahan.md`, `docs/MOBILE.md` | Flutter sebagai klien tambahan (belum diimplementasikan) |


## Pembayaran SPayLater di atas utang (TK-107, AT-12)

`POST /liability-payments` menolak nominal di atas utang tercatat dengan `409 conflict` ("melebihi utang tercatat"), tanpa transaksi atau posting. **Ini pengaman sementara (usulan), bukan keputusan akhir Faqih** (pertanyaan terbuka 5).

## Batas login dan IP klien (TK-103b)

Batas: `LOGIN_MAX_ATTEMPTS` gagal per `LOGIN_WINDOW_SECONDS` per IP (default 5 per 900 detik), di memori; hilang saat `api` restart. Lebih dari batas: `429 rate_limited`, termasuk bila password benar.

IP klien memakai alamat koneksi. Header `CF-Connecting-IP` hanya dipercaya bila `TRUSTED_PROXY_HEADERS=true`; set hanya bila origin tidak terbuka langsung (bind `127.0.0.1`, semua trafik lewat proxy tepercaya yang mengisi header itu). **Tanpa jalur tepercaya, semua klien tampak berasal dari IP proxy, sehingga batas efektif global, bukan per IP.** Jangan anggap batas per IP berfungsi sebelum jalur tepercaya diverifikasi di host (TK-103b, terbuka).

## Backup dan restore (TK-003)

Enkripsi `gpg --symmetric` (AES256). Kunci di `BACKUP_ENC_KEY` (atau `BACKUP_ENC_KEY_FILE`), terpisah dari kunci lain; tidak pernah dicetak.

```sh
BACKUP_ENC_KEY=... ops/backup.sh                 # -> backups/moniq-<waktu>.sql.gpg
BACKUP_ENC_KEY=... ops/restore.sh backups/X.sql.gpg   # ke DB sementara moniq_restore_tmp
# menimpa DB hidup (hanya bila yakin):
BACKUP_ENC_KEY=... MONIQ_RESTORE_LIVE=ya-timpa ops/restore.sh backups/X.sql.gpg moniq
ops/tests/itest_backup.sh                         # uji dump -> dekripsi -> restore
```

Jalankan `ops/backup.sh` sebelum tiap migrasi di host (kecuali DB sintetis). Restore sementara membuat berkas teks biasa di `/tmp` (izin 600) selama proses lalu dihapus.

## Ganti password atau secret sesi (TK-005)

Password hanya ada sebagai hash di `AUTH_PASSWORD_HASH`. Buat hash baru (password dibaca dari stdin, tidak lewat argumen):

```sh
docker compose run --rm -T api python -m app.hashpw   # ketik password lalu Enter
```

Tempel hash ke `.env` (dalam tanda kutip tunggal, karena memuat `$`), lalu cabut semua sesi dan mulai ulang `api`:

```sh
docker compose exec db psql -U moniq_migrator -d moniq -c 'DELETE FROM sessions'
docker compose up -d api
```

Mengganti `SESSION_SECRET` juga membatalkan semua cookie (tanda tangan tidak cocok); tetap hapus baris `sessions` agar bersih.

## Hasil uji PWA

Belum ada. Diisi setelah `TK-008` selesai (median, jumlah pengukuran, platform, hambatan bila ≥15 detik). Pengukuran prototipe tidak mencakup login dan latensi API; uji end-to-end dengan form sungguhan dilakukan di `TK-311`.

## Hasil verifikasi akhir

Tanggal: 2026-12-21. **Status MVP: Belum selesai.**

Lulus (otomatis, PostgreSQL asli di Compose lokal, data sintetis):

- Suite pytest (invarian ledger, auth, hardening, API, konkurensi, metrik), tes validator frontend, dan `tsc` bersih.
- `ops/tests/itest_backup.sh`, `ops/tests/itest_restore.sh` (Tes #13), `ops/tests/itest_install.sh`.
- Akses tanpa sesi ditolak (401), cookie lama setelah logout ditolak, log tidak memuat nominal/merchant/password.
- Tidak ada data keuangan riil yang pernah dicatat.

Belum selesai (kriteria wajib terbuka):

- Median capture <15 detik di HP dengan form sungguhan (TK-311): **belum diukur**. UI dibangun atas override dan **belum diverifikasi HP**.
- TK-007a (uji manual HP), TK-008 (deploy gate + ukur prototipe, go/no-go): terbuka.
- TK-103b: host produksi, enkripsi disk, uji Tunnel/IP klien, reset DB host, persetujuan S-02: terbuka.
- Cek DevTools HP: respons `/api/v1/*` tidak masuk Cache Storage (secara kode service worker hanya meng-cache `/_next/static/` dan `/icons/`): terbuka.
- Cron backup belum dipasang; image rilis `v0.1.0-alpha.1` sudah terbit, tetapi penarikan tanpa login dari VM bersih belum diuji; `install.sh` belum diuji di VPS bersih.
- Jalur A (impor CSV/review) dan struk: di luar cakupan (a); N/A.

## Query metrik

Kebiasaan mencatat (target >= 5 dari 7 hari), dari `transactions.created_at` untuk `kind='expense'` dan `origin='manual'`, tanggal Asia/Jakarta. Transfer, saldo awal, penyesuaian, reversal, dan impor tidak dihitung. Jalankan tanpa mengubah kode:

```sh
docker compose exec -T db psql -U moniq_migrator -d moniq < ops/metrics/usage-days.sql
```

Selisih belum terjelaskan per akun: `GET /api/v1/accounts/{id}/reconciliation` (kolom `difference`). Bagian impor dan **Gabungkan** diuji di M4 (di luar cakupan).

## Operasional

### Backup terjadwal (TK-309a)

Contoh crontab ada di `ops/backup.cron.example` (usulan: harian 02:30; frekuensi diputuskan Faqih, pertanyaan 8). Retensi: `BACKUP_KEEP` berkas terbaru (default 14). Kunci backup di berkas izin 600 di luar repo (`BACKUP_ENC_KEY_FILE`). **Cron belum dipasang di host mana pun; pasang sendiri.** Perintah backup/restore: bagian "Backup dan restore" di atas.

### Uji restore (TK-309b, Tes #13)

`ops/tests/itest_restore.sh` (container Postgres, volume, jaringan, dan image sendiri per run; tidak menyentuh stack dev): backup, lalu restore ke DB sementara memakai salinan kunci terpisah (berkas), dengan skema penuh. Memeriksa jumlah baris tabel inti, jumlah trigger, `SUM(postings)` per transaksi = 0, dan trigger komposisi masih menolak transaksi tidak seimbang.

- Hasil 2026-12-21 (laptop, data sintetis): lulus. Dekripsi payload dilewati karena `raw_events` belum ada (M4); ulangi di TK-202 bila M4 dikerjakan.
- Ulangi uji ini di host produksi sebelum data riil (manual).

### Rollback (TK-309c)

Migrasi aditif tidak menjamin image lama jalan di skema baru (contoh: image yang tidak mengisi `finalized_at` ditolak trigger saat commit).

1. Sebelum rollback aplikasi, jalankan satu capture sintetis dengan **image lama terhadap skema saat ini** (mis. `docker run -i --rm --network <jaringan compose> -e DATABASE_URL=... <image-lama> python -` dengan skrip yang memanggil `ledger.create_expense`), dan `test_invariants.py` dengan kode lama bila perlu.
2. Bila gagal: **roll-forward** dengan perbaikan, jangan turunkan versi.
3. Restore dari backup hanya untuk korupsi data (transaksi setelah titik backup hilang); jalan terakhir.

Dijalankan sekali pada lingkungan sintetis (2026-12-21): image dari commit TK-006b (`2411021`) terhadap skema saat ini (migrasi 0001..0007): capture sintetis berhasil, jadi rollback ke image itu akan diizinkan oleh prosedur. Catatan: hasil ini spesifik untuk pasangan image/skema tersebut.

### Gerbang yang masih terbuka

Lihat `docs/DECISIONS.md` (TK-007a, TK-008, TK-103b, TK-311). Status MVP: **Belum selesai**.