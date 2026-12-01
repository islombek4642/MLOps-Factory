<#
.SYNOPSIS
    MLOps Factory — Barcha servislarni avtomatik o'rnatish va ishga tushirish skripti (Windows).
.DESCRIPTION
    1. Python (.venv) va Node.js (frontend) kutubxonalarini avtomatik o'rnatadi.
    2. .env fayli yo'q bo'lsa .env.example dan yaratadi.
    3. FastAPI Backend (8000), React Frontend (3000) va HTTPS Tunnelni ishga tushiradi.
    4. Telegram Serverless bot uchun tayyor /set_backend <URL> buyrug'ini chiqaradi.
#>

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RootDir

Write-Host "=== MLOps Factory: Avtomatik ishga tushirish ===" -ForegroundColor Cyan

# 1. Python va Node.js tekshiruvi
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[XATO] Python topilmadi. Iltimos Python 3.11+ o'rnating." -ForegroundColor Red
    exit 1
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "[XATO] Node.js / npm topilmadi. Iltimos Node.js 20+ o'rnating." -ForegroundColor Red
    exit 1
}

# 2. .env tayyorlash
$EnvFile = Join-Path $RootDir ".env"
$EnvExample = Join-Path $RootDir ".env.example"
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "[INFO] .env fayli .env.example asosida yaratildi." -ForegroundColor Yellow
}

# 3. Python virtual muhiti va kutubxonalar
$VenvDir = Join-Path $RootDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[1/4] Python virtual muhiti (.venv) yaratilmoqda..." -ForegroundColor Green
    python -m venv $VenvDir
}

$InstalledMarker = Join-Path $VenvDir ".installed"
if (-not (Test-Path $InstalledMarker)) {
    Write-Host "[2/4] Python kutubxonalari o'rnatilmoqda (birinchi marta 1-2 daqiqa ketishi mumkin)..." -ForegroundColor Green
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -e ".[dev]"
    if ($LASTEXITCODE -eq 0) {
        New-Item -ItemType File -Path $InstalledMarker -Force | Out-Null
    }
} else {
    Write-Host "[2/4] Python kutubxonalari allaqachon o'rnatilgan." -ForegroundColor Green
}

# 4. Frontend kutubxonalari
$FrontendDir = Join-Path $RootDir "frontend"
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[3/4] Frontend (npm) kutubxonalari o'rnatilmoqda..." -ForegroundColor Green
    Push-Location $FrontendDir
    npm install
    Pop-Location
} else {
    Write-Host "[3/4] Frontend kutubxonalari allaqachon o'rnatilgan." -ForegroundColor Green
}

# 5. Backend va Frontendni ishga tushirish
Write-Host "[4/4] Backend (8000), Frontend (3000) va Tunnel ishga tushirilmoqda..." -ForegroundColor Green

$BackendLog = Join-Path $RootDir ".backend.log"
$FrontendLog = Join-Path $RootDir ".frontend.log"

$BackendProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "`"$VenvPython`" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 > `"$BackendLog`" 2>&1" `
    -WorkingDirectory $RootDir -PassThru -WindowStyle Hidden

$FrontendProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm run dev -- --host 127.0.0.1 --port 3000 > `"$FrontendLog`" 2>&1" `
    -WorkingDirectory $FrontendDir -PassThru -WindowStyle Hidden

# 6. Tunnelni ishga tushirish (cloudflared bo'lsa u, bo'lmasa npx localtunnel)
$TunnelLog = Join-Path $RootDir ".tunnel.log"
if (Test-Path $TunnelLog) { Remove-Item $TunnelLog -Force }

if (Get-Command cloudflared -ErrorAction SilentlyContinue) {
    Write-Host "[TUNNEL] cloudflared ishga tushirilmoqda..." -ForegroundColor Cyan
    $TunnelProc = Start-Process -FilePath "cloudflared" `
        -ArgumentList "tunnel", "--url", "http://127.0.0.1:8000" `
        -RedirectStandardError $TunnelLog -PassThru -WindowStyle Hidden
} else {
    Write-Host "[TUNNEL] npx localtunnel ishga tushirilmoqda..." -ForegroundColor Cyan
    $TunnelProc = Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c", "npx --yes localtunnel --port 8000 > `"$TunnelLog`" 2>&1" `
        -WorkingDirectory $RootDir -PassThru -WindowStyle Hidden
}

# Tunnel URL chiqishini kutish (maksimum 25 soniya)
$TunnelUrl = $null
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Seconds 1
    if (Test-Path $TunnelLog) {
        $content = Get-Content $TunnelLog -Raw -ErrorAction SilentlyContinue
        if ($content -match "https://[a-zA-Z0-9\-\.]+\.(trycloudflare\.com|loca\.lt)") {
            $TunnelUrl = $matches[0]
            break
        }
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host " MLOps Factory muvaffaqiyatli ishga tushdi!" -ForegroundColor Green
Write-Host " Web Dashboard : http://127.0.0.1:3000/" -ForegroundColor White
Write-Host " Backend API   : http://127.0.0.1:8000/docs" -ForegroundColor White
if ($TunnelUrl) {
    Write-Host " Tunnel HTTPS  : $TunnelUrl" -ForegroundColor Yellow
    Write-Host ""
    Write-Host " Telegram Serverless Botga quyidagi buyruqni yuboring:" -ForegroundColor Cyan
    Write-Host " /set_backend $TunnelUrl" -ForegroundColor Yellow
} else {
    Write-Host " [OGOHLANTIRISH] Tunnel URL aniqlanmadi. .tunnel.log faylini tekshiring." -ForegroundColor Red
}
Write-Host "============================================================" -ForegroundColor Green
Write-Host "To'xtatish uchun shu oynada ENTER bosing..." -ForegroundColor Gray

try {
    Read-Host | Out-Null
} finally {
    Write-Host "Servislar to'xtatilmoqda..." -ForegroundColor Yellow
    foreach ($p in @($TunnelProc, $FrontendProc, $BackendProc)) {
        if ($p -and -not $p.HasExited) {
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        }
    }
    if (Test-Path $TunnelLog) { Remove-Item $TunnelLog -Force -ErrorAction SilentlyContinue }
    Write-Host "Barcha servislar to'xtatildi." -ForegroundColor Green
}
