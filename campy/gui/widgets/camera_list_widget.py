"""
Camera List Widget
Displays available cameras with connection status indication
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLabel, QPushButton
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QBrush, QColor
import logging


class CameraListWidget(QWidget):
    """Widget for displaying available cameras"""
    
    # Signals
    camera_selected = pyqtSignal(int)  # camera index
    camera_double_clicked = pyqtSignal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Header with Connect All button
        header_layout = QHBoxLayout()
        header = QLabel("Available Cameras")
        header.setStyleSheet("font-weight: bold; padding: 5px;")
        header_layout.addWidget(header)
        
        # Connect All button
        self.connect_all_btn = QPushButton("Connect All")
        self.connect_all_btn.setMaximumWidth(100)
        self.connect_all_btn.setToolTip("Connect to all available cameras with current settings")
        self.connect_all_btn.clicked.connect(self._on_connect_all_clicked)
        header_layout.addWidget(self.connect_all_btn)
        
        layout.addLayout(header_layout)
        
        # Camera list
        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.list_widget)
        
        # Store camera data
        self.camera_data = []  # List of {index, name, serial, connected}
    
    def add_camera(self, index: int, name: str, serial: str, connected: bool = False):
        """Add camera to list"""
        # Create list item
        item_text = f"{name} ({serial})"
        item = QListWidgetItem(item_text)
        
        # Set item data
        item.setData(Qt.ItemDataRole.UserRole, index)
        
        # Set color based on connection status
        if connected:
            item.setForeground(QBrush(QColor(0, 0, 0)))  # Black
        else:
            item.setForeground(QBrush(QColor(128, 128, 128)))  # Grey
        
        self.list_widget.addItem(item)
        
        # Store camera data
        self.camera_data.append({
            'index': index,
            'name': name,
            'serial': serial,
            'connected': connected
        })
    
    def update_camera_status(self, index: int, connected: bool):
        """Update camera connection status"""
        # Find item by index
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == index:
                # Update color
                if connected:
                    item.setForeground(QBrush(QColor(0, 0, 0)))  # Black
                else:
                    item.setForeground(QBrush(QColor(128, 128, 128)))  # Grey
                
                # Update stored data
                for cam_data in self.camera_data:
                    if cam_data['index'] == index:
                        cam_data['connected'] = connected
                        break
                break
    
    def clear_cameras(self):
        """Clear all cameras from list"""
        self.list_widget.clear()
        self.camera_data.clear()
    
    def get_selected_camera_index(self) -> int:
        """Get index of currently selected camera"""
        items = self.list_widget.selectedItems()
        if items:
            return items[0].data(Qt.ItemDataRole.UserRole)
        return -1
    
    def _on_selection_changed(self):
        """Handle selection change"""
        index = self.get_selected_camera_index()
        if index >= 0:
            self.camera_selected.emit(index)
    
    def _on_item_double_clicked(self, item: QListWidgetItem):
        """Handle item double click"""
        index = item.data(Qt.ItemDataRole.UserRole)
        self.camera_double_clicked.emit(index)
    
    def _on_connect_all_clicked(self):
        """Handle Connect All button click"""
        # Emit signal for each camera in the list
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item:
                camera_index = item.data(Qt.ItemDataRole.UserRole)
                self.camera_double_clicked.emit(camera_index)
                logging.info(f"Connect All: Requesting connection for camera {camera_index}")

