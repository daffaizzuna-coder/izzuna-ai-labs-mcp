# Menghubungkan Izzuna AI Labs ke ChatGPT

1. Deploy MCP server terlebih dahulu dan pastikan endpoint HTTPS `/mcp` dapat dijangkau.
2. Buka ChatGPT web dan periksa pengaturan Apps/Connectors atau Developer Mode yang tersedia pada akun/workspace.
3. Jika akun mendukung custom MCP server, tambahkan koneksi dengan transport Streamable HTTP dan URL `https://HOST-ANDA/mcp`.
4. Beri nama Izzuna AI Labs dan simpan.
5. Pilih koneksi tersebut di percakapan, lalu uji `list_studios`.
6. Tempel `prompts/MASTER_INSTRUCTIONS.md` pada konfigurasi GPT yang relevan jika Anda membuat GPT khusus.

Catatan: letak menu dan ketersediaan custom MCP dapat berbeda menurut akun, paket, workspace, wilayah, dan kebijakan produk. Admin workspace mungkin perlu mengizinkan konektor. Server publik tanpa autentikasi berarti siapa pun yang memiliki URL dapat memanggilnya.
