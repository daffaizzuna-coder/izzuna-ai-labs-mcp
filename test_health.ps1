try {
    Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 10 | ConvertTo-Json -Depth 5
} catch {
    Write-Host "Server belum merespons. Jalankan start_windows.bat terlebih dahulu."
    throw
}
