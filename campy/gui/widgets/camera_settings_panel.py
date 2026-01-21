"""
Camera Settings Panel
Form panel for configuring camera-specific parameters
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLineEdit, QPushButton,
    QSpinBox, QDoubleSpinBox, QLabel, QHBoxLayout, QFileDialog, QGroupBox
)
from PyQt6.QtCore import pyqtSignal
import logging
import os
import re


class CameraSettingsPanel(QWidget):
    """Panel for camera settings configuration"""
    
    # Signals
    settings_changed = pyqtSignal(dict)  # settings dictionary
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Header
        header = QLabel("Camera Settings")
        header.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(header)
        
        # Create group box
        group = QGroupBox()
        form_layout = QFormLayout(group)
        form_layout.setSpacing(10)
        
        # Camera settings file (.pfs)
        pfs_layout = QHBoxLayout()
        self.pfs_edit = QLineEdit()
        self.pfs_edit.setPlaceholderText("Path to .pfs file")
        self.pfs_browse_btn = QPushButton("Browse...")
        self.pfs_browse_btn.clicked.connect(self._browse_pfs_file)
        pfs_layout.addWidget(self.pfs_edit)
        pfs_layout.addWidget(self.pfs_browse_btn)
        form_layout.addRow("Settings File (.pfs):", pfs_layout)
        
        # Frame width
        self.width_spin = QSpinBox()
        self.width_spin.setRange(640, 4096)
        self.width_spin.setValue(1920)
        self.width_spin.setSuffix(" px")
        self.width_spin.setKeyboardTracking(True)  # Enable numpad input
        form_layout.addRow("Frame Width:", self.width_spin)
        
        # Frame height
        self.height_spin = QSpinBox()
        self.height_spin.setRange(480, 4096)
        self.height_spin.setValue(1200)
        self.height_spin.setSuffix(" px")
        self.height_spin.setKeyboardTracking(True)  # Enable numpad input
        form_layout.addRow("Frame Height:", self.height_spin)
        
        # Display frame rate
        self.display_fps_spin = QDoubleSpinBox()
        self.display_fps_spin.setRange(1.0, 100.0)
        self.display_fps_spin.setValue(10.0)
        self.display_fps_spin.setSuffix(" fps")
        self.display_fps_spin.setDecimals(1)
        self.display_fps_spin.setKeyboardTracking(True)  # Enable numpad input
        form_layout.addRow("Display FPS:", self.display_fps_spin)
        
        layout.addWidget(group)
        
        # Apply button
        self.apply_btn = QPushButton("Apply to Selected")
        self.apply_btn.clicked.connect(self._on_apply_clicked)
        layout.addWidget(self.apply_btn)
        
        # Add stretch at bottom
        layout.addStretch()
    
    def _browse_pfs_file(self):
        """Open file browser for .pfs file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Camera Settings File",
            "./configs",
            "Pylon Feature Stream (*.pfs)"
        )
        if file_path:
            self.pfs_edit.setText(file_path)
            
            # Parse the .pfs file and auto-update Width and Height
            parsed_values = self._parse_pfs_file(file_path)
            if parsed_values:
                width, height = parsed_values
                if width is not None:
                    self.width_spin.setValue(width)
                    logging.info(f"Auto-updated Frame Width to {width} from .pfs file")
                if height is not None:
                    self.height_spin.setValue(height)
                    logging.info(f"Auto-updated Frame Height to {height} from .pfs file")
    
    def _parse_pfs_file(self, file_path: str):
        """
        Parse .pfs file to extract Width and Height parameters
        
        Args:
            file_path: Path to the .pfs file
        
        Returns:
            Tuple of (width, height) or None if parsing fails
        """
        try:
            if not os.path.exists(file_path):
                logging.warning(f"PFS file not found: {file_path}")
                return None
            
            width = None
            height = None
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    
                    # Match lines like "Width	1024" or "Width\t1024"
                    if line.startswith('Width'):
                        match = re.match(r'^Width\s+(\d+)', line)
                        if match:
                            width = int(match.group(1))
                    
                    # Match lines like "Height	1108" or "Height\t1108"
                    elif line.startswith('Height'):
                        match = re.match(r'^Height\s+(\d+)', line)
                        if match:
                            height = int(match.group(1))
                    
                    # Stop if we've found both
                    if width is not None and height is not None:
                        break
            
            if width is not None or height is not None:
                logging.info(f"Parsed .pfs file: Width={width}, Height={height}")
                return (width, height)
            else:
                logging.warning(f"No Width/Height parameters found in .pfs file: {file_path}")
                return None
                
        except Exception as e:
            logging.error(f"Error parsing .pfs file {file_path}: {e}")
            return None
    
    def _on_apply_clicked(self):
        """Emit settings when apply is clicked"""
        settings = self.get_settings()
        self.settings_changed.emit(settings)
    
    def get_settings(self) -> dict:
        """Get current settings as dictionary"""
        return {
            'camera_name': 'Camera',  # Default name, will be overridden by camera index
            'pfs_file': self.pfs_edit.text(),
            'frame_width': self.width_spin.value(),
            'frame_height': self.height_spin.value(),
            'display_fps': self.display_fps_spin.value(),
            'recording_fps': 60.0  # Default, actual recording FPS now set in Recording Panel
        }
    
    def set_settings(self, settings: dict):
        """Set settings from dictionary"""
        if 'pfs_file' in settings:
            self.pfs_edit.setText(settings['pfs_file'])
        if 'frame_width' in settings:
            self.width_spin.setValue(settings['frame_width'])
        if 'frame_height' in settings:
            self.height_spin.setValue(settings['frame_height'])
        if 'display_fps' in settings:
            self.display_fps_spin.setValue(settings['display_fps'])

