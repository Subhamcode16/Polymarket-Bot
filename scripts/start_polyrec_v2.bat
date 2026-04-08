@echo off
:: ============================================================
:: POLYREC V2 - ONE-CLICK LAUNCHER
:: Loads .env vars, then starts the bot in a visible window
:: ============================================================

title Polyrec V2 Bot - Trading Engine

:: Change to script directory
cd /d "%~dp0"

:: Load environment variables from .env file
for /f "usebackq tokens=1,* delims==" %%A in ("..\.env") do (
    if not "%%A"=="" if not "%%A:~0,1%"=="#" (
        set "%%A=%%B"
    )
)

echo.
echo  ==========================================
echo   POLYREC V2 PRODUCTION BOT
echo  ==========================================
echo   Mode    : DRY RUN (safe - no real money)
echo   Logs    : polyrec_bot.log
echo   Monitor : claude_debug_agent.py (6h)
echo  ==========================================
echo.

python polyrec_v2_production.py

if errorlevel 1 (
    echo.
    echo [ERROR] Bot exited with errors. Check polyrec_bot.log
    pause
)
