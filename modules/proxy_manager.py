"""
Module quản lý Proxy
- Load proxy từ file
- Parse format host:port:user:pass
- Random proxy
- Check proxy hoạt động
- Rotate proxy khi lỗi
"""

import sys
from pathlib import Path

# Thêm thư mục cha vào Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import random
import requests
from typing import Optional, Dict, List
from config import PROXY_FILE, PROXY_FORMAT
import logging

logger = logging.getLogger(__name__)


class ProxyManager:
    """Quản lý Proxy pool"""
    
    def __init__(self, proxy_file: Path = PROXY_FILE):
        """
        Initialize Proxy Manager
        
        Args:
            proxy_file: Đường dẫn file chứa proxy
        """
        self.proxy_file = proxy_file
        self.proxies = []
        self.current_proxy = None
        self.failed_proxies = set()  # Track proxy bị lỗi
        
        # Load proxies
        self._load_proxies()
    
    def _load_proxies(self) -> None:
        """Load danh sách proxy từ file"""
        try:
            with open(self.proxy_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):  # Skip comment lines
                    proxy = self._parse_proxy(line)
                    if proxy:
                        self.proxies.append(proxy)
            
            logger.info(f"✅ Loaded {len(self.proxies)} proxies from {self.proxy_file}")
            
        except FileNotFoundError:
            logger.error(f"❌ Proxy file not found: {self.proxy_file}")
            self.proxies = []
        except Exception as e:
            logger.error(f"❌ Failed to load proxies: {e}")
            self.proxies = []
    
    def _parse_proxy(self, proxy_line: str) -> Optional[Dict]:
        """
        Parse proxy từ string theo format host:port:user:pass
        
        Args:
            proxy_line: String proxy (VD: "host:port:user:pass")
            
        Returns:
            Dict chứa thông tin proxy hoặc None nếu invalid
        """
        try:
            parts = proxy_line.split(':')
            
            if len(parts) == 4:
                # Format: host:port:user:pass
                host, port, user, password = parts
                return {
                    'host': host.strip(),
                    'port': int(port.strip()),
                    'username': user.strip(),
                    'password': password.strip(),
                    'raw': proxy_line
                }
            elif len(parts) == 2:
                # Format: host:port (no auth)
                host, port = parts
                return {
                    'host': host.strip(),
                    'port': int(port.strip()),
                    'username': None,
                    'password': None,
                    'raw': proxy_line
                }
            else:
                logger.warning(f"Invalid proxy format: {proxy_line}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to parse proxy '{proxy_line}': {e}")
            return None
    
    def get_random_proxy(self) -> Optional[Dict]:
        """
        Lấy proxy random từ pool (exclude failed proxies)
        
        Returns:
            Dict proxy hoặc None nếu không có proxy
        """
        # Filter out failed proxies
        available_proxies = [p for p in self.proxies if p['raw'] not in self.failed_proxies]
        
        if not available_proxies:
            logger.warning("⚠️ No available proxies!")
            # Reset failed proxies và thử lại
            self.failed_proxies.clear()
            available_proxies = self.proxies
        
        if not available_proxies:
            logger.error("❌ No proxies loaded!")
            return None
        
        proxy = random.choice(available_proxies)
        self.current_proxy = proxy
        logger.info(f"Selected proxy: {proxy['host']}:{proxy['port']}")
        return proxy
    
    def get_next_proxy(self) -> Optional[Dict]:
        """
        Lấy proxy tiếp theo (rotate)
        Alias cho get_random_proxy()
        
        Returns:
            Dict proxy hoặc None
        """
        return self.get_random_proxy()
    
    def mark_proxy_failed(self, proxy: Dict) -> None:
        """
        Đánh dấu proxy bị lỗi
        
        Args:
            proxy: Dict proxy
        """
        proxy_str = proxy['raw']
        self.failed_proxies.add(proxy_str)
        logger.warning(f"❌ Marked proxy as failed: {proxy['host']}:{proxy['port']}")
    
    def format_for_selenium(self, proxy: Dict) -> str:
        """
        Format proxy cho Selenium (chrome options)
        
        Args:
            proxy: Dict proxy
            
        Returns:
            String format: "host:port" hoặc "user:pass@host:port"
        """
        if proxy['username'] and proxy['password']:
            return f"{proxy['username']}:{proxy['password']}@{proxy['host']}:{proxy['port']}"
        else:
            return f"{proxy['host']}:{proxy['port']}"
    
    def format_for_requests(self, proxy: Dict, protocol: str = "http") -> Dict:
        """
        Format proxy cho requests library
        
        Args:
            proxy: Dict proxy
            protocol: "http" hoặc "https"
            
        Returns:
            Dict format: {"http": "...", "https": "..."}
        """
        if proxy['username'] and proxy['password']:
            proxy_url = f"{protocol}://{proxy['username']}:{proxy['password']}@{proxy['host']}:{proxy['port']}"
        else:
            proxy_url = f"{protocol}://{proxy['host']}:{proxy['port']}"
        
        return {
            "http": proxy_url,
            "https": proxy_url
        }
    
    def check_proxy(self, proxy: Dict, timeout: int = 10) -> bool:
        """
        Kiểm tra proxy có hoạt động không
        
        Args:
            proxy: Dict proxy
            timeout: Timeout (giây)
            
        Returns:
            True nếu proxy hoạt động, False nếu không
        """
        try:
            logger.info(f"Checking proxy: {proxy['host']}:{proxy['port']}...")
            
            proxy_dict = self.format_for_requests(proxy)
            
            # Test với httpbin.org
            response = requests.get(
                'http://httpbin.org/ip',
                proxies=proxy_dict,
                timeout=timeout
            )
            
            if response.status_code == 200:
                ip_info = response.json()
                logger.info(f"✅ Proxy working! IP: {ip_info.get('origin')}")
                return True
            else:
                logger.warning(f"⚠️ Proxy returned status {response.status_code}")
                return False
                
        except requests.exceptions.ProxyError:
            logger.error(f"❌ Proxy connection error")
            return False
        except requests.exceptions.Timeout:
            logger.error(f"❌ Proxy timeout")
            return False
        except Exception as e:
            logger.error(f"❌ Proxy check failed: {e}")
            return False
    
    def get_working_proxy(self, max_attempts: int = 3) -> Optional[Dict]:
        """
        Lấy proxy hoạt động (tự động check)
        
        Args:
            max_attempts: Số lần thử tối đa
            
        Returns:
            Dict proxy hoặc None
        """
        for attempt in range(max_attempts):
            proxy = self.get_random_proxy()
            if not proxy:
                return None
            
            if self.check_proxy(proxy):
                return proxy
            else:
                self.mark_proxy_failed(proxy)
        
        logger.error(f"❌ Failed to find working proxy after {max_attempts} attempts")
        return None
    
    def reload_proxies(self) -> None:
        """Reload lại danh sách proxy từ file"""
        logger.info("Reloading proxies...")
        self.proxies = []
        self.failed_proxies.clear()
        self._load_proxies()
    
    def get_stats(self) -> Dict:
        """
        Lấy thống kê proxy pool
        
        Returns:
            Dict chứa: total, available, failed
        """
        return {
            'total': len(self.proxies),
            'available': len(self.proxies) - len(self.failed_proxies),
            'failed': len(self.failed_proxies)
        }


