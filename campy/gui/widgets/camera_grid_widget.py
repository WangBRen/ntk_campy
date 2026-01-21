"""
Camera Grid Widget
Dynamic grid container for camera view widgets with resizable splitters
Supports 2x2 layout (4 cameras) and 2x3 layout (6 cameras)
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QSplitter
from PyQt6.QtCore import pyqtSignal, Qt
from campy.gui.widgets.camera_view_widget import CameraViewWidget
import logging


class CameraGridWidget(QWidget):
    """Dynamic grid for displaying multiple camera feeds with resizable splitters
    
    Supports:
    - 2x2 layout for 4 cameras
    - 2x3 layout for 6 cameras
    """
    
    # Signals
    camera_view_clicked = pyqtSignal(int)  # camera index
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.fullscreen_camera_index = -1  # -1 means not in fullscreen
        self.current_layout = '2x2'  # Default layout
        self.num_cameras = 4  # Default number of cameras
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI with nested QSplitter for resizable grid"""
        # Main layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(5, 5, 5, 5)
        self.main_layout.setSpacing(0)
        
        # Create 6 camera view widgets (max supported)
        self.camera_views = []
        camera_names = ["Camera1", "Camera2", "Camera3", "Camera4", "Camera5", "Camera6"]
        
        for i, name in enumerate(camera_names):
            view = CameraViewWidget(name)
            view.right_clicked.connect(lambda idx=i: self._on_view_right_clicked(idx))
            self.camera_views.append(view)
        
        # Flag to indicate if this is initial setup
        self._is_initial_setup = True
        
        # Create initial 2x2 layout
        self._create_2x2_layout()
        
        self._is_initial_setup = False
    
    def _create_2x2_layout(self):
        """Create 2x2 grid layout for 4 cameras"""
        # Clear existing layout (removes camera views from old splitters first)
        self._clear_layout()
        
        # Create nested splitters for 2x2 resizable grid
        # Horizontal splitter (top level) splits left and right columns
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setHandleWidth(4)
        self.main_splitter.setChildrenCollapsible(False)
        
        # Left vertical splitter (Camera 0 and Camera 2)
        self.left_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_splitter.setHandleWidth(4)
        self.left_splitter.setChildrenCollapsible(False)
        self.left_splitter.addWidget(self.camera_views[0])  # Top-left
        self.camera_views[0].show()
        self.left_splitter.addWidget(self.camera_views[2])  # Bottom-left
        self.camera_views[2].show()
        
        # Right vertical splitter (Camera 1 and Camera 3)
        self.right_splitter = QSplitter(Qt.Orientation.Vertical)
        self.right_splitter.setHandleWidth(4)
        self.right_splitter.setChildrenCollapsible(False)
        self.right_splitter.addWidget(self.camera_views[1])  # Top-right
        self.camera_views[1].show()
        self.right_splitter.addWidget(self.camera_views[3])  # Bottom-right
        self.camera_views[3].show()
        
        # Add vertical splitters to horizontal splitter
        self.main_splitter.addWidget(self.left_splitter)
        self.main_splitter.addWidget(self.right_splitter)
        
        # Set equal initial sizes (50/50 split)
        self.main_splitter.setSizes([500, 500])
        self.left_splitter.setSizes([300, 300])
        self.right_splitter.setSizes([300, 300])
        
        # Hide cameras 4 and 5
        self.camera_views[4].hide()
        self.camera_views[5].hide()
        
        self.main_layout.addWidget(self.main_splitter)
        self.current_layout = '2x2'
        
        # Force update to ensure widgets render correctly after layout change
        for i in range(4):
            self.camera_views[i].update()
            self.camera_views[i].repaint()
        
        logging.info("Created 2x2 camera grid layout")
    
    def _create_2x3_layout(self):
        """Create 2x3 grid layout for 6 cameras"""
        # Clear existing layout (removes camera views from old splitters first)
        self._clear_layout()
        
        # Create nested splitters for 2x3 resizable grid
        # Horizontal splitter (top level) splits left, middle, and right columns
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setHandleWidth(4)
        self.main_splitter.setChildrenCollapsible(False)
        
        # Left vertical splitter (Camera 0 and Camera 3)
        self.left_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_splitter.setHandleWidth(4)
        self.left_splitter.setChildrenCollapsible(False)
        self.left_splitter.addWidget(self.camera_views[0])  # Top-left
        self.camera_views[0].show()
        self.left_splitter.addWidget(self.camera_views[3])  # Bottom-left
        self.camera_views[3].show()
        
        # Middle vertical splitter (Camera 1 and Camera 4)
        self.middle_splitter = QSplitter(Qt.Orientation.Vertical)
        self.middle_splitter.setHandleWidth(4)
        self.middle_splitter.setChildrenCollapsible(False)
        self.middle_splitter.addWidget(self.camera_views[1])  # Top-middle
        self.camera_views[1].show()
        self.middle_splitter.addWidget(self.camera_views[4])  # Bottom-middle
        self.camera_views[4].show()
        
        # Right vertical splitter (Camera 2 and Camera 5)
        self.right_splitter = QSplitter(Qt.Orientation.Vertical)
        self.right_splitter.setHandleWidth(4)
        self.right_splitter.setChildrenCollapsible(False)
        self.right_splitter.addWidget(self.camera_views[2])  # Top-right
        self.camera_views[2].show()
        self.right_splitter.addWidget(self.camera_views[5])  # Bottom-right
        self.camera_views[5].show()
        
        # Add vertical splitters to horizontal splitter
        self.main_splitter.addWidget(self.left_splitter)
        self.main_splitter.addWidget(self.middle_splitter)
        self.main_splitter.addWidget(self.right_splitter)
        
        # Set equal initial sizes (33/33/33 split)
        self.main_splitter.setSizes([333, 333, 334])
        self.left_splitter.setSizes([300, 300])
        self.middle_splitter.setSizes([300, 300])
        self.right_splitter.setSizes([300, 300])
        
        self.main_layout.addWidget(self.main_splitter)
        self.current_layout = '2x3'
        
        # Force update to ensure widgets render correctly after layout change
        for i in range(6):
            self.camera_views[i].update()
            self.camera_views[i].repaint()
        
        logging.info("Created 2x3 camera grid layout")
    
    def _clear_layout(self):
        """Clear the current layout"""
        # Skip clearing if this is initial setup (nothing to clear yet)
        if hasattr(self, '_is_initial_setup') and self._is_initial_setup:
            return
        
        # First, remove all camera views from their parent widgets (splitters)
        # This prevents them from being deleted when splitters are destroyed
        for view in self.camera_views:
            view.setParent(None)
        
        # Now remove all widgets from main layout
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            widget = item.widget()
            if widget:
                # Delete the widget (splitters, but not camera views which were already deparented)
                widget.deleteLater()
    
    def set_camera_count(self, count: int):
        """
        Set the number of cameras and adjust layout accordingly
        
        Args:
            count: Number of cameras (4 or 6 supported)
        """
        if count == self.num_cameras and hasattr(self, 'main_splitter'):
            return  # Already in correct layout
        
        self.num_cameras = count
        
        if count <= 4:
            if self.current_layout != '2x2':
                self._create_2x2_layout()
        elif count <= 6:
            if self.current_layout != '2x3':
                self._create_2x3_layout()
        else:
            logging.warning(f"Unsupported camera count: {count}. Maximum is 6.")
            # Use 2x3 layout for more than 6 cameras
            if self.current_layout != '2x3':
                self._create_2x3_layout()
    
    def get_camera_view(self, index: int) -> CameraViewWidget:
        """Get camera view widget by index (0-5 for up to 6 cameras)"""
        if 0 <= index < len(self.camera_views):
            return self.camera_views[index]
        return None
    
    def set_camera_name(self, index: int, name: str):
        """Set camera name for specific view"""
        view = self.get_camera_view(index)
        if view:
            view.set_camera_name(name)
    
    def update_camera_frame(self, index: int, qimage):
        """Update frame for specific camera view"""
        view = self.get_camera_view(index)
        if view:
            # If in fullscreen mode and this is the fullscreen camera, stretch to fill
            stretch = (self.fullscreen_camera_index == index)
            view.update_frame(qimage, stretch_to_fill=stretch)
    
    def update_camera_status(self, index: int, resolution: str = None, fps: float = None):
        """Update status for specific camera view"""
        view = self.get_camera_view(index)
        if view:
            view.update_status(resolution, fps)
    
    def clear_camera_frame(self, index: int):
        """Clear frame for specific camera view"""
        view = self.get_camera_view(index)
        if view:
            view.clear_frame()
    
    def _on_view_right_clicked(self, index: int):
        """Handle right-click on camera view"""
        self.camera_view_clicked.emit(index)
    
    def enter_fullscreen(self, index: int):
        """
        Enter fullscreen mode for specified camera
        
        Args:
            index: Camera index (0-5) to display in fullscreen
        """
        if not (0 <= index < len(self.camera_views)):
            return
        
        # Store fullscreen state
        self.fullscreen_camera_index = index
        
        # Hide all splitters
        self.left_splitter.hide()
        self.right_splitter.hide()
        if hasattr(self, 'middle_splitter'):
            self.middle_splitter.hide()
        
        # Remove selected camera from its splitter temporarily
        fullscreen_view = self.camera_views[index]
        
        if self.current_layout == '2x2':
            if index in [0, 2]:  # Left column
                self.left_splitter.widget(0 if index == 0 else 1).setParent(None)
            else:  # Right column
                self.right_splitter.widget(0 if index == 1 else 1).setParent(None)
        else:  # 2x3 layout
            if index in [0, 3]:  # Left column
                self.left_splitter.widget(0 if index == 0 else 1).setParent(None)
            elif index in [1, 4]:  # Middle column
                self.middle_splitter.widget(0 if index == 1 else 1).setParent(None)
            else:  # Right column (2, 5)
                self.right_splitter.widget(0 if index == 2 else 1).setParent(None)
        
        # Add fullscreen view directly to main layout
        main_layout = self.layout()
        main_layout.addWidget(fullscreen_view)
        fullscreen_view.show()
        
        logging.info(f"Entered fullscreen mode for camera {index}")
    
    def exit_fullscreen(self):
        """Exit fullscreen mode and restore grid layout"""
        if self.fullscreen_camera_index == -1:
            return  # Not in fullscreen
        
        # Get the fullscreen camera index
        fs_index = self.fullscreen_camera_index
        fullscreen_view = self.camera_views[fs_index]
        
        # Remove from main layout
        main_layout = self.layout()
        main_layout.removeWidget(fullscreen_view)
        
        # Restore view to appropriate splitter based on current layout
        if self.current_layout == '2x2':
            if fs_index == 0:  # Top-left
                self.left_splitter.insertWidget(0, fullscreen_view)
            elif fs_index == 1:  # Top-right
                self.right_splitter.insertWidget(0, fullscreen_view)
            elif fs_index == 2:  # Bottom-left
                self.left_splitter.insertWidget(1, fullscreen_view)
            elif fs_index == 3:  # Bottom-right
                self.right_splitter.insertWidget(1, fullscreen_view)
            
            # Show splitters
            self.left_splitter.show()
            self.right_splitter.show()
            
            # Reset splitter sizes to equal distribution
            self.main_splitter.setSizes([500, 500])
            self.left_splitter.setSizes([300, 300])
            self.right_splitter.setSizes([300, 300])
        
        else:  # 2x3 layout
            if fs_index == 0:  # Top-left
                self.left_splitter.insertWidget(0, fullscreen_view)
            elif fs_index == 1:  # Top-middle
                self.middle_splitter.insertWidget(0, fullscreen_view)
            elif fs_index == 2:  # Top-right
                self.right_splitter.insertWidget(0, fullscreen_view)
            elif fs_index == 3:  # Bottom-left
                self.left_splitter.insertWidget(1, fullscreen_view)
            elif fs_index == 4:  # Bottom-middle
                self.middle_splitter.insertWidget(1, fullscreen_view)
            elif fs_index == 5:  # Bottom-right
                self.right_splitter.insertWidget(1, fullscreen_view)
            
            # Show splitters
            self.left_splitter.show()
            self.middle_splitter.show()
            self.right_splitter.show()
            
            # Reset splitter sizes to equal distribution
            self.main_splitter.setSizes([333, 333, 334])
            self.left_splitter.setSizes([300, 300])
            self.middle_splitter.setSizes([300, 300])
            self.right_splitter.setSizes([300, 300])
        
        # Reset fullscreen state
        self.fullscreen_camera_index = -1
        
        logging.info(f"Exited fullscreen mode from camera {fs_index}")
    
    def is_fullscreen(self) -> bool:
        """Check if currently in fullscreen mode"""
        return self.fullscreen_camera_index != -1
    
    def get_fullscreen_camera_index(self) -> int:
        """Get the index of camera in fullscreen, or -1 if not in fullscreen"""
        return self.fullscreen_camera_index

