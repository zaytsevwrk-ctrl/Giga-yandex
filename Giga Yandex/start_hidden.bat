@echo off
echo Запускаю бота в фоновом режиме...

REM Останавливаем существующие процессы
taskkill /F /IM python.exe >nul 2>&1
timeout /t 2 /nobreak >nul

REM Запускаем бота в скрытом окне
start /min pythonw giga_bot.py

echo Бот запущен в фоне!
echo Для остановки используйте: stop_hidden.bat
timeout /t 3 /nobreak >nul
