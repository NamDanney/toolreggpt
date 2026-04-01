"""
Modern Professional GUI for RegGPT Tool - FINAL REDESIGN
- 2-column layout: Left (Controls) + Right (Table)
- Soft, pleasant color scheme
- Compact, easy to use
- 100% Vietnamese
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTableWidget, QTableWidgetItem, QSpinBox,
    QCheckBox, QHeaderView, QFileDialog, QMessageBox,
    QDialog, QRadioButton, QButtonGroup, QComboBox, QFrame, QGroupBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QIcon, QPixmap  # ✅ Thêm QIcon
from pathlib import Path  # ✅ Thêm Path
from datetime import datetime
from typing import Dict, List
import shutil
import subprocess
import os

from config import OUTPUT_DIR, MAX_THREADS, PROXY_FILE
from modules.batch_register import BatchRegistration


class RegistrationWorker(QThread):
    """Worker thread - Real-time updates"""
    
    account_started = pyqtSignal(int)
    account_progress = pyqtSignal(int, str)
    account_data_updated = pyqtSignal(int, str, str)  # ✅ NEW: email/password real-time
    account_created = pyqtSignal(int, dict)
    account_failed = pyqtSignal(int, dict)
    finished = pyqtSignal(dict)
    
    def __init__(self, target_count: int, use_proxy: bool, threads: int):
        super().__init__()
        self.target_count = target_count
        self.use_proxy = use_proxy
        self.threads = threads
        self.batch = None
    
    def run(self):
        try:
            self.batch = BatchRegistration(
                target_count=self.target_count,
                use_proxy=self.use_proxy,
                max_workers=self.threads,
                on_account_started=self._on_started,
                on_account_progress=self._on_progress,
                on_account_created=self._on_created,
                on_account_failed=self._on_failed
            )
            
            summary = self.batch.run()
            self.finished.emit(summary)
            
        except Exception as e:
            self.finished.emit({'error': str(e)})
    
    def _on_started(self, data):
        """✅ FIX: Dùng account_num từ data thay vì counter"""
        account_num = data.get('account_num', 0)
        self.account_started.emit(account_num)
    
    def _on_progress(self, data):
        """✅ FIX: Dùng account_num từ data"""
        account_num = data.get('account_num', 0)
        status = data.get('status', 'Processing...')
        
        # ✅ NEW: Nếu có email/password → emit real-time
        email = data.get('email')
        password = data.get('password')
        
        if email and password:
            self.account_data_updated.emit(account_num, email, password)
        
        self.account_progress.emit(account_num, status)
    
    def _on_created(self, data):
        """✅ FIX: Dùng account_num từ data"""
        account_num = data.get('account_num', 0)
        self.account_created.emit(account_num, data)
    
    def _on_failed(self, data):
        """✅ FIX: Dùng account_num từ data"""
        account_num = data.get('account_num', 0)
        self.account_failed.emit(account_num, data)


class ExportDialog(QDialog):
    """Dialog xuất file - Simple & Clean"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Xuất File")
        self.setFixedSize(380, 240)
        self.setStyleSheet("""
            QDialog {
                background: #F8FAFB;
            }
            QLabel {
                color: #2D3748;
            }
            QRadioButton {
                color: #4A5568;
                font-size: 12px;
                padding: 6px;
            }
            QPushButton {
                background: #4F46E5;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #4338CA;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Chọn định dạng xuất file")
        title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title.setStyleSheet("color: #1F2937;")
        layout.addWidget(title)
        
        self.button_group = QButtonGroup()
        
        formats = [
            ("Đầy đủ (Email | Password | 2FA | Tên)", "full"),
            ("Email | Password | 2FA", "email_pass_2fa"),
            ("Email | Password", "email_pass"),
            ("Chỉ Email", "email_only")
        ]
        
        for i, (label, value) in enumerate(formats):
            radio = QRadioButton(label)
            if i == 0:
                radio.setChecked(True)
            self.button_group.addButton(radio, i)
            layout.addWidget(radio)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setStyleSheet("""
            QPushButton {
                background: #9CA3AF;
            }
            QPushButton:hover {
                background: #6B7280;
            }
        """)
        btn_cancel.clicked.connect(self.reject)
        
        btn_ok = QPushButton("Xuất File")
        btn_ok.clicked.connect(self.accept)
        
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_ok)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)
        
        self.format_map = {i: v for i, (_, v) in enumerate(formats)}
    
    def get_format(self) -> str:
        return self.format_map.get(self.button_group.checkedId(), "full")


class ModernMainWindow(QMainWindow):
    """Modern Main Window - FINAL REDESIGN"""
    
    def __init__(self):
        super().__init__()
        self.accounts = []
        self.worker = None
        self.is_running = False
        self.account_row_map = {}
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI - 2 Column Layout with Scrollbar"""
        self.setWindowTitle("RegGPT Tool - ClonzenTeam")
        self.setGeometry(100, 50, 1300, 750)
        
        # ✅ NEW: Set Window Icon
        icon_path = Path(__file__).parent.parent / "assets" / "logo.ico"
        if not icon_path.exists():
            # Fallback to PNG if ICO not found
            icon_path = Path(__file__).parent.parent / "assets" / "logo.png"
        
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        
        # Soft color scheme
        self.setStyleSheet("""
            QMainWindow {
                background: #F3F4F6;
            }
            QLabel {
                color: #374151;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # ===== HEADER - ĐEN =====
        header = QFrame()
        header.setStyleSheet("""
            QFrame {
                background: #1F2937;
                padding: 15px;
                border-bottom: 3px solid #10B981;
            }
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setSpacing(3)
        
        title = QLabel("TOOL RegGPT - ClonzenTeam")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setStyleSheet("color: white;")
        title.setAlignment(Qt.AlignCenter)
        
        subtitle = QLabel("Zalo: 0389032527 | NamTool")
        subtitle.setFont(QFont("Segoe UI", 9))
        subtitle.setStyleSheet("color: #9CA3AF;")
        subtitle.setAlignment(Qt.AlignCenter)
        
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        
        main_layout.addWidget(header)
        
        # ===== CONTENT AREA (2 COLUMNS) =====
        content = QFrame()
        content.setStyleSheet("background: #F3F4F6;")
        content_layout = QHBoxLayout(content)
        content_layout.setSpacing(12)
        content_layout.setContentsMargins(12, 12, 12, 12)
        
        # ========== LEFT COLUMN: CONTROLS (with ScrollArea) ==========
        from PyQt5.QtWidgets import QScrollArea
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setFixedWidth(360)
        
        left_panel = QFrame()
        left_panel.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 10px;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setSpacing(12)
        left_layout.setContentsMargins(15, 15, 15, 15)
        
        # --- Config Group ---
        config_group = QGroupBox("⚙️ Cấu hình")
        config_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        config_group.setStyleSheet("""
            QGroupBox {
                color: #1F2937;
                border: 2px solid #E5E7EB;
                border-radius: 6px;
                padding: 12px;
                margin-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        config_layout = QVBoxLayout()
        config_layout.setSpacing(10)
        
        # Số lượng
        lbl_count = QLabel("Số lượng tài khoản:")
        lbl_count.setFont(QFont("Segoe UI", 9, QFont.Bold))
        lbl_count.setStyleSheet("color: #4B5563;")
        
        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 1000)
        self.spin_count.setValue(10)
        self.spin_count.setFixedHeight(35)
        self.spin_count.setStyleSheet("""
            QSpinBox {
                padding: 6px;
                border: 2px solid #D1D5DB;
                border-radius: 5px;
                background: white;
                font-size: 12px;
            }
            QSpinBox:focus {
                border: 2px solid #4F46E5;
            }
        """)
        
        config_layout.addWidget(lbl_count)
        config_layout.addWidget(self.spin_count)
        
        # Threads
        lbl_threads = QLabel("Số luồng (Threads):")
        lbl_threads.setFont(QFont("Segoe UI", 9, QFont.Bold))
        lbl_threads.setStyleSheet("color: #4B5563;")
        
        self.combo_threads = QComboBox()
        self.combo_threads.addItems([str(i) for i in range(1, MAX_THREADS + 1)])
        self.combo_threads.setCurrentIndex(2)
        self.combo_threads.setFixedHeight(35)
        self.combo_threads.setStyleSheet("""
            QComboBox {
                padding: 6px;
                border: 2px solid #D1D5DB;
                border-radius: 5px;
                background: white;
                font-size: 12px;
            }
            QComboBox:focus {
                border: 2px solid #4F46E5;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)
        
        config_layout.addWidget(lbl_threads)
        config_layout.addWidget(self.combo_threads)
        
        # Proxy
        self.check_proxy = QCheckBox("Sử dụng Proxy")
        self.check_proxy.setChecked(True)
        self.check_proxy.setFont(QFont("Segoe UI", 9, QFont.Bold))
        self.check_proxy.setStyleSheet("""
            QCheckBox {
                color: #4B5563;
                spacing: 6px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
        """)
        
        config_layout.addWidget(self.check_proxy)
        
        # Upload Proxy
        self.btn_upload_proxy = QPushButton("Upload File Proxy")
        self.btn_upload_proxy.setFixedHeight(32)
        self.btn_upload_proxy.setStyleSheet("""
            QPushButton {
                background: #8B5CF6;
                color: white;
                border: none;
                padding: 6px 12px;
                border-radius: 5px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #7C3AED;
            }
        """)
        self.btn_upload_proxy.clicked.connect(self.upload_proxy_file)
        
        config_layout.addWidget(self.btn_upload_proxy)
        
        config_group.setLayout(config_layout)
        left_layout.addWidget(config_group)
        
        # --- Actions Group ---
        actions_group = QGroupBox("Hành động")
        actions_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        actions_group.setStyleSheet("""
            QGroupBox {
                color: #1F2937;
                border: 2px solid #E5E7EB;
                border-radius: 6px;
                padding: 12px;
                margin-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        actions_layout = QVBoxLayout()
        actions_layout.setSpacing(8)
        
        self.btn_start = QPushButton("Bắt Đầu")
        self.btn_start.setFixedHeight(40)
        self.btn_start.setStyleSheet("""
            QPushButton {
                background: #10B981;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #059669;
            }
            QPushButton:disabled {
                background: #9CA3AF;
            }
        """)
        self.btn_start.clicked.connect(self.start_registration)
        
        self.btn_stop = QPushButton("Dừng")
        self.btn_stop.setFixedHeight(40)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet("""
            QPushButton {
                background: #EF4444;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #DC2626;
            }
            QPushButton:disabled {
                background: #9CA3AF;
            }
        """)
        self.btn_stop.clicked.connect(self.stop_registration)
        
        self.btn_export = QPushButton("Xuất File")
        self.btn_export.setFixedHeight(40)
        self.btn_export.setStyleSheet("""
            QPushButton {
                background: #3B82F6;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #2563EB;
            }
        """)
        self.btn_export.clicked.connect(self.export_file)
        
        # ✅ NEW: Button Fix Chrome
        self.btn_fix_chrome = QPushButton("Cập nhật Phiên bản Chrome")
        self.btn_fix_chrome.setFixedHeight(35)
        self.btn_fix_chrome.setStyleSheet("""
            QPushButton {
                background: #F59E0B;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 6px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #D97706;
            }
        """)
        self.btn_fix_chrome.clicked.connect(self.fix_chrome_version)
        
        actions_layout.addWidget(self.btn_start)
        actions_layout.addWidget(self.btn_stop)
        actions_layout.addWidget(self.btn_export)
        actions_layout.addWidget(self.btn_fix_chrome)  # ✅ Thêm button
        
        actions_group.setLayout(actions_layout)
        left_layout.addWidget(actions_group)
        
        # --- Stats Group - CLEAN & MINIMAL ---
        stats_group = QGroupBox("Thống kê")
        stats_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        stats_group.setStyleSheet("""
            QGroupBox {
                color: #1F2937;
                border: 2px solid #E5E7EB;
                border-radius: 6px;
                padding: 12px;
                margin-top: 8px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        stats_layout = QVBoxLayout()
        stats_layout.setSpacing(12)
        stats_layout.setContentsMargins(0, 5, 0, 5)
        
        # ✅ Success row - SIMPLE
        success_row = QHBoxLayout()
        success_row.setSpacing(0)
        success_row.setContentsMargins(0, 0, 0, 0)
        
        success_label = QLabel("Thành công:")
        success_label.setFont(QFont("Segoe UI", 10))
        success_label.setStyleSheet("color: #6B7280;")
        
        self.lbl_success = QLabel("0")
        self.lbl_success.setFont(QFont("Segoe UI", 24, QFont.Bold))
        self.lbl_success.setStyleSheet("color: #10B981;")
        self.lbl_success.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        success_row.addWidget(success_label)
        success_row.addStretch()
        success_row.addWidget(self.lbl_success)
        
        # ✅ Failed row - SIMPLE
        failed_row = QHBoxLayout()
        failed_row.setSpacing(0)
        failed_row.setContentsMargins(0, 0, 0, 0)
        
        failed_label = QLabel("Thất bại:")
        failed_label.setFont(QFont("Segoe UI", 10))
        failed_label.setStyleSheet("color: #6B7280;")
        
        self.lbl_failed = QLabel("0")
        self.lbl_failed.setFont(QFont("Segoe UI", 24, QFont.Bold))
        self.lbl_failed.setStyleSheet("color: #EF4444;")
        self.lbl_failed.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        failed_row.addWidget(failed_label)
        failed_row.addStretch()
        failed_row.addWidget(self.lbl_failed)
        
        stats_layout.addLayout(success_row)
        stats_layout.addLayout(failed_row)
        
        stats_group.setLayout(stats_layout)
        left_layout.addWidget(stats_group)
        
        left_layout.addStretch()
        
        scroll_area.setWidget(left_panel)
        
        # ========== RIGHT COLUMN: TABLE ==========
        right_panel = QFrame()
        right_panel.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 10px;
            }
        """)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setSpacing(8)
        right_layout.setContentsMargins(15, 15, 15, 15)
        
        table_header = QLabel("Danh sách tài khoản")
        table_header.setFont(QFont("Segoe UI", 12, QFont.Bold))
        table_header.setStyleSheet("color: #1F2937;")
        right_layout.addWidget(table_header)
        
        # ✅ Table với selection mode
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "ID", "Email", "Password", "2FA", "Tên", "Trạng thái"
        ])
        
        # ✅ Enable row selection
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.MultiSelection)
        
        self.table.setStyleSheet("""
            QTableWidget {
                background: white;
                gridline-color: #E5E7EB;
                border: 1px solid #E5E7EB;
                border-radius: 6px;
                font-size: 11px;
            }
            QHeaderView::section {
                background: #F9FAFB;
                color: #374151;
                padding: 8px;
                border: none;
                border-bottom: 2px solid #D1D5DB;
                font-weight: bold;
                font-size: 11px;
            }
            QTableWidget::item {
                padding: 6px;
                border-bottom: 1px solid #F3F4F6;
            }
            QTableWidget::item:selected {
                background: #EEF2FF;
                color: #1F2937;
            }
        """)
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.Fixed)
        header.setSectionResizeMode(5, QHeaderView.Fixed)
        
        self.table.setColumnWidth(0, 50)
        self.table.setColumnWidth(2, 120)
        self.table.setColumnWidth(4, 140)
        self.table.setColumnWidth(5, 180)
        
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        
        right_layout.addWidget(self.table)
        
        content_layout.addWidget(scroll_area)
        content_layout.addWidget(right_panel)
        
        main_layout.addWidget(content)
        
        # Status bar
        self.statusBar().showMessage("Sẵn sàng")
        self.statusBar().setStyleSheet("""
            QStatusBar {
                background: #F9FAFB;
                color: #374151;
                font-weight: bold;
                padding: 6px;
                border-top: 1px solid #E5E7EB;
            }
        """)
    
    # ===== METHODS =====
    
    def upload_proxy_file(self):
        """Upload proxy file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn File Proxy",
            str(Path.home()),
            "Text Files (*.txt)"
        )
        
        if not file_path:
            return
        
        try:
            if PROXY_FILE.exists():
                backup = PROXY_FILE.with_suffix('.txt.bak')
                shutil.copy(PROXY_FILE, backup)
            
            shutil.copy(file_path, PROXY_FILE)
            
            with open(PROXY_FILE, 'r') as f:
                count = len([l for l in f if l.strip() and not l.startswith('#')])
            
            QMessageBox.information(
                self,
                "Thành công",
                f"Đã upload {count} proxy!\n\nFile cũ đã backup: {backup.name}"
            )
            
            self.statusBar().showMessage(f"Đã load {count} proxy")
            
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể upload:\n{e}")
    
    def start_registration(self):
        """Start registration"""
        self.accounts = []
        self.table.setRowCount(0)
        self.account_row_map = {}
        
        # ✅ Chỉ reset success và failed
        self.lbl_success.setText("0")
        self.lbl_failed.setText("0")
        
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.spin_count.setEnabled(False)
        self.check_proxy.setEnabled(False)
        self.combo_threads.setEnabled(False)
        self.btn_upload_proxy.setEnabled(False)
        
        self.is_running = True
        self.statusBar().showMessage("Đang chạy...")
        
        self.worker = RegistrationWorker(
            target_count=self.spin_count.value(),
            use_proxy=self.check_proxy.isChecked(),
            threads=int(self.combo_threads.currentText())
        )
        
        self.worker.account_started.connect(self.on_account_started)
        self.worker.account_progress.connect(self.on_account_progress)
        self.worker.account_data_updated.connect(self.on_account_data_updated)
        self.worker.account_created.connect(self.on_account_created)
        self.worker.account_failed.connect(self.on_account_failed)
        self.worker.finished.connect(self.on_finished)
        
        self.worker.start()
    
    def stop_registration(self):
        """Stop registration"""
        if self.worker:
            self.worker.quit()
            self.worker.wait()
        
        self.is_running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.spin_count.setEnabled(True)
        self.check_proxy.setEnabled(True)
        self.combo_threads.setEnabled(True)
        self.btn_upload_proxy.setEnabled(True)
        
        self.statusBar().showMessage("Đã dừng")
    
    def on_account_started(self, account_num: int):
        """✅ FIX: Account started - Dùng account_num"""
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        # ✅ Mapping account_num → row
        self.account_row_map[account_num] = row
        
        # ID
        id_item = QTableWidgetItem(str(account_num))
        id_item.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row, 0, id_item)
        
        # Email, Password, 2FA, Tên - để trống
        for col in [1, 2, 3, 4]:
            empty_item = QTableWidgetItem("")
            self.table.setItem(row, col, empty_item)
        
        # Trạng thái
        status_item = QTableWidgetItem("Đang khởi tạo...")
        status_item.setForeground(QColor("#F59E0B"))
        self.table.setItem(row, 5, status_item)
        
        self.table.scrollToBottom()
    
    def on_account_progress(self, account_num: int, status: str):
        """✅ FIX: Account progress"""
        row = self.account_row_map.get(account_num)
        
        if row is None:
            return
        
        status_item = QTableWidgetItem(str(status))
        status_item.setForeground(QColor("#3B82F6"))
        self.table.setItem(row, 5, status_item)
    
    def on_account_data_updated(self, account_num: int, email: str, password: str):
        """✅ NEW: Update email/password NGAY KHI CÓ"""
        row = self.account_row_map.get(account_num)
        
        if row is None:
            return
        
        # Update email & password real-time
        self.table.setItem(row, 1, QTableWidgetItem(email))
        self.table.setItem(row, 2, QTableWidgetItem(password))
    
    def on_account_created(self, account_num: int, account: Dict):
        """✅ FIX: Account created"""
        row = self.account_row_map.get(account_num)
        
        if row is None:
            return
        
        # ✅ Thêm account_num vào dict
        account['account_num'] = account_num
        self.accounts.append({**account, 'status': 'success'})
        
        # Update all columns
        self.table.setItem(row, 1, QTableWidgetItem(account['email']))
        self.table.setItem(row, 2, QTableWidgetItem(account['password']))
        self.table.setItem(row, 3, QTableWidgetItem(account.get('2fa_secret', 'N/A')))
        self.table.setItem(row, 4, QTableWidgetItem(account['full_name']))
        
        status_item = QTableWidgetItem("Thành công")
        status_item.setForeground(QColor("#10B981"))
        status_item.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.table.setItem(row, 5, status_item)
        
        self.update_stats()
    
    def on_account_failed(self, account_num: int, account: Dict):
        """✅ FIX: Account failed"""
        row = self.account_row_map.get(account_num)
        
        if row is None:
            return
        
        account['account_num'] = account_num
        self.accounts.append({**account, 'status': 'failed'})
        
        # Update fields
        if 'email' in account:
            self.table.setItem(row, 1, QTableWidgetItem(account['email']))
        
        if 'password' in account:
            self.table.setItem(row, 2, QTableWidgetItem(account['password']))
        
        if 'full_name' in account:
            self.table.setItem(row, 4, QTableWidgetItem(account['full_name']))
        
        self.table.setItem(row, 3, QTableWidgetItem('N/A'))
        
        status_item = QTableWidgetItem("Thất bại")
        status_item.setForeground(QColor("#EF4444"))
        status_item.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.table.setItem(row, 5, status_item)
        
        self.update_stats()
    
    def update_stats(self):
        """Update stats - CHỈ success và failed"""
        total = len(self.accounts)
        success = len([a for a in self.accounts if a.get('status') == 'success'])
        failed = total - success
        
        self.lbl_success.setText(str(success))
        self.lbl_failed.setText(str(failed))

    def on_finished(self, summary: Dict):
        """Finished"""
        self.is_running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.spin_count.setEnabled(True)
        self.check_proxy.setEnabled(True)
        self.combo_threads.setEnabled(True)
        self.btn_upload_proxy.setEnabled(True)
        
        if 'error' in summary:
            self.statusBar().showMessage(f"Lỗi: {summary['error']}")
            QMessageBox.critical(self, "Lỗi", f"Lỗi:\n{summary['error']}")
        else:
            self.statusBar().showMessage("Hoàn thành!")
            
            success = summary.get('success', 0)
            failed = summary.get('failed', 0)
            rate = summary.get('success_rate', 0)
            
            QMessageBox.information(
                self,
                "Hoàn thành",
                f"Thành công: {success}\n"
                f"Thất bại: {failed}\n"
                f"Tỷ lệ: {rate:.1f}%"
            )
    
    def export_file(self):
        """✅ Export file - Hỗ trợ selection"""
        if not self.accounts:
            QMessageBox.warning(self, "Cảnh báo", "Chưa có tài khoản!")
            return
        
        # ✅ Check nếu có rows được chọn
        selected_rows = set(item.row() for item in self.table.selectedItems())
        
        if selected_rows:
            # Export chỉ rows được chọn
            accounts_to_export = []
            for account in self.accounts:
                account_num = account.get('account_num')
                row = self.account_row_map.get(account_num)
                if row in selected_rows:
                    accounts_to_export.append(account)
            
            if not accounts_to_export:
                QMessageBox.warning(self, "Cảnh báo", "Không có tài khoản thành công trong lựa chọn!")
                return
            
            msg = f"Xuất {len(accounts_to_export)} tài khoản đã chọn?"
        else:
            # Export tất cả
            accounts_to_export = [a for a in self.accounts if a.get('status') == 'success']
            
            if not accounts_to_export:
                QMessageBox.warning(self, "Cảnh báo", "Không có tài khoản thành công!")
                return
            
            msg = f"Xuất tất cả {len(accounts_to_export)} tài khoản?"
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "Xác nhận",
            msg,
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Chọn format
        dialog = ExportDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            return
        
        format_type = dialog.get_format()
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        default_name = f"accounts_{timestamp}.txt"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu File",
            str(OUTPUT_DIR / default_name),
            "Text Files (*.txt)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("ClonzenTeam - RegGPT\n")
                f.write(f"Format: {format_type}\n")
                f.write("#" + "="*70 + "\n\n")
                
                for account in accounts_to_export:
                    if account.get('status') != 'success':
                        continue
                    
                    if format_type == "full":
                        line = f"{account['email']}|{account['password']}|{account.get('2fa_secret', 'N/A')}|{account['full_name']}\n"
                    elif format_type == "email_pass":
                        line = f"{account['email']}|{account['password']}\n"
                    elif format_type == "email_pass_2fa":
                        line = f"{account['email']}|{account['password']}|{account.get('2fa_secret', 'N/A')}\n"
                    else:
                        line = f"{account['email']}\n"
                    
                    f.write(line)
            
            QMessageBox.information(self, "Thành công", f"Đã xuất {len(accounts_to_export)} tài khoản:\n{file_path}")
            self.statusBar().showMessage(f"Đã xuất: {Path(file_path).name}")
            
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi:\n{e}")
    
    def fix_chrome_version(self):
        """Fix Chrome version mismatch - THREAD SAFE"""
        reply = QMessageBox.question(
            self,
            "Fix Chrome Version",
            "Thao tác này sẽ:\n"
            "1. Đóng tất cả Chrome\n"
            "2. Xóa cache ChromeDriver\n"
            "3. Cập nhật undetected-chromedriver\n\n"
            "Tiếp tục?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Disable button
        self.btn_fix_chrome.setEnabled(False)
        self.btn_fix_chrome.setText("Đang fix...")
        self.statusBar().showMessage("Đang fix Chrome version...")
        
        # ✅ FIX: Dùng QTimer để schedule trong main thread
        from PyQt5.QtCore import QTimer
        
        def run_fix():
            try:
                # Step 1: Close Chrome
                QTimer.singleShot(0, lambda: self.statusBar().showMessage("1/4: Đóng Chrome..."))
                subprocess.run(['taskkill', '/F', '/IM', 'chrome.exe', '/T'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(1)
                
                # Step 2: Clear cache
                QTimer.singleShot(0, lambda: self.statusBar().showMessage("2/4: Xóa cache ChromeDriver..."))
                cache_dir = Path.home() / 'AppData' / 'Local' / 'undetected_chromedriver'
                if cache_dir.exists():
                    import shutil
                    shutil.rmtree(cache_dir, ignore_errors=True)
                time.sleep(0.5)
                
                # Step 3: Update driver
                QTimer.singleShot(0, lambda: self.statusBar().showMessage("3/4: Cập nhật undetected-chromedriver..."))
                subprocess.run([sys.executable, '-m', 'pip', 'uninstall', 
                              'undetected-chromedriver', '-y'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                
                subprocess.run([sys.executable, '-m', 'pip', 'install', 
                              'undetected-chromedriver', '--upgrade'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                
                # Step 4: Done - Schedule trong main thread
                def show_success():
                    self.statusBar().showMessage("✅ Hoàn thành!")
                    QMessageBox.information(
                        self,
                        "Thành công",
                        "✅ Fix Chrome version thành công!\n\n"
                        "Vui lòng khởi động lại tool."
                    )
                    self.btn_fix_chrome.setEnabled(True)
                    self.btn_fix_chrome.setText("🔧 Fix Chrome Version")
                
                QTimer.singleShot(0, show_success)
                
            except Exception as e:
                # Error handling - Schedule trong main thread
                def show_error():
                    QMessageBox.critical(
                        self,
                        "Lỗi",
                        f"Không thể fix:\n{e}"
                    )
                    self.btn_fix_chrome.setEnabled(True)
                    self.btn_fix_chrome.setText("🔧 Fix Chrome Version")
                
                QTimer.singleShot(0, show_error)
        
        # ✅ FIX: 3 dòng này phải INDENT vào trong method
        import threading
        thread = threading.Thread(target=run_fix, daemon=True)
        thread.start()


def run_modern_gui():
    """Run GUI"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = ModernMainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    run_modern_gui()