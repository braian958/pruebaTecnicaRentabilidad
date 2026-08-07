@echo off
REM ============================================================
REM  Ejecutar Reconciliacion de Pagos
REM  Activa el entorno virtual (venv) y corre main.py
REM ============================================================

setlocal

REM Ir a la carpeta donde esta este .bat
cd /d "%~dp0"

echo ============================================================
echo   Reconciliacion de Pagos
echo ============================================================
echo.

REM --- Si main.py no esta aqui pero si en una subcarpeta
REM     "reconciliacion-pagos", entrar ahi automaticamente ---
if not exist "main.py" (
    if exist "reconciliacion-pagos\main.py" (
        cd /d "%~dp0reconciliacion-pagos"
    )
)

REM --- Verificar que exista main.py en la carpeta actual ---
if not exist "main.py" (
    echo [ERROR] No se encontro "main.py" ni aqui ni en una subcarpeta "reconciliacion-pagos".
    echo Carpeta actual: %cd%
    echo.
    pause
    exit /b 1
)

REM --- Verificar que exista el entorno virtual ---
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] No se encontro el entorno virtual en "venv\Scripts\activate.bat"
    echo Carpeta actual: %cd%
    echo Verifica que la carpeta "venv" este junto a main.py.
    echo.
    pause
    exit /b 1
)

echo Activando entorno virtual...
call "venv\Scripts\activate.bat"

if errorlevel 1 (
    echo [ERROR] No se pudo activar el entorno virtual.
    pause
    exit /b 1
)

echo Entorno virtual activado.
echo.

REM --- Instalar dependencias ---
echo Instalando dependencias desde requirements.txt...
echo.
python -m pip install -r requirements.txt

if errorlevel 1 (
    echo [ERROR] No se pudieron instalar las dependencias.
    pause
    exit /b 1
)

echo Dependencias instaladas correctamente.
echo.

echo Iniciando aplicacion...
echo.
python main.py

set EXIT_CODE=%ERRORLEVEL%

echo.
if %EXIT_CODE% NEQ 0 (
    echo ============================================================
    echo   La aplicacion finalizo con errores ^(codigo %EXIT_CODE%^).
    echo ============================================================
) else (
    echo ============================================================
    echo   La aplicacion finalizo correctamente.
    echo ============================================================
)

echo.
pause

endlocal