"""
Script đóng gói RegGPT Tool thành file .exe
Sử dụng PyInstaller với cấu hình tối ưu
"""

import PyInstaller.__main__
import shutil
from pathlib import Path

# Cấu hình
APP_NAME = "RegGPT_Tool"
ICON_PATH = "icon.ico"  # Nếu có icon (tùy chọn)
VERSION = "2.0.0"

# ===== PyInstaller Arguments =====
args = [
    'main_gui.py',  # Entry point
    
    # ===== OUTPUT =====
    '--name=' + APP_NAME,
    '--onedir',  # Tạo folder (nhanh hơn --onefile)
    # '--onefile',  # Uncomment nếu muốn 1 file .exe duy nhất (chậm hơn)
    
    # ===== ICON (nếu có) =====
    # f'--icon={ICON_PATH}',  # Uncomment nếu có file icon.ico
    
    # ===== HIDDEN IMPORTS =====
    '--hidden-import=PyQt5',
    '--hidden-import=PyQt5.QtCore',
    '--hidden-import=PyQt5.QtGui',
    '--hidden-import=PyQt5.QtWidgets',
    '--hidden-import=selenium',
    '--hidden-import=undetected_chromedriver',
    '--hidden-import=requests',
    '--hidden-import=pyotp',
    '--hidden-import=PIL',
    '--hidden-import=pyzbar',
    '--hidden-import=pyperclip',
    
    # ===== DATA FILES =====
    '--add-data=data;data',  # Thêm folder data
    # '--add-data=config.py;.',  # Config sẽ được tự động include
    
    # ===== OPTIONS =====
    '--noconfirm',  # Không hỏi confirm
    '--clean',  # Clean trước khi build
    '--windowed',  # Không hiện console (GUI only)
    # '--noconsole',  # Tương tự --windowed
    
    # ===== OPTIMIZATION =====
    '--optimize=2',  # Python bytecode optimization
    
    # ===== EXCLUDE =====
    '--exclude-module=matplotlib',
    '--exclude-module=numpy',
    '--exclude-module=pandas',
]

print("=" * 70)
print(f"🚀 BUILDING {APP_NAME} v{VERSION}")
print("=" * 70)

# Run PyInstaller
PyInstaller.__main__.run(args)

print("\n" + "=" * 70)
print("✅ BUILD COMPLETED!")
print("=" * 70)
print(f"\n📦 Output folder: dist/{APP_NAME}/")
print(f"📄 Executable: dist/{APP_NAME}/{APP_NAME}.exe")
print("\n⚠️  Remember to copy 'data' folder to dist/{APP_NAME}/ if not included!")
print("=" * 70)