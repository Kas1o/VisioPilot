import sys
from pathlib import Path
from typing import List, Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QScrollArea, QGridLayout,
    QLabel, QFrame, QSplitter, QTextEdit, QDialog,
    QMessageBox, QFileDialog, QApplication, QProgressDialog
)
from PySide6.QtCore import Qt, QSize, Signal, QThread
from PySide6.QtGui import QPixmap, QImage

from src.core.database import get_session, Photo, init_db
from src.core.scanner import get_uncaptioned_photos
from src.core.processor import PhotoProcessor
from src.gui.photo_widget import PhotoWidget
from src.gui.preview_dialog import PreviewDialog


class ScanWorker(QThread):
    progress = Signal(int, int)
    finished = Signal(int)
    
    def __init__(self, processor: PhotoProcessor):
        super().__init__()
        self.processor = processor
        self._is_running = True
    
    def run(self):
        uncaptioned = get_uncaptioned_photos(self.processor.photos_path)
        total = len(uncaptioned)
        processed = 0
        
        for full_path, file_name, file_hash in uncaptioned:
            if not self._is_running:
                break
            try:
                self.processor.process_photo(full_path, file_name, file_hash)
                processed += 1
                self.progress.emit(processed, total)
            except Exception as e:
                print(f"Error processing {file_name}: {e}")
        
        self.finished.emit(processed)
    
    def stop(self):
        self._is_running = False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VisioPilot - AI照片管理")
        self.setMinimumSize(1200, 800)
        
        init_db()
        self.processor = PhotoProcessor()
        self.scan_worker: Optional[ScanWorker] = None
        
        self._setup_ui()
        self._load_photos()
    
    def _setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 搜索栏
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索照片 (描述、标签、文件名)...")
        self.search_input.returnPressed.connect(self._on_search)
        search_layout.addWidget(self.search_input)
        
        self.search_btn = QPushButton("搜索")
        self.search_btn.clicked.connect(self._on_search)
        search_layout.addWidget(self.search_btn)
        
        self.clear_btn = QPushButton("清除")
        self.clear_btn.clicked.connect(self._on_clear_search)
        search_layout.addWidget(self.clear_btn)
        
        main_layout.addLayout(search_layout)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        self.scan_btn = QPushButton("扫描新照片")
        self.scan_btn.clicked.connect(self._on_scan)
        toolbar_layout.addWidget(self.scan_btn)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self._load_photos)
        toolbar_layout.addWidget(self.refresh_btn)
        
        toolbar_layout.addStretch()
        
        self.status_label = QLabel("就绪")
        toolbar_layout.addWidget(self.status_label)
        
        main_layout.addLayout(toolbar_layout)
        
        # 照片网格区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.photos_container = QWidget()
        self.photos_layout = QGridLayout(self.photos_container)
        self.photos_layout.setSpacing(10)
        self.photos_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        self.scroll_area.setWidget(self.photos_container)
        main_layout.addWidget(self.scroll_area)
    
    def _load_photos(self, search_term: str = ""):
        # 清除现有照片
        while self.photos_layout.count():
            item = self.photos_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        session = get_session()
        try:
            query = session.query(Photo)
            
            if search_term:
                search_pattern = f"%{search_term}%"
                query = query.filter(
                    (Photo.description.like(search_pattern)) |
                    (Photo.tags.like(search_pattern)) |
                    (Photo.file_name.like(search_pattern))
                )
            
            photos = query.order_by(Photo.updated_at.desc()).all()
            
            self.status_label.setText(f"共 {len(photos)} 张照片")
            
            columns = 4
            for i, photo in enumerate(photos):
                widget = PhotoWidget(photo)
                widget.clicked.connect(self._on_photo_clicked)
                widget.edit_requested.connect(self._on_photo_edit)
                self.photos_layout.addWidget(widget, i // columns, i % columns)
                
        finally:
            session.close()
    
    def _on_search(self):
        term = self.search_input.text().strip()
        self._load_photos(term)
    
    def _on_clear_search(self):
        self.search_input.clear()
        self._load_photos()
    
    def _on_photo_clicked(self, photo: Photo):
        dialog = PreviewDialog(photo, self)
        dialog.exec()
    
    def _on_photo_edit(self, photo: Photo):
        dialog = PreviewDialog(photo, self, editable=True)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_photos(self.search_input.text().strip())
    
    def _on_scan(self):
        uncaptioned = get_uncaptioned_photos(self.processor.photos_path)
        if not uncaptioned:
            QMessageBox.information(self, "扫描完成", "没有发现新照片")
            return
        
        reply = QMessageBox.question(
            self, "确认扫描",
            f"发现 {len(uncaptioned)} 张新照片，是否开始处理？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.scan_btn.setEnabled(False)
            self.scan_worker = ScanWorker(self.processor)
            self.scan_worker.finished.connect(self._on_scan_finished)
            self.scan_worker.start()
    
    def _on_scan_finished(self, count: int):
        self.scan_btn.setEnabled(True)
        QMessageBox.information(self, "处理完成", f"成功处理 {count} 张照片")
        self._load_photos()
    
    def closeEvent(self, event):
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()
            self.scan_worker.wait(2000)
        event.accept()


def run_gui():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    run_gui()
