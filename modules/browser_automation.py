"""
Module tự động hóa trình duyệt
- Khởi tạo undetected ChromeDriver
- Setup proxy
- Anti-detection
- Navigate & interact với elements
"""

import sys
from pathlib import Path

# Thêm thư mục cha vào Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import time
import random
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from typing import Optional, Dict
from config import (
    BROWSER_CONFIG, 
    DELAYS, 
    USER_AGENTS_FILE,
    CHATGPT_SIGNUP_URL,
    OUTPUT_DIR
)
from modules.proxy_extension import create_proxy_auth_extension  # ✅ THÊM import
import logging

logger = logging.getLogger(__name__)


class BrowserAutomation:
    """Quản lý trình duyệt automation với anti-detection"""
    
    def __init__(self, proxy: Optional[Dict] = None, headless: bool = False):
        """
        Initialize Browser Automation
        
        Args:
            proxy: Dict proxy (từ ProxyManager)
            headless: Chạy headless mode (không khuyến nghị với ChatGPT)
        """
        self.proxy = proxy
        self.headless = headless
        self.driver = None
        self.user_agent = self._get_random_user_agent()
        
    def _get_random_user_agent(self) -> str:
        """Lấy User-Agent random từ file"""
        try:
            with open(USER_AGENTS_FILE, 'r', encoding='utf-8') as f:
                # ✅ Bỏ qua dòng comment (#) và dòng trống
                user_agents = [
                    line.strip() 
                    for line in f 
                    if line.strip() and not line.strip().startswith('#')
                ]
        
            if user_agents:
                ua = random.choice(user_agents)  # ✅ Random từ 50 Chrome UAs
                logger.info(f"Selected User-Agent: {ua[:50]}...")
                return ua
        except Exception as e:
            logger.error(f"Failed to load user agents: {e}")
    
        # Fallback
        return "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    def _setup_chrome_options(self) -> uc.ChromeOptions:
        """
        Setup Chrome options với anti-detection
        
        Returns:
            ChromeOptions object
        """
        options = uc.ChromeOptions()
        
        # ✅ FIX: Ép buộc ngôn ngữ Tiếng Việt
        options.add_argument('--lang=vi')
        
        # ✅ FIX: Dùng add_argument thay vì experimental options cho user-agent
        options.add_argument(f'--user-agent={self.user_agent}')
        
        # ✅ PROXY WITH AUTHENTICATION
        if self.proxy:
            if self.proxy['username'] and self.proxy['password']:
                # ✅ Authenticated proxy - Dùng extension
                logger.info("Setting up authenticated proxy with extension...")
                
                # Tạo extension
                ext_path = create_proxy_auth_extension(self.proxy, OUTPUT_DIR)
                
                # Load extension
                options.add_extension(str(ext_path))
                
                logger.info(f"Using proxy: {self.proxy['host']}:{self.proxy['port']}")
            else:
                # No auth proxy
                proxy_str = f"{self.proxy['host']}:{self.proxy['port']}"
                options.add_argument(f'--proxy-server={proxy_str}')
                logger.info(f"Using proxy: {proxy_str}")
        
        # Headless mode (không khuyến nghị)
        if self.headless:
            options.add_argument('--headless=new')
            logger.warning("⚠️ Running in headless mode - may be detected!")
        
        # Window size
        options.add_argument(f'--window-size={BROWSER_CONFIG["window_size"]}')
        
        # ✅ FIX: Anti-detection arguments
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-web-security')
        options.add_argument('--disable-features=IsolateOrigins,site-per-process')
        options.add_argument('--disable-infobars')
        options.add_argument('--disable-notifications')
        
        # ✅ FIX: Chỉ thêm prefs
        prefs = {
            'credentials_enable_service': False,
            'profile.password_manager_enabled': False,
            # ✅ FIX: Thêm dòng này để ép Accept-Language header là tiếng Việt
            'intl.accept_languages': 'vi-VN,vi,en-US,en',
        }
        
        # Disable images để tăng tốc (nếu config)
        if BROWSER_CONFIG.get('disable_images'):
            prefs['profile.managed_default_content_settings.images'] = 2
        
        options.add_experimental_option('prefs', prefs)
        
        return options
    
    def start_browser(self) -> bool:
        """
        Khởi động trình duyệt
        
        Returns:
            True nếu thành công, False nếu lỗi
        """
        try:
            logger.info("Starting undetected ChromeDriver...")
            
            options = self._setup_chrome_options()
            
            # ✅ FIX: Tự động detect Chrome version
            import re
            import subprocess
            
            chrome_version = None
            try:
                result = subprocess.run(
                    ['reg', 'query', 'HKEY_CURRENT_USER\\Software\\Google\\Chrome\\BLBeacon', '/v', 'version'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                match = re.search(r'(\d+)\.', result.stdout)
                if match:
                    chrome_version = int(match.group(1))
                    logger.info(f"✅ Detected Chrome version: {chrome_version}")
            except Exception as e:
                logger.warning(f"Could not detect Chrome version: {e}")
            
            # ✅ Khởi tạo driver với version detect
            self.driver = uc.Chrome(
                options=options,
                version_main=chrome_version,  # ✅ Auto-detect hoặc None
                use_subprocess=True,
                driver_executable_path=None,  # ✅ Để uc.Chrome tự tải
            )
            
            # ✅ Execute CDP commands để ẩn webdriver (sau khi khởi tạo)
            try:
                self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                    "userAgent": self.user_agent
                })
            except Exception as e:
                logger.warning(f"Could not override user agent via CDP: {e}")
            
            # Override navigator.webdriver
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            
            logger.info("✅ Browser started successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to start browser: {e}")
            return False
    
    def close_browser(self) -> None:
        """Đóng trình duyệt (fix OSError)"""
        if self.driver:
            try:
                # ✅ FIX: Đóng tất cả tabs trước
                try:
                    for handle in self.driver.window_handles:
                        self.driver.switch_to.window(handle)
                        self.driver.close()
                except:
                    pass
                
                # Quit driver
                self.driver.quit()
                logger.info("Browser closed")
            except Exception as e:
                # ✅ Bỏ qua lỗi OSError khi quit
                if "invalid" not in str(e).lower():
                    logger.error(f"Error closing browser: {e}")
            finally:
                self.driver = None

    def navigate_to(self, url: str, wait_time: int = 10) -> bool:
        """
        Navigate đến URL
        
        Args:
            url: URL cần mở
            wait_time: Thời gian đợi trang load (giây)
            
        Returns:
            True nếu thành công
        """
        try:
            logger.info(f"Navigating to: {url}")
            self.driver.get(url)
            
            # Random delay
            self._random_delay()
            
            # Đợi page load
            WebDriverWait(self.driver, wait_time).until(
                lambda d: d.execute_script('return document.readyState') == 'complete'
            )
            
            logger.info("✅ Page loaded successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to navigate: {e}")
            return False
    
    def _random_delay(self, min_sec: float = None, max_sec: float = None) -> None:
        """
        Random delay để giống human
        
        Args:
            min_sec: Tối thiểu (default từ config)
            max_sec: Tối đa (default từ config)
        """
        min_sec = min_sec or DELAYS['min']
        max_sec = max_sec or DELAYS['max']
        
        delay = random.uniform(min_sec, max_sec)
        logger.debug(f"Sleeping for {delay:.2f}s...")
        time.sleep(delay)
    
    def human_type(self, element, text: str) -> None:
        """
        Gõ text với tốc độ giống human
        
        Args:
            element: WebElement
            text: Text cần gõ
        """
        for char in text:
            element.send_keys(char)
            # Random delay giữa các ký tự
            delay_ms = random.randint(DELAYS['typing_min'], DELAYS['typing_max'])
            time.sleep(delay_ms / 1000)
    
    def find_element(
        self, 
        by: By, 
        value: str, 
        wait_time: int = 10,
        clickable: bool = False
    ) -> Optional:
        """
        Tìm element với wait
        
        Args:
            by: By.ID, By.XPATH, etc.
            value: Selector value
            wait_time: Thời gian đợi tối đa
            clickable: Đợi element clickable (thay vì visible)
            
        Returns:
            WebElement hoặc None
        """
        try:
            if clickable:
                element = WebDriverWait(self.driver, wait_time).until(
                    EC.element_to_be_clickable((by, value))
                )
            else:
                element = WebDriverWait(self.driver, wait_time).until(
                    EC.presence_of_element_located((by, value))
                )
            
            logger.debug(f"Found element: {value}")
            return element
            
        except TimeoutException:
            logger.error(f"Timeout finding element: {value}")
            return None
        except Exception as e:
            logger.error(f"Error finding element: {e}")
            return None
    
    def screenshot(self, filename: str) -> bool:
        """
        Chụp màn hình
        
        Args:
            filename: Tên file (sẽ lưu vào output/)
            
        Returns:
            True nếu thành công
        """
        try:
            filepath = OUTPUT_DIR / filename
            self.driver.save_screenshot(str(filepath))
            logger.info(f"📸 Screenshot saved: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return False
    
    def wait_for_url_change(self, current_url: str, timeout: int = 30) -> bool:
        """
        Đợi URL thay đổi (sau khi submit form)
        
        Args:
            current_url: URL hiện tại
            timeout: Timeout (giây)
            
        Returns:
            True nếu URL đã thay đổi
        """
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.current_url != current_url
            )
            logger.info(f"URL changed to: {self.driver.current_url}")
            return True
        except TimeoutException:
            logger.warning("URL did not change within timeout")
            return False
    
    def execute_script(self, script: str, *args):
        """
        Execute JavaScript
        
        Args:
            script: JavaScript code
            *args: Arguments to pass to script (e.g., WebElement)
            
        Returns:
            Result của script
        """
        return self.driver.execute_script(script, *args)
    
    def get_current_url(self) -> str:
        """Lấy URL hiện tại"""
        return self.driver.current_url if self.driver else ""
    
    def scroll_to_element(self, element) -> None:
        """
        Scroll đến element
        
        Args:
            element: WebElement
        """
        try:
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            self._random_delay(0.5, 1.5)
        except Exception as e:
            logger.error(f"Failed to scroll to element: {e}")


