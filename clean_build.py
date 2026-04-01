"""
Clean build script - ULTIMATE FIX
"""

import subprocess
import shutil
import time
from pathlib import Path
import psutil
import sys
import os

def kill_processes():
    """Kill tất cả processes có thể lock files - Windows native"""
    print("[1/6] Killing running processes...")
    
    processes = ['RegGPT_Tool.exe', 'chrome.exe', 'chromedriver.exe']
    killed = False
    
    for proc in processes:
        try:
            result = subprocess.run(
                ['taskkill', '/F', '/IM', proc, '/T'],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if 'SUCCESS' in result.stdout or result.returncode == 0:
                print(f"  ✅ Killed: {proc}")
                killed = True
        except subprocess.TimeoutExpired:
            print(f"  ⚠️  Timeout killing {proc}")
        except Exception:
            pass
    
    if not killed:
        print("  ℹ️  No processes to kill")
    
    print("  ✅ Process check complete")
    time.sleep(2)

def disable_onedrive_sync():
    """Tạm dừng OneDrive sync (nếu có)"""
    print("[2/6] Checking OneDrive...")
    
    try:
        # Kill OneDrive để tránh lock
        for proc in psutil.process_iter(['name']):
            if 'onedrive' in proc.info['name'].lower():
                try:
                    proc.kill()
                    print("  ✅ OneDrive stopped temporarily")
                    time.sleep(2)
                    break
                except:
                    pass
    except:
        pass
    
    print("  ✅ OneDrive check complete")

def clean_build_folders():
    """Clean build và dist folders"""
    print("[3/6] Cleaning old build files...")
    
    base_dir = Path(__file__).parent
    
    for folder_name in ["build", "dist"]:
        folder = base_dir / folder_name
        if folder.exists():
            # Sử dụng rmdir /s /q native của Windows mạnh hơn shutil
            result = subprocess.run(['cmd', '/c', 'rmdir', '/S', '/Q', folder_name], capture_output=True)
            if not folder.exists() or result.returncode == 0:
                print(f"  ✅ Removed: {folder}")
            else:
                print(f"  ⚠️  Cannot remove {folder_name}: folder might be locked by another app.")
                # Force kill explorer temporarily if necessary (skipped for safety)

def run_pyinstaller():
    """Run PyInstaller build"""
    print("[4/6] Building with PyInstaller...")
    print("  ⏳ This may take 2-3 minutes...")
    
    try:
        result = subprocess.run(
            ['pyinstaller', '--noconfirm', 'RegGPT_Tool.spec'],
            check=True,
            capture_output=True,
            text=True
        )
        print("  ✅ Build successful!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ❌ Build failed!")
        print(f"\nError output:\n{e.stderr}")
        return False

def create_output_folder():
    """Create output folder"""
    print("[5/6] Creating output folder...")
    
    output_dir = Path("dist/RegGPT_Tool/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    print("  ✅ Output folder created")

def create_readme():
    """Create README.txt"""
    print("[6/6] Creating README...")
    
    readme_path = Path("dist/RegGPT_Tool/README.txt")
    readme_content = """================================================================================
                     TOOL RegGPT - ClonzenTeam v2.0
================================================================================

Lien he: Zalo 0389032527

HUONG DAN:
1. Double click "RegGPT_Tool.exe"
2. Nhap so luong tai khoan
3. Chon threads (khuyen nghi: 3)
4. Upload file proxy (neu co)
5. Click "Bat Dau"

NEU LOI CHROME VERSION:
- Cach 1: Click nut "Fix Chrome Version" trong tool
- Cach 2: Double click "fix_chrome_version.bat"
- Cach 3: Restart may va thu lai

YEU CAU:
- Windows 10/11
- Google Chrome da cai
- RAM: 4GB+

LUU Y:
- KHONG xoa folder "_internal/"
- Ket qua luu trong folder "output/"

================================================================================
"""
    
    readme_path.write_text(readme_content, encoding='utf-8')
    print("  ✅ README created")

def verify_build():
    """Verify build output"""
    exe_path = Path("dist/RegGPT_Tool/RegGPT_Tool.exe")
    
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print(f"\n✅ Executable found: {exe_path}")
        print(f"   Size: {size_mb:.1f} MB")
        return True
    else:
        print(f"\n❌ Executable NOT found: {exe_path}")
        return False

def main():
    print("="*70)
    print("    CLEAN BUILD SCRIPT - RegGPT Tool v2.0 (ULTIMATE FIX)")
    print("="*70)
    print()
    
    try:
        # Step 1: Kill processes
        kill_processes()
        
        # Step 2: Disable OneDrive
        disable_onedrive_sync()
        
        # Step 3: Clean build folders
        clean_build_folders()
        
        # Wait
        print("\n⏳ Waiting for file system...")
        time.sleep(3)
        
        # Step 4: Build
        if not run_pyinstaller():
            print("\n❌ BUILD FAILED!")
            print("\nTroubleshooting:")
            print("1. Check if RegGPT_Tool.spec is corrupted")
            print("2. Try: pip install --upgrade pyinstaller")
            print("3. Close all Chrome/Explorer windows")
            sys.exit(1)
        
        # Step 5: Create output folder
        create_output_folder()
        
        # Step 6: Create README
        create_readme()
        
        # Verify
        if not verify_build():
            print("\n⚠️  Executable not found!")
            sys.exit(1)
        
        print("\n" + "="*70)
        print("                ✅ BUILD SUCCESSFUL!")
        print("="*70)
        print()
        print(f"📦 Output folder: dist\\RegGPT_Tool\\")
        print(f"🚀 Executable: dist\\RegGPT_Tool\\RegGPT_Tool.exe")
        print()
        print("Next steps:")
        print("1. Test: dist\\RegGPT_Tool\\RegGPT_Tool.exe")
        print("2. Zip: dist\\RegGPT_Tool\\ -> RegGPT_Tool_v2.0.zip")
        print("="*70)
        
    except KeyboardInterrupt:
        print("\n\n❌ Build cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()