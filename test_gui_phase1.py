"""
Test script for Phase 1 GUI implementation
Run with: python test_gui_phase1.py
"""

import sys
from PyQt6.QtWidgets import QApplication
from campy.gui.main_window import CampyMainWindow


def test_main_window():
    """Test main window initialization"""
    app = QApplication(sys.argv)
    
    # Create main window
    window = CampyMainWindow()
    
    # Add test cameras to list
    window.camera_list_widget.add_camera(0, "Camera1", "12345678", False)
    window.camera_list_widget.add_camera(1, "Camera2", "12345679", True)
    window.camera_list_widget.add_camera(2, "Camera3", "12345680", False)
    window.camera_list_widget.add_camera(3, "Camera4", "12345681", False)
    
    # Set some test camera names in grid
    window.camera_grid_widget.set_camera_name(0, "Camera1 (12345678)")
    window.camera_grid_widget.set_camera_name(1, "Camera2 (12345679)")
    window.camera_grid_widget.set_camera_name(2, "Camera3 (12345680)")
    window.camera_grid_widget.set_camera_name(3, "Camera4 (12345681)")
    
    # Show window
    window.show()
    
    # Test sidebar toggling
    print("Testing sidebar toggle...")
    print(f"Initial splitter sizes: {window.main_splitter.sizes()}")
    
    sys.exit(app.exec())


if __name__ == "__main__":
    test_main_window()

