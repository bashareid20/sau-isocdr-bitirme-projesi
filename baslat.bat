@echo off
chcp 65001 >nul
title IsoCDR — Proje Baslatma
echo.
echo  ╔══════════════════════════════════════════╗
echo  ║   IsoCDR — Zero-Trust CDR Engine         ║
echo  ╚══════════════════════════════════════════╝
echo.

cd /d "%~dp0"

echo [1/3] Demo dosyalari kontrol ediliyor...
if not exist "demo\ornekler\01_tehlikeli_fatura.docx" (
    python demo\olustur_ornek_dosyalar.py
)

echo [2/3] Backend baslatiliyor (port 8000)...
start "IsoCDR Backend" cmd /k "cd /d %~dp0backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak >nul

echo [3/3] Frontend baslatiliyor (port 5173)...
start "IsoCDR Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo  Backend API : http://localhost:8000/docs
echo  Frontend UI : http://localhost:5173
echo  Demo rehber : demo\JURI_DEMO_SENARYOSU.md
echo.
echo  Tarayiciyi acmak icin 10 saniye bekleniyor...
timeout /t 10 /nobreak >nul
start http://localhost:5173
echo.
echo  Hazir! Juri sunumu icin demo\JURI_DEMO_SENARYOSU.md dosyasini acin.
pause