# ===== HELPER FUNCTIONS =====

def create_browser(proxy: Optional[Dict] = None, headless: bool = False) -> Optional[BrowserAutomation]:
    """
    Quick wrapper: Tạo browser automation instance
    
    Args:
        proxy: Dict proxy
        headless: Headless mode
        
    Returns:
        BrowserAutomation instance hoặc None
    """
    try:
        browser = BrowserAutomation(proxy=proxy, headless=headless)
        if browser.start_browser():
            return browser
        return None
    except Exception as e:
        logger.error(f"Failed to create browser: {e}")
        return None


# ===== TEST FUNCTION =====

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("TESTING BROWSER AUTOMATION MODULE")
    print("=" * 60)
    
    # Test without proxy first
    print("\n[TEST 1] Starting browser (no proxy)...")
    browser = BrowserAutomation()
    
    if not browser.start_browser():
        print("❌ Failed to start browser")
        exit(1)
    
    print("✅ Browser started!")
    
    # Test navigate
    print("\n[TEST 2] Navigating to ChatGPT signup page...")
    if browser.navigate_to(CHATGPT_SIGNUP_URL):
        print("✅ Navigation successful!")
    else:
        print("❌ Navigation failed")
    
    # Test screenshot
    print("\n[TEST 3] Taking screenshot...")
    if browser.screenshot("test_browser.png"):
        print("✅ Screenshot saved!")
    
    # Wait a bit
    print("\n[TEST 4] Waiting 5 seconds...")
    time.sleep(5)
    
    # Close browser
    print("\n[TEST 5] Closing browser...")
    browser.close_browser()
    print("✅ Browser closed!")
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETED")
    print("=" * 60)