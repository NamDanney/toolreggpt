"""
Modules package for ChatGPT Auto Register Tool
"""

from .tempmail import TempMailManager, create_temp_email, get_otp_from_email
from .data_generator import (
    DataGenerator,
    generate_password,
    generate_vietnamese_name,
    generate_birthdate
)
from .proxy_manager import ProxyManager, get_random_proxy, check_proxy
from .browser_automation import BrowserAutomation, create_browser
from .chatgpt_register import ChatGPTRegistration, register_chatgpt_account

__all__ = [
    # TempMail
    'TempMailManager',
    'create_temp_email',
    'get_otp_from_email',
    
    # Data Generator
    'DataGenerator',
    'generate_password',
    'generate_vietnamese_name',
    'generate_birthdate',
    
    # Proxy Manager
    'ProxyManager',
    'get_random_proxy',
    'check_proxy',
    
    # Browser Automation
    'BrowserAutomation',
    'create_browser',
    
    # ChatGPT Registration
    'ChatGPTRegistration',
    'register_chatgpt_account',
]