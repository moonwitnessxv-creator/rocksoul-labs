# Rocksoul Labs

Konsol riset MoonWitness menghubungkan cerita, peristiwa, orang, teks, perspektif, hukum, dan relasi. Cari rekaman, ikuti hubungan antarsumber, lalu simpan hasil peninjauan.

[Operasi dan API](docs/labs.md) · [Asal 12 modul](docs/sources.md) · [Kode konsol](apps/labs)

## Mulai di Ubuntu

Siapkan Git, OpenSSL dan Docker Compose v2 dengan dukungan `--wait`.

```sh
git clone https://github.com/moonwitnessxv-creator/rocksoul-labs.git
cd rocksoul-labs
sh tools/deploy.sh
```

Skrip membuat kredensial di `.env` jika file belum ada. Jika sudah ada, pastikan `LABS_REVIEWER` berisi minimal 16 karakter. Pembuatan indeks pertama dapat memakan beberapa menit. Pantau dengan `docker compose logs -f labs`.

Buka [konsol lokal](http://127.0.0.1:8080) dan masuk sebagai `reviewer` dengan nilai `LABS_REVIEWER`. Untuk VPS, jalankan `ssh -L 8080:127.0.0.1:8080 user@host` dari komputer lokal terlebih dahulu.

## Pekerjaan harian

| Tujuan                                                 | Perintah                                                     |
| ------------------------------------------------------ | ------------------------------------------------------------ |
| Buat akun pribadi                                      | `docker compose exec labs python accounts.py rezza reviewer` |
| Perbarui aplikasi dan indeks setelah menarik perubahan | `sh tools/deploy.sh`                                         |
| Hentikan konsol dan pertahankan data                   | `docker compose stop labs`                                   |
| Jalankan kembali                                       | `docker compose start labs`                                  |

## Layanan opsional

Konsol utama berfungsi dengan katalog lokal. Jalankan profil tambahan hanya jika diperlukan.

| Profil   | Perintah                                          | Layanan                                 |
| -------- | ------------------------------------------------- | --------------------------------------- |
| Engine   | `docker compose --profile engines up -d --build`  | LAW dan RGBL di jaringan internal       |
| Frontend | `docker compose --profile surfaces up -d --build` | Web 8081, Platform 8082, Community 8083 |

Keenam image berhasil dibangun pada pengujian bertahap 20 Desember 2026. Frontend lama masih terpisah dan mengembalikan HTTP 503 pada rute `/api/`. Kueri LAW memerlukan token layanan. Lihat [panduan konfigurasi](docs/labs.md) sebelum mengaktifkannya.

## Cakupan pengujian

| Komponen | Pemeriksaan yang lulus |
| --- | --- |
| [Labs, LAW, Corpus](https://github.com/moonwitnessxv-creator/rocksoul-labs/actions/runs/50582730291) | Build ketiga image, health dan jumlah rekaman per domain pada Labs |
| [Web](https://github.com/moonwitnessxv-creator/rocksoul-labs/actions/runs/50582933268), [Platform](https://github.com/moonwitnessxv-creator/rocksoul-labs/actions/runs/50583068310), [Community](https://github.com/moonwitnessxv-creator/rocksoul-labs/actions/runs/50583232709) | Build dan respons HTML per layanan setelah perbaikan |
| Konsol lokal di Chromium | Pencarian dan graph pada lebar 320, 360, 390, 768, 1024 dan 1440 piksel. Pengiriman review pada desktop |

Tautan menunjuk ke pekerjaan per layanan. Beberapa run sebelumnya juga mencatat kegagalan layanan lain yang telah diperbaiki pada run berikutnya. Pengujian belum mencakup transaksi lintas keenam layanan, kueri live kedua engine atau deployment VPS.
