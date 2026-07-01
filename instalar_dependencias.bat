@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"

if not exist "logs" mkdir "logs"
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do set "STAMP=%%i"
set "LOG_FILE=logs\instalacion_%STAMP%.log"
set "PYTHON_CMD="

call :log "===================================="
call :log "  INSTALADOR MINI SISTEMA ETL"
call :log "===================================="
call :log "Log de instalacion: %LOG_FILE%"
call :log ""

call :log "[INFO] Verificando carpeta del proyecto..."
if not exist "app.py" call :fail "No se encontro app.py. Es necesario porque contiene el dashboard principal. Solucion: ejecuta este BAT desde la carpeta del proyecto."
if not exist "requirements.txt" call :fail "No se encontro requirements.txt. Es necesario para instalar dependencias. Solucion: restaura este archivo desde el repositorio."
if not exist ".env.example" call :fail "No se encontro .env.example. Es necesario para crear .env sin credenciales reales. Solucion: restaura este archivo desde el repositorio."

for %%d in ("data" "data\entrada" "data\salida" "logs") do (
    if not exist "%%~d" (
        call :log "[INFO] Creando carpeta necesaria: %%~d"
        mkdir "%%~d"
    )
)
call :log "[OK] Archivos y carpetas base verificados."

call :log "[INFO] Verificando conexion a internet..."
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri 'https://pypi.org' -TimeoutSec 8 | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
    call :fail "No hay conexion a internet. No se pueden descargar Python ni dependencias. Solucion: conectate a internet y vuelve a ejecutar este instalador."
)
call :log "[OK] Conexion a internet detectada."

call :log "[INFO] Buscando Python 3.10 o superior..."
call :check_python "python"
if not defined PYTHON_CMD call :check_python "py"
if not defined PYTHON_CMD call :check_python "py -3"

if not defined PYTHON_CMD (
    call :log "[AVISO] No se encontro Python 3.10 o superior."
    call :install_python
    call :log "[INFO] Verificando Python despues de intentar instalar..."
    call :check_python "python"
    if not defined PYTHON_CMD call :check_python "py"
    if not defined PYTHON_CMD call :check_python "py -3"
)

if not defined PYTHON_CMD (
    call :fail "Python pudo haberse instalado correctamente, pero Windows aun no actualizo el PATH. Cierra esta ventana y vuelve a ejecutar instalar_dependencias.bat. Si persiste, instala Python 3.10+ desde python.org y marca Add python.exe to PATH."
)

call :log "[OK] Python seleccionado: %PYTHON_CMD%"
%PYTHON_CMD% --version >> "%LOG_FILE%" 2>&1

call :log "[INFO] Verificando pip..."
%PYTHON_CMD% -m pip --version >nul 2>&1
if errorlevel 1 (
    call :log "[AVISO] pip no esta disponible. Intentando instalar con ensurepip..."
    %PYTHON_CMD% -m ensurepip --upgrade >> "%LOG_FILE%" 2>&1
    if errorlevel 1 call :fail "No se pudo instalar pip. Causa probable: instalacion incompleta de Python. Solucion: reinstala Python 3.10+ marcando Add python.exe to PATH."
)
call :log "[OK] pip disponible."

call :log "[INFO] Creando o reutilizando entorno virtual venv..."
if not exist "venv\Scripts\activate.bat" (
    %PYTHON_CMD% -m venv venv >> "%LOG_FILE%" 2>&1
    if errorlevel 1 call :fail "No se pudo crear venv. Causa probable: Python sin modulo venv o permisos insuficientes. Solucion: reinstala Python o ejecuta en una carpeta con permisos."
) else (
    call :log "[OK] venv ya existe. Se reutilizara."
)

call :log "[INFO] Activando entorno virtual..."
call "venv\Scripts\activate.bat" >> "%LOG_FILE%" 2>&1
if errorlevel 1 call :fail "No se pudo activar venv. Solucion: borra la carpeta venv y vuelve a ejecutar instalar_dependencias.bat."
call :log "[OK] Entorno virtual activo."

call :log "[INFO] Actualizando pip, setuptools y wheel..."
python -m pip install --upgrade pip setuptools wheel >> "%LOG_FILE%" 2>&1
if errorlevel 1 call :fail "No se pudieron actualizar pip, setuptools y wheel. Causa probable: internet, permisos o antivirus. Solucion: revisa conexion y vuelve a ejecutar."

call :log "[INFO] Instalando dependencias desde requirements.txt..."
python -m pip install -r requirements.txt >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    call :log "[AVISO] Fallo la instalacion. Reintentando despues de actualizar herramientas base..."
    python -m pip install --upgrade pip setuptools wheel >> "%LOG_FILE%" 2>&1
    python -m pip install -r requirements.txt >> "%LOG_FILE%" 2>&1
    if errorlevel 1 call :fail "No se pudieron instalar las dependencias. Puede ser internet, permisos, antivirus o una dependencia mal escrita."
)
call :log "[OK] Dependencias instaladas."

call :verify_libraries

