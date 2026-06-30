@echo off
setlocal

cd /d "%~dp0"

echo ====================================
echo   INSTALADOR MINI SISTEMA ETL
echo ====================================
echo.

set "PYTHON_CMD="

echo [1/7] Verificando si Python esta instalado...
python --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    echo Python detectado con el comando python.
) else (
    py --version >nul 2>&1
    if not errorlevel 1 (
        set "PYTHON_CMD=py -3"
        echo Python detectado con el lanzador py.
    )
)

if "%PYTHON_CMD%"=="" (
    echo Python no fue encontrado con python ni con py.
    echo.
    echo [2/7] Intentando instalar Python 3.12 con winget...
    winget --version >nul 2>&1
    if errorlevel 1 (
        echo Winget no esta disponible en este equipo.
        echo Instala Python manualmente desde https://www.python.org/
        echo Durante la instalacion marca la opcion "Add python.exe to PATH".
        echo Luego vuelve a ejecutar este instalador.
        echo.
        pause
        exit /b 1
    )

    winget install -e --id Python.Python.3.12
    if errorlevel 1 (
        echo No se pudo instalar Python automaticamente con winget.
        echo Instala Python manualmente desde https://www.python.org/
        echo Durante la instalacion marca la opcion "Add python.exe to PATH".
        echo Luego vuelve a ejecutar este instalador.
        echo.
        pause
        exit /b 1
    )

    echo.
    echo [3/7] Verificando Python despues de la instalacion...
    python --version >nul 2>&1
    if not errorlevel 1 (
        set "PYTHON_CMD=python"
        echo Python ya esta disponible con el comando python.
    ) else (
        py --version >nul 2>&1
        if not errorlevel 1 (
            set "PYTHON_CMD=py -3"
            echo Python ya esta disponible con el lanzador py.
        )
    )
)

if "%PYTHON_CMD%"=="" (
    echo Python se instalo o intento instalarse, pero aun no esta disponible.
    echo Cierra esta ventana, abre una nueva terminal y vuelve a ejecutar este BAT.
    echo Si el problema continua, instala Python desde https://www.python.org/
    echo y marca la opcion "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

echo.
echo Comando de Python seleccionado: %PYTHON_CMD%
%PYTHON_CMD% --version
echo.

echo [4/7] Creando entorno virtual venv...
if not exist "venv\Scripts\activate.bat" (
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo No se pudo crear el entorno virtual venv.
        echo Verifica que Python este instalado correctamente.
        echo.
        pause
        exit /b 1
    )
) else (
    echo El entorno virtual venv ya existe. Se reutilizara.
)

echo.
echo [5/7] Activando entorno virtual...
call "venv\Scripts\activate.bat"
if errorlevel 1 (
    echo No se pudo activar el entorno virtual.
    echo Puedes borrar la carpeta venv y volver a ejecutar este instalador.
    echo.
    pause
    exit /b 1
)

echo.
echo [6/7] Actualizando pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo No se pudo actualizar pip.
    echo Revisa tu conexion a internet o permisos del entorno.
    echo.
    pause
    exit /b 1
)

echo.
echo [7/7] Instalando dependencias desde requirements.txt...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Ocurrio un error al instalar las dependencias.
    echo Revisa tu conexion a internet y vuelve a ejecutar este instalador.
    echo.
    pause
    exit /b 1
)

echo.
echo ====================================
echo   INSTALACION COMPLETADA
echo ====================================
echo Ahora puedes abrir el dashboard con abrir_dashboard.bat
echo o ejecutar la consola con ejecutar_programa.bat
echo.
pause

endlocal
