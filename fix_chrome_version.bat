@echo off
REM filepath: fix_chrome_version.bat
echo ========================================
echo FIX: Chrome Version Mismatch
echo ========================================

echo.
echo Step 1: Closing Chrome processes...
taskkill /F /IM chrome.exe 2>nul
taskkill /F /IM chromedriver.exe 2>nul
timeout /t 2 >nul

echo.
echo Step 2: Deleting ChromeDriver cache...
cd %APPDATA%
if exist undetected_chromedriver (
    rmdir /s /q undetected_chromedriver
    echo ✅ Cache deleted!
) else (
    echo ⚠️ Cache not found (already clean)
)

echo.
echo Step 3: Updating undetected-chromedriver...
pip uninstall undetected-chromedriver -y
pip install undetected-chromedriver --upgrade

echo.
echo Step 4: Checking Chrome version...
reg query "HKEY_CURRENT_USER\Software\Google\Chrome\BLBeacon" /v version

echo.
echo ========================================
echo FIX COMPLETED!
echo ========================================
echo.
echo Next steps:
echo 1. Restart your terminal/IDE
echo 2. Run: python main_gui.py
echo 3. Test with 1 account first
echo.
pause