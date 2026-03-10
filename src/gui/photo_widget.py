from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QPixmap, QImage

from src.core.database import Photo
from PIL import Image
import io


class PhotoWidget(QFrame):
    clicked = Signal(Photo)
    edit_requested = Signal(Photo)
    
    THUMBNAIL_SIZE = 200
    
    def __init__(self, photo: Photo, parent=None):
        super().__init__(parent)
        self.photo = photo
        self._setup_ui()
        self._load_thumbnail()
    
    def _setup_ui(self):
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        self.setFixedSize(self.THUMBNAIL_SIZE + 20, self.THUMBNAIL_SIZE + 80)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # 缩略图
        self.image_label = QLabel()
        self.image_label.setFixedSize(self.THUMBNAIL_SIZE, self.THUMBNAIL_SIZE)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background-color: #f0f0f0;")
        layout.addWidget(self.image_label)
        
        # 文件名
        self.name_label = QLabel(self._truncate_name(self.photo.file_name))
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setWordWrap(True)
        layout.addWidget(self.name_label)
        
        # 标签预览
        tags = self.photo.get_tags()
        tags_text = ", ".join(tags[:3]) + "..." if len(tags) > 3 else ", ".join(tags)
        self.tags_label = QLabel(tags_text or "无标签")
        self.tags_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tags_label.setStyleSheet("color: gray; font-size: 10px;")
        self.tags_label.setWordWrap(True)
        layout.addWidget(self.tags_label)
    
    def _truncate_name(self, name: str, max_len: int = 20) -> str:
        if len(name) <= max_len:
            return name
        name, ext = name.rsplit(".", 1)
        return f"{name[:max_len-3]}...{ext}"
    
    def _load_thumbnail(self):
        try:
            # 使用 Pillow 打开图片并生成缩略图
            with Image.open(self.photo.file_path) as img:
                img.thumbnail((self.THUMBNAIL_SIZE, self.THUMBNAIL_SIZE))
                
                # 转换为 RGBA 确保兼容性
                if img.mode != "RGBA":
                    img = img.convert("RGBA")
                
                # 使用 QImage 直接加载
                data = img.tobytes("raw", "RGBA")
                qimage = QImage(data, img.width, img.height, QImage.Format.Format_RGBA8888)
                pixmap = QPixmap.fromImage(qimage.copy())
                
                self.image_label.setPixmap(pixmap)
        except Exception as e:
            self.image_label.setText("无法加载")
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.photo)
        elif event.button() == Qt.MouseButton.RightButton:
            self.edit_requested.emit(self.photo)
