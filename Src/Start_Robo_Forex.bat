@echo off
title Robo Forex - Executor Automático
color 0A

echo ==========================================
echo         INICIANDO ROBO FOREX V2
echo ==========================================
echo.

:: CAMINHO BASE DO PROJETO
cd /d "C:\Users\oi\Documents\Robo_Forex_v2\Robo_ForexMT5\Src"

:: ATIVAR AMBIENTE ANACONDA
echo Ativando ambiente Anaconda...
call "C:\Users\oi\anaconda3\Scripts\activate.bat" base

echo Ambiente ativado!
echo.

:: INICIAR O ROBÔ (usa config.json automaticamente)
echo Iniciando MAIN...
start "Robo Forex - MAIN" cmd /k "python main.py"

:: AGUARDA UM POUCO PARA DEPOIS INICIAR O DASHBOARD
timeout /t 5 >nul

:: EXECUTA O DASHBOARD
echo Iniciando Dashboard Pro...
start "Dashboard Pro" cmd /k "streamlit run DashboardPro.py --server.port 8501"

echo.
echo ==========================================
echo    >>> Tudo iniciado com sucesso! <<<
echo ==========================================
pause
