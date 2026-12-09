@echo off
REM ============================================================
REM  COVER AUDIO TOOL - INSTALLER (chay 1 lan duy nhat)
REM  Tao virtual env + cai dependencies + torch CUDA.
REM  Yeu cau: Python 3.10-3.11 da cai (tick "Add to PATH").
REM ============================================================
setlocal
cd /d "%~dp0"

echo.
echo ============================================================
echo   COVER AUDIO TOOL - Dang cai dat...
echo ============================================================
echo.

REM --- Tim Python 3.11 / 3.10 ban 64-bit (Windows 10 / 11) ---
REM Thu "py" launcher truoc (may cai nhieu ban Python van chon dung ban).
set "PY="
py -3.11-64 -c "import sys" >nul 2>&1
if not errorlevel 1 goto :py311
py -3.10-64 -c "import sys" >nul 2>&1
if not errorlevel 1 goto :py310
python -c "import sys,struct; sys.exit(0 if sys.version_info[:2] in [(3,10),(3,11)] and struct.calcsize('P')==8 else 1)" >nul 2>&1
if not errorlevel 1 goto :pyplain
echo [LOI] Khong tim thay Python 3.11 (hoac 3.10) ban 64-bit.
echo Hay cai Python 3.11 "Windows installer (64-bit)" tu
echo   https://www.python.org/downloads/release/python-3119/
echo Nho tick "Add Python to PATH" khi cai. (Windows 7 / 32-bit khong ho tro.)
pause
exit /b 1
:py311
set "PY=py -3.11-64"
goto :py_ok
:py310
set "PY=py -3.10-64"
goto :py_ok
:pyplain
set "PY=python"
:py_ok
echo Dung Python:
%PY% --version

echo [1/5] Tao virtual environment (.venv)...
if not exist ".venv" (
    %PY% -m venv .venv
    if errorlevel 1 (
        echo [LOI] Khong tao duoc virtual env.
        pause
        exit /b 1
    )
) else (
    echo       .venv da ton tai - bo qua.
)

echo [2/5] Nang cap pip...
call .venv\Scripts\python.exe -m pip install --upgrade pip

echo [3/5] Cai PyTorch (CUDA 12.1 - can GPU NVIDIA)...
echo       (Neu may KHONG co GPU NVIDIA, xoa " --index-url ..." de dung ban CPU - se cham hon)
call .venv\Scripts\pip.exe install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu121
if errorlevel 1 (
    echo [CANH BAO] Cai torch CUDA that bai. Thu ban CPU...
    call .venv\Scripts\pip.exe install torch==2.5.1 torchaudio==2.5.1
)

echo [4/5] Cai cac thu vien con lai (co the mat vai phut)...
call .venv\Scripts\pip.exe install -r requirements.txt
if errorlevel 1 (
    echo [LOI] Cai dependencies that bai.
    pause
    exit /b 1
)

echo [5/5] Cai trinh duyet Chromium cho Playwright (tu dong hoa Gemini/Suno)...
call .venv\Scripts\python.exe -m playwright install chromium
if errorlevel 1 (
    echo [CANH BAO] Cai Chromium that bai - chay lai: .venv\Scripts\python.exe -m playwright install chromium
)

REM --- Kiem tra ffmpeg (bat buoc cho ghep video / tron nhac) ---
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [CANH BAO] Khong tim thay ffmpeg trong PATH.
    echo   Cai bang lenh:  winget install Gyan.FFmpeg
    echo   hoac tai tu https://www.gyan.dev/ffmpeg/builds/ roi them thu muc bin vao PATH.
)

REM --- Tao file .env neu chua co ---
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo.
        echo [!] Da tao file .env tu mau. Mo .env va dien OPENAI_API_KEY neu can dung AI.
    )
)

REM --- File .exe mo tool trong cua so ung dung + loi tat Desktop ---
echo.
echo Tao CoverMusic.exe va loi tat ngoai Desktop...
powershell -NoProfile -ExecutionPolicy Bypass -File "launcher_exe\setup_app.ps1" -Dir "%CD%"

echo.
echo ============================================================
echo   CAI DAT XONG! Bam dup "Cover Music by Lucas Studio" ngoai Desktop
echo   (hoac CoverMusic.exe / start.bat trong thu muc nay).
echo ============================================================
echo.
pause
endlocal
