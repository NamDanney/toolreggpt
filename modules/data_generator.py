"""
Module sinh dữ liệu random cho đăng ký tài khoản
- Password random
- Họ tên Việt Nam
- Ngày sinh (1985-2000)
"""

import sys
from pathlib import Path

# Thêm thư mục cha vào Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import random
import string
import json
from datetime import datetime, timedelta
from typing import Tuple
from config import PASSWORD_CONFIG, BIRTH_YEAR_RANGE, VIETNAMESE_NAMES_FILE
import logging

logger = logging.getLogger(__name__)


class DataGenerator:
    """Generator dữ liệu random cho đăng ký tài khoản"""
    
    def __init__(self):
        """Load database họ tên Việt"""
        self.names_db = self._load_vietnamese_names()
        
    def _load_vietnamese_names(self) -> dict:
        """
        Load database họ tên Việt từ JSON
        
        Returns:
            Dict chứa: ho, ten_dem, ten
        """
        try:
            with open(VIETNAMESE_NAMES_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"✅ Loaded Vietnamese names database")
                return data
        except Exception as e:
            logger.error(f"Failed to load Vietnamese names: {e}")
            # Fallback data
            return {
                "ho": ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng"],
                "ten_dem": ["Văn", "Thị", "Đức", "Minh", "Hữu"],
                "ten": ["An", "Bình", "Cường", "Dũng", "Hải"]
            }
    
    def generate_password(
        self,
        length: int = PASSWORD_CONFIG['length'],
        use_uppercase: bool = PASSWORD_CONFIG['use_uppercase'],
        use_lowercase: bool = PASSWORD_CONFIG['use_lowercase'],
        use_digits: bool = PASSWORD_CONFIG['use_digits'],
        use_special: bool = PASSWORD_CONFIG['use_special'],
        special_chars: str = PASSWORD_CONFIG['special_chars']
    ) -> str:
        """
        Sinh password random
        
        Args:
            length: Độ dài password (default: 12)
            use_uppercase: Có chữ hoa
            use_lowercase: Có chữ thường
            use_digits: Có số
            use_special: Có ký tự đặc biệt
            special_chars: Danh sách ký tự đặc biệt
            
        Returns:
            Password string
        """
        # Build character pool
        chars = ""
        if use_lowercase:
            chars += string.ascii_lowercase
        if use_uppercase:
            chars += string.ascii_uppercase
        if use_digits:
            chars += string.digits
        if use_special:
            chars += special_chars
        
        if not chars:
            raise ValueError("At least one character type must be enabled")
        
        # Generate password
        password = ''.join(random.choice(chars) for _ in range(length))
        
        # Đảm bảo password có ít nhất 1 ký tự của mỗi loại (nếu enabled)
        password_list = list(password)
        
        if use_uppercase and not any(c.isupper() for c in password):
            password_list[0] = random.choice(string.ascii_uppercase)
        
        if use_lowercase and not any(c.islower() for c in password):
            password_list[1] = random.choice(string.ascii_lowercase)
        
        if use_digits and not any(c.isdigit() for c in password):
            password_list[2] = random.choice(string.digits)
        
        if use_special and not any(c in special_chars for c in password):
            password_list[3] = random.choice(special_chars)
        
        # Shuffle để random vị trí
        random.shuffle(password_list)
        password = ''.join(password_list)
        
        logger.debug(f"Generated password: {password}")
        return password
    
    def generate_vietnamese_name(self) -> str:
        """
        Sinh họ tên Việt Nam random
        
        Returns:
            Họ tên đầy đủ (VD: "Nguyễn Văn An")
        """
        ho = random.choice(self.names_db['ho'])
        ten_dem = random.choice(self.names_db['ten_dem'])
        ten = random.choice(self.names_db['ten'])
        
        full_name = f"{ho} {ten_dem} {ten}"
        logger.debug(f"Generated name: {full_name}")
        return full_name
    
    def generate_birthdate(
        self,
        year_range: Tuple[int, int] = BIRTH_YEAR_RANGE,
        format: str = "%d/%m/%Y"
    ) -> str:
        """
        Sinh ngày sinh random
        
        Args:
            year_range: Tuple (năm bắt đầu, năm kết thúc), default: (1985, 2000)
            format: Format ngày tháng, default: "dd/mm/yyyy"
            
        Returns:
            Ngày sinh string (VD: "15/03/1992")
        """
        year = random.randint(year_range[0], year_range[1])
        month = random.randint(1, 12)
        
        # Số ngày trong tháng (xử lý tháng 2 và năm nhuận)
        if month == 2:
            if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0):
                max_day = 29  # Năm nhuận
            else:
                max_day = 28
        elif month in [4, 6, 9, 11]:
            max_day = 30
        else:
            max_day = 31
        
        day = random.randint(1, max_day)
        
        birthdate = datetime(year, month, day)
        birthdate_str = birthdate.strftime(format)
        
        logger.debug(f"Generated birthdate: {birthdate_str}")
        return birthdate_str
    
    def generate_birthdate_parts(
        self,
        year_range: Tuple[int, int] = BIRTH_YEAR_RANGE
    ) -> dict:
        """
        Sinh ngày sinh và trả về từng phần riêng biệt (cho form ChatGPT)
        
        Args:
            year_range: Tuple (năm bắt đầu, năm kết thúc)
            
        Returns:
            Dict với keys: day, month, year
        """
        year = random.randint(year_range[0], year_range[1])
        month = random.randint(1, 12)
        
        # Số ngày trong tháng
        if month == 2:
            if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0):
                max_day = 29
            else:
                max_day = 28
        elif month in [4, 6, 9, 11]:
            max_day = 30
        else:
            max_day = 31
        
        day = random.randint(1, max_day)
        
        logger.debug(f"Generated birthdate parts: {day}/{month}/{year}")
        
        return {
            "day": day,
            "month": month,
            "year": year
        }
    
    def generate_account_data(self) -> dict:
        """
        Sinh toàn bộ dữ liệu cho 1 tài khoản
        
        Returns:
            Dict chứa: password, full_name, birthdate (parts)
        """
        data = {
            "password": self.generate_password(),
            "full_name": self.generate_vietnamese_name(),
            "birthdate": self.generate_birthdate_parts()
        }
        
        logger.info(f"Generated account data: {data['full_name']}, {data['birthdate']['year']}")
        return data


