@echo off
setlocal

cd /d "%~dp0"

echo ====================================
echo      DASHBOARD MINI SISTEMA ETL
echo ====================================
echo.

if not exist "venv\Scripts\activate.bat" (
    echo No se encontro el entorno virtual venv.
    echo Ejecuta primero instalar_dependencias.bat para instalar dependencias.
    echo.
    pause
    exit /b 1
)

echo Activando entorno virtual...
call "venv\Scripts\activate.bat"
if errorlevel 1 (
    echo No se pudo activar el entorno virtual.
    echo Verifica que la carpeta venv exista correctamente.
    echo.
    pause
    exit /b 1
)

python --version >nul 2>&1
if errorlevel 1 (
    echo El Python del entorno virtual no se pudo ejecutar.
    echo Vuelve a crear el entorno ejecutando instalar_dependencias.bat.
    echo.
    pause
    exit /b 1
)

python -c "import streamlit, pandas, openpyxl, dotenv, mysql.connector, sqlalchemy, pymysql, plotly, reportlab" >nul 2>&1
if errorlevel 1 (
    echo Streamlit no esta instalado o faltan dependencias principales.
    echo Ejecuta instalar_dependencias.bat y vuelve a intentar.
    echo.
    pause
    exit /b 1
)

echo Abriendo dashboard con Streamlit...
echo.
python -m streamlit run app.py

echo.
pause

endlocal
