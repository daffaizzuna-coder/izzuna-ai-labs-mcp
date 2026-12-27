# Izzuna AI Labs — Custom MCP Server (Public)
**Version 1.0.1 | Imagine. Create. Produce.**

MCP server Python yang mengekspos 12 katalog utama sebagai tools melalui MCP Streamable HTTP pada endpoint `/mcp`.

> ZIP ini berisi source code. Server belum online sampai dijalankan di komputer atau di-deploy ke hosting HTTPS. Akses publik tanpa login berarti siapa pun yang mengetahui URL dapat memanggil tools.

## Struktur folder
```text
izzuna_ai_labs_mcp/
├── izzuna_mcp/server.py
├── izzuna_mcp/studios.json
├── izzuna_mcp/web/catalog.html
├── prompts/MASTER_INSTRUCTIONS.md
├── deploy/CHATGPT_SETUP.md
├── Dockerfile
├── render.yaml
├── requirements.txt
├── start_windows.bat
├── test_health.ps1
└── README.md
```

## A. Jalankan di laptop Windows 10/11
1. Install Python 3.11 atau 3.12. Saat instalasi, centang **Add Python to PATH**.
2. Ekstrak ZIP ke folder mudah ditemukan, misalnya `C:\IzzunaAI`.
3. Buka folder hasil ekstrak, klik address bar File Explorer, ketik `powershell`, lalu Enter.
4. Jalankan:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m izzuna_mcp.server
```
Jika PowerShell memblokir aktivasi environment:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```
5. Biarkan jendela terminal tetap terbuka. Server lokal berjalan di `http://127.0.0.1:8000`.
6. Buka PowerShell kedua dan jalankan `Invoke-RestMethod http://127.0.0.1:8000/health`. Respons harus memuat `status: ok`.

Alternatif: klik dua kali `start_windows.bat` untuk memasang dependensi dan menjalankan server.

## B. Deploy ke internet
Cara umum: GitHub + Render.
1. Buat repository GitHub baru.
2. Upload isi folder proyek. Jangan upload `.venv` atau `.env`.
3. Hubungkan repository ke Render, pilih **New > Blueprint**.
4. Render membaca `render.yaml` dan Dockerfile.
5. Setelah deploy, salin URL HTTPS dari Render.
6. URL MCP menjadi `https://NAMA-SERVICE.onrender.com/mcp`.
7. Uji `https://NAMA-SERVICE.onrender.com/health`.

Hosting gratis dapat memiliki batas penggunaan, waktu tidur, atau perubahan ketentuan. ZIP tidak membuat domain/hosting secara otomatis.

### Penyimpanan proyek permanen (Render)
Blueprint `render.yaml` memakai paket **Starter** dengan persistent disk 1 GB pada `/var/data` dan variabel `IZZUNA_DB_PATH=/var/data/izzuna.sqlite3`. Ini diperlukan agar database SQLite tidak hilang saat container diganti atau server di-redeploy. Paket Free tidak menyediakan persistent disk untuk kebutuhan ini. Pastikan disk tetap terpasang pada service yang sama saat deploy.

## C. Hubungkan ke ChatGPT
Jika akun/workspace Anda menyediakan custom MCP connector, tambahkan sebagai **Streamable HTTP** dengan URL HTTPS berakhiran `/mcp`. Ketersediaan fitur bergantung pada paket, wilayah, kebijakan produk, dan izin administrator workspace. Server publik tidak otomatis membuat fitur ini tersedia di semua akun.

## Katalog 12 katalog utama
Sumber kebenaran tunggal katalog utama berada di `izzuna_mcp/studios.json`: tepat 12 entri dengan nomor, nama resmi, deskripsi, thumbnail, subkategori, 30 opsi gaya per subkategori, dan tahapan workflow. Katalog web menggunakan konfigurasi yang sama dan menampilkan 12 kartu utama dalam urutan tetap. Nama katalog tidak boleh diubah oleh sesi atau hasil AI.

## Tools
`show_studio_catalog`, `list_studios`, `get_studio_details`, `open_studio`, `start_project`, `continue_project`, `get_project_dna`, `list_saved_projects`, `delete_saved_project`, `build_production_package`, dan 30 tools khusus studio.

## Batasan dan keamanan
- Ini workflow/prompt server; belum menghasilkan gambar, video, atau audio secara langsung.
- Proyek disimpan di SQLite. Agar bertahan saat restart/redeploy, arahkan `IZZUNA_DB_PATH` ke persistent disk; fallback `/tmp` bersifat sementara.
- 12 katalog utama memiliki pilihan subkategori dan gaya produksi. Workflow menghasilkan brief/paket produksi tekstual; rendering media memerlukan integrasi generator eksternal.
- Tidak ada autentikasi sesuai pilihan publik. Tambahkan rate limit, monitoring, dan proteksi penyalahgunaan sebelum dibuka luas.
- Jangan menyimpan API key, password, atau data pribadi di repository publik.
- Periksa lisensi/kebijakan layanan generator eksternal sebelum integrasi.

Lisensi MIT. Lihat `LICENSE`.
