# Deploy self-hosted (dokumentasi)

Panduan untuk pengguna Moniq. **Tidak ada perintah di sini yang dijalankan oleh `install.sh` atau agent.** Pengguna menjalankannya sendiri.

## Prinsip

- Compose rilis mengikat port hanya ke `127.0.0.1`. Moniq tidak terbuka ke jaringan tanpa reverse proxy milik Anda.
- HTTPS wajib untuk PWA yang bisa dipasang dan cookie `Secure`. `install.sh` tidak mengurus domain atau sertifikat.
- Alamat publik hanya lewat `APP_ORIGIN` di `.env` (mis. `https://moniq.example.com`). Request non-GET dengan header `Origin` selain `APP_ORIGIN` ditolak `403 forbidden_origin`.
- Header `X-Forwarded-Proto` dan IP klien hanya boleh dipercaya bila origin tidak terbuka langsung (bind `127.0.0.1` memenuhi syarat).

## Opsi A: Caddy (domain publik)

Contoh `Caddyfile` di host (instal Caddy sendiri):

```
moniq.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Caddy mengurus sertifikat otomatis; DNS A/AAAA ke host adalah tanggung jawab pengguna. Alternatif: profil Compose `caddy` opsional bila disediakan di `ops/release/docker-compose.yml`.

## Opsi B: `tailscale serve` (privat di tailnet)

Pastikan HTTPS tailnet aktif. Periksa dulu entri yang ada agar tidak menimpa:

```
tailscale serve status
tailscale serve --bg --https=8444 http://127.0.0.1:8080
```

Set `APP_ORIGIN=https://<host>.<tailnet>.ts.net:8444`. Rollback hanya entri ini: `tailscale serve --https=8444 off`. Jangan `tailscale serve reset` (menghapus entri lain). Verifikasi sintaks pada versi Tailscale Anda dengan `tailscale serve --help`. Jangan pakai `funnel` kecuali ingin terbuka ke internet.

## Lainnya

- Backup, restore, upgrade: subperintah `install.sh` (lihat README "Operasional").
- Simpan `.env` dan backup di luar repo. Jangan commit berkas tersebut.
