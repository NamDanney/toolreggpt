import sys
from pathlib import Path

# Thêm thư mục cha vào Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import time
import re
from typing import Optional, Dict, List
from config import TEMPMAIL_API_TOKEN, TEMPMAIL_API_URL, DELAYS
import logging

logger = logging.getLogger(__name__)


class TempMailManager:
    """Quản lý TempMail API"""
    
    def __init__(self, api_token: str = TEMPMAIL_API_TOKEN):
        self.api_token = api_token
        self.base_url = TEMPMAIL_API_URL
        self.headers = {
            'Accept': 'application/json',
            'Authorization': f'Bearer {api_token}'
        }
        
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict:
        """
        Thực hiện request tới API
        
        Args:
            method: GET, POST, etc.
            endpoint: API endpoint
            data: Dữ liệu gửi đi (nếu có)
            
        Returns:
            Response JSON
        """
        url = f"{self.base_url}/{endpoint}"
        
        try:
            if method == "GET":
                response = requests.get(url, headers=self.headers, timeout=30)
            elif method == "POST":
                response = requests.post(
                    url, 
                    headers={**self.headers, 'Content-Type': 'application/json'},
                    json=data,
                    timeout=30
                )
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def create_email(self, username: Optional[str] = None, domain: Optional[str] = None) -> Dict:
        """
        Tạo email tạm mới
        
        Args:
            username: Tên người dùng (để trống sẽ random)
            domain: Domain email (để trống sẽ random)
            
        Returns:
            {
                "id": 12345,
                "email": "abc123@tempmail.id.vn"
            }
        """
        data = {}
        if username:
            data['user'] = username
        if domain:
            data['domain'] = domain
            
        logger.info(f"Creating new email... (username: {username or 'random'})")
        
        result = self._make_request("POST", "email/create", data)
        
        if result.get('success') and 'data' in result:
            email_data = result['data']
            logger.info(f"✅ Email created: {email_data.get('email')}")
            return email_data
        else:
            logger.error(f"❌ Failed to create email: {result}")
            raise Exception(f"Failed to create email: {result.get('message')}")
    
    def create_email_with_preferred_domain(
        self,
        preferred_extensions: Optional[List[str]] = None,
        max_retries: int = 10,
        username: Optional[str] = None
    ) -> Dict:
        """
        Tạo email và đảm bảo domain thuộc đuôi ưu tiên.
        Nếu API không hỗ trợ chỉ định domain, sẽ retry cho đến khi được domain đúng.
        
        Args:
            preferred_extensions: Danh sách đuôi ưu tiên, mặc định ['.edu.vn', '.store', '.xyz']
            max_retries: Số lần thử tối đa
            username: Tên user (tùy chọn)
        
        Returns:
            email_data dict giống create_email()
        """
        import random
        
        if preferred_extensions is None:
            preferred_extensions = ['.edu.vn', '.store', '.xyz']
        
        # ===== THử CHỈNH DOMAIN QUA API TRƯỚC =====
        # Danh sách các domain biết được từ log thực tế
        known_good_domains = [
            'hathitrannhien.edu.vn',
            'tempmail.ckvn.edu.vn',
            'nghienplus.store',
            'hdiscord.xyz',
        ]
        
        # Lần 1: Thử truyền từng domain từ known list vào API
        random.shuffle(known_good_domains)
        for domain in known_good_domains:
            try:
                email_data = self.create_email(username=username, domain=domain)
                actual_email = email_data.get('email', '')
                actual_domain = actual_email.split('@')[-1] if '@' in actual_email else ''
                
                if any(actual_domain.endswith(ext) for ext in preferred_extensions):
                    logger.info(f"✅ Got preferred domain email: {actual_email}")
                    return email_data
                else:
                    logger.warning(f"⚠️ API returned domain '{actual_domain}' instead of requested '{domain}', retrying...")
            except Exception as e:
                logger.warning(f"⚠️ Failed to create email with domain '{domain}': {e}")
                continue
        
        # Lần 2: Retry tạo email random và kiểm tra sau
        logger.info(f"🔄 Retrying random email creation, filtering by extension {preferred_extensions}...")
        for attempt in range(max_retries):
            try:
                email_data = self.create_email(username=username)
                actual_email = email_data.get('email', '')
                actual_domain = actual_email.split('@')[-1] if '@' in actual_email else ''
                
                if any(actual_domain.endswith(ext) for ext in preferred_extensions):
                    logger.info(f"✅ [{attempt+1}/{max_retries}] Got preferred domain: {actual_email}")
                    return email_data
                else:
                    logger.info(f"⏳ [{attempt+1}/{max_retries}] Got '{actual_domain}' (not preferred), retrying...")
                    
            except Exception as e:
                logger.warning(f"⚠️ Attempt {attempt+1} failed: {e}")
        
        # Fallback cuối: trả về bất kỳ email nào
        logger.warning(f"⚠️ Could not get preferred domain after {max_retries} retries, using any available")
        return self.create_email(username=username)


    def get_email_list(self) -> List[Dict]:
        """
        Lấy danh sách email của user
        
        Returns:
            List of emails
        """
        result = self._make_request("GET", "email")
        return result.get('data', [])
    
    def get_messages(self, email: str, silent: bool = False) -> List[Dict]:
        """
        Lấy danh sách thư của email
        
        Args:
            email: Email address (STRING)
            silent: Không log nếu = True
            
        Returns:
            List of messages
        """
        if not silent:
            logger.debug(f"Checking inbox for email: {email}")
        
        # ✅ FIX: Dùng endpoint query với email address
        result = self._make_request("GET", f"email/query/{email}")
        
        # ✅ FIX: API trả về data là LIST trực tiếp, không phải object
        if result.get('success') and 'data' in result:
            data = result['data']
            # Nếu data là dict có 'items', lấy items
            if isinstance(data, dict) and 'items' in data:
                messages = data['items']
            # Nếu data là list trực tiếp
            elif isinstance(data, list):
                messages = data
            else:
                messages = []
        else:
            messages = []
        
        if not silent and len(messages) > 0:
            logger.info(f"Found {len(messages)} message(s)")
        
        return messages
    
    def get_message_content(self, message_id: str) -> Dict:
        """
        Đọc nội dung thư
        
        Args:
            message_id: ID của thư (string)
            
        Returns:
            Message content
        """
        logger.debug(f"Reading message ID: {message_id}")
        
        result = self._make_request("GET", f"message/{message_id}")
        
        if result.get('success') and 'data' in result:
            return result['data']
        return {}
    
    def extract_otp_code(self, message_content: str) -> Optional[str]:
        """
        Trích xuất mã OTP từ nội dung email hoặc subject
        
        Args:
            message_content: Nội dung email (HTML, text) hoặc subject
            
        Returns:
            OTP code (6-8 digits) hoặc None
        """
        # Pattern cho OTP ChatGPT (thường là 6 số)
        patterns = [
            r'mã.*?(\d{6})',  # "Mã ChatGPT của bạn là 123456"
            r'code.*?(\d{6})',  # "Your code is 123456"
            r'\b(\d{6})\b',  # 6 chữ số đơn độc
            r'verification.*?(\d{6})',  # "verification code: 123456"
            r'OTP.*?(\d{6})',  # "OTP: 123456"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message_content, re.IGNORECASE)
            if match:
                otp = match.group(1)
                logger.info(f"✅ OTP extracted: {otp}")
                return otp
        
        logger.warning("⚠️ No OTP found in message")
        return None
    
    def wait_for_otp(
        self, 
        email: str,
        timeout: int = 100,
        check_interval: int = 10,
        sender_filter: str = "OpenAI",
        progress_interval: int = 30
    ) -> Optional[str]:
        """
        Đợi và lấy mã OTP từ email
        
        Args:
            email: Email address (STRING)
            timeout: Thời gian đợi tối đa (giây) - Default: 100s
            check_interval: Khoảng thời gian kiểm tra (giây)
            sender_filter: Lọc email từ sender (OpenAI, ChatGPT, etc.)
            progress_interval: Khoảng thời gian log progress (giây)
            
        Returns:
            OTP code hoặc None nếu timeout
        """
        logger.info(f"⏳ Waiting for OTP (timeout: {timeout}s)...")
        
        start_time = time.time()
        last_progress_log = 0
        
        while True:
            try:
                elapsed = time.time() - start_time
                
                # Check timeout
                if elapsed >= timeout:
                    logger.error(f"❌ Timeout waiting for OTP after {timeout}s")
                    return None
                
                # Lấy danh sách thư
                messages = self.get_messages(email, silent=True)
                
                # Kiểm tra từng thư
                for message in messages:
                    # Filter theo sender (nếu có)
                    sender_name = message.get('sender_name', '')
                    from_email = message.get('from', '')
                    subject = message.get('subject', '')
                    
                    # Check sender_name hoặc from
                    if sender_filter:
                        if sender_filter.lower() not in sender_name.lower() and \
                           sender_filter.lower() not in from_email.lower():
                            continue
                    
                    logger.info(f"📧 New message from: {sender_name} ({from_email})")
                    logger.info(f"   Subject: {subject}")
                    
                    # Thử extract OTP từ subject trước (nhanh hơn)
                    otp = self.extract_otp_code(subject)
                    if otp:
                        return otp
                    
                    # Nếu không có trong subject, đọc body
                    message_id = message.get('id')
                    content = self.get_message_content(message_id)
                    
                    # Trích xuất OTP từ body
                    body = content.get('body', '') or content.get('html', '') or content.get('content', '')
                    otp = self.extract_otp_code(body)
                    
                    if otp:
                        return otp
                
                # Chỉ log progress mỗi 30s
                if elapsed - last_progress_log >= progress_interval:
                    logger.info(f"⏳ Still waiting... ({int(elapsed)}s / {timeout}s)")
                    last_progress_log = elapsed
                
                # Chờ trước khi check lại
                time.sleep(check_interval)
                
            except Exception as e:
                logger.error(f"Error while waiting for OTP: {e}")
                time.sleep(check_interval)
    
    def verify_token(self) -> Dict:
        """
        Kiểm tra thông tin token
        
        Returns:
            User info
        """
        result = self._make_request("GET", "user")
        
        if result.get('success') and 'data' in result:
            return result['data']
        return result


# ===== HELPER FUNCTIONS =====

def create_temp_email() -> Optional[Dict]:
    """
    Tạo email tạm nhanh (wrapper function)
    
    Returns:
        Email info hoặc None nếu lỗi
    """
    try:
        manager = TempMailManager()
        return manager.create_email()
    except Exception as e:
        logger.error(f"Failed to create temp email: {e}")
        return None


def get_otp_from_email(email: str, timeout: int = 100) -> Optional[str]:
    """
    Lấy OTP từ email (wrapper function)
    
    Args:
        email: Email address (STRING)
        timeout: Thời gian đợi tối đa (default: 100s)
        
    Returns:
        OTP code hoặc None
    """
    try:
        manager = TempMailManager()
        return manager.wait_for_otp(email, timeout)
    except Exception as e:
        logger.error(f"Failed to get OTP: {e}")
        return None


# ===== TEST FUNCTION =====

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("TESTING TEMPMAIL MODULE")
    print("=" * 60)
    
    manager = TempMailManager()
    
    # Test 1: Verify token
    print("\n[TEST 1] Verifying API token...")
    try:
        user_info = manager.verify_token()
        print(f"✅ Token valid!")
        print(f"   User: {user_info.get('name')}")
        print(f"   Email: {user_info.get('email')}")
    except Exception as e:
        print(f"❌ Token invalid: {e}")
        exit(1)
    
    # Test 2: Create email
    print("\n[TEST 2] Creating new email...")
    try:
        email_data = manager.create_email()
        email_address = email_data['email']
        print(f"✅ Email created: {email_address}")
        print(f"   Email ID: {email_data['id']}")
        
        # Test 3: Check inbox
        print("\n[TEST 3] Checking inbox...")
        messages = manager.get_messages(email_address)
        print(f"✅ Inbox checked ({len(messages)} messages)")
        
        # Test 4: Wait for OTP (100s)
        print("\n[TEST 4] Waiting for OTP (100s)...")
        print(f"📧 Test email: {email_address}")
        print("   (Send an email with OTP to test, or wait 100s to skip)")
        print()
        
        otp = manager.wait_for_otp(email_address, timeout=100)
        
        if otp:
            print(f"\n✅ OTP received: {otp}")
        else:
            print(f"\n⚠️ No OTP received within 100s (this is normal for test)")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETED")
    print("=" * 60)