call :log "[INFO] Verificando Streamlit..."
python -m streamlit --version >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    call :log "[AVISO] Streamlit no funciona. Intentando reinstalar..."
    python -m pip install --upgrade streamlit >> "%LOG_FILE%" 2>&1
    python -m streamlit --version >> "%LOG_FILE%" 2>&1
    if errorlevel 1 call :fail "Streamlit no pudo ejecutarse. Solucion: revisa el log, internet y permisos del entorno virtual."
)
call :log "[OK] Streamlit funciona correctamente."

call :log "[INFO] Verificando archivo .env..."
if not exist ".env" (
    copy ".env.example" ".env" >nul
    call :log "[AVISO] Se creo el archivo .env. Debes abrirlo y colocar tus credenciales reales de MySQL."
) else (
    call :log "[OK] Archivo .env encontrado."
)

findstr /C:"MYSQL_PASSWORD=tu_password_aqui" ".env.example" >nul 2>&1
if errorlevel 1 call :fail ".env.example no tiene el placeholder seguro MYSQL_PASSWORD=tu_password_aqui. Solucion: corrige .env.example antes de publicar."
call :log "[OK] .env.example no contiene contrasena real."

call :log "[INFO] MySQL es opcional para usar el dashboard."
call :check_mysql_optional

call :log ""
call :log "===================================="
call :log "  INSTALACION COMPLETADA"
call :log "===================================="
call :log "[OK] Puedes abrir el dashboard con abrir_dashboard.bat"
call :log "[INFO] Si quieres usar MySQL, edita .env con credenciales validas."
echo.
pause
exit /b 0

:check_python
set "CANDIDATE=%~1"
%CANDIDATE% --version >nul 2>&1
if errorlevel 1 exit /b 1
%CANDIDATE% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 (
    call :log "[AVISO] Se encontro %CANDIDATE%, pero es menor a Python 3.10."
    exit /b 1
)
set "PYTHON_CMD=%CANDIDATE%"
exit /b 0

:install_python
call :log "[INFO] Intentando instalar Python 3.12 con winget..."
winget --version >nul 2>&1
if not errorlevel 1 (
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements >> "%LOG_FILE%" 2>&1
    if not errorlevel 1 (
        call :log "[OK] winget termino la instalacion de Python."
        exit /b 0
    )
    call :log "[AVISO] winget no pudo instalar Python."
) else (
    call :log "[AVISO] winget no esta disponible."
)

call :log "[INFO] Intentando descargar instalador oficial de Python 3.12 con PowerShell..."
if not exist "temp_installers" mkdir "temp_installers"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe' -OutFile 'temp_installers\python-3.12.8-amd64.exe'; exit 0 } catch { exit 1 }" >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    call :log "[ERROR] No se pudo descargar el instalador oficial de Python."
    exit /b 1
)

call :log "[INFO] Ejecutando instalador de Python en modo silencioso..."
"temp_installers\python-3.12.8-amd64.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0 >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    call :log "[ERROR] No se pudo ejecutar el instalador de Python."
    exit /b 1
)
call :log "[OK] Instalador de Python ejecutado."
exit /b 0

:verify_libraries
call :log "[INFO] Verificando librerias principales..."
python -c "import pandas, openpyxl, streamlit, plotly, dotenv, sqlalchemy, pymysql, reportlab, mysql.connector" >> "%LOG_FILE%" 2>&1
if not errorlevel 1 (
    call :log "[OK] Librerias principales disponibles."
    exit /b 0
)

call :log "[AVISO] Faltan librerias. Intentando instalar dependencias nuevamente..."
python -m pip install -r requirements.txt >> "%LOG_FILE%" 2>&1
python -c "import pandas, openpyxl, streamlit, plotly, dotenv, sqlalchemy, pymysql, reportlab, mysql.connector" >> "%LOG_FILE%" 2>&1
if errorlevel 1 call :fail "No se pudieron importar todas las librerias principales. Revisa requirements.txt y el log de instalacion."
call :log "[OK] Librerias principales disponibles despues del reintento."
exit /b 0

:check_mysql_optional
findstr /C:"MYSQL_PASSWORD=tu_password_aqui" ".env" >nul 2>&1
if not errorlevel 1 (
    call :log "[AVISO] MySQL no esta configurado todavia. El dashboard funciona para limpiar datos y generar reportes."
    exit /b 0
)

python -c "import os, mysql.connector; from dotenv import load_dotenv; load_dotenv('.env'); conn=mysql.connector.connect(host=os.getenv('MYSQL_HOST','localhost'), port=int(os.getenv('MYSQL_PORT','3306')), user=os.getenv('MYSQL_USER'), password=os.getenv('MYSQL_PASSWORD'), database=os.getenv('MYSQL_DATABASE'), connection_timeout=5); conn.close()" >> "%LOG_FILE%" 2>&1
if errorlevel 1 (
    call :log "[AVISO] No se pudo conectar a MySQL. El dashboard funcionara para limpiar datos y generar reportes, pero la carga a MySQL requiere servidor activo y credenciales validas."
) else (
    call :log "[OK] Conexion opcional a MySQL exitosa."
)
exit /b 0

:log
echo %~1
>> "%LOG_FILE%" echo [%date% %time%] %~1
exit /b 0

:fail
call :log "[ERROR] %~1"
echo.
echo La instalacion no pudo continuar.
echo Revisa el log: %LOG_FILE%
echo.
pause
goto :fatal_exit

:fatal_exit
exit /b 1
