"""
Tạo Chrome Extension để xử lý Authenticated Proxy
(Vì undetected-chromedriver không hỗ trợ proxy auth trực tiếp)
- Option 3: Cache extension theo proxy (tạo 1 lần, dùng lại)
"""

import zipfile
import os
from pathlib import Path
from typing import Dict
import logging

logger = logging.getLogger(__name__)


def create_proxy_auth_extension(proxy: Dict, output_dir: Path) -> Path:
    """
    Tạo Chrome Extension để authenticate proxy
    (Chỉ tạo lại nếu proxy thay đổi - CACHE)
    
    Args:
        proxy: Dict {'host', 'port', 'username', 'password'}
        output_dir: Thư mục lưu extension
        
    Returns:
        Path đến file .zip extension
    """
    
    # ✅ FIX: Tạo filename theo proxy để cache
    proxy_hash = f"{proxy['host']}_{proxy['port']}_{proxy['username']}"
    plugin_zip = output_dir / f"proxy_auth_{hash(proxy_hash) % 10000}.zip"
    
    # ✅ Nếu file đã tồn tại, dùng lại
    if plugin_zip.exists():
        logger.info(f"♻️ Reusing existing proxy extension: {plugin_zip.name}")
        return plugin_zip
    
    # ✅ Chỉ tạo mới nếu chưa có
    manifest_json = """
    {
        "version": "1.0.0",
        "manifest_version": 2,
        "name": "Proxy Auth Extension",
        "permissions": [
            "proxy",
            "tabs",
            "unlimitedStorage",
            "storage",
            "<all_urls>",
            "webRequest",
            "webRequestBlocking"
        ],
        "background": {
            "scripts": ["background.js"]
        },
        "minimum_chrome_version":"22.0.0"
    }
    """
    
    background_js = """
    var config = {
            mode: "fixed_servers",
            rules: {
              singleProxy: {
                scheme: "http",
                host: "%s",
                port: parseInt(%s)
              },
              bypassList: ["localhost"]
            }
          };

    chrome.proxy.settings.set({value: config, scope: "regular"}, function() {});

    function callbackFn(details) {
        return {
            authCredentials: {
                username: "%s",
                password: "%s"
            }
        };
    }

    chrome.webRequest.onAuthRequired.addListener(
                callbackFn,
                {urls: ["<all_urls>"]},
                ['blocking']
    );
    """ % (proxy['host'], proxy['port'], proxy['username'], proxy['password'])
    
    # Tạo thư mục tạm
    plugin_dir = output_dir / "proxy_auth_plugin"
    plugin_dir.mkdir(exist_ok=True)
    
    # Ghi file manifest.json
    with open(plugin_dir / "manifest.json", 'w') as f:
        f.write(manifest_json)
    
    # Ghi file background.js
    with open(plugin_dir / "background.js", 'w') as f:
        f.write(background_js)
    
    # Tạo file .zip
    with zipfile.ZipFile(plugin_zip, 'w') as zp:
        zp.write(plugin_dir / "manifest.json", "manifest.json")
        zp.write(plugin_dir / "background.js", "background.js")
    
    logger.info(f"✅ Created new proxy extension: {plugin_zip.name}")
    
    # Cleanup thư mục tạm
    import shutil
    shutil.rmtree(plugin_dir)
    
    return plugin_zip