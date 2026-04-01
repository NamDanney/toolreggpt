import os
from pathlib import Path

# ===== ĐƯỜNG DẪN THƯ MỤC =====
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = OUTPUT_DIR / "logs"

# Tạo thư mục nếu chưa tồn tại
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# ===== TEMPMAIL API =====
TEMPMAIL_API_TOKEN = "7108|eEYAloqUZRLLTTr4enDxbPki7WMb0531bVAaXum42eb9b882"
TEMPMAIL_API_URL = "https://tempmail.id.vn/api"

# ===== CHATGPT URL =====
CHATGPT_SIGNUP_URL = "https://chatgpt.com/signup"

# ===== PASSWORD SETTINGS (RANDOM) =====
PASSWORD_CONFIG = {
    "length": 12,              # Độ dài password
    "use_uppercase": True,     # Có chữ hoa
    "use_lowercase": True,     # Có chữ thường
    "use_digits": True,        # Có số
    "use_special": True,       # Có ký tự đặc biệt
    "special_chars": "!@#$%^&*"  # Danh sách ký tự đặc biệt
}

# ===== PROXY SETTINGS =====
PROXY_FILE = DATA_DIR / "proxies.txt"
PROXY_FORMAT = "host:port:user:pass"  # Format proxy của bạn

# ===== BROWSER SETTINGS =====
BROWSER_CONFIG = {
    "headless": False,          # ⚠️ KHÔNG chạy ẩn (để bật 2FA sau này)
    "window_size": "1920,1080",
    "disable_images": False,    # Load ảnh để tự nhiên hơn
    "user_agent": None,         # Sẽ random
}

# ===== ANTI-DETECTION SETTINGS =====
DELAYS = {
    "min": 1.5,              # Từ 2 → 1.5
    "max": 4,                # Từ 5 → 4
    "typing_min": 40,        # Từ 50 → 40
    "typing_max": 120,       # Từ 150 → 120
    "wait_otp": 180,         # GIỮ NGUYÊN
}

# ===== RETRY SETTINGS =====
MAX_RETRIES = 3                 # Số lần retry tối đa cho mỗi tài khoản
RETRY_DELAY = 10                # Delay giữa các lần retry (giây)

# ===== THREADING SETTINGS =====
MAX_THREADS = 4                 # Tối đa 4 luồng
THREAD_START_DELAY = 2.5        # Delay giữa các thread (giây)

# ===== NĂM SINH =====
BIRTH_YEAR_RANGE = (1985, 2000)  # Từ 1985 đến 2000

# ===== LOGGING =====
LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"

# ===== DATABASE HỌ TÊN VIỆT =====
VIETNAMESE_NAMES_FILE = DATA_DIR / "vietnamese_names.json"
USER_AGENTS_FILE = DATA_DIR / "user_agents.txt"