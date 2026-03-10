from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTextEdit, QLineEdit, QScrollArea,
    QWidget, QMessageBox, QSplitter
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl

from src.core.database import Photo, get_session
from PIL import Image


class PreviewDialog(QDialog):
    def __init__(self, photo: Photo, parent=None, editable: bool = False):
        super().__init__(parent)
        self.photo = photo
        self.editable = editable
        self.setWindowTitle(photo.file_name)
        self.setMinimumSize(900, 700)
        
        self._setup_ui()
        self._load_image()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        
        # 左侧：图片预览
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(400, 400)
        self.image_label.setStyleSheet("background-color: #2a2a2a;")
        left_layout.addWidget(self.image_label)
        
        # 文件信息
        info_text = f"""
        <b>文件名:</b> {self.photo.file_name}<br>
        <b>路径:</b> {self.photo.file_path}<br>
        <b>添加时间:</b> {self.photo.created_at.strftime('%Y-%m-%d %H:%M')}
        """
        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        left_layout.addWidget(info_label)
        
        layout.addWidget(left_widget, stretch=2)
        
        # 右侧：描述和标签
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # 描述
        right_layout.addWidget(QLabel("<b>描述:</b>"))
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlainText(self.photo.description or "")
        self.desc_edit.setReadOnly(not self.editable)
        self.desc_edit.setMinimumHeight(150)
        right_layout.addWidget(self.desc_edit)
        
        # 标签
        right_layout.addWidget(QLabel("<b>标签 (逗号分隔):</b>"))
        self.tags_edit = QLineEdit()
        tags = self.photo.get_tags()
        self.tags_edit.setText(", ".join(tags))
        self.tags_edit.setReadOnly(not self.editable)
        right_layout.addWidget(self.tags_edit)
        
        # 按钮
        btn_layout = QHBoxLayout()
        
        if self.editable:
            self.save_btn = QPushButton("保存")
            self.save_btn.clicked.connect(self._on_save)
            btn_layout.addWidget(self.save_btn)
            
            self.cancel_btn = QPushButton("取消")
            self.cancel_btn.clicked.connect(self.reject)
            btn_layout.addWidget(self.cancel_btn)
        else:
            self.open_btn = QPushButton("用默认应用打开")
            self.open_btn.clicked.connect(self._on_open_external)
            btn_layout.addWidget(self.open_btn)
            
            self.edit_btn = QPushButton("编辑")
            self.edit_btn.clicked.connect(self._on_edit)
            btn_layout.addWidget(self.edit_btn)
            
            self.close_btn = QPushButton("关闭")
            self.close_btn.clicked.connect(self.accept)
            btn_layout.addWidget(self.close_btn)
        
        btn_layout.addStretch()
        right_layout.addLayout(btn_layout)
        
        layout.addWidget(right_widget, stretch=1)
    
    def _load_image(self):
        try:
            with Image.open(self.photo.file_path) as img:
                # 限制最大显示尺寸
                max_size = 600
                img.thumbnail((max_size, max_size))
                
                # 转换为 RGBA 确保兼容性
                if img.mode != "RGBA":
                    img = img.convert("RGBA")
                
                data = img.tobytes("raw", "RGBA")
                qimage = QImage(data, img.width, img.height, QImage.Format.Format_RGBA8888)
                pixmap = QPixmap.fromImage(qimage.copy())
                
                self.image_label.setPixmap(pixmap)
        except Exception as e:
            self.image_label.setText(f"无法加载图片: {e}")
    
    def _on_edit(self):
        self.editable = True
        self.desc_edit.setReadOnly(False)
        self.tags_edit.setReadOnly(False)
        self.edit_btn.setText("保存")
        self.edit_btn.clicked.disconnect()
        self.edit_btn.clicked.connect(self._on_save)
    
    def _on_save(self):
        try:
            session = get_session()
            try:
                # 重新获取对象
                photo = session.query(Photo).filter_by(id=self.photo.id).first()
                if photo:
                    photo.description = self.desc_edit.toPlainText().strip()
                    
                    # 解析标签
                    tags_text = self.tags_edit.text().strip()
                    tags = [t.strip() for t in tags_text.split(",") if t.strip()]
                    photo.set_tags(tags)
                    
                    session.commit()
                    
                    # 更新本地对象
                    self.photo.description = photo.description
                    self.photo.tags = photo.tags
                    
                    QMessageBox.information(self, "成功", "保存成功")
                    self.accept()
            finally:
                session.close()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {e}")
    
    def _on_open_external(self):
        file_path = self.photo.file_path
        url = QUrl.fromLocalFile(file_path)
        if not QDesktopServices.openUrl(url):
            QMessageBox.warning(self, "错误", "无法用系统默认应用打开文件")