# ===== HELPER FUNCTIONS =====

def get_random_proxy() -> Optional[Dict]:
    """
    Quick wrapper: Lấy proxy random
    
    Returns:
        Dict proxy hoặc None
    """
    manager = ProxyManager()
    return manager.get_random_proxy()


def check_proxy(proxy_string: str) -> bool:
    """
    Quick wrapper: Check proxy
    
    Args:
        proxy_string: String proxy "host:port:user:pass"
        
    Returns:
        True nếu proxy hoạt động
    """
    manager = ProxyManager()
    proxy = manager._parse_proxy(proxy_string)
    if proxy:
        return manager.check_proxy(proxy)
    return False


# ===== TEST FUNCTION =====

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("TESTING PROXY MANAGER MODULE")
    print("=" * 60)
    
    manager = ProxyManager()
    
    # Test 1: Load proxies
    print(f"\n[TEST 1] Loaded proxies")
    stats = manager.get_stats()
    print(f"   Total proxies: {stats['total']}")
    print(f"   Available: {stats['available']}")
    print(f"   Failed: {stats['failed']}")
    
    if stats['total'] == 0:
        print("\n⚠️ No proxies found! Please add proxies to data/proxies.txt")
        exit(0)
    
    # Test 2: Get random proxy
    print(f"\n[TEST 2] Getting random proxy...")
    proxy = manager.get_random_proxy()
    if proxy:
        print(f"   Host: {proxy['host']}")
        print(f"   Port: {proxy['port']}")
        print(f"   Username: {proxy['username']}")
        print(f"   Password: {proxy['password']}")
    
    # Test 3: Format for Selenium
    print(f"\n[TEST 3] Format for Selenium:")
    print(f"   {manager.format_for_selenium(proxy)}")
    
    # Test 4: Format for Requests
    print(f"\n[TEST 4] Format for Requests:")
    requests_format = manager.format_for_requests(proxy)
    print(f"   {requests_format}")
    
    # Test 5: Check proxy (optional - có thể mất thời gian)
    print(f"\n[TEST 5] Checking if proxy works...")
    print("   (This may take a few seconds...)")
    is_working = manager.check_proxy(proxy)
    if is_working:
        print("   ✅ Proxy is working!")
    else:
        print("   ❌ Proxy is not working")
    
    # Test 6: Get working proxy
    print(f"\n[TEST 6] Getting working proxy (max 3 attempts)...")
    working_proxy = manager.get_working_proxy(max_attempts=3)
    if working_proxy:
        print(f"   ✅ Found working proxy: {working_proxy['host']}:{working_proxy['port']}")
    else:
        print("   ❌ No working proxy found")
    
    # Test 7: Stats
    print(f"\n[TEST 7] Final stats:")
    stats = manager.get_stats()
    print(f"   Total: {stats['total']}")
    print(f"   Available: {stats['available']}")
    print(f"   Failed: {stats['failed']}")
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETED")
    print("=" * 60)