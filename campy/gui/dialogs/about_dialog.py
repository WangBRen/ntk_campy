"""
About Dialog
Shows application information, version, and credits
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTextEdit, QDialogButtonBox, QTabWidget, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import sys
import platform


class AboutDialog(QDialog):
    """About dialog for CamPy GUI"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About CamPy")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        
        # App icon/logo (using emoji since no custom icon)
        icon_label = QLabel("🎥")
        icon_label.setStyleSheet("font-size: 64px;")
        header_layout.addWidget(icon_label)
        
        # App name and version
        info_layout = QVBoxLayout()
        name_label = QLabel("CamPy")
        name_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        info_layout.addWidget(name_label)
        
        version_label = QLabel("Version 2.0.1 (GUI Edition)")
        version_label.setStyleSheet("font-size: 14px; color: #7f8c8d;")
        info_layout.addWidget(version_label)
        
        header_layout.addLayout(info_layout)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Tab widget for different sections
        tabs = QTabWidget()
        
        # About tab
        about_widget = self._create_about_tab()
        tabs.addTab(about_widget, "About")
        
        # System Info tab
        system_widget = self._create_system_tab()
        tabs.addTab(system_widget, "System")
        
        # Credits tab
        credits_widget = self._create_credits_tab()
        tabs.addTab(credits_widget, "Credits")
        
        layout.addWidget(tabs)
        
        # Close button
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def _create_about_tab(self) -> QWidget:
        """Create About tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        description = QLabel(
            "CamPy is a multi-camera recording system designed for "
            "synchronized video capture using Basler cameras.\n\n"
            "Features:\n"
            "• Multi-camera live preview and recording\n"
            "• Hardware trigger synchronization via Arduino\n"
            "• GPU-accelerated video encoding (H.264/H.265)\n"
            "• Flexible camera configuration\n"
            "• Frame-accurate timestamp metadata"
        )
        description.setWordWrap(True)
        description.setStyleSheet("padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        layout.addWidget(description)
        
        layout.addStretch()
        
        # Copyright
        copyright_label = QLabel(
            "© 2025 CamPy Project\n"
            "Licensed under open source license"
        )
        copyright_label.setStyleSheet("color: #95a5a6; font-size: 10px;")
        copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(copyright_label)
        
        return widget
    
    def _create_system_tab(self) -> QWidget:
        """Create System Info tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Gather system information
        system_info = [
            ("Python Version", f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"),
            ("Platform", platform.system()),
            ("Platform Version", platform.release()),
            ("Architecture", platform.machine()),
            ("PyQt6 Version", "6.4.0+"),
        ]
        
        info_text = ""
        for key, value in system_info:
            info_text += f"<b>{key}:</b> {value}<br>"
        
        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        info_label.setStyleSheet("padding: 10px;")
        layout.addWidget(info_label)
        
        layout.addStretch()
        
        return widget
    
    def _create_credits_tab(self) -> QWidget:
        """Create Credits tab"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        credits = QTextEdit()
        credits.setReadOnly(True)
        credits.setHtml("""
            <h3>Development</h3>
            <p>Developed with assistance from Claude (Anthropic)</p>
            
            <h3>Dependencies</h3>
            <ul>
                <li><b>PyQt6</b> - GUI framework</li>
                <li><b>pypylon</b> - Basler camera SDK</li>
                <li><b>FFmpeg</b> - Video encoding</li>
                <li><b>NumPy</b> - Numerical computing</li>
                <li><b>PySerial</b> - Arduino communication</li>
                <li><b>PyYAML</b> - Configuration management</li>
            </ul>
            
            <h3>Special Thanks</h3>
            <p>Thanks to all contributors and users of the CamPy project.</p>
        """)
        layout.addWidget(credits)
        
        return widget

