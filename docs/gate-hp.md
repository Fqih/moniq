# Checklist gate HP (satu sesi, dua pengukuran)

Dijalankan Faqih sendiri. Dokumen ini hanya checklist: **belum ada yang diuji dan tidak ada kotak yang dicentang.** Centang hanya setelah dikerjakan di HP sungguhan, dan catat hasilnya di bagian "Hasil" bawah. Status MVP tetap "Belum selesai" sampai TK-007a, TK-008, dan TK-311 selesai dan TK-103b lulus.

Perangkat uji: poco-x6-pro-5g (Android, Chrome), tersambung ke tailnet lewat aplikasi Tailscale. Hanya data sintetis.

Dua pengukuran, satu sesi, jangan dicampur:

| Task | Form | Layanan | Mulai | Selesai |
|---|---|---|---|---|
| `TK-008` | Prototipe (tanpa login, tanpa API, tanpa penyimpanan) | VPS: `web` + `proxy` | Ketuk ikon home screen | Konfirmasi simulasi muncul |
| `TK-311` | Form asli | Laptop: stack penuh (web, api, DB sintetis) | Ketuk ikon home screen (sudah login) | Transaksi tersimpan, respons `201` |

HTTPS wajib untuk keduanya (cookie `Secure`; lihat README "Uji di HP"). Tidak ada `http://` ke HP.

## A. Pra-cek VPS (baca saja, kamu yang menjalankan)

Perintah di bawah tidak mengubah apa pun. Jalankan di VPS dan simpan keluarannya; jangan lanjut ke deploy (README "Deploy gate PWA") sebelum semuanya masuk akal.

```sh
uname -m                      # harapan: x86_64 (image gate dibangun linux/amd64)
free -m                       # catat memori bebas
df -h /                       # ruang disk untuk image (~105 MB terkompresi)
docker --version && docker compose version
docker ps                     # catat container yang sudah ada; jangan diganggu
ss -ltn                       # 8080 dan 8444 tidak boleh sudah terpakai
tailscale version
tailscale status              # VPS dan HP terlihat, keduanya online
tailscale serve status        # catat entri yang ada (jangan ditimpa)
tailscale funnel status       # funnel tidak dipakai; harus kosong untuk 8444
```

- [ ] `uname -m` = `x86_64`
- [ ] Memori bebas dan disk cukup
- [ ] Port 8080 dan 8444 bebas di `ss -ltn`, dan tidak ada di `serve`/`funnel status`
- [ ] VPS dan HP sama-sama muncul online di `tailscale status`
- [ ] HTTPS tailnet aktif (kebijakan tailnet; cek di admin console Tailscale)

## B. Persiapan (sebelum ke HP)

- [ ] Gate di VPS naik sesuai README "Deploy gate PWA" langkah 1–8, termasuk izin eksplisit untuk `tailscale serve`. URL gate: `https://<vps>.<tailnet>.ts.net:8444/`
- [ ] Laptop: stack penuh naik dengan `.env` sintetis: `docker compose up -d --build`. Set `APP_ORIGIN` ke URL HTTPS laptop (di bawah), bukan `localhost`.
- [ ] Laptop: HTTPS ke stack penuh lewat `tailscale serve` milikmu sendiri. Cek `tailscale serve status` lebih dulu, pilih port yang belum dipakai, mis. `tailscale serve --bg --https=8445 http://127.0.0.1:8080`. Rollback hanya entri ini (`tailscale serve --https=8445 off`); jangan `serve reset`. Verifikasi sintaks dengan `tailscale serve --help`.
- [ ] Dari laptop: `curl -sI https://<laptop>.<tailnet>.ts.net:8445/` dan gate di `:8444` memberi 200 dengan sertifikat valid
- [ ] Reset DB sintetis laptop kosong dari data uji lama (volume baru) agar hasil bersih. Transaksi sintetis lama tidak dihapus lewat SQL; gunakan volume baru.
- [ ] Hash password dan `.env` laptop dibuat sendiri (README "Ganti password atau secret sesi"); jangan dibagikan

## C. Sesi di HP

Catat setiap pengukuran (detik) dari ketukan ikon sampai kondisi selesai. Disarankan ≥10 pengukuran per task, bukan syarat; catat jumlah aktual.

### C1. TK-007a dan TK-008 (prototipe, URL gate `:8444`)

- [ ] Buka URL gate di Chrome, pasang ke home screen, buka dari ikon
- [ ] Uji manual TK-007a (README "Uji manual TK-007a (HP)") langkah 1–6
- [ ] Ukur: ketuk ikon, isi nominal, pilih akun, Simpan, sampai konfirmasi simulasi (≥10 kali bila bisa)
- [ ] Catat median, jumlah pengukuran, platform, dan hambatan (keyboard, jumlah tap, pemasangan)
- [ ] Keputusan go/no-go PWA: median <15 detik = go; ≥15 detik = hambatan terukur, keputusan di Faqih

### C2. TK-311 (stack penuh, URL laptop `:8445`)

- [ ] Buka URL laptop di Chrome, login dengan password sintetis, pasang ke home screen
- [ ] Ukur: ketuk ikon (sesi sudah login), isi nominal, pilih akun, Simpan, sampai transaksi tersimpan dan tampil (≥10 kali bila bisa)
- [ ] Konfirmasi tiap simpan = respons `201`: di laptop `docker compose logs api` memuat log akses (hanya metadata, tanpa nominal) dengan status 201; jumlah 201 sama dengan jumlah simpan
- [ ] Cek login ulang setelah logout: cookie lama ditolak (401)
- [ ] DevTools HP (`chrome://inspect` dari desktop): `localStorage`, `sessionStorage`, IndexedDB tidak memuat nominal atau merchant; Cache Storage hanya `moniq-static-v1` dengan `/_next/static/*` dan `/icons/*`, tanpa respons `/api/v1/*`
- [ ] Catat median, jumlah pengukuran, dan hambatan (login, latensi)

## D. Bersihkan

- [ ] Rollback entri `serve` milikmu di laptop (port 8445) dan di VPS (port 8444), sesuai README langkah 9
- [ ] `docker compose -f ~/moniq-gate/docker-compose.yml down` di VPS
- [ ] Laptop: `docker compose down`; hapus volume sintetis bila tidak dipakai lagi

## Hasil (diisi setelah uji; sekarang kosong)

| Task | Median (detik) | Jumlah pengukuran | Platform | Hambatan | Tanggal |
|---|---|---|---|---|---|
| TK-008 | belum diukur | | | | |
| TK-311 | belum diukur | | | | |

Setelah terisi, salin ringkasannya ke README ("Hasil uji PWA" dan "Hasil verifikasi akhir") dan `docs/DECISIONS.md`. TK-103b (host produksi, S-02, volume DB baru) tetap terpisah dan terbuka.
