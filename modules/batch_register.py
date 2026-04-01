"""
Module đăng ký hàng loạt tài khoản ChatGPT
- Multi-threading với proxy rotation ngẫu nhiên
- Xuất file TXT: email|password|2fa|name
- Progress tracking real-time
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import time
import threading
from datetime import datetime
from typing import Optional, Dict, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging

from modules.chatgpt_register import ChatGPTRegistration
from modules.proxy_manager import ProxyManager
from config import OUTPUT_DIR, MAX_RETRIES, RETRY_DELAY, MAX_THREADS, THREAD_START_DELAY

logger = logging.getLogger(__name__)


class BatchRegistration:
    """Quản lý đăng ký hàng loạt với multi-threading + proxy rotation"""
    
    def __init__(
        self,
        target_count: int,
        use_proxy: bool = True,
        max_workers: int = 3,
        headless: bool = False,
        on_account_started: Optional[callable] = None,
        on_account_progress: Optional[callable] = None,
        on_account_created: Optional[callable] = None,
        on_account_failed: Optional[callable] = None
    ):
        """
        Args:
            target_count: Số tài khoản cần đăng ký
            use_proxy: Sử dụng proxy
            headless: Headless mode
            max_workers: Số luồng chạy đồng thời
            on_account_started: Callback khi BẮT ĐẦU tạo account
            on_account_progress: Callback khi có TIẾN TRÌNH
            on_account_created: Callback khi tạo thành công
            on_account_failed: Callback khi tạo thất bại
        """
        self.target_count = target_count
        self.use_proxy = use_proxy
        self.max_workers = max_workers
        self.headless = headless
        
        # Callbacks
        self.on_account_started = on_account_started
        self.on_account_progress = on_account_progress
        self.on_account_created = on_account_created
        self.on_account_failed = on_account_failed
        
        # Thread-safe counters
        self.lock = threading.Lock()
        self.success_count = 0
        self.failed_count = 0
        self.total_processed = 0
        # ✅ NEW: Counter riêng cho account_num (không dùng total_processed)
        self.account_num_counter = 0
        
        # Storage
        self.successful_accounts = []
        
        # Proxy manager
        self.proxy_manager = ProxyManager() if use_proxy else None
        
        # Output file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.output_file = OUTPUT_DIR / f"batch_accounts_{timestamp}.txt"
        self._init_output_file()
    
    def _init_output_file(self) -> None:
        """Khởi tạo file TXT - ĐƠN GIẢN HƠN"""
        with open(self.output_file, 'w', encoding='utf-8') as f:
            f.write(f"ClonzenTeam - RegGPT\n")
            f.write(f"Format: email|password|2fa_secret|full_name\n")
            f.write("#" + "="*70 + "\n\n")
        
        logger.info(f"📄 Output file created: {self.output_file}")
    
    def _register_single_account(self, thread_id: int, attempt: int = 1) -> Optional[Dict]:
        """Đăng ký 1 tài khoản (với retry + progress callbacks)"""
        try:
            # ✅ FIX: Dùng counter riêng (thread-safe increment)
            with self.lock:
                self.account_num_counter += 1
                account_num = self.account_num_counter
            
            # ✅ FIX: Emit STARTED callback với account_num
            if self.on_account_started:
                self.on_account_started({'account_num': account_num})
            
            logger.info(f"\n{'='*70}")
            logger.info(f"[THREAD-{thread_id}] 🚀 REGISTERING ACCOUNT #{account_num}")
            logger.info(f"   Progress: {self.success_count}/{self.target_count}")
            logger.info(f"   Success: {self.success_count} | Failed: {self.failed_count}")
            logger.info(f"{'='*70}\n")
            
            # ✅ Emit PROGRESS callbacks với account_num
            def emit_progress(status: str, email: str = None, password: str = None):
                if self.on_account_progress:
                    data = {
                        'account_num': account_num,
                        'status': status
                    }
                    # ✅ NEW: Thêm email/password nếu có
                    if email:
                        data['email'] = email
                    if password:
                        data['password'] = password
                    
                    self.on_account_progress(data)
            
            emit_progress('Đang khởi tạo...')
            
            # ✅ Lấy proxy NGẪU NHIÊN cho thread này
            proxy = self._get_proxy_for_thread() if self.use_proxy else None
            
            # Tạo registration instance
            registration = ChatGPTRegistration(
                use_proxy=bool(proxy),
                headless=self.headless
            )
            
            # ✅ QUAN TRỌNG: Override _generate_account_data để emit email/password ngay
            original_generate = registration._generate_account_data
            
            def custom_generate():
                data = original_generate()
                # ✅ Emit ngay khi có email/password
                emit_progress('Đã tạo email/password', 
                            email=data['email'], 
                            password=data['password'])
                return data
            
            registration._generate_account_data = custom_generate
            
            # Override _init_browser
            original_init = registration._init_browser
            def custom_init():
                emit_progress('Đang mở trình duyệt...')
                return original_init()
            registration._init_browser = custom_init
            
            # Override _fill_email
            original_fill_email = registration._fill_email
            def custom_fill_email(email):
                emit_progress('Đang nhập email...', email=email)
                return original_fill_email(email)
            registration._fill_email = custom_fill_email
            
            # Override _fill_password
            original_fill_password = registration._fill_password
            def custom_fill_password(password):
                emit_progress('Đang nhập mật khẩu...', password=password)
                return original_fill_password(password)
            registration._fill_password = custom_fill_password
            
            # Override _wait_and_enter_otp
            original_wait_otp = registration._wait_and_enter_otp
            def custom_wait_otp(email, timeout=100):
                emit_progress('Đang chờ OTP...')
                return original_wait_otp(email, timeout)
            registration._wait_and_enter_otp = custom_wait_otp
            
            # Override _fill_name
            original_fill_name = registration._fill_name
            def custom_fill_name(name):
                emit_progress('Đang nhập tên...')
                return original_fill_name(name)
            registration._fill_name = custom_fill_name
            
            # Override _enable_2fa
            original_enable_2fa = registration._enable_2fa
            def custom_enable_2fa():
                emit_progress('Đang bật 2FA...')
                return original_enable_2fa()
            registration._enable_2fa = custom_enable_2fa
            
            # Đăng ký account
            emit_progress('Đang đăng ký...')
            account = registration.register_account()
            
            if account:
                # ✅ QUAN TRỌNG: Thêm account_num vào account data
                account['account_num'] = account_num
                logger.info(f"[THREAD-{thread_id}] ✅ Account #{account_num} registered successfully!")
                return account
            else:
                logger.error(f"[THREAD-{thread_id}] ❌ Account #{account_num} failed")
                return None
                
        except Exception as e:
            logger.error(f"[THREAD-{thread_id}] Error registering account: {e}")
            return None
    
    def _get_proxy_for_thread(self) -> Optional[Dict]:
        """
        Lấy proxy NGẪU NHIÊN cho mỗi thread
        (Thread-safe - mỗi thread gọi sẽ nhận proxy khác nhau)
        """
        if not self.proxy_manager:
            return None
        
        # Thread-safe get random proxy
        with self.lock:
            proxy = self.proxy_manager.get_random_proxy()
        
        if proxy:
            logger.info(f"[Thread-{threading.current_thread().name}] Using proxy: {proxy['host']}:{proxy['port']}")
        
        return proxy
    
    def run(self) -> Dict:
        """
        Chạy batch registration (multi-threading)
        
        Returns:
            Summary dict
        """
        logger.info(f"\n{'='*70}")
        logger.info(f" STARTING BATCH REGISTRATION (MULTI-THREADING)")
        logger.info(f"   Target: {self.target_count} accounts")
        logger.info(f"   Threads: {self.max_workers}")
        logger.info(f"   Proxy: {'Enabled (Random rotation)' if self.use_proxy else 'Disabled'}")
        logger.info(f"{'='*70}\n")
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="Worker") as executor:
            futures = {}
            
            # ✅ FIX: Submit tasks với delay để tránh xung đột ChromeDriver
            for i in range(self.target_count):
                thread_id = (i % self.max_workers) + 1
                
                # ✅ Delay 2-3s giữa mỗi lần submit để tránh xung đột
                if i > 0:
                    delay = THREAD_START_DELAY
                    logger.info(f"⏸️ Waiting {delay}s before starting next thread...")
                    time.sleep(delay)
                
                future = executor.submit(self._register_single_account, thread_id)
                futures[future] = i + 1
                
                logger.info(f"✅ Submitted task #{i + 1} (Thread-{thread_id})")
            
            # Process completed tasks
            for future in as_completed(futures):
                task_num = futures[future]
                
                # Thread-safe increment
                with self.lock:
                    self.total_processed += 1
                
                try:
                    account = future.result()
                    
                    if account:
                        # ✅ SUCCESS
                        with self.lock:
                            self.success_count += 1
                            self.successful_accounts.append(account)
                        
                        logger.info(f"\n✅ Task #{task_num} completed: {account['email']}")
                        logger.info(f"   Progress: {self.total_processed}/{self.target_count}")
                        
                        # ✅ Lưu vào file
                        self._save_account(account)
                        
                        # ✅ Callback created với account_num
                        if self.on_account_created:
                            self.on_account_created(account)
                        
                    else:
                        # ✅ FAILED
                        with self.lock:
                            self.failed_count += 1
                        
                        logger.error(f"\n❌ Task #{task_num} failed")
                        
                        # ✅ Gọi callback failed với account_num từ task_num
                        if self.on_account_failed:
                            self.on_account_failed({
                                'account_num': task_num,
                                'email': 'N/A',
                                'password': 'N/A',
                                'full_name': 'N/A'
                            })
                    
                except Exception as e:
                    with self.lock:
                        self.failed_count += 1
                    
                    logger.error(f"\n❌ Task #{task_num} error: {e}")
                    
                    # ✅ Gọi callback failed
                    if self.on_account_failed:
                        self.on_account_failed({
                            'account_num': task_num,
                            'email': 'N/A',
                            'password': 'N/A',
                            'full_name': 'N/A'
                        })
        
        # ✅ Cleanup
        self._cleanup_output_folder()
        
        # ✅ Generate summary
        elapsed_time = time.time() - start_time
        summary = self._generate_summary(elapsed_time)
        
        return summary
    
    def _generate_summary(self, elapsed_time: float) -> Dict:
        """Tạo báo cáo tổng kết"""
        summary = {
            'target': self.target_count,
            'total_processed': self.total_processed,
            'success': self.success_count,
            'failed': self.failed_count,
            'success_rate': (self.success_count / self.total_processed * 100) if self.total_processed > 0 else 0,
            'elapsed_time': elapsed_time,
            'avg_time_per_account': elapsed_time / self.total_processed if self.total_processed > 0 else 0,
            'output_file': str(self.output_file),
            'threads_used': self.max_workers
        }
        
        # ✅ KHÔNG GHI SUMMARY VÀO FILE NỮA (chỉ để trong log)
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📊 BATCH REGISTRATION COMPLETED!")
        logger.info(f"{'='*70}")
        logger.info(f"Target: {summary['target']} accounts")
        logger.info(f"Success: {summary['success']} ✅")
        logger.info(f"Failed: {summary['failed']} ❌")
        logger.info(f"Success Rate: {summary['success_rate']:.1f}%")
        logger.info(f"Total Time: {elapsed_time/60:.1f} minutes")
        logger.info(f"Avg Time/Account: {summary['avg_time_per_account']/60:.1f} minutes")
        logger.info(f"Threads Used: {summary['threads_used']}")
        logger.info(f"Output File: {summary['output_file']}")
        logger.info(f"{'='*70}\n")
        
        return summary
    
    def _cleanup_output_folder(self) -> None:
        """Tự động dọn dẹp screenshots, JSON files VÀ proxy extensions cũ"""
        try:
            logger.info("\n🧹 Cleaning up output folder...")
            
            deleted_png = 0
            deleted_json = 0
            deleted_proxy = 0
            
            for file in OUTPUT_DIR.glob("*"):
                if file.is_file():
                    filename = file.name
                    
                    # Xóa PNG
                    if filename.endswith('.png'):
                        file.unlink()
                        deleted_png += 1
                    
                    # Xóa account JSON
                    elif filename.startswith('account_') and filename.endswith('.json'):
                        file.unlink()
                        deleted_json += 1
                    
                    # ✅ THÊM: Xóa proxy extensions (GIỮ LẠI CHỈ 4 FILE MỚI NHẤT)
                    elif filename.startswith('proxy_auth_') and filename.endswith('.zip'):
                        # Lấy tất cả proxy extensions
                        pass  # Xử lý sau
            
            # ✅ Xóa proxy extensions cũ (giữ lại 4 file mới nhất)
            proxy_files = sorted(
                OUTPUT_DIR.glob("proxy_auth_*.zip"),
                key=lambda f: f.stat().st_mtime,
                reverse=True
            )
            
            # Giữ 4 file mới nhất, xóa phần còn lại
            for old_proxy in proxy_files[4:]:
                old_proxy.unlink()
                deleted_proxy += 1
            
            logger.info(f"✅ Cleanup done: Deleted {deleted_png} PNG + {deleted_json} JSON + {deleted_proxy} old proxy extensions")
            
        except Exception as e:
            logger.warning(f"Cleanup failed (non-critical): {e}")
    
    def _save_account(self, account_data: Dict) -> None:
        """
        Lưu account vào file TXT (thread-safe)
        Format: email|password|2fa|name
        """
        try:
            with self.lock:
                twofa = account_data.get('2fa_secret') or 'None'
                line = f"{account_data['email']}|{account_data['password']}|{twofa}|{account_data['full_name']}\n"
                
                with open(self.output_file, 'a', encoding='utf-8') as f:
                    f.write(line)
                
                logger.debug(f"Saved account to file: {account_data['email']}")
                
        except Exception as e:
            logger.error(f"Failed to save account: {e}")


# ===== HELPER FUNCTION =====

def register_batch(
    count: int = 10,
    use_proxy: bool = True,
    threads: int = 3
) -> Dict:
    """
    Quick wrapper: Đăng ký hàng loạt
    
    Args:
        count: Số tài khoản (người dùng nhập)
        use_proxy: Dùng proxy
        threads: Số luồng
        
    Returns:
        Summary dict
    """
    batch = BatchRegistration(
        target_count=count,
        use_proxy=use_proxy,
        max_workers=threads
    )
    
    return batch.run()


# ===== MAIN SCRIPT (CLI) =====

if __name__ == "__main__":
    import logging
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - [%(threadName)s] - %(levelname)s - %(message)s'
    )
    
    print("="*70)
    print("CHATGPT BATCH REGISTRATION TOOL")
    print("="*70)
    
    # ✅ Người dùng nhập số lượng
    try:
        count = int(input("\n📝 Nhập số lượng account cần tạo: "))
        if count <= 0:
            print("❌ Số lượng phải > 0!")
            exit(1)
    except ValueError:
        print("❌ Vui lòng nhập số hợp lệ!")
        exit(1)
    
    # ✅ Chọn proxy
    use_proxy_input = input("🌐 Sử dụng proxy? (y/n, default=y): ").strip().lower()
    use_proxy = use_proxy_input != 'n'
    
    # ✅ Chọn số threads
    try:
        threads_input = input(f"⚡ Số luồng chạy song song (1-{MAX_THREADS}, default=3): ").strip()
        threads = int(threads_input) if threads_input else 3
        threads = max(1, min(threads, MAX_THREADS))
    except ValueError:
        threads = 3
    
    print(f"\n✅ Cấu hình:")
    print(f"   - Số lượng: {count} accounts")
    print(f"   - Proxy: {'Enabled (Random rotation)' if use_proxy else 'Disabled'}")
    print(f"   - Threads: {threads}")
    
    confirm = input("\n🚀 Bắt đầu? (y/n): ").strip().lower()
    if confirm != 'y':
        print("❌ Đã hủy!")
        exit(0)
    
    # ✅ Chạy batch
    summary = register_batch(count=count, use_proxy=use_proxy, threads=threads)
    
    print("\n" + "="*70)
    print("✅ HOÀN THÀNH!")
    print("="*70)
    print(f"✅ Thành công: {summary['success']}/{summary['target']}")
    print(f"❌ Thất bại: {summary['failed']}")
    print(f"📊 Tỷ lệ: {summary['success_rate']:.1f}%")
    print(f"📄 File kết quả: {summary['output_file']}")
    print("="*70)