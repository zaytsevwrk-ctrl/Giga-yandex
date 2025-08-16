@echo off
echo ========================================
echo Запуск Giga Bot - Технический консультант
echo ========================================

:check_processes
echo Проверяю запущенные процессы Python...
tasklist /FI "IMAGENAME eq python.exe" 2>NUL | find /I "python.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo Найдены запущенные процессы Python. Останавливаю...
    taskkill /F /IM python.exe >NUL 2>&1
    timeout /t 3 /nobreak >NUL
    goto check_processes
)

echo Все процессы Python остановлены.
echo.
echo Запускаю бота...
echo.
python giga_bot.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Бот завершился с ошибкой. Нажмите любую клавишу для перезапуска...
    pause >NUL
    goto check_processes
)

echo.
echo Бот остановлен. Нажмите любую клавишу для выхода...
pause >NUL

