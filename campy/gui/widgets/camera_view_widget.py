"""
Camera View Widget
Individual camera view cell for displaying frames and status
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage


class CameraViewWidget(QWidget):
    """Widget for displaying camera feed and status"""
    
    # Signals
    right_clicked = pyqtSignal()
    
    def __init__(self, camera_name: str = "Camera", parent=None):
        super().__init__(parent)
        self.camera_name = camera_name
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        
        # Header with camera name
        self.header_label = QLabel(self.camera_name)
        self.header_label.setStyleSheet("""
            QLabel {
                background-color: #2c3e50;
                color: white;
                padding: 5px;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.header_label)
        
        # Image display area
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("QLabel { background-color: #34495e; }")
        self.image_label.setMinimumSize(320, 240)
        self.image_label.setScaledContents(False)
        self.image_label.setText("No Signal")
        self.image_label.setStyleSheet("""
            QLabel {
                background-color: #34495e;
                color: #95a5a6;
                font-size: 14px;
            }
        """)
        layout.addWidget(self.image_label, stretch=1)
        
        # Status bar
        status_layout = QHBoxLayout()
        status_layout.setContentsMargins(5, 2, 5, 2)
        
        self.resolution_label = QLabel("--")
        self.fps_label = QLabel("-- fps")
        
        status_layout.addWidget(self.resolution_label)
        status_layout.addStretch()
        status_layout.addWidget(self.fps_label)
        
        status_widget = QWidget()
        status_widget.setLayout(status_layout)
        status_widget.setStyleSheet("background-color: #ecf0f1; padding: 2px;")
        layout.addWidget(status_widget)
    
    def set_camera_name(self, name: str):
        """Set camera name displayed in header"""
        self.camera_name = name
        self.header_label.setText(name)
    
    def update_frame(self, image: QImage, stretch_to_fill: bool = False):
        """Update displayed frame
        
        Args:
            image: QImage to display
            stretch_to_fill: If True, stretch to fill entire widget (for fullscreen mode)
        """
        if image and not image.isNull():
            # Clear any existing text first (important for "No Signal" text)
            self.image_label.setText("")
            
            # Scale image to fit label
            pixmap = QPixmap.fromImage(image)
            
            if stretch_to_fill:
                # Fullscreen mode: stretch to fill but keep aspect ratio
                scaled_pixmap = pixmap.scaled(
                    self.image_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            else:
                # Normal mode: fit within label
                scaled_pixmap = pixmap.scaled(
                    self.image_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.FastTransformation
                )
            
            self.image_label.setPixmap(scaled_pixmap)
            # For fullscreen, also set alignment to center
            if stretch_to_fill:
                self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    
    def clear_frame(self):
        """Clear displayed frame and show 'No Signal'"""
        self.image_label.clear()
        self.image_label.setText("No Signal")
    
    def update_status(self, resolution: str = None, fps: float = None):
        """Update status bar information"""
        if resolution:
            self.resolution_label.setText(resolution)
        if fps is not None:
            self.fps_label.setText(f"{fps:.1f} fps")
    
    def contextMenuEvent(self, event):
        """Handle right-click context menu"""
        self.right_clicked.emit()