# ===== HELPER FUNCTIONS =====

def generate_password(**kwargs) -> str:
    """
    Quick wrapper: Sinh password random
    
    Args:
        **kwargs: Tham số cho DataGenerator.generate_password()
        
    Returns:
        Password string
    """
    generator = DataGenerator()
    return generator.generate_password(**kwargs)


def generate_vietnamese_name() -> str:
    """
    Quick wrapper: Sinh họ tên Việt
    
    Returns:
        Họ tên đầy đủ
    """
    generator = DataGenerator()
    return generator.generate_vietnamese_name()


def generate_birthdate(format: str = "%d/%m/%Y") -> str:
    """
    Quick wrapper: Sinh ngày sinh
    
    Args:
        format: Format ngày tháng
        
    Returns:
        Ngày sinh string
    """
    generator = DataGenerator()
    return generator.generate_birthdate(format=format)


# ===== TEST FUNCTION =====

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("TESTING DATA GENERATOR MODULE")
    print("=" * 60)
    
    generator = DataGenerator()
    
    # Test 1: Generate passwords
    print("\n[TEST 1] Generating 5 random passwords...")
    for i in range(5):
        password = generator.generate_password()
        print(f"   {i+1}. {password}")
    
    # Test 2: Generate Vietnamese names
    print("\n[TEST 2] Generating 5 Vietnamese names...")
    for i in range(5):
        name = generator.generate_vietnamese_name()
        print(f"   {i+1}. {name}")
    
    # Test 3: Generate birthdates
    print("\n[TEST 3] Generating 5 birthdates (1985-2000)...")
    for i in range(5):
        birthdate = generator.generate_birthdate()
        print(f"   {i+1}. {birthdate}")
    
    # Test 4: Generate birthdate parts
    print("\n[TEST 4] Generating birthdate parts...")
    for i in range(5):
        parts = generator.generate_birthdate_parts()
        print(f"   {i+1}. Day: {parts['day']}, Month: {parts['month']}, Year: {parts['year']}")
    
    # Test 5: Generate full account data
    print("\n[TEST 5] Generating 3 complete account data...")
    for i in range(3):
        data = generator.generate_account_data()
        print(f"\n   Account {i+1}:")
        print(f"      Password: {data['password']}")
        print(f"      Name: {data['full_name']}")
        print(f"      Birthdate: {data['birthdate']['day']}/{data['birthdate']['month']}/{data['birthdate']['year']}")
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETED")
    print("=" * 60)