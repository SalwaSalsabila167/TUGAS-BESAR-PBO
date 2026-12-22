@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================
echo       PEMBUATAN INSTALLER BIZFLOW
echo ========================================
py -m pip install --upgrade pip
if errorlevel 1 goto gagal
py -m pip install -r requirements.txt
if errorlevel 1 goto gagal
py -m PyInstaller --noconfirm --clean BizFlow.spec
if errorlevel 1 goto gagal
echo.
echo BUILD SELESAI. Folder aplikasi ada di dist\BizFlow
 echo Selanjutnya buka file BizFlow_Setup.iss dengan Inno Setup Compiler.
pause
exit /b 0
:gagal
echo.
echo BUILD GAGAL. Salin pesan error di atas dan kirimkan ke ChatGPT.
pause
exit /b 1
