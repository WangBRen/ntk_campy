"""
CamPy GUI Application Entry Point
Initializes PyQt6 application and launches main window
"""

import sys
import os

# CRITICAL: Disable Qt accessibility BEFORE importing PyQt6
# This fixes atspi warnings and numpad input DBus errors on Linux
os.environ['QT_ACCESSIBILITY'] = '0'
os.environ['QT_LINUX_ACCESSIBILITY_ALWAYS_ON'] = '0'

import logging
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from campy.gui.main_window import CampyMainWindow


def main():
    """Main entry point for CamPy GUI application"""
    
    # Create log directory if it doesn't exist
    log_dir = os.path.join(os.getcwd(), 'log')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Generate log filename with timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_filename = os.path.join(log_dir, f'campy_gui_{timestamp}.log')
    
    # Configure logging to both console and file
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S',
        handlers=[
            logging.FileHandler(log_filename),  # Log to file
            logging.StreamHandler(sys.stdout)   # Log to console
        ]
    )
    
    logging.info("Starting CamPy GUI Application")
    logging.info(f"Log file: {log_filename}")
    
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    # Create application instance
    app = QApplication(sys.argv)
    app.setApplicationName("CamPy")
    app.setOrganizationName("CamPy")
    app.setOrganizationDomain("campy.local")
    
    # Create and show main window
    main_window = CampyMainWindow()
    main_window.show()
    
    # Execute application event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

