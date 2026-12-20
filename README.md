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

Build profil tambahan belum diverifikasi. Frontend lama masih terpisah dan mengembalikan HTTP 503 pada rute `/api/`. Kueri LAW memerlukan token layanan. Lihat [panduan konfigurasi](docs/labs.md) sebelum mengaktifkannya.
