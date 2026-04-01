"""
Entry point cho GUI version của RegGPT Tool - MODERN EDITION
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from gui.modern_window import run_modern_gui

if __name__ == "__main__":
    run_modern_gui()