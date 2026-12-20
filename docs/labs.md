# Audit dan operasi Rocksoul Labs

Basis e48b5c8, 9.948 file pada 12 snapshot. Perbandingan SHA blob menunjukkan 725 entri tambahan dengan isi sama. Identitas isi tidak membuktikan bahwa dua file memiliki peran yang sama. Salinan artefak, fixture dan data riset tetap berada dalam konteks sumber.

## Workspace

Buka rocksoul-labs.code-workspace. npm start mengelola stack Compose. npm run index membangun katalog lokal dengan Python 3.12 dan SQLite FTS5. npm run module -- legend build meneruskan perintah ke modul melalui Corepack setelah dependensi modul terpasang. Gunakan nama singkat seperti ui, web, mftl atau rgbl. Gunakan Linux untuk tautan simbolik.

| Modul | Temuan | Pemakaian |
| --- | --- | --- |
| platform, community | Vite, npm 11.6, UI dipatok ke commit upstream | Frontend terpisah |
| web | pnpm 10.5, Vite, path UI lama | Alias packages/ui menuju rocksoul-ui |
| assets, ui | aset statis dan library React | Build library dahulu untuk web |
| legend, superhero | Vite, UI dari GitHub dengan revisi berbeda | EVENT dan PERSON dibaca dari data |
| mftl, aws | npm workspace bertingkat | STORY dari data, LAW hanya data/aws |
| rgbl | pnpm 10.33.4 dan Turbo | TEXT memakai datasets/*/data/core/resources/*.jsonl |
| jizz, correlation | server Node mandiri | PERSPECTIVE dan RELATIONSHIP dari berkas riset |

Root mempertahankan lockfile dan build terpisah. Hanya konsol Labs terdaftar sebagai npm workspace langsung. API Labs menggabungkan pembacaan snapshot. Mesin analisis AWS, layanan komunitas, IAM Platform, otomasi riset dan frontend lama belum disatukan ke runtime ini.

## API dan bukti

HTTP Basic dengan akun individual dan dua peran. Akun bersama dari environment tersedia untuk bootstrap. Gunakan HTTPS di luar localhost. Akun bersama tidak membedakan individu dalam satu peran. GET /health dapat diakses tanpa akun. GET /api/domains mengembalikan jumlah dan peran. GET /api/search?q=Jerusalem&domain=EVENT&offset=0 memuat hingga 30 hasil. Gunakan queue=1 untuk keputusan terakhir pending atau disputed. GET /api/record?key=RELATIONSHIP%3ACORR-CASE-ICC-TEMPORAL-JURISDICTION mengembalikan detail, relasi, dan histori. POST /api/review memerlukan reviewer, header X-Labs bernilai review serta JSON berisi key, decision (pending, reviewed, disputed) dan note.

Katalog berisi rekaman dan dokumen pendukung, termasuk kandidat. Grafik menelusuri edge eksplisit Correlation dan referensi ID lokal yang cocok. Endpoint tanpa rekaman ditandai belum tersedia. Baca status, batasan dan bukti pada data sumber sebelum memakai klaim. Review hanya menambah log internal. ID duplikat dibedakan dengan path dan nomor baris. Tautan sumber mengikuti main.

## Operasi VPS

Jalankan sh tools/deploy.sh dari checkout Ubuntu dengan OpenSSL dan Docker Compose v2 yang mendukung --wait. Layanan hanya membuka 127.0.0.1:8080. Beri ruang untuk katalog sementara dan katalog lama selama rebuild. Katalog diganti setelah indeks lengkap. Volume research menyimpan reviews.db. Hindari down -v jika data perlu disimpan.

Sebelum pembaruan, hentikan penulisan dengan docker compose stop labs lalu docker compose cp labs:/state/reviews.db ./reviews-backup.db dan pindahkan backup ke tempat privat. Untuk pemulihan, hentikan layanan, salin kembali database, pastikan UID 10001 dapat menulis dan mulai ulang. Untuk rollback kode, gunakan checkout commit sebelumnya yang memiliki stack Labs dan jalankan kembali deploy dengan nama proyek Compose yang sama.

## Integrasi lanjutan

Akun personal tersimpan di reviews.db dengan hash kata sandi. Gunakan docker compose exec labs python accounts.py NAMA PERAN. Pilih reader atau reviewer untuk membuat atau memperbarui akun dan disable untuk mencabut akses. Pertahankan LABS_REVIEWER dalam konfigurasi bootstrap meski LABS_SHARED=0. Audit menyimpan nama dan hash rekaman. Antrean menampilkan review pending, disputed, review tanpa hash serta perubahan isi sejak keputusan terakhir. Ini memerlukan reindeks dan tidak mengunduh data baru.

Snapshot analisis dihasilkan saat image dibangun dari summarizeCase pada Correlation dan snapshotFor pada data live Jizz. Graph menggabungkan referensi lokal, relasi Correlation dan tautan eksplisit dari AWS. Referensi tanpa rekaman tetap dapat diperiksa sebagai label. Graph menampilkan maksimal sepuluh relasi, daftar di bawahnya memuat seluruh relasi.

Profil engines menambahkan law dan corpus di jaringan Compose. GET /api/engine/text?q=mercy menggunakan API pencarian RGBL. GET /api/engine/law?id=CASE-AWS-JERUSALEM-70 memerlukan akun reviewer serta LABS_AWS_TOKEN yang diterima API LAW. Konfigurasi autentikasi dan seed penyimpanan AWS tetap menjadi tanggung jawab layanan LAW. Jangan commit .env. Default tanpa profil memakai katalog lokal.

Profil surfaces menyajikan build statis Web, Platform dan Community melalui localhost pada port 8081, 8082 dan 8083. Frontend ini mempertahankan rute asalnya. Endpoint /api/ pada host statis memberi 503 sampai backend masing-masing disambungkan. Jangan ekspos ke publik sebagai aplikasi terautentikasi. SSO, sinkronisasi riset eksternal dan asisten model bahasa belum tersedia.
