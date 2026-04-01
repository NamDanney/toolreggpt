@echo off
REM filepath: build.bat
echo ========================================
echo Building RegGPT Tool v2.0
echo ========================================

REM Clean old builds
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM Build with spec
pyinstaller RegGPT_Tool.spec

REM Create output folder
mkdir dist\RegGPT_Tool\output

REM Copy README
echo Creating README...
(
echo ================================================================================
echo                     TOOL RegGPT - ClonzenTeam v2.0
echo ================================================================================
echo.
echo Lien he: Zalo 0389032527
echo.
echo HUONG DAN:
echo 1. Double click "RegGPT_Tool.exe"
echo 2. Nhap so luong tai khoan
echo 3. Chon threads ^(khuyen nghi: 3^)
echo 4. Upload file proxy ^(neu co^)
echo 5. Click "Bat Dau"
echo.
echo YEU CAU:
echo - Windows 10/11
echo - Google Chrome da cai
echo - RAM: 4GB+
echo.
echo LUU Y:
echo - KHONG xoa folder "_internal/"
echo - Ket qua luu trong folder "output/"
echo.
echo ================================================================================
) > dist\RegGPT_Tool\README.txt

echo.
echo ========================================
echo BUILD COMPLETED!
echo ========================================
echo.
echo Output: dist\RegGPT_Tool\
echo Executable: dist\RegGPT_Tool\RegGPT_Tool.exe
echo.
pause