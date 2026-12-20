# Rocksoul Labs

Konsol riset MoonWitness untuk menelusuri kasus, teks, peristiwa, orang, cerita, perspektif dan aturan hukum. [Audit dan panduan operasi](docs/labs.md).

## Menjalankan di Ubuntu

Dari root checkout dengan Docker Compose v2, buat kredensial sekali. Jika .env sudah ada, tambahkan LABS_REVIEWER secara manual tanpa menimpa konfigurasi lain.

```sh
umask 077
test -e .env || printf 'LABS_REVIEWER=%s\nLABS_READER=%s\n' "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" > .env
docker compose up -d --build
docker compose logs -f labs
```

Buka http://127.0.0.1:8080 setelah proses indeks selesai. Gunakan akun reviewer atau reader dengan kata sandi terkait di .env. Di VPS, gunakan terowongan SSH `ssh -L 8080:127.0.0.1:8080 user@host` dari komputer lokal. Gunakan reverse proxy HTTPS bila menyediakan akses jaringan.

## Profil dan akun

Jalankan `docker compose exec labs python accounts.py rezza reviewer` untuk membuat akun personal. Setelah akses personal tersedia, set LABS_SHARED=0 di .env dan jalankan ulang Compose untuk menonaktifkan akses bersama. Lihat [panduan](docs/labs.md) untuk profil opsional dan batas integrasi.

- `npm run analyze` membuat snapshot Correlation dan Perspective.
- `npm run index` membangun ulang snapshot dan katalog lokal. Restart proses Labs setelahnya.
- `npm run build` membangun semua image. Siapkan .env dahulu.
- `npm run full` menjalankan semua profil. Hanya gunakan pada host pengembangan sampai konfigurasi engine dan frontend terverifikasi.

## Sumber

Snapshot sumber awal per modul. Konsol baru berada di apps/labs. Crayon tidak tersedia pada saat migrasi.

| Modul | Commit sumber |
| --- | --- |
| [rocksoul-platform](apps/rocksoul-platform/) | [5febbdd4d40ae95c5bf18148bc18af6d48a43f79](https://github.com/bjo163/rocksoul-platform/commit/5febbdd4d40ae95c5bf18148bc18af6d48a43f79) |
| [rocksoul-web](apps/rocksoul-web/) | [4a9753356eb17512efee5e99ff91c785eabda71c](https://github.com/bjo163/rocksoul-web/commit/4a9753356eb17512efee5e99ff91c785eabda71c) |
| [rocksoul-community](apps/rocksoul-community/) | [234d5d1da317b2bd93efe3873de4b763082c8b5b](https://github.com/bjo163/rocksoul-community/commit/234d5d1da317b2bd93efe3873de4b763082c8b5b) |
| [rocksoul-ui](packages/rocksoul-ui/) | [68b1f16192a2bbd4694f5b75efee675a4272aabf](https://github.com/bjo163/rocksoul-ui/commit/68b1f16192a2bbd4694f5b75efee675a4272aabf) |
| [rocksoul-assets](packages/rocksoul-assets/) | [fd6a545160312bfe4b3419d846961abbcd7bfabd](https://github.com/bjo163/rocksoul-assets/commit/fd6a545160312bfe4b3419d846961abbcd7bfabd) |
| [rocksoul-aws](domains/rocksoul-aws/) | [719413cc3d6c5c8349a87a1863e84c0e0f97e1c9](https://github.com/bjo163/rocksoul-aws/commit/719413cc3d6c5c8349a87a1863e84c0e0f97e1c9) |
| [rocksoul-mftl](domains/rocksoul-mftl/) | [1519de291267eaa90960bcb04f7ac94e325d9d35](https://github.com/bjo163/rocksoul-mftl/commit/1519de291267eaa90960bcb04f7ac94e325d9d35) |
| [rocksoul-legend](domains/rocksoul-legend/) | [1c1e851189530185cacf695a3c25adedce94fbb4](https://github.com/bjo163/rocksoul-legend/commit/1c1e851189530185cacf695a3c25adedce94fbb4) |
| [rocksoul-superhero](domains/rocksoul-superhero/) | [89963d5f5801aec3d44d2d55538e2a882e37f86b](https://github.com/bjo163/rocksoul-superhero/commit/89963d5f5801aec3d44d2d55538e2a882e37f86b) |
| [rocksoul-rgbl](domains/rocksoul-rgbl/) | [534a21893728de64b5f28f27ea600e8609d7b8c4](https://github.com/bjo163/rocksoul-rgbl/commit/534a21893728de64b5f28f27ea600e8609d7b8c4) |
| [rocksoul-jizz](domains/rocksoul-jizz/) | [c7ebf234432cc57534fda815c3eb7faacae62be9](https://github.com/bjo163/rocksoul-jizz/commit/c7ebf234432cc57534fda815c3eb7faacae62be9) |
| [rocksoul-correlation](domains/rocksoul-correlation/) | [380ac810747a79b7efa22affb934b302ac224524](https://github.com/bjo163/rocksoul-correlation/commit/380ac810747a79b7efa22affb934b302ac224524) |
