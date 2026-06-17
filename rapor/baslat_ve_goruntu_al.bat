@echo off
chcp 65001 >nul
echo IsoCDR — Proje baslatma ve ekran goruntuleri
echo.

start "IsoCDR Backend" cmd /k "cd /d %~dp0..\backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
timeout /t 4 /nobreak >nul

start "IsoCDR Frontend" cmd /k "cd /d %~dp0..\frontend && npm run dev"
echo Backend: http://localhost:8000/docs
echo Frontend: http://localhost:5173
echo.
echo 15 saniye bekleniyor...
timeout /t 15 /nobreak >nul

cd /d %~dp0
python capture_screenshots.py
python build_bitirme_raporu.py
echo.
echo Rapor: %~dp0IsoCDR_Bitirme_Projesi_Raporu.docx
pause
