@echo off
echo Останавливаю скрытого бота...

REM Останавливаем все процессы Python
taskkill /F /IM python.exe >nul 2>&1
taskkill /F /IM pythonw.exe >nul 2>&1

echo Готово! Бот остановлен.
timeout /t 2 /nobreak >nul
