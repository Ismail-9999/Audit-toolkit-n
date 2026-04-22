@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

:: Activate virtual environment
if not exist ".venv\Scripts\activate.bat" (
    echo.
    echo Creating virtual environment...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo ERROR: Failed to create virtual environment. Check Python is installed.
        pause
        exit /b 1
    )
    echo Installing dependencies...
    call .venv\Scripts\activate.bat
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo ERROR: Failed to install dependencies.
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

echo.
echo ============================================
echo   Audit Analytics - Planet Sport / Baker Tilly Majer
echo ============================================
echo.
echo   [1] Dashboard  (Streamlit browser interface)
echo   [2] CLI        (Generate Excel report directly)
echo   [3] Exit
echo.
set /p choice="Choose an option (1/2/3): "

if "%choice%"=="1" goto dashboard
if "%choice%"=="2" goto cli
if "%choice%"=="3" goto end

echo Invalid choice.
goto end

:dashboard
echo.
echo Starting Streamlit dashboard...
echo Open your browser at http://localhost:8501
echo Press Ctrl+C to stop.
echo.
python -m streamlit run app/dashboard.py
goto end

:cli
echo.
set /p input_path="Input file (CSV or Excel path): "
set /p output_path="Output Excel report path [output/rapport_audit.xlsx]: "
if "!output_path!"=="" set output_path=output\rapport_audit.xlsx
set /p materiality="Materiality threshold in MAD [50000]: "
if "!materiality!"=="" set materiality=50000
set /p client="Client name [Planet Sport]: "
if "!client!"=="" set client=Planet Sport

if not exist "output" mkdir output

echo.
echo Running audit pipeline...
echo.
python main.py --input "!input_path!" --output "!output_path!" --materiality !materiality! --client "!client!"

if %errorlevel%==0 (
    echo.
    echo Report saved to: !output_path!
) else (
    echo.
    echo ERROR: Audit pipeline failed. Check the input file and parameters.
)

:end
echo.
pause
endlocal