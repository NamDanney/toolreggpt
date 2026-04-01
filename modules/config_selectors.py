"""
ChatGPT UI Selectors (Updated: 2025-12-01)
"""

# ===== SIGNUP PAGE =====
SIGNUP_SELECTORS = {
    "signup_button": "button[data-testid='signup-button'], button[type='submit']",
    "email_input": "input[type='email'], input#email, input[name='email']",
    "continue_button": "button[type='submit'], button.btn.btn-primary[type='submit']",
}

# ===== PASSWORD PAGE =====
PASSWORD_SELECTORS = {
    "password_input": "input[type='password'], input[name='password'], input[name='current-password'], input[autocomplete='new-password'], input[autocomplete='current-password webauthn'], input[id*='password']",
    "continue_button": "button[type='submit'], button[data-dd-action-name='Continue']",
}

# ===== OTP PAGE =====
OTP_SELECTORS = {
    "otp_input": "input[autocomplete='one-time-code']",
    "continue_button": "button[type='submit'][name='intent'][value='validate'], button[type='submit']",
}

# ===== PROFILE PAGE (Name + Birthdate) =====
PROFILE_SELECTORS = {
    "name_input": "input[autocomplete='name'], .react-aria-TextField input[type='text'], input[name='name']",
    
    "birthdate_day": "div[data-type='day']",
    "birthdate_month": "div[data-type='month']",
    "birthdate_year": "div[data-type='year']",
    
    "submit_button": [
        "button[type='submit']:not([disabled])",
        "button[data-dd-action-name='Continue']",
        "button._primary_wetqs_99[type='submit']:not([disabled])",
        "button._root_wetqs_60._primary_wetqs_99[type='submit']",
        "//button[contains(text(), 'Hoàn tất')]",
        "//button[contains(text(), 'Complete')]"
    ],
}

# ===== ERROR PAGE (After Submit Profile or Anywhere) =====
ERROR_SELECTORS = {
    "try_again_button": [
        "button[data-dd-action-name='Try again']",
        "//button[contains(text(), 'Thử lại')]",
        "//button[contains(text(), 'Try again')]",
        "._root_3rdp0_62._outline_3rdp0_115"
    ],
    "error_message": [
        "div.text-center.text-gray-900",  # Div chứa text lỗi (trong screenshot mẫu)
        "div[data-testid='error-message']",
        "//div[contains(text(), 'The email you provided is not supported')]",
        "//div[contains(text(), 'lỗi không xác định')]"
    ]
}

# ===== 2FA PAGE =====
TWOFA_SELECTORS = {
    "settings_url": "https://chatgpt.com/#settings/Security",
    "toggle_button_off": "button[data-testid='mfa-authenticator-toggle'][aria-checked='false'], button[role='switch'][aria-checked='false']",
    "toggle_button_on": "button[data-testid='mfa-authenticator-toggle'][aria-checked='true'], button[role='switch'][aria-checked='true']",
    "copy_secret_button": "button[aria-label='Sao chép'], button[aria-label='Copy']",
    "qr_code_image": "img, canvas, svg",
    
    # ✅ FIX: Input TOTP
    "totp_input": 'input[placeholder*="6 chữ số"], input[placeholder*="6-digit"]',
    
    # ✅ FIX: Nút "Xác minh" - Ưu tiên XPath tìm theo TEXT
    "verify_button": [
        "//button[descendant::div[contains(text(), 'Xác minh')]]",  # ✅ Chính xác nhất theo ảnh
        "//button[contains(., 'Xác minh')]",
        "//div[contains(@class, 'flex-row-reverse')]//button[contains(@class, 'btn-primary')]",
        "//button[contains(text(), 'Verify')]",
    ],
}