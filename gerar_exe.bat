@echo off
title Gerador de Executavel - Calculadora Precificacao RTC Pro
cd /d "%~dp0"

echo ============================================================================
echo  1. Verificando instalacao do Python...
echo ============================================================================
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] Python nao encontrado no PATH!
    echo Instale pelo CMD com: winget install -e --id Python.Python.3.12
    pause
    exit /b 1
)

echo.
echo ============================================================================
echo  2. Executando Suite de Testes Automatizados (Validacao LC 214/2025)...
echo ============================================================================
python -m unittest discover -s tests -p "test_*.py" -v
if %errorlevel% neq 0 (
    echo [ERRO] Falha nos testes automatizados! Abortando compilacao.
    pause
    exit /b 1
)

echo.
echo ============================================================================
echo  3. Instalando/Verificando PyInstaller...
echo ============================================================================
pip install pyinstaller --quiet

echo.
echo ============================================================================
echo  4. Compilando Calculadora_Precificacao_RTC_Pro.exe...
echo ============================================================================
pyinstaller --noconfirm --onefile --windowed --name "Calculadora_Precificacao_RTC_Pro" --paths "." main.py

echo.
echo ============================================================================
echo  CONCLUIDO COM SUCESSO!
echo  Seu executavel esta pronto em:
echo  dist\Calculadora_Precificacao_RTC_Pro.exe
echo ============================================================================
pause
