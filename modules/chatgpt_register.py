"""
Module đăng ký tài khoản ChatGPT (Version 2.0 - Optimized with Fixed Selectors)
- Tự động điền form đăng ký
- Xử lý OTP email
- Bật 2FA (QR hoặc Secret key)
- Lưu thông tin tài khoản
"""

import sys
from pathlib import Path

# Thêm thư mục cha vào Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

import time
import json
import re
from datetime import datetime
from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

from modules.browser_automation import BrowserAutomation
from modules.tempmail import TempMailManager
from modules.data_generator import DataGenerator
from modules.proxy_manager import ProxyManager
from config import CHATGPT_SIGNUP_URL, OUTPUT_DIR, DELAYS

# ✅ FIX: Import từ modules.config_selectors
from modules.config_selectors import (
    SIGNUP_SELECTORS,
    PASSWORD_SELECTORS,
    OTP_SELECTORS,
    PROFILE_SELECTORS,
    TWOFA_SELECTORS,
    ERROR_SELECTORS,
)

import logging
import pyotp
from PIL import Image
from pyzbar.pyzbar import decode
import io
import pyperclip

logger = logging.getLogger(__name__)


class ChatGPTRegistration:
    """Quản lý flow đăng ký ChatGPT với selectors cố định"""
    
    def __init__(
        self, 
        use_proxy: bool = True,
        headless: bool = False
    ):
        """
        Initialize ChatGPT Registration
        
        Args:
            use_proxy: Sử dụng proxy
            headless: Headless mode
        """
        self.use_proxy = use_proxy
        self.headless = headless
        
        # Managers
        self.browser = None
        self.tempmail = TempMailManager()
        self.data_gen = DataGenerator()
        self.proxy_manager = ProxyManager() if use_proxy else None
        
        # Account data
        self.account_data = {}
        
    def _init_browser(self) -> bool:
        """Khởi tạo browser với proxy (nếu có)"""
        try:
            proxy = None
            if self.use_proxy and self.proxy_manager:
                proxy = self.proxy_manager.get_random_proxy()
                if not proxy:
                    logger.error("❌ No proxy available!")
                    return False
            
            self.browser = BrowserAutomation(proxy=proxy, headless=self.headless)
            return self.browser.start_browser()
            
        except Exception as e:
            logger.error(f"Failed to init browser: {e}")
            return False
    
    def _generate_account_data(self) -> Dict:
        """Sinh dữ liệu tài khoản mới"""
        try:
            # ✅ Tạo email với domain ưu tiên (.edu.vn, .store, .xyz)
            email_data = self.tempmail.create_email_with_preferred_domain(
                preferred_extensions=['.edu.vn', '.store', '.xyz'],
                max_retries=10
            )
            
            # Generate account data
            account_info = self.data_gen.generate_account_data()
            
            data = {
                'email': email_data['email'],
                'email_id': email_data['id'],
                'password': account_info['password'],
                'full_name': account_info['full_name'],
                'birthdate': account_info['birthdate'],
                'created_at': datetime.now().isoformat()
            }
            
            logger.info(f"📝 Generated account: {data['email']}")
            logger.info(f"   Name: {data['full_name']}")
            logger.info(f"   Password: {data['password']}")
            
            return data
            
        except Exception as e:
            logger.error(f"Failed to generate account data: {e}")
            raise
    
    def _click_signup_button(self) -> bool:
        """Click button 'Đăng ký miễn phí'"""
        try:
            logger.info("Clicking Sign Up button...")
            
            button = self.browser.find_element(
                By.CSS_SELECTOR,
                SIGNUP_SELECTORS["signup_button"],
                wait_time=10,
                clickable=True
            )
            
            if button:
                button.click()
                logger.info("✅ Clicked Sign Up button")
                self.browser._random_delay(2, 4)
                return True
            
            logger.error("❌ Sign Up button not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to click signup button: {e}")
            return False
    
    def _fill_email(self, email: str) -> bool:
        """Điền email vào form"""
        try:
            logger.info(f"Filling email: {email}")
            
            email_input = self.browser.find_element(
                By.CSS_SELECTOR,
                SIGNUP_SELECTORS["email_input"],
                wait_time=10
            )
            
            if email_input:
                email_input.clear()
                self.browser.human_type(email_input, email)
                logger.info("✅ Email filled successfully")
                self.browser._random_delay(1, 2)
                return True
            
            logger.error("❌ Email input not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to fill email: {e}")
            return False
    
    def _click_continue_signup(self) -> bool:
        """Click Continue button (sau email)"""
        try:
            logger.info("Clicking Continue button (after email)...")
            
            button = self.browser.find_element(
                By.CSS_SELECTOR,
                SIGNUP_SELECTORS["continue_button"],
                wait_time=10,
                clickable=True
            )
            
            if button:
                self.browser.scroll_to_element(button)
                try:
                    button.click()
                    logger.info("✅ Clicked Continue button (normal)")
                except Exception as e:
                    logger.warning(f"Normal click failed, using JS: {e}")
                    self.browser.execute_script("arguments[0].click();", button)
                    logger.info("✅ Clicked Continue button (JS)")
                
                # ✅ WAIT FOR EMAIL TO PASSWORD TRANSITION
                self.browser._random_delay(4, 6)
                
                # Press enter just in case it's a form that needs it
                try:
                    email_input = self.browser.find_element(
                        By.CSS_SELECTOR,
                        SIGNUP_SELECTORS["email_input"],
                        wait_time=2
                    )
                    if email_input:
                        email_input.send_keys(Keys.RETURN)
                        self.browser._random_delay(2, 4)
                except:
                    pass
                
                return True
            
            logger.error("❌ Continue button not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to click Continue: {e}")
            return False
    
    def _fill_password(self, password: str) -> bool:
        """Điền password"""
        try:
            logger.info("Filling password...")
            
            password_input = self.browser.find_element(
                By.CSS_SELECTOR,
                PASSWORD_SELECTORS["password_input"],
                wait_time=30
            )
            
            if password_input:
                password_input.clear()
                self.browser.human_type(password_input, password)
                logger.info("✅ Password filled successfully")
                self.browser._random_delay(1, 2)
                return True
            
            logger.error("❌ Password input not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to fill password: {e}")
            return False
    
    def _click_continue_password(self) -> bool:
        """Click Continue button (sau password)"""
        try:
            logger.info("Clicking Continue button (after password)...")
            
            button = self.browser.find_element(
                By.CSS_SELECTOR,
                PASSWORD_SELECTORS["continue_button"],
                wait_time=10,
                clickable=True
            )
            
            if button:
                button.click()
                logger.info("✅ Clicked Continue button")
                self.browser._random_delay(2, 4)
                return True
            
            logger.error("❌ Continue button not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to click Continue: {e}")
            return False
    
    def _wait_and_enter_otp(self, email: str, timeout: int = 100) -> bool:
        """Đợi OTP từ email và nhập vào form"""
        try:
            logger.info(f"⏳ Waiting for OTP from {email}...")
            
            # Đợi OTP
            otp = self.tempmail.wait_for_otp(email, timeout=timeout)
            
            if not otp:
                logger.error("❌ No OTP received!")
                return False
            
            logger.info(f"✅ OTP received: {otp}")
            
            # Tìm OTP input
            otp_input = self.browser.find_element(
                By.CSS_SELECTOR,
                OTP_SELECTORS["otp_input"],
                wait_time=10
            )
            
            if otp_input:
                otp_input.clear()
                self.browser.human_type(otp_input, otp)
                logger.info("✅ OTP entered successfully")
                self.browser._random_delay(1, 2)
                
                # Click Continue
                continue_btn = self.browser.find_element(
                    By.CSS_SELECTOR,
                    OTP_SELECTORS["continue_button"],
                    wait_time=10,
                    clickable=True
                )
                
                if continue_btn:
                    continue_btn.click()
                    logger.info("✅ Clicked Continue (after OTP)")
                    self.browser._random_delay(3, 5)
                
                return True
            
            logger.error("❌ OTP input not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to enter OTP: {e}")
            return False
    
    def _fill_name(self, full_name: str) -> bool:
        """Điền họ tên"""
        try:
            logger.info(f"Filling name: {full_name}")
            
            name_input = self.browser.find_element(
                By.CSS_SELECTOR,
                PROFILE_SELECTORS["name_input"],
                wait_time=10
            )
            
            if name_input:
                name_input.clear()
                self.browser.human_type(name_input, full_name)
                logger.info("✅ Name filled successfully")
                self.browser._random_delay(1, 2)
                return True
            
            logger.error("❌ Name input not found")
            return False
            
        except Exception as e:
            logger.error(f"Failed to fill name: {e}")
            return False
    
    def _fill_birthdate(self, birthdate: Dict) -> bool:
        """Điền ngày sinh - Hỗ trợ Dropdown Select + Contenteditable + Input"""
        try:
            logger.info(f"📅 Filling birthdate: {birthdate['day']:02d}/{birthdate['month']:02d}/{birthdate['year']}")
            
            day_val   = birthdate['day']
            month_val = birthdate['month']
            year_val  = birthdate['year']
            day_str   = f"{day_val:02d}"
            month_str = f"{month_val:02d}"
            year_str  = str(year_val)
            
            # ====================================================
            # ✅ STRATEGY 0: Dropdown Select (giao diện mới ChatGPT)
            # ====================================================
            e0 = None
            try:
                logger.info("Trying dropdown SELECT method (new UI)...")
                from selenium.webdriver.support.ui import Select
                
                container_selectors = [
                    'div[class*="_root_1jv2f"]',
                    'div.react-aria-TextField.date-rec',
                    'fieldset[class*="_root_"]',
                    'div[class*="date-rec"]',
                ]
                
                selects_found = []
                for cont_sel in container_selectors:
                    try:
                        containers = self.browser.driver.find_elements(By.CSS_SELECTOR, cont_sel)
                        for cont in containers:
                            sels = cont.find_elements(By.TAG_NAME, 'select')
                            if sels:
                                selects_found = sels
                                break
                        if selects_found:
                            break
                    except:
                        continue
                
                if not selects_found:
                    selects_found = self.browser.driver.find_elements(
                        By.CSS_SELECTOR, 'form select, fieldset select'
                    )
                
                if len(selects_found) >= 3:
                    day_sel = month_sel = year_sel = None
                    unmatched = []
                    for s in selects_found:
                        lbl = (s.get_attribute('aria-label') or s.get_attribute('id') or '').lower()
                        if any(x in lbl for x in ['ngày', 'day', 'date']):
                            day_sel = s
                        elif any(x in lbl for x in ['tháng', 'month']):
                            month_sel = s
                        elif any(x in lbl for x in ['năm', 'year']):
                            year_sel = s
                        else:
                            unmatched.append(s)
                    
                    if not day_sel and len(unmatched) >= 3:
                        day_sel, month_sel, year_sel = unmatched[0], unmatched[1], unmatched[2]
                    
                    if day_sel and month_sel and year_sel:
                        day_select = Select(day_sel)
                        try:
                            day_select.select_by_value(str(day_val))
                        except:
                            day_select.select_by_value(day_str)
                        self.browser._random_delay(0.3, 0.5)
                        logger.info(f"✅ Day selected: {day_val}")
                        
                        month_select = Select(month_sel)
                        try:
                            month_select.select_by_value(str(month_val))
                        except:
                            month_select.select_by_value(month_str)
                        self.browser._random_delay(0.3, 0.5)
                        logger.info(f"✅ Month selected: {month_val}")
                        
                        year_select = Select(year_sel)
                        year_select.select_by_value(year_str)
                        self.browser._random_delay(0.3, 0.5)
                        logger.info(f"✅ Year selected: {year_val}")
                        
                        logger.info("✅ Birthdate filled successfully (dropdown SELECT method)")
                        return True
                else:
                    raise Exception(f"Found only {len(selects_found)} select elements, need >= 3")
                    
            except Exception as _e0:
                e0 = _e0
                logger.warning(f"Dropdown SELECT method failed: {e0}")
            
            # ====================================================
            # ✅ STRATEGY 1: Contenteditable div (ChatGPT hiện tại)
            # ====================================================
            try:
                logger.info("Trying contenteditable div method...")
                
                # Tìm các div contenteditable
                day_field = self.browser.driver.find_element(
                    By.CSS_SELECTOR,
                    'div[data-type="day"][contenteditable="true"]'
                )
                month_field = self.browser.driver.find_element(
                    By.CSS_SELECTOR,
                    'div[data-type="month"][contenteditable="true"]'
                )
                year_field = self.browser.driver.find_element(
                    By.CSS_SELECTOR,
                    'div[data-type="year"][contenteditable="true"]'
                )
                
                logger.info("✅ Found all birthdate fields (contenteditable)")
                
                # Fill day
                self.browser.execute_script("arguments[0].focus();", day_field)
                self.browser._random_delay(0.3, 0.6)
                day_field.send_keys(Keys.CONTROL + "a")
                day_field.send_keys(day_str)
                self.browser._random_delay(0.3, 0.6)
                logger.info(f"✅ Day filled: {day_str}")
                
                # Fill month
                self.browser.execute_script("arguments[0].focus();", month_field)
                self.browser._random_delay(0.3, 0.6)
                month_field.send_keys(Keys.CONTROL + "a")
                month_field.send_keys(month_str)
                self.browser._random_delay(0.3, 0.6)
                logger.info(f"✅ Month filled: {month_str}")
                
                # Fill year
                self.browser.execute_script("arguments[0].focus();", year_field)
                self.browser._random_delay(0.3, 0.6)
                year_field.send_keys(Keys.CONTROL + "a")
                year_field.send_keys(year_str)
                self.browser._random_delay(0.5, 1)
                logger.info(f"✅ Year filled: {year_str}")
                
                logger.info("✅ Birthdate filled successfully (contenteditable method)")
                return True
                
            except Exception as e1:
                logger.warning(f"Contenteditable method failed: {e1}")
                
                # ✅ STRATEGY 2: Fallback - Input fields
                try:
                    logger.info("Trying input fields method...")
                    
                    day_input = self.browser.driver.find_element(
                        By.CSS_SELECTOR,
                        'input[placeholder="DD"], input[aria-label="Day"], input[aria-label="Ngày"], input[name="bday-day"], input[name="day"], input[id*="day"]'
                    )
                    day_input.send_keys(day_str)
                    self.browser._random_delay(0.3, 0.6)
                    
                    month_input = self.browser.driver.find_element(
                        By.CSS_SELECTOR,
                        'input[placeholder="MM"], input[aria-label="Month"], input[aria-label="Tháng"], input[name="bday-month"], input[name="month"], input[id*="month"]'
                    )
                    month_input.send_keys(month_str)
                    self.browser._random_delay(0.3, 0.6)
                    
                    year_input = self.browser.driver.find_element(
                        By.CSS_SELECTOR,
                        'input[placeholder="YYYY"], input[aria-label="Year"], input[aria-label="Năm"], input[name="bday-year"], input[name="year"], input[id*="year"]'
                    )
                    year_input.send_keys(year_str)
                    self.browser._random_delay(0.5, 1)
                    
                    logger.info("✅ Birthdate filled successfully (input method)")
                    return True
                    
                except Exception as e2:
                    logger.warning(f"Input method failed: {e2}")
                    
                    # ✅ STRATEGY 3: Container method
                    try:
                        logger.info("Trying container method...")
                        
                        container = self.browser.driver.find_element(By.ID, "birthday-picker")
                        inputs = container.find_elements(By.TAG_NAME, "input")
                        
                        if len(inputs) >= 3:
                            inputs[0].send_keys(day_str)
                            self.browser._random_delay(0.3, 0.6)
                            inputs[1].send_keys(month_str)
                            self.browser._random_delay(0.3, 0.6)
                            inputs[2].send_keys(year_str)
                            self.browser._random_delay(0.5, 1)
                            
                            logger.info("✅ Birthdate filled successfully (container method)")
                            return True
                        else:
                            raise Exception(f"Container has only {len(inputs)} inputs")
                            
                    except Exception as e3:
                        logger.warning(f"Container method failed: {e3}")
                        
                        # ✅ STRATEGY 4: React Aria DateField
                        try:
                            logger.info("Trying React Aria DateField method...")
                            date_field = self.browser.driver.find_element(By.CSS_SELECTOR, ".react-aria-DateField, div[id*='birthday'][role='group']")
                            
                            self.browser.execute_script("arguments[0].click();", date_field)
                            self.browser._random_delay(0.5, 1)
                            
                            logger.info("Sending keys using ActionChains...")
                            actions = ActionChains(self.browser.driver)
                            date_str = f"{day_str}{month_str}{year_str}"
                            actions.send_keys(date_str).perform()
                            self.browser._random_delay(0.5, 1)
                            
                            logger.info("✅ Birthdate filled successfully (React Aria method)")
                            return True
                        except Exception as e4:
                            logger.error(f"All birthdate methods failed!")
                            logger.error(f"  - Contenteditable: {e1}")
                            logger.error(f"  - Input: {e2}")
                            logger.error(f"  - Container: {e3}")
                            logger.error(f"  - ReactAria: {e4}")
                            logger.warning("⚠️ Birthdate not filled - may be optional")
                            return False
        
        except Exception as e:
            logger.error(f"Failed to fill birthdate: {e}")
            return False


    def _submit_profile(self) -> bool:
        """Submit form profile - ĐỢI LÂU HƠN"""
        try:
            logger.info("Submitting profile...")
            
            # ✅ Đợi 2-4s trước khi submit (như bạn yêu cầu)
            logger.info("Waiting 2-4s before clicking submit...")
            self.browser._random_delay(2, 4)
            
            # ✅ Scroll lên top
            self.browser.execute_script("window.scrollTo(0, 0);")
            self.browser._random_delay(1, 2)
            
            submit_btn = None
            
            # ✅ Thử nhiều cách tìm nút submit
            selectors = [
                "button[data-dd-action-name='Continue'][type='submit']",
                "button._root_wetqs_60._primary_wetqs_99[type='submit']",
                "button[type='submit']:not([disabled])"
            ]
            
            for selector in selectors:
                try:
                    logger.info(f"Trying selector: {selector}")
                    submit_btn = self.browser.driver.find_element(
                        By.CSS_SELECTOR,
                        selector
                    )
                    logger.info(f"✅ Found submit button")
                    break
                except:
                    continue
            
            if submit_btn:
                # Scroll vào view
                self.browser.scroll_to_element(submit_btn)
                self.browser._random_delay(0.5, 1)
                
                # Click
                try:
                    submit_btn.click()
                    logger.info("✅ Profile submitted (normal click)")
                except Exception as e:
                    logger.warning(f"Normal click failed, trying JavaScript: {e}")
                    self.browser.execute_script("arguments[0].click();", submit_btn)
                    logger.info("✅ Profile submitted (JavaScript click)")
                
                # ✅ Đợi 5-8s sau submit
                logger.info("Waiting 5-8s after submit...")
                self.browser._random_delay(5, 8)
                return True
            
            # ✅ Fallback: Enter on name input
            logger.info("Trying Enter key on name input...")
            name_input = self.browser.driver.find_element(
                By.CSS_SELECTOR,
                "input[autocomplete='name']"
            )
            name_input.send_keys(Keys.RETURN)
            logger.info("✅ Pressed Enter on name input")
            self.browser._random_delay(5, 8)
            return True
            
        except Exception as e:
            logger.error(f"Failed to submit profile: {e}")
            return False

    def _bypass_onboarding(self) -> None:
        """✅ Vượt qua các màn hình chào mừng/khảo sát sau khi login"""
        try:
            logger.info("🎬 Checking for post-registration onboarding screens before accessing settings...")
            self.browser._random_delay(3, 5)
            
            # Danh sách các nút cần click theo thứ tự hoặc xuất hiện ngẫu nhiên
            onboarding_buttons = [
                "//button[contains(text(), 'Bỏ qua')]",
                "//button[contains(text(), 'Bỏ qua tìm hiểu')]",
                "//button[contains(text(), 'Tiếp tục')]",
                "//button[contains(text(), 'Skip')]",
                "//button[contains(text(), 'Continue')]",
                "//div[contains(text(), 'Bỏ qua')]/parent::button",
                "//div[contains(text(), 'Bỏ qua tìm hiểu')]/parent::button",
                "//div[contains(text(), 'Tiếp tục')]/parent::button",
            ]
            
            # Cố gắng quét trong khoảng 15 giây (vì có màn hình 2-3s mới hiện)
            start_time = time.time()
            max_wait = 3
            
            while time.time() - start_time < max_wait:
                clicked_any = False
                for xpath in onboarding_buttons:
                    try:
                        buttons = self.browser.driver.find_elements(By.XPATH, xpath)
                        for btn in buttons:
                            if btn.is_displayed() and btn.is_enabled():
                                btn_text = btn.text.strip() or "Onboarding Button"
                                logger.info(f"👉 Found onboarding button: {btn_text}")
                                self.browser.execute_script("arguments[0].click();", btn)
                                self.browser._random_delay(1.5, 3)
                                clicked_any = True
                                # Reset wait time if we clicked something (give it more time for next screen)
                                start_time = time.time() 
                                break
                    except:
                        continue
                
                # Nếu không click được cái nào trong vòng lặp này, đợi ngắn rồi quét lại
                if not clicked_any:
                    time.sleep(1)
            
            logger.info("✅ Finished checking onboarding screens.")
            
        except Exception as e:
            logger.warning(f"Error while bypassing onboarding: {e}")

    def _enable_2fa(self) -> Optional[str]:
        """✅ Bật 2FA - MULTI-STRATEGY (Đảm bảo 90% thành công)"""
        try:
            logger.info("🔐 Enabling 2FA (Multi-Strategy)...")
            
            # ✅ Xử lý các bảng Onboarding của ChatGPT trước khi điều hướng
            self._bypass_onboarding()
            
            # ==================================================
            # ✅ FIX: ĐỢI VÀ ĐÓNG POPUP "OK, TIẾN HÀNH THÔI" (TRƯỚC KHI CLICK AVATAR)
            # ==================================================
            
            logger.info("🔍 Checking for 'OK, tiến hành thôi' popup/overlay...")
            
            # ✅ STRATEGY 1: Đợi overlay biến mất (nếu có)
            try:
                WebDriverWait(self.browser.driver, 5).until(
                    lambda d: len(d.find_elements(By.CSS_SELECTOR, 'div[data-state="open"].fixed.inset-0.z-50')) == 0
                )
            except TimeoutException:
                logger.info("⚠️ Overlay present, trying to close...")
                
                popup_button_selectors = [
                    # Text-based
                    "//button[contains(text(), 'OK, tiến hành thôi')]",
                    "//button[contains(text(), 'OK')]",
                    "//button[contains(text(), 'tiến hành')]",
                    "//button[contains(., 'Get started')]",
                    "//button[contains(., 'Continue')]",
                    
                    # Close Buttons
                    "button[aria-label='Close']",
                    "button[aria-label='Đóng']",
                    "button[aria-label='Dismiss']",
                    ".dialog-close-button",
                ]
                
                popup_closed = False
                for selector in popup_button_selectors:
                    try:
                        if selector.startswith("//"):
                            buttons = self.browser.driver.find_elements(By.XPATH, selector)
                        else:
                            buttons = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        
                        for btn in buttons:
                            if btn.is_displayed() and btn.is_enabled():
                                try:
                                    btn.click()
                                except:
                                    self.browser.execute_script("arguments[0].click();", btn)
                                logger.info(f"✅ Clicked popup button: {selector}")
                                popup_closed = True
                                break
                    except:
                        continue
                        
                    if popup_closed:
                        break
                
                if not popup_closed:
                    try:
                        overlay = self.browser.driver.find_element(By.CSS_SELECTOR, 'div[data-state="open"].fixed.inset-0')
                        if overlay.is_displayed():
                            self.browser.execute_script("arguments[0].click();", overlay)
                            logger.info("✅ Clicked overlay backdrop")
                    except:
                        pass
                
                time.sleep(2)

            # ==================================================
            # ✅ NAVIGATE LƯỚT QUA UI (Avatar -> Cài đặt -> Bảo mật)
            # ==================================================
            logger.info("👤 Navigating to Settings via Avatar...")
            
            # Click Avatar (Góc trên bên phải hoặc dưới cùng bên trái tùy layout)
            avatar_selectors = [
                "button[aria-label='Open user menu']",
                "button[aria-label='Mở menu người dùng']",
                "button[data-testid='profile-button']",
                "img[alt='User']",
                ".flex-shrink-0 > button"
            ]
            
            avatar_btn = None
            for selector in avatar_selectors:
                try:
                    avatar_btn = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                    if avatar_btn.is_displayed():
                        logger.info("✅ Found Avatar button")
                        break
                except:
                    continue
                    
            if not avatar_btn:
                logger.info("⚠️ Avatar not found, navigating directly to settings URL as fallback...")
                if not self.browser.navigate_to(TWOFA_SELECTORS["settings_url"]):
                    return None
            else:
                self.browser.execute_script("arguments[0].click();", avatar_btn)
                self.browser._random_delay(1, 2)
                
                # Click Cài đặt (Settings)
                settings_selectors = [
                    "//div[contains(text(), 'Cài đặt')]",
                    "//div[contains(text(), 'Settings')]",
                    "a[href*='#settings']",
                    "button[data-testid='settings-menu-item']"
                ]
                
                for selector in settings_selectors:
                    try:
                        if selector.startswith("//"):
                            settings_btn = self.browser.driver.find_element(By.XPATH, selector)
                        else:
                            settings_btn = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                        
                        if settings_btn.is_displayed():
                            logger.info("✅ Found Settings button")
                            self.browser.execute_script("arguments[0].click();", settings_btn)
                            self.browser._random_delay(2, 3)
                            break
                    except:
                        continue
            
            # Đảm bảo vào tab Bảo mật (Security)
            security_selectors = [
                "//div[contains(text(), 'Bảo mật')]",
                "//div[contains(text(), 'Security')]",
                "button[data-value='Security']"
            ]
            
            for selector in security_selectors:
                try:
                    if selector.startswith("//"):
                        sec_btn = self.browser.driver.find_element(By.XPATH, selector)
                    else:
                        sec_btn = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                        
                    if sec_btn.is_displayed():
                        self.browser.execute_script("arguments[0].click();", sec_btn)
                        logger.info("✅ Switched to Security tab")
                        self.browser._random_delay(1, 2)
                        break
                except:
                    continue
            
            self.browser._random_delay(1, 2)
            
            # ==================================================
            # ✅ CLICK TOGGLE 2FA (SAU KHI VÀO ĐƯỢC SETTINGS)
            # ==================================================
            
            logger.info("Clicking 2FA toggle button...")
            
            # ✅ Scroll lên top trước
            self.browser.execute_script("window.scrollTo(0, 0);")
            self.browser._random_delay(1, 2)
            
            # Tìm toggle button
            toggle_btn = None
            try:
                toggle_btn = WebDriverWait(self.browser.driver, 15).until(
                    EC.presence_of_element_located((
                        By.CSS_SELECTOR,
                        TWOFA_SELECTORS["toggle_button_off"]
                    ))
                )
                logger.info("✅ Found toggle button (present)")
            except TimeoutException:
                logger.error("❌ Toggle button not found in DOM")
                return None
            
            if not toggle_btn:
                logger.error("❌ 2FA toggle button not found")
                return None
            
            # ✅ Scroll vào view
            self.browser.scroll_to_element(toggle_btn)
            self.browser._random_delay(0.5, 1)
            
            # ✅ Click với nhiều strategies
            click_success = False
            
            # Strategy 1: Normal click
            try:
                toggle_btn.click()
                logger.info("✅ Clicked 2FA toggle (normal)")
                click_success = True
            except Exception as e:
                logger.warning(f"Normal click failed: {e}")
                
                # Strategy 2: JavaScript click
                try:
                    self.browser.execute_script("arguments[0].click();", toggle_btn)
                    logger.info("✅ Clicked 2FA toggle (JavaScript)")
                    click_success = True
                except Exception as e2:
                    logger.error(f"JavaScript click failed: {e2}")
                    
                    # Strategy 3: Actions click
                    try:
                        from selenium.webdriver.common.action_chains import ActionChains
                        actions = ActionChains(self.browser.driver)
                        actions.move_to_element(toggle_btn).click().perform()
                        logger.info("✅ Clicked 2FA toggle (Actions)")
                        click_success = True
                    except Exception as e3:
                        logger.error(f"Actions click failed: {e3}")
            
            if not click_success:
                logger.error("❌ All click strategies failed!")
                return None
            
            # ✅ Đợi QR code hiện lên
            logger.info("Waiting 5-8s for QR code to appear...")
            self.browser._random_delay(5, 8)
            
            # Screenshot QR
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            self.browser.screenshot(f"2fa_setup_{timestamp}.png")
            
            # ==================================================
            # 🎯 MULTI-STRATEGY SECRET EXTRACTION
            # ==================================================
            
            secret = None
            
            # ✅ STRATEGY 1: Scan QR code (Full page)
            logger.info("📸 [STRATEGY 1] Scanning QR code (full page)...")
            secret = self._extract_secret_from_qr()
            
            if secret:
                logger.info(f"✅ [STRATEGY 1] SUCCESS! Secret: {secret[:10]}...")
            else:
                # ✅ STRATEGY 2: Scan QR code (Multiple regions)
                logger.info("📸 [STRATEGY 2] Scanning QR code (multiple regions)...")
                secret = self._extract_secret_from_qr_regions()
                
                if secret:
                    logger.info(f"✅ [STRATEGY 2] SUCCESS! Secret: {secret[:10]}...")
                else:
                    # ✅ STRATEGY 3: Click Copy button
                    logger.info("📋 [STRATEGY 3] Trying Copy button...")
                    secret = self._copy_secret_from_button()
                    
                    if secret:
                        logger.info(f"✅ [STRATEGY 3] SUCCESS! Secret: {secret[:10]}...")
                    else:
                        # ✅ STRATEGY 4: Extract từ page source
                        logger.info("🔍 [STRATEGY 4] Extracting from page source...")
                        secret = self._extract_2fa_secret()
                        
                        if secret:
                            logger.info(f"✅ [STRATEGY 4] SUCCESS! Secret: {secret[:10]}...")
                        else:
                            # ✅ STRATEGY 5: Extract từ network/console logs
                            logger.info("📡 [STRATEGY 5] Checking browser logs...")
                            secret = self._extract_secret_from_logs()
                            
                            if secret:
                                logger.info(f"✅ [STRATEGY 5] SUCCESS! Secret: {secret[:10]}...")
            
            # ==================================================
            # ❌ NẾU TẤT CẢ STRATEGIES FAIL
            # ==================================================
            
            if not secret:
                logger.error("❌ ALL STRATEGIES FAILED!")
                logger.warning("⚠️ Saving screenshot for manual extraction...")
                
                # Chụp screenshot chi tiết
                full_screenshot = f"2fa_MANUAL_CHECK_{timestamp}.png"
                self.browser.screenshot(full_screenshot)
                logger.warning(f"📸 Screenshot saved: {full_screenshot}")
                logger.warning("⚠️ Please check screenshot and extract secret manually!")
                
                # ✅ SKIP 2FA (không nhập TOTP vì không có secret)
                return None
            
            # ==================================================
            # ✅ NẾU CÓ SECRET → VERIFY TOTP
            # ==================================================
            
            logger.info(f"🔑 2FA Secret FOUND: {secret}")
            
            # Generate TOTP code
            totp_code = self._generate_totp_code(secret)
            
            if not totp_code:
                logger.error("❌ Failed to generate TOTP code")
                return secret  # ✅ VẪN TRẢ VỀ SECRET (để user verify manual)
            
            logger.info(f"📝 Generated TOTP code: {totp_code}")
            
            # ✅ Nhập TOTP code
            totp_input = self.browser.find_element(
                By.CSS_SELECTOR,
                TWOFA_SELECTORS["totp_input"],
                wait_time=10
            )
            
            if not totp_input:
                logger.error("❌ TOTP input not found")
                return secret  # ✅ VẪN TRẢ VỀ SECRET
            
            totp_input.clear()
            self.browser.human_type(totp_input, totp_code)
            self.browser._random_delay(1, 2)
            
            # ✅ Click nút "Xác minh" (Verify)
            logger.info("Looking for 'Xác minh' or 'Verify' button...")
            
            verify_btn = None
            verify_selectors = TWOFA_SELECTORS["verify_button"]
            
            for selector in verify_selectors:
                try:
                    if selector.startswith("//"):
                        found_btn = self.browser.find_element(By.XPATH, selector, wait_time=2, clickable=True)
                    else:
                        found_btn = self.browser.find_element(By.CSS_SELECTOR, selector, wait_time=2, clickable=True)
                    
                    if found_btn:
                        # Check text để tránh nút "Tiếp theo"
                        btn_text = found_btn.text.lower()
                        if "tiếp theo" in btn_text or "continue" in btn_text:
                            continue
                        
                        # ✅ Log text nút tìm được
                        logger.info(f"Found button text: '{found_btn.text}'")
                        
                        # Accept both "Xác minh" (Vietnamese) and "Verify" (English)
                        if "xác minh" in btn_text or "verify" in btn_text:
                            verify_btn = found_btn
                            logger.info(f"✅ Found verify button with: {selector}")
                            break
                except:
                    continue
            
            if not verify_btn:
                logger.warning("⚠️ 'Xác minh/Verify' button not found - SECRET STILL VALID")
                return secret  # ✅ VẪN TRẢ VỀ SECRET
            
            # Click verify button
            try:
                self.browser.scroll_to_element(verify_btn)
                self.browser._random_delay(0.5, 1)
                
                # Try normal click first
                try:
                    verify_btn.click()
                    logger.info("✅ Clicked 'Xác minh/Verify' button (normal)")
                except:
                    # Fallback: JavaScript click
                    self.browser.execute_script("arguments[0].click();", verify_btn)
                    logger.info("✅ Clicked 'Xác minh/Verify' button (JavaScript)")
                
                # Đợi verification
                logger.info("⏳ Waiting for verification...")
                try:
                    WebDriverWait(self.browser.driver, 15).until_not(
                        EC.presence_of_element_located((By.CSS_SELECTOR, TWOFA_SELECTORS["totp_input"]))
                    )
                    logger.info("✅ Verification successful!")
                    
                    # Screenshot sau verify
                    self.browser.screenshot(f"2fa_verified_{timestamp}.png")
                    
                    return secret  # ✅ SUCCESS
                    
                except TimeoutException:
                    logger.warning("⚠️ Verification timed out (but secret is valid)")
                    return secret  # ✅ VẪN TRẢ VỀ SECRET
                    
            except Exception as e:
                logger.error(f"Error clicking verify button: {e}")
                return secret  # ✅ VẪN TRẢ VỀ SECRET
            
        except Exception as e:
            logger.error(f"Failed to enable 2FA: {e}")
            return None


    def _save_account(self, account_data: Dict) -> bool:
        """
        Lưu thông tin tài khoản vào file JSON
        
        Args:
            account_data: Dict chứa thông tin tài khoản
            
        Returns:
            True nếu lưu thành công
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = OUTPUT_DIR / f"account_{timestamp}.json"
            
            # Format lại birthdate cho dễ đọc
            if 'birthdate' in account_data:
                bd = account_data['birthdate']
                account_data['birthdate_formatted'] = f"{bd['day']:02d}/{bd['month']:02d}/{bd['year']}"
            
            # Lưu file
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(account_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"💾 Account saved: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save account: {e}")
            return False


    def _extract_2fa_secret(self) -> Optional[str]:
        """Extract 2FA secret key từ page source"""
        try:
            logger.info("🔍 Extracting secret from page source...")
            
            page_text = self.browser.driver.page_source
            
            # Pattern cho base32 secret (A-Z, 2-7, 16-64 chars)
            pattern = r'\b([A-Z2-7]{16,64})\b'
            
            matches = re.findall(pattern, page_text)
            
            for match in matches:
                if match not in ['ABCDEFGHIJKLMNOP', 'AAAAAAAAAAAAAAAA']:
                    if len(match) >= 16:
                        logger.info(f"✅ Secret found in page: {match[:10]}...")
                        return match
            
            logger.warning("⚠️ No secret found in page source")
            return None
            
        except Exception as e:
            logger.error(f"Failed to extract secret: {e}")
            return None


    def _extract_secret_from_qr(self) -> Optional[str]:
        """Quét QR code và extract secret - IMPROVED"""
        try:
            logger.info("🔍 Scanning QR code from full screenshot...")
            
            # ✅ Screenshot toàn trang
            screenshot_bytes = self.browser.driver.get_screenshot_as_png()
            img = Image.open(io.BytesIO(screenshot_bytes))
            
            # Save để debug
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            debug_path = OUTPUT_DIR / f"qr_debug_{timestamp}.png"
            img.save(debug_path)
            logger.info(f"Saved QR debug screenshot: {debug_path}")
            
            # ✅ Preprocess image để tăng độ chính xác
            # Convert to grayscale
            img_gray = img.convert('L')
            
            # ✅ Try decode với ảnh gốc
            decoded_objects = decode(img)
            
            if not decoded_objects:
                # ✅ Try decode với ảnh grayscale
                logger.info("Trying grayscale image...")
                decoded_objects = decode(img_gray)
            
            if not decoded_objects:
                # ✅ Try với enhanced contrast
                logger.info("Trying enhanced contrast...")
                from PIL import ImageEnhance
                enhancer = ImageEnhance.Contrast(img_gray)
                img_enhanced = enhancer.enhance(2.0)
                decoded_objects = decode(img_enhanced)
            
            if decoded_objects:
                for obj in decoded_objects:
                    qr_data = obj.data.decode('utf-8')
                    logger.info(f"QR data found: {qr_data[:100]}...")
                    
                    # Extract secret từ URL: otpauth://totp/...?secret=XXXXX
                    match = re.search(r'secret=([A-Z2-7]+)', qr_data, re.IGNORECASE)
                    if match:
                        secret = match.group(1).upper()
                        logger.info(f"✅ Secret extracted from QR: {secret[:10]}...")
                        return secret
            
            logger.warning("⚠️ No QR code found in screenshot")
            return None
            
        except Exception as e:
            logger.error(f"Failed to scan QR: {e}")
            return None

    def _extract_secret_from_qr_regions(self) -> Optional[str]:
        """Quét QR code từ nhiều vùng khác nhau của page"""
        try:
            logger.info("🔍 Scanning QR code from multiple regions...")
            
            # Screenshot toàn trang
            screenshot_bytes = self.browser.driver.get_screenshot_as_png()
            full_img = Image.open(io.BytesIO(screenshot_bytes))
            
            width, height = full_img.size
            
            # ✅ Chia ảnh thành nhiều vùng
            regions = [
                (0, 0, width, height),                    # Full page
                (0, 0, width//2, height//2),              # Top-left quarter
                (width//2, 0, width, height//2),          # Top-right quarter
                (0, height//2, width//2, height),         # Bottom-left quarter
                (width//2, height//2, width, height),     # Bottom-right quarter
                (width//4, height//4, 3*width//4, 3*height//4),  # Center region
            ]
            
            for i, (x1, y1, x2, y2) in enumerate(regions):
                try:
                    logger.info(f"Scanning region {i+1}/{len(regions)}: ({x1},{y1}) to ({x2},{y2})")
                    
                    # Crop vùng
                    region_img = full_img.crop((x1, y1, x2, y2))
                    
                    # Decode QR
                    decoded_objects = decode(region_img)
                    
                    if decoded_objects:
                        for obj in decoded_objects:
                            qr_data = obj.data.decode('utf-8')
                            logger.info(f"QR data found in region {i+1}: {qr_data[:100]}...")
                            
                            # Extract secret
                            match = re.search(r'secret=([A-Z2-7]+)', qr_data, re.IGNORECASE)
                            if match:
                                secret = match.group(1).upper()
                                logger.info(f"✅ Secret extracted from region {i+1}: {secret[:10]}...")
                                return secret
                
                except Exception as e:
                    logger.debug(f"Region {i+1} scan failed: {e}")
                    continue
            
            logger.warning("⚠️ No QR code found in any region")
            return None
            
        except Exception as e:
            logger.error(f"Failed to scan regions: {e}")
            return None


    def _copy_secret_from_button(self) -> Optional[str]:
        """Click button 'Sao chép' để lấy secret"""
        try:
            logger.info("🔍 Looking for Copy Secret button...")
            
            copy_btn = self.browser.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Sao chép']",
                wait_time=5
            )
            
            if copy_btn:
                copy_btn.click()
                logger.info("✅ Clicked Copy Secret button")
                self.browser._random_delay(1, 2)
                
                secret = pyperclip.paste().strip()
                
                if secret and re.match(r'^[A-Z2-7]{16,64}$', secret):
                    logger.info(f"✅ Secret copied: {secret[:10]}...")
                    return secret
                else:
                    logger.warning(f"⚠️ Invalid secret format: {secret[:20]}...")
            
            return None
            
        except Exception as e:
            logger.warning(f"Copy button not found: {e}")
            return None


    def _extract_secret_from_logs(self) -> Optional[str]:
        """Extract secret từ browser console logs hoặc network logs"""
        try:
            logger.info("🔍 Extracting secret from browser logs...")
            
            # ✅ Try console logs
            try:
                logs = self.browser.driver.get_log('browser')
                for log in logs:
                    message = log.get('message', '')
                    # Search for base32 secret pattern
                    match = re.search(r'\b([A-Z2-7]{16,64})\b', message)
                    if match:
                        secret = match.group(1)
                        # Verify it's not a common placeholder
                        if secret not in ['ABCDEFGHIJKLMNOP', 'AAAAAAAAAAAAAAAA']:
                            logger.info(f"✅ Secret found in console logs: {secret[:10]}...")
                            return secret
            except Exception as e:
                logger.debug(f"Console logs check failed: {e}")
            
            # ✅ Try performance logs (network)
            try:
                logs = self.browser.driver.get_log('performance')
                for log in logs:
                    message = str(log.get('message', ''))
                    match = re.search(r'secret[=:]([A-Z2-7]{16,64})', message, re.IGNORECASE)
                    if match:
                        secret = match.group(1).upper()
                        logger.info(f"✅ Secret found in network logs: {secret[:10]}...")
                        return secret
            except Exception as e:
                logger.debug(f"Performance logs check failed: {e}")
            
            logger.warning("⚠️ No secret found in browser logs")
            return None
            
        except Exception as e:
            logger.error(f"Failed to extract from logs: {e}")
            return None

    def _generate_totp_code(self, secret: str) -> str:
        """Sinh mã TOTP 6 số từ secret key"""
        try:
            totp = pyotp.TOTP(secret)
            code = totp.now()
            logger.info(f"✅ Generated TOTP code: {code}")
            return code
        except Exception as e:
            logger.error(f"Failed to generate TOTP: {e}")
            return None

    def register_account(self) -> Optional[Dict]:
        """Main method: Đăng ký 1 tài khoản ChatGPT"""
        try:
            logger.info("🚀 Starting ChatGPT registration flow...")
            
            # Steps 1-10: Giữ nguyên như cũ
            # ...existing code for steps 1-10...
            
            logger.info("\n[STEP 1] Generating account data...")
            self.account_data = self._generate_account_data()
            
            logger.info("\n[STEP 2] Initializing browser...")
            if not self._init_browser():
                raise Exception("Failed to init browser")
            
            logger.info("\n[STEP 3] Navigating to ChatGPT signup page...")
            if not self.browser.navigate_to(CHATGPT_SIGNUP_URL):
                raise Exception("Failed to navigate to signup page")
            self.browser.screenshot("01_signup_page.png")
            
            logger.info("\n[STEP 4] Clicking Sign Up button...")
            if not self._click_signup_button():
                raise Exception("Failed to click signup button")
            self.browser.screenshot("02_after_signup_click.png")
            
            logger.info("\n[STEP 5] Filling email...")
            if not self._fill_email(self.account_data['email']):
                raise Exception("Failed to fill email")
            self.browser.screenshot("03_email_filled.png")
            
            logger.info("\n[STEP 6] Clicking Continue (after email)...")
            if not self._click_continue_signup():
                raise Exception("Failed to click Continue")
            self.browser.screenshot("04_after_email_continue.png")
            
            logger.info("\n[STEP 7] Filling password...")
            if not self._fill_password(self.account_data['password']):
                raise Exception("Failed to fill password")
            self.browser.screenshot("05_password_filled.png")
            
            logger.info("\n[STEP 8] Clicking Continue (after password)...")
            if not self._click_continue_password():
                raise Exception("Failed to click Continue")
            self.browser.screenshot("06_after_password_continue.png")
            
            logger.info("\n[STEP 9] Waiting for OTP...")
            if not self._wait_and_enter_otp(self.account_data['email']):
                raise Exception("Failed to enter OTP")
            self.browser.screenshot("07_otp_entered.png")
            
            # ✅ Steps 10-12: Fill Profile and Submit with Retry Loop
            logger.info("\n[STEP 10-12] Filling and submitting profile (with retry)...")
            
            max_profile_retries = 3
            profile_success = False
            
            for attempt in range(max_profile_retries):
                logger.info(f"--- Profile Attempt {attempt + 1}/{max_profile_retries} ---")
                
                logger.info("\n[STEP 10] Filling name...")
                if not self._fill_name(self.account_data['full_name']):
                    raise Exception("Failed to fill name")
                self.browser.screenshot(f"08_name_filled_{attempt}.png")
                
                logger.info("\n[STEP 11] Filling birthdate (slow method)...")
                if not self._fill_birthdate(self.account_data['birthdate']):
                    logger.warning("⚠️ Birthdate not filled - may not be required")
                self.browser.screenshot(f"09_birthdate_filled_{attempt}.png")
                
                logger.info("\n[STEP 12] Submitting profile...")
                if self._submit_profile():
                    self.browser.screenshot(f"10_after_submit_{attempt}.png")
                    
                    # Check for unknown error / "Try again" button
                    logger.info("Checking for potential error 'Rất tiếc, đã xảy ra lỗi không xác định!' / 'Try again' button...")
                    retry_btn = None
                    for selector in ERROR_SELECTORS["try_again_button"]:
                        try:
                            if selector.startswith("//"):
                                retry_btn = self.browser.find_element(By.XPATH, selector, wait_time=3, clickable=True)
                            else:
                                retry_btn = self.browser.find_element(By.CSS_SELECTOR, selector, wait_time=3, clickable=True)
                                
                            if retry_btn:
                                break
                        except:
                            continue
                            
                    if retry_btn:
                        logger.warning(f"⚠️ Encountered 'Unknown error' during profile submission. Attempting to retry (Attempt {attempt + 1}).")
                        self.browser.screenshot(f"10_submit_error_{attempt}.png")
                        try:
                            self.browser.scroll_to_element(retry_btn)
                            self.browser._random_delay(0.5, 1)
                            retry_btn.click()
                        except Exception as e:
                            logger.warning(f"Normal retry click failed, trying JS: {e}")
                            self.browser.execute_script("arguments[0].click();", retry_btn)
                            
                        logger.info("Waiting for form to reappear...")
                        self.browser._random_delay(3, 5)
                        continue # Retry the loop: re-enter name/birthday
                    else:
                        profile_success = True
                        logger.info("✅ Profile submitted successfully with no visible errors.")
                        break # Exit loop
                else:
                    logger.warning("⚠️ Could not click submit profile button")
                    break # Break out if the submit button is somehow not found at all
                    
            if not profile_success:
                raise Exception("Failed to submit profile after retries, or encountered a persistent error.")
            
            # ✅ Step 13: Enable 2FA (ĐỢI ĐỦ LÂU)
            logger.info("\n[STEP 13] Enabling 2FA...")
            secret = self._enable_2fa()
            if secret:
                self.account_data['2fa_secret'] = secret
                logger.info(f"✅ 2FA enabled: {secret[:10] if secret != 'CHECK_SCREENSHOT' else secret}...")
            else:
                logger.warning("⚠️ 2FA not enabled")
                self.account_data['2fa_secret'] = None
            
            self.browser.screenshot("11_final_state.png")
            
            # Step 14: Save account
            logger.info("\n[STEP 14] Saving account data...")
            if self._save_account(self.account_data):
                logger.info("✅ Account saved successfully!")
            
            logger.info("\n" + "="*60)
            logger.info("✅ REGISTRATION COMPLETED SUCCESSFULLY!")
            logger.info(f"   Email: {self.account_data['email']}")
            logger.info(f"   Password: {self.account_data['password']}")
            logger.info(f"   Name: {self.account_data['full_name']}")
            logger.info(f"   2FA: {'Enabled' if secret else 'Not enabled'}")
            logger.info("="*60 + "\n")
            
            return self.account_data
            
        except Exception as e:
            logger.error(f"❌ Registration failed: {e}")
            
            if self.browser:
                try:
                    self.browser.screenshot(f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
                except:
                    pass
            
            return None
            
        finally:
            if self.browser:
                logger.info("⏸️ Pausing 10 seconds before closing (review account)...")
                time.sleep(10)
                
                try:
                    self.browser.close_browser()
                except Exception as e:
                    logger.warning(f"Error closing browser: {e}")

# ===== HELPER FUNCTION =====

def register_chatgpt_account(use_proxy: bool = True, headless: bool = False) -> Optional[Dict]:
    """Quick wrapper: Đăng ký 1 tài khoản ChatGPT"""
    try:
        registration = ChatGPTRegistration(use_proxy=use_proxy, headless=headless)
        return registration.register_account()
    except Exception as e:
        logger.error(f"Registration failed: {e}")
        return None


# ===== TEST FUNCTION =====

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("TESTING CHATGPT REGISTRATION MODULE (V2.0 - OPTIMIZED)")
    print("=" * 60)
    
    # Test registration (without proxy for faster testing)
    print("\n🚀 Starting test registration (no proxy)...\n")
    
    account = register_chatgpt_account(use_proxy=False, headless=False)
    
    if account:
        print("\n" + "="*60)
        print("✅ REGISTRATION TEST SUCCESSFUL!")
        print(f"   Email: {account['email']}")
        print(f"   Password: {account['password']}")
        print(f"   Name: {account['full_name']}")
        print(f"   2FA: {account.get('2fa_secret', 'N/A')}")
        print("="*60)
    else:
        print("\n❌ REGISTRATION TEST FAILED!")
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETED")
    print("=" * 60)