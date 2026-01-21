"""
Validation Dialog
Shows detailed validation errors in a formatted dialog
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTextEdit, QDialogButtonBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QFont


class ValidationDialog(QDialog):
    """Dialog for displaying validation errors"""
    
    def __init__(self, title: str, errors: list, parent=None):
        """
        Args:
            title: Dialog title
            errors: List of error messages
            parent: Parent widget
        """
        super().__init__(parent)
        self.errors = errors
        self.setWindowTitle(title)
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        
        # Header with icon and title
        header_layout = QHBoxLayout()
        
        # Error icon (using ⚠ symbol since we don't have custom icons)
        icon_label = QLabel("⚠")
        icon_label.setStyleSheet("font-size: 48px; color: #e74c3c;")
        header_layout.addWidget(icon_label)
        
        # Title
        title_label = QLabel("Validation Failed")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Error count
        count_label = QLabel(f"{len(self.errors)} issue(s) found:")
        count_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        layout.addWidget(count_label)
        
        # Error list
        error_text = QTextEdit()
        error_text.setReadOnly(True)
        error_text.setFont(QFont("Monospace", 10))
        
        # Format errors with numbers
        formatted_errors = []
        for i, error in enumerate(self.errors, 1):
            formatted_errors.append(f"{i}. {error}")
        
        error_text.setPlainText("\n\n".join(formatted_errors))
        layout.addWidget(error_text)
        
        # Help text
        help_label = QLabel("Please fix these issues before recording.")
        help_label.setStyleSheet("color: #7f8c8d; font-style: italic; margin-top: 10px;")
        layout.addWidget(help_label)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button_box.accepted.connect(self.accept)
        layout.addWidget(button_box)


class ErrorDialog(QDialog):
    """Dialog for displaying runtime errors with options"""
    
    def __init__(self, title: str, message: str, details: str = None, parent=None):
        """
        Args:
            title: Dialog title
            message: Main error message
            details: Optional detailed error info (traceback, etc.)
            parent: Parent widget
        """
        super().__init__(parent)
        self.details = details
        self.setWindowTitle(title)
        self.setMinimumWidth(500)
        self._init_ui(message)
    
    def _init_ui(self, message: str):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        
        # Header with icon
        header_layout = QHBoxLayout()
        
        # Error icon
        icon_label = QLabel("✖")
        icon_label.setStyleSheet("font-size: 48px; color: #e74c3c;")
        header_layout.addWidget(icon_label)
        
        # Message
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setStyleSheet("font-size: 14px;")
        header_layout.addWidget(message_label, stretch=1)
        
        layout.addLayout(header_layout)
        
        # Details section (collapsible)
        if self.details:
            details_label = QLabel("Error Details:")
            details_label.setStyleSheet("font-weight: bold; margin-top: 15px;")
            layout.addWidget(details_label)
            
            details_text = QTextEdit()
            details_text.setReadOnly(True)
            details_text.setFont(QFont("Monospace", 9))
            details_text.setPlainText(self.details)
            details_text.setMaximumHeight(200)
            layout.addWidget(details_text)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button_box.accepted.connect(self.accept)
        layout.addWidget(button_box)


class ConfirmationDialog(QDialog):
    """Dialog for getting user confirmation with details"""
    
    def __init__(self, title: str, message: str, details: list = None, parent=None):
        """
        Args:
            title: Dialog title
            message: Main message
            details: Optional list of detail items
            parent: Parent widget
        """
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        self._init_ui(message, details)
    
    def _init_ui(self, message: str, details: list):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        
        # Message
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setStyleSheet("font-size: 13px; margin-bottom: 10px;")
        layout.addWidget(message_label)
        
        # Details
        if details:
            for detail in details:
                detail_label = QLabel(f"• {detail}")
                detail_label.setStyleSheet("margin-left: 20px; color: #34495e;")
                detail_label.setWordWrap(True)
                layout.addWidget(detail_label)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Yes | 
            QDialogButtonBox.StandardButton.No
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

