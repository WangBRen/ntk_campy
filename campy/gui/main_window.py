"""
CamPy Main Window
Implements the primary application window with three-panel layout,
collapsible sidebars, toolbar, and menu system
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QSplitter, QVBoxLayout, QHBoxLayout,
    QToolBar, QStatusBar, QMenuBar, QMenu, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QSettings, pyqtSignal, QSize
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from campy.gui.widgets.camera_list_widget import CameraListWidget
from campy.gui.widgets.camera_settings_panel import CameraSettingsPanel
from campy.gui.widgets.camera_grid_widget import CameraGridWidget
from campy.gui.widgets.recording_panel import RecordingPanel
from campy.gui.widgets.dannce_panel import DanncePanel
from campy.gui.widgets.dannce_results_widget import DannceResultsWidget
from campy.gui.controllers.camera_manager import CameraManager
from campy.gui.controllers.recording_controller import RecordingController
from campy.gui.controllers.arduino_controller import ArduinoController
from campy.gui.controllers.config_manager import ConfigManager
from campy.gui.controllers.dannce_controller import DannceController
from campy.gui.dialogs import ValidationDialog, ErrorDialog, AboutDialog  # Phase 8, 9
import logging


class CampyMainWindow(QMainWindow):
    """Main application window for CamPy GUI"""
    
    # Signals
    camera_connect_requested = pyqtSignal(int)  # camera index
    camera_disconnect_requested = pyqtSignal(int)
    stream_start_requested = pyqtSignal(int)
    stream_stop_requested = pyqtSignal(int)
    recording_start_requested = pyqtSignal()
    recording_stop_requested = pyqtSignal()
    
    def __init__(self):
        """Initialize main window"""
        super().__init__()
        
        # Window properties
        self.setWindowTitle("CamPy - Multi-Camera Recording System")
        self.setMinimumSize(1280, 720)
        
        # State variables
        self.left_sidebar_expanded_width = 0
        self.right_sidebar_expanded_width = 0
        self.left_sidebar_max_width = 0
        self.right_sidebar_max_width = 0
        
        # Initialize UI components
        self._init_ui()
        self._create_menu_bar()
        self._create_toolbar()
        self._create_status_bar()
        self._setup_signals()
        
        # Initialize camera manager
        self.camera_manager = CameraManager()
        self.camera_manager.cameras_enumerated.connect(self._on_cameras_enumerated)
        self.camera_manager.camera_connected.connect(self._on_camera_connected)
        self.camera_manager.camera_disconnected.connect(self._on_camera_disconnected)
        self.camera_manager.streaming_started.connect(self._on_streaming_started)
        self.camera_manager.streaming_stopped.connect(self._on_streaming_stopped)
        self.camera_manager.frame_ready.connect(self._on_frame_ready)
        self.camera_manager.error_occurred.connect(self._on_camera_error)
        
        # Initialize Arduino controller
        self.arduino_controller = ArduinoController()
        self.arduino_controller.connected.connect(self._on_arduino_connected)
        self.arduino_controller.disconnected.connect(self._on_arduino_disconnected)
        self.arduino_controller.trigger_started.connect(self._on_arduino_trigger_started)
        self.arduino_controller.trigger_stopped.connect(self._on_arduino_trigger_stopped)
        self.arduino_controller.ports_enumerated.connect(self._on_arduino_ports_enumerated)
        self.arduino_controller.error_occurred.connect(self._on_camera_error)
        
        # Initialize configuration manager
        self.config_manager = ConfigManager()
        self.config_manager.config_loaded.connect(self._on_config_loaded)
        self.config_manager.config_saved.connect(self._on_config_saved)
        self.config_manager.error_occurred.connect(self._on_camera_error)
        
        # Initialize recording controller
        self.recording_controller = RecordingController(self.camera_manager, self.arduino_controller)
        self.recording_controller.recording_started.connect(self._on_recording_started)
        self.recording_controller.recording_stopped.connect(self._on_recording_stopped)
        self.recording_controller.recording_progress.connect(self._on_recording_progress)
        self.recording_controller.validation_failed.connect(self._on_validation_failed)
        self.recording_controller.warmup_progress.connect(self._on_warmup_progress)
        self.recording_controller.stopping_recording.connect(self._on_stopping_recording)
        self.recording_controller.frame_for_display.connect(self._on_recording_display_frame)
        self.recording_controller.sync_validation_completed.connect(self._on_sync_validation_completed)
        self.recording_controller.error_occurred.connect(self._on_camera_error)

        # Initialize DANNCE controller
        self.dannce_controller = DannceController()
        self.dannce_controller.inference_started.connect(self._on_dannce_started)
        self.dannce_controller.inference_progress.connect(self._on_dannce_progress)
        self.dannce_controller.inference_completed.connect(self._on_dannce_completed)
        self.dannce_controller.inference_cancelled.connect(self._on_dannce_cancelled)
        self.dannce_controller.inference_error.connect(self._on_camera_error)

        # DANNCE results widget (created on demand)
        self.dannce_results_widget = None

        # Track currently selected camera
        self.selected_camera_index = -1
        
        # Start maximized
        self.showMaximized()
        
        # Restore previous state if exists
        self.restore_window_state()
        
        # Initialize camera systems and enumerate
        self.camera_manager.initialize_systems()
        self.refresh_cameras()
        
        # Enumerate Arduino ports
        self.arduino_controller.enumerate_ports()
    
    def _init_ui(self):
        """Initialize UI layout and widgets"""
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Create three-panel splitter
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setHandleWidth(3)
        self.main_splitter.setChildrenCollapsible(False)
        
        # Apply splitter styling
        self.main_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #cccccc;
            }
            QSplitter::handle:hover {
                background-color: #999999;
            }
            QSplitter::handle:horizontal {
                width: 3px;
            }
        """)
        
        # Create left sidebar
        self.left_sidebar = self._create_left_sidebar()
        
        # Create center content area
        self.center_widget = self._create_center_area()
        
        # Create right sidebar
        self.right_sidebar = self._create_right_sidebar()
        
        # Add widgets to splitter
        self.main_splitter.addWidget(self.left_sidebar)
        self.main_splitter.addWidget(self.center_widget)
        self.main_splitter.addWidget(self.right_sidebar)
        
        # Calculate initial sizes (20%-60%-20%)
        screen_width = self.screen().geometry().width()
        left_width = int(screen_width * 0.20)
        center_width = int(screen_width * 0.60)
        right_width = int(screen_width * 0.20)
        
        # Set initial splitter sizes
        self.main_splitter.setSizes([left_width, center_width, right_width])
        
        # Store expanded widths
        self.left_sidebar_expanded_width = left_width
        self.right_sidebar_expanded_width = right_width
        self.left_sidebar_max_width = int(screen_width * 0.4)
        self.right_sidebar_max_width = int(screen_width * 0.4)
        
        # Set sidebar constraints
        self.left_sidebar.setMinimumWidth(30)
        self.right_sidebar.setMinimumWidth(30)
        
        # Add splitter to main layout
        main_layout.addWidget(self.main_splitter)
    
    def _create_left_sidebar(self) -> QWidget:
        """Create left sidebar with camera list and settings"""
        sidebar = QWidget()
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Create camera list widget (upper 50%)
        self.camera_list_widget = CameraListWidget()
        layout.addWidget(self.camera_list_widget, stretch=1)
        
        # Create camera settings panel (lower 50%)
        self.camera_settings_panel = CameraSettingsPanel()
        layout.addWidget(self.camera_settings_panel, stretch=1)
        
        return sidebar
    
    def _create_center_area(self) -> QWidget:
        """Create center area with 2x2 camera grid"""
        center = QWidget()
        layout = QVBoxLayout(center)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Create camera grid widget
        self.camera_grid_widget = CameraGridWidget()
        layout.addWidget(self.camera_grid_widget)
        
        return center
    
    def _create_right_sidebar(self) -> QWidget:
        """Create right sidebar with recording settings and DANNCE panel"""
        sidebar = QWidget()
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Create recording panel
        self.recording_panel = RecordingPanel()
        layout.addWidget(self.recording_panel)

        # Create DANNCE inference panel
        self.dannce_panel = DanncePanel()
        self.dannce_panel.set_enabled_state(False)
        layout.addWidget(self.dannce_panel)

        return sidebar
    
    def _create_menu_bar(self):
        """Create application menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        load_config_action = QAction("&Load Configuration...", self)
        load_config_action.setShortcut(QKeySequence("Ctrl+O"))
        load_config_action.triggered.connect(self._on_load_config_clicked)
        file_menu.addAction(load_config_action)
        
        save_config_action = QAction("&Save Configuration...", self)
        save_config_action.setShortcut(QKeySequence("Ctrl+S"))
        save_config_action.triggered.connect(self._on_save_config_clicked)
        file_menu.addAction(save_config_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        toggle_left_action = QAction("Toggle &Left Sidebar", self)
        toggle_left_action.setShortcut(QKeySequence("Ctrl+1"))
        toggle_left_action.triggered.connect(self.toggle_left_sidebar)
        view_menu.addAction(toggle_left_action)
        
        toggle_right_action = QAction("Toggle &Right Sidebar", self)
        toggle_right_action.setShortcut(QKeySequence("Ctrl+2"))
        toggle_right_action.triggered.connect(self.toggle_right_sidebar)
        view_menu.addAction(toggle_right_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("&Tools")

        preview_dannce_action = QAction("Preview DANNCE &Results...", self)
        preview_dannce_action.setShortcut(QKeySequence("Ctrl+D"))
        preview_dannce_action.triggered.connect(self._on_preview_dannce_results)
        tools_menu.addAction(preview_dannce_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        about_action = QAction("&About CamPy", self)
        about_action.setToolTip("Show application information and version")
        about_action.triggered.connect(self._on_about_clicked)
        help_menu.addAction(about_action)
    
    def _create_toolbar(self):
        """Create main toolbar with action buttons"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(32, 32))
        self.addToolBar(toolbar)
        
        # Connect/Disconnect button
        self.connect_action = QAction("Connect", self)
        self.connect_action.setToolTip("Connect to selected camera")
        self.connect_action.setEnabled(False)
        toolbar.addAction(self.connect_action)
        
        # Note: Stream button removed - cameras auto-stream at display FPS when connected
        
        toolbar.addSeparator()
        
        # Load configuration button
        self.load_config_action = QAction("Load Config", self)
        self.load_config_action.setToolTip("Load configuration preset")
        self.load_config_action.triggered.connect(self._on_load_config_clicked)
        toolbar.addAction(self.load_config_action)
        
        # Save configuration button
        self.save_config_action = QAction("Save Config", self)
        self.save_config_action.setToolTip("Save configuration preset")
        self.save_config_action.triggered.connect(self._on_save_config_clicked)
        toolbar.addAction(self.save_config_action)
        
        toolbar.addSeparator()
        
        # Toggle left sidebar button
        self.toggle_left_action = QAction("◧", self)
        self.toggle_left_action.setToolTip("Toggle left sidebar (Ctrl+1)")
        self.toggle_left_action.triggered.connect(self.toggle_left_sidebar)
        toolbar.addAction(self.toggle_left_action)
        
        # Toggle right sidebar button
        self.toggle_right_action = QAction("◨", self)
        self.toggle_right_action.setToolTip("Toggle right sidebar (Ctrl+2)")
        self.toggle_right_action.triggered.connect(self.toggle_right_sidebar)
        toolbar.addAction(self.toggle_right_action)
        
        # Store toolbar reference
        self.toolbar = toolbar
    
    def _create_status_bar(self):
        """Create status bar"""
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        status_bar.showMessage("Ready | No cameras detected")
    
    def _setup_signals(self):
        """Connect internal signals"""
        # Camera list selection changes
        self.camera_list_widget.camera_selected.connect(
            self._on_camera_selected
        )
        
        # Camera double-click (for Connect All feature)
        self.camera_list_widget.camera_double_clicked.connect(
            self._on_camera_connect_requested
        )
        
        # Connect action
        self.connect_action.triggered.connect(self._on_connect_clicked)
        
        # Recording panel signals
        self.recording_panel.start_recording_requested.connect(self._on_start_recording_clicked)
        self.recording_panel.stop_recording_requested.connect(self._on_stop_recording_clicked)
        
        # Camera view right-click (for fullscreen menu)
        self.camera_grid_widget.camera_view_clicked.connect(self._on_camera_view_right_clicked)

        # DANNCE panel signals
        self.dannce_panel.run_com_requested.connect(self._on_run_com_clicked)
        self.dannce_panel.run_dannce_requested.connect(self._on_run_dannce_clicked)
        self.dannce_panel.run_both_requested.connect(self._on_run_both_clicked)
        self.dannce_panel.cancel_inference_requested.connect(self._on_cancel_inference_clicked)
        self.dannce_panel.preview_results_requested.connect(self._on_preview_dannce_results)
    
    def toggle_left_sidebar(self):
        """Toggle left sidebar collapse/expand"""
        current_sizes = self.main_splitter.sizes()
        
        if current_sizes[0] > 50:  # Currently expanded
            # Save current width before collapsing
            self.left_sidebar_expanded_width = current_sizes[0]
            # Collapse: set to 30px
            collapsed_width = 30
            self.main_splitter.setSizes([
                collapsed_width,
                current_sizes[1] + current_sizes[0] - collapsed_width,
                current_sizes[2]
            ])
        else:  # Currently collapsed
            # Expand: restore to saved width or default 20%
            if self.left_sidebar_expanded_width < 200:
                self.left_sidebar_expanded_width = int(self.width() * 0.20)
            
            self.main_splitter.setSizes([
                self.left_sidebar_expanded_width,
                current_sizes[1] - self.left_sidebar_expanded_width + current_sizes[0],
                current_sizes[2]
            ])
    
    def toggle_right_sidebar(self):
        """Toggle right sidebar collapse/expand"""
        current_sizes = self.main_splitter.sizes()
        
        if current_sizes[2] > 50:  # Currently expanded
            # Save current width before collapsing
            self.right_sidebar_expanded_width = current_sizes[2]
            # Collapse: set to 30px
            collapsed_width = 30
            self.main_splitter.setSizes([
                current_sizes[0],
                current_sizes[1] + current_sizes[2] - collapsed_width,
                collapsed_width
            ])
        else:  # Currently collapsed
            # Expand: restore to saved width or default 20%
            if self.right_sidebar_expanded_width < 200:
                self.right_sidebar_expanded_width = int(self.width() * 0.20)
            
            self.main_splitter.setSizes([
                current_sizes[0],
                current_sizes[1] - self.right_sidebar_expanded_width + current_sizes[2],
                self.right_sidebar_expanded_width
            ])
    
    def resizeEvent(self, event):
        """Handle window resize to maintain sidebar constraints"""
        super().resizeEvent(event)
        
        # Update maximum widths based on new window size (40% of width)
        new_width = self.width()
        self.left_sidebar_max_width = int(new_width * 0.4)
        self.right_sidebar_max_width = int(new_width * 0.4)
        
        # Ensure sidebars don't exceed new maximum
        current_sizes = self.main_splitter.sizes()
        needs_adjustment = False
        
        if current_sizes[0] > self.left_sidebar_max_width:
            current_sizes[0] = self.left_sidebar_max_width
            needs_adjustment = True
        
        if current_sizes[2] > self.right_sidebar_max_width:
            current_sizes[2] = self.right_sidebar_max_width
            needs_adjustment = True
        
        if needs_adjustment:
            # Recalculate center width
            current_sizes[1] = new_width - current_sizes[0] - current_sizes[2]
            self.main_splitter.setSizes(current_sizes)
    
    def save_window_state(self):
        """Save window and splitter state to QSettings"""
        settings = QSettings('CamPy', 'MainWindow')
        settings.setValue('geometry', self.saveGeometry())
        settings.setValue('windowState', self.saveState())
        settings.setValue('splitter_state', self.main_splitter.saveState())
        
        # Save sidebar widths for restoration
        current_sizes = self.main_splitter.sizes()
        settings.setValue('left_sidebar_width', current_sizes[0])
        settings.setValue('right_sidebar_width', current_sizes[2])
        settings.setValue('left_sidebar_expanded_width', self.left_sidebar_expanded_width)
        settings.setValue('right_sidebar_expanded_width', self.right_sidebar_expanded_width)
    
    def restore_window_state(self):
        """Restore window and splitter state from QSettings"""
        settings = QSettings('CamPy', 'MainWindow')
        
        # Restore window geometry and state
        geometry = settings.value('geometry')
        if geometry:
            self.restoreGeometry(geometry)
        
        window_state = settings.value('windowState')
        if window_state:
            self.restoreState(window_state)
        
        # Restore splitter state
        splitter_state = settings.value('splitter_state')
        if splitter_state:
            self.main_splitter.restoreState(splitter_state)
        
        # Restore sidebar expanded widths
        left_width = settings.value('left_sidebar_expanded_width', type=int)
        if left_width:
            self.left_sidebar_expanded_width = left_width
        
        right_width = settings.value('right_sidebar_expanded_width', type=int)
        if right_width:
            self.right_sidebar_expanded_width = right_width
    
    def refresh_cameras(self):
        """Refresh camera list"""
        logging.info("Refreshing camera list...")
        self.camera_list_widget.clear_cameras()
        self.camera_manager.enumerate_cameras()
        self.statusBar().showMessage("Refreshing cameras...")
    
    def _on_cameras_enumerated(self, camera_list: list):
        """Handle camera enumeration results"""
        self.camera_list_widget.clear_cameras()
        for cam in camera_list:
            self.camera_list_widget.add_camera(
                cam['index'],
                f"{cam['name']} - {cam['model']}",
                cam['serial'],
                cam['connected']
            )
        
        # Update status bar
        count = len(camera_list)
        connected = sum(1 for c in camera_list if c['connected'])
        self.statusBar().showMessage(
            f"Ready | {count} camera(s) detected | {connected} connected"
        )
    
    def _on_camera_connected(self, index: int, cam_params: dict):
        """Handle camera connection success"""
        # Update camera list color
        self.camera_list_widget.update_camera_status(index, True)
        
        # Update camera view name
        camera_name = cam_params.get('cameraName', f'Camera{index}')
        self.camera_grid_widget.set_camera_name(index, camera_name)
        
        # Auto-start streaming at display FPS
        self.camera_manager.start_streaming(index)
        logging.info(f"Auto-started streaming for camera {index} at display FPS")
        
        # Update connect button text
        self.connect_action.setText("Disconnect")
        
        # Update GPU assignments in recording panel (Phase 7)
        self.recording_panel.update_gpu_assignments(self.camera_manager.connected_cameras)
        
        # Update camera grid layout based on number of connected cameras
        self._update_camera_grid_layout()
        
        # Update status bar
        self.statusBar().showMessage(f"Camera {index} connected and streaming")
    
    def _on_camera_disconnected(self, index: int):
        """Handle camera disconnection"""
        # Update camera list color
        self.camera_list_widget.update_camera_status(index, False)
        
        # Update connect button text
        self.connect_action.setText("Connect")
        
        # Update GPU assignments in recording panel (Phase 7)
        self.recording_panel.update_gpu_assignments(self.camera_manager.connected_cameras)
        
        # Update camera grid layout based on number of connected cameras
        self._update_camera_grid_layout()
        
        # Update status bar
        self.statusBar().showMessage(f"Camera {index} disconnected")
    
    def _on_camera_error(self, error_msg: str):
        """Handle camera errors"""
        QMessageBox.warning(self, "Camera Error", error_msg)
    
    def _update_camera_grid_layout(self):
        """Update camera grid layout based on number of connected cameras"""
        num_connected = len(self.camera_manager.connected_cameras)
        
        # Determine required layout
        if num_connected <= 4:
            self.camera_grid_widget.set_camera_count(4)
            logging.info(f"Camera grid layout: 2x2 (for {num_connected} connected cameras)")
        elif num_connected <= 6:
            self.camera_grid_widget.set_camera_count(6)
            logging.info(f"Camera grid layout: 2x3 (for {num_connected} connected cameras)")
        else:
            # More than 6 cameras - use 2x3 layout and show warning
            self.camera_grid_widget.set_camera_count(6)
            logging.warning(f"More than 6 cameras connected ({num_connected}). Only 6 camera views available.")
            QMessageBox.warning(self, "Camera Limit", 
                              f"{num_connected} cameras connected, but only 6 camera views are available.\n"
                              "Additional cameras will not be displayed.")
        
        # Force layout to process events and update
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
        
        # Refresh all camera views to ensure they display correctly after layout change
        for idx in self.camera_manager.connected_cameras.keys():
            view = self.camera_grid_widget.get_camera_view(idx)
            if view:
                view.update()
                view.repaint()
        
        logging.info("Camera views refreshed after layout change")
    
    def closeEvent(self, event):
        """Handle window close event"""
        self.save_window_state()
        # Shutdown camera manager
        self.camera_manager.shutdown()
        event.accept()
    
    def _on_camera_selected(self, camera_index: int):
        """Handle camera selection in list"""
        self.selected_camera_index = camera_index
        
        # Enable connect button when camera is selected
        self.connect_action.setEnabled(True)
        
        # Update connect button text based on connection status
        if self.camera_manager.is_camera_connected(camera_index):
            self.connect_action.setText("Disconnect")
        else:
            self.connect_action.setText("Connect")
    
    def _on_connect_clicked(self):
        """Handle connect button click"""
        selected_index = self.camera_list_widget.get_selected_camera_index()
        if selected_index < 0:
            return
        
        # Check if camera is already connected
        if self.camera_manager.is_camera_connected(selected_index):
            # Disconnect
            self.camera_manager.disconnect_camera(selected_index)
        else:
            # Connect with current settings
            settings = self.camera_settings_panel.get_settings()
            self.camera_manager.connect_camera(selected_index, settings)
    
    def _on_camera_connect_requested(self, camera_index: int):
        """Handle camera connection request from Connect All button"""
        if not self.camera_manager.is_camera_connected(camera_index):
            # Connect with current settings
            settings = self.camera_settings_panel.get_settings()
            self.camera_manager.connect_camera(camera_index, settings)
            logging.info(f"Connect All: Connecting camera {camera_index}")
    
    def _on_streaming_started(self, index: int):
        """Handle streaming started"""
        # Update status bar
        self.statusBar().showMessage(f"Streaming from camera {index}")
    
    def _on_streaming_stopped(self, index: int):
        """Handle streaming stopped"""
        # Clear camera view
        view = self.camera_grid_widget.get_camera_view(index)
        if view:
            view.clear_frame()
            view.update_status("--", 0.0)
        
        # Update status bar
        self.statusBar().showMessage(f"Stopped streaming from camera {index}")
    
    def _on_frame_ready(self, index: int, image, fps: float):
        """Handle new frame from camera"""
        # Log first frame reception
        if not hasattr(self, '_first_frame_logged'):
            self._first_frame_logged = {}
        if index not in self._first_frame_logged:
            logging.info(f"Main window received first frame from camera {index}")
            self._first_frame_logged[index] = True
        
        # Get camera view for this index
        view = self.camera_grid_widget.get_camera_view(index)
        if view:
            # Update frame
            view.update_frame(image)
            
            # Update status
            cam_params = self.camera_manager.get_camera_params(index)
            if cam_params:
                resolution = f"{cam_params['frameWidth']}x{cam_params['frameHeight']}"
                view.update_status(resolution, fps)
        else:
            logging.warning(f"Camera view for index {index} not found")
    
    # Stream button removed - cameras auto-stream when connected
    
    def _on_start_recording_clicked(self):
        """Handle start recording button click"""
        # Get recording settings from panel
        settings = self.recording_panel.get_settings()

        # Start recording, passing the entire panel for last-minute value checks
        self.recording_controller.start_recording(settings, self.recording_panel)
    
    def _on_stop_recording_clicked(self):
        """Handle stop recording button click"""
        self.recording_controller.stop_recording()
    
    def _on_recording_started(self):
        """Handle recording started"""
        # Update UI state
        self.recording_panel.set_recording_state(True)
        
        # Disable connect action during recording
        self.connect_action.setEnabled(False)
        
        # Update status bar
        self.statusBar().showMessage("Recording in progress...")
    
    def _on_recording_stopped(self):
        """Handle recording stopped"""
        # Update UI state
        self.recording_panel.set_recording_state(False)
        
        # Re-enable connect action
        self.connect_action.setEnabled(True)
        
        # Restart streaming for all connected cameras at display FPS
        for idx in list(self.camera_manager.connected_cameras.keys()):
            if not self.camera_manager.is_streaming(idx):
                logging.info(f"Restarting streaming for camera {idx} at display FPS")
                self.camera_manager.start_streaming(idx)
        
        # Update status bar
        self.statusBar().showMessage("Recording stopped, streaming restored")

        # Enable DANNCE inference for the last recording
        if hasattr(self.recording_controller, 'recording_settings'):
            video_folder = self.recording_controller.recording_settings.get('video_folder', '')
            if video_folder:
                self.dannce_panel.set_video_folder(video_folder)
                self.dannce_panel.set_enabled_state(True)
    
    def _on_recording_progress(self, camera_index: int, frame_count: int):
        """Handle recording progress update (frame-based)"""
        # Check if this is an overall progress update (camera_index = -1)
        if camera_index == -1:
            # frame_count is the current frame count
            rec_info = self.recording_controller.get_recording_time_info()
            mode = rec_info['mode']
            current_frames = rec_info['current_frames']
            target_frames = rec_info['target_frames']
            fps = rec_info['fps']
            
            # Calculate time from frames
            current_time = current_frames / fps if fps > 0 else 0
            
            if mode == 'fixed':
                target_time = target_frames / fps if fps > 0 else 0
                # Format as HH:MM:SS / HH:MM:SS (frames / total_frames)
                current_time_str = self._format_time(int(current_time))
                target_time_str = self._format_time(int(target_time))
                
                status = self.recording_controller.get_recording_status()
                cameras_count = status.get('cameras', 0)
                self.statusBar().showMessage(
                    f"🔴 Recording: {current_time_str} / {target_time_str} "
                    f"({current_frames}/{target_frames} frames) | {cameras_count} cameras"
                )
            else:
                current_time_str = self._format_time(int(current_time))
                status = self.recording_controller.get_recording_status()
                cameras_count = status.get('cameras', 0)
                self.statusBar().showMessage(
                    f"🔴 Recording: {current_time_str} ({current_frames} frames) | {cameras_count} cameras"
                )
        # Per-camera frame count updates are not shown on status bar (only overall progress is displayed)
    
    def _format_time(self, seconds: int) -> str:
        """Format seconds as HH:MM:SS"""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _on_validation_failed(self, error_msg: str):
        """Handle validation failure (Phase 8: Enhanced validation dialog)"""
        # Get detailed errors from recording controller
        is_valid, errors = self.recording_controller.validate_cameras()
        
        # Show enhanced validation dialog
        if errors:
            dialog = ValidationDialog("Recording Validation Failed", errors, self)
            dialog.exec()
        else:
            # Fallback to simple message box
            QMessageBox.critical(self, "Recording Validation Failed", error_msg)
    
    def _on_warmup_progress(self, seconds_remaining: int):
        """Handle warmup progress"""
        # Update recording panel button to show warmup state
        self.recording_panel.set_warmup_state(seconds_remaining)
        
        if seconds_remaining > 0:
            self.statusBar().showMessage(f"Camera warmup: {seconds_remaining} seconds remaining...")
        else:
            self.statusBar().showMessage("Warmup complete, starting recording...")
    
    def _on_stopping_recording(self):
        """Handle stopping/flushing state"""
        self.recording_panel.set_stopping_state()
        self.statusBar().showMessage("Stopping recording, flushing buffers...")
    
    def _on_recording_display_frame(self, camera_index: int, qimage):
        """Handle frame for display during recording"""
        # Convert Bayer to RGB if needed (in GUI thread, non-blocking)
        from PyQt6.QtGui import QImage
        import cv2
        import numpy as np
        
        # Check if image is grayscale (raw Bayer format)
        if qimage.format() == QImage.Format.Format_Grayscale8:
            # Convert Bayer to BGR for display
            ptr = qimage.bits()
            ptr.setsize(qimage.sizeInBytes())
            bayer_array = np.frombuffer(ptr, np.uint8).reshape((qimage.height(), qimage.width()))
            
            # Determine Bayer pattern from camera parameters
            # Default to RG if not specified (fixes red/blue color swap)
            cam_params = self.camera_manager.get_camera_params(camera_index)
            pixel_format = cam_params.get('pixelFormatInput', 'bayer_rggb8') if cam_params else 'bayer_rggb8'
            
            # Select appropriate Bayer conversion based on pixel format
            if 'rg' in pixel_format.lower():
                # BayerRG pattern: RGRG... / GBGB...
                bayer_code = cv2.COLOR_BayerRG2BGR
            elif 'bg' in pixel_format.lower():
                # BayerBG pattern: BGBG... / GRGR...
                bayer_code = cv2.COLOR_BayerBG2BGR
            elif 'gr' in pixel_format.lower():
                # BayerGR pattern: GRGR... / BGBG...
                bayer_code = cv2.COLOR_BayerGR2BGR
            elif 'gb' in pixel_format.lower():
                # BayerGB pattern: GBGB... / RGRG...
                bayer_code = cv2.COLOR_BayerGB2BGR
            else:
                # Default to RG (most common, fixes color swap issue)
                bayer_code = cv2.COLOR_BayerRG2BGR
                logging.warning(f"Unknown Bayer pattern '{pixel_format}', defaulting to RG")
            
            # Convert Bayer to BGR
            bgr_frame = cv2.cvtColor(bayer_array, bayer_code)
            
            # Convert BGR to RGB for Qt
            rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
            
            # Create RGB QImage
            height, width, channels = rgb_frame.shape
            bytes_per_line = channels * width
            rgb_frame = np.ascontiguousarray(rgb_frame)
            display_image = QImage(rgb_frame.data, width, height, bytes_per_line, QImage.Format.Format_RGB888)
            display_image = display_image.copy()  # Make a copy to ensure data persists
            
            self.camera_grid_widget.update_camera_frame(camera_index, display_image)
        else:
            # Already RGB, use as-is
            self.camera_grid_widget.update_camera_frame(camera_index, qimage)
    
    def _on_arduino_connected(self, port: str):
        """Handle Arduino connection"""
        self.statusBar().showMessage(f"Arduino connected on {port}")
    
    def _on_arduino_disconnected(self):
        """Handle Arduino disconnection"""
        self.statusBar().showMessage("Arduino disconnected")
    
    def _on_arduino_trigger_started(self, frequency: int):
        """Handle Arduino trigger started"""
        self.statusBar().showMessage(f"Arduino trigger started: {frequency} Hz")
    
    def _on_arduino_trigger_stopped(self):
        """Handle Arduino trigger stopped"""
        self.statusBar().showMessage("Arduino trigger stopped")
    
    def _on_arduino_ports_enumerated(self, ports: list):
        """Handle Arduino ports enumeration"""
        # Update recording panel with available ports
        self.recording_panel.update_serial_ports(ports)
    
    def _on_load_config_clicked(self):
        """Handle load configuration action"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Configuration",
            "",
            "JSON Config (*.json);;All Files (*)"
        )
        
        if file_path:
            self.config_manager.load_preset(file_path)
    
    def _on_save_config_clicked(self):
        """Handle save configuration action"""
        # Gather current settings from GUI
        config_data = self._gather_current_config()
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Configuration",
            "",
            "JSON Config (*.json);;All Files (*)"
        )
        
        if file_path:
            # Add .json extension if not present
            if not file_path.endswith('.json'):
                file_path += '.json'
            
            self.config_manager.save_preset(file_path, config_data)
    
    def _gather_current_config(self) -> dict:
        """Gather current configuration from GUI"""
        # Get camera settings (for all connected cameras)
        camera_settings = []
        for idx, cam_params in self.camera_manager.connected_cameras.items():
            cam_config = {
                'index': idx,
                'camera_name': cam_params.get('cameraName', f'Camera{idx+1}'),
                'pfs_file': cam_params.get('cameraSettings', ''),
                'frame_width': cam_params.get('frameWidth', 1920),
                'frame_height': cam_params.get('frameHeight', 1200),
                'display_fps': cam_params.get('displayFrameRate', 10.0),
                'recording_fps': cam_params.get('frameRate', 60.0),
                'gpu_id': cam_params.get('gpuID', -1),
            }
            camera_settings.append(cam_config)
        
        # Get recording settings
        recording_settings = self.recording_panel.get_settings()
        
        # Get Arduino settings
        arduino_status = self.arduino_controller.get_status()
        arduino_settings = {
            'enabled': recording_settings.get('arduino_enabled', False),
            'port': recording_settings.get('serial_port', ''),
            'baud_rate': recording_settings.get('baud_rate', 9600),
            'pin': recording_settings.get('trigger_pin', 2),
        }
        
        return {
            'cameras': camera_settings,
            'recording': recording_settings,
            'arduino': arduino_settings
        }
    
    def _on_config_loaded(self, config: dict):
        """Handle configuration loaded"""
        # Apply configuration to GUI
        self._apply_config_to_gui(config)
        self.statusBar().showMessage("Configuration loaded successfully")
    
    def _on_config_saved(self, file_path: str):
        """Handle configuration saved"""
        self.statusBar().showMessage(f"Configuration saved to {file_path}")
    
    def _apply_config_to_gui(self, config: dict):
        """Apply configuration to GUI elements"""
        try:
            # Validate config first
            is_valid, error_msg = self.config_manager.validate_config(config)
            if not is_valid:
                QMessageBox.warning(self, "Invalid Configuration", 
                                  f"Configuration validation failed:\n{error_msg}")
                return
            
            # Apply camera settings (stored for when cameras connect)
            # Note: Camera settings will be applied when cameras are connected
            cameras = config.get('cameras', [])
            logging.info(f"Loaded configuration for {len(cameras)} cameras")
            
            # Apply recording settings to panel
            recording = config.get('recording', {})
            # Note: Would need to add set_settings() method to RecordingPanel
            # For now, just log
            logging.info(f"Recording settings loaded: {recording}")
            
            # Apply Arduino settings
            arduino = config.get('arduino', {})
            logging.info(f"Arduino settings loaded: {arduino}")
            
            QMessageBox.information(self, "Configuration Loaded",
                                  f"Configuration loaded for {len(cameras)} camera(s).\n\n"
                                  "Camera settings will be applied when cameras are connected.")
            
        except Exception as e:
            error_msg = f"Failed to apply configuration: {e}"
            logging.error(error_msg)
            QMessageBox.critical(self, "Configuration Error", error_msg)

    
    def _on_about_clicked(self):
        """Handle About menu click (Phase 9)"""
        dialog = AboutDialog(self)
        dialog.exec()
    
    def _on_camera_view_right_clicked(self, index: int):
        """Handle right-click on camera view to show fullscreen menu"""
        from PyQt6.QtWidgets import QMenu
        from PyQt6.QtGui import QAction
        
        # Create context menu
        menu = QMenu(self)
        
        # Check if currently in fullscreen mode
        if self.camera_grid_widget.is_fullscreen():
            # Show "Exit Full Screen" option
            exit_fullscreen_action = QAction("Exit Full Screen", self)
            exit_fullscreen_action.triggered.connect(self._exit_fullscreen)
            menu.addAction(exit_fullscreen_action)
        else:
            # Show "Enter Full Screen" option
            enter_fullscreen_action = QAction("Enter Full Screen", self)
            enter_fullscreen_action.triggered.connect(lambda: self._enter_fullscreen(index))
            menu.addAction(enter_fullscreen_action)
        
        # Show menu at cursor position
        menu.exec(self.cursor().pos())
    
    def _enter_fullscreen(self, index: int):
        """Enter fullscreen mode for specified camera"""
        logging.info(f"Entering fullscreen mode for camera {index}")
        self.camera_grid_widget.enter_fullscreen(index)
        self.statusBar().showMessage(f"Fullscreen: Camera {index + 1}")
    
    def _exit_fullscreen(self):
        """Exit fullscreen mode"""
        logging.info("Exiting fullscreen mode")
        self.camera_grid_widget.exit_fullscreen()
        self.statusBar().showMessage("Exited fullscreen mode")
    
    def _on_sync_validation_completed(self, results: dict):
        """Handle synchronization validation results"""
        if not results.get('success', False):
            # Validation failed or was skipped
            error_msg = results.get('error', 'Unknown error')
            logging.warning(f"Sync validation failed: {error_msg}")
            # Don't show error dialog if it's just a missing file issue
            # (this is expected for manual stop before frames are written)
            if 'not found' not in error_msg.lower():
                QMessageBox.warning(self, "Synchronization Validation", 
                                  f"Unable to validate camera synchronization:\n{error_msg}")
            return
        
        # Format and display results
        camera_dirs = results.get('camera_dirs', [])
        reference_cam = results.get('reference_camera', '')
        min_frames = results.get('min_frames', 0)
        statistics = results.get('statistics', {})
        unit = results.get('unit', 'μs')
        n_cameras = results.get('n_cameras', 0)
        
        # Build message
        message = f"<h3>Camera Synchronization Validation</h3>"
        message += f"<p><b>Cameras analyzed:</b> {n_cameras}</p>"
        message += f"<p><b>Reference camera:</b> {reference_cam}</p>"
        message += f"<p><b>Frames analyzed:</b> {min_frames}</p>"
        message += f"<p><b>Time unit:</b> {unit}</p>"
        message += "<hr>"
        message += "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse;'>"
        message += "<tr style='background-color: #f0f0f0;'>"
        message += "<th>Camera</th><th>Mean Δt</th><th>Std Dev</th><th>Max |Δt|</th><th>Min Δt</th><th>Max Δt</th>"
        message += "</tr>"
        
        for cam, stats in statistics.items():
            message += f"<tr>"
            message += f"<td><b>{cam}</b></td>"
            message += f"<td>{stats['mean_diff']:.2f}</td>"
            message += f"<td>{stats['std_diff']:.2f}</td>"
            message += f"<td>{stats['max_abs_diff']:.2f}</td>"
            message += f"<td>{stats['min_diff']:.2f}</td>"
            message += f"<td>{stats['max_diff']:.2f}</td>"
            message += f"</tr>"
        
        message += "</table>"
        message += f"<p><i>All values in {unit}</i></p>"
        
        # Show in message box
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Synchronization Validation Results")
        msg_box.setTextFormat(Qt.TextFormat.RichText)
        msg_box.setText(message)
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.exec()
        
        logging.info(f"Sync validation completed: {n_cameras} cameras, {min_frames} frames analyzed")

    # ---- DANNCE Inference Handlers ----

    def _on_run_com_clicked(self):
        """Handle Run COM Predict button"""
        settings = self.dannce_panel.get_settings()
        self.dannce_controller.start_com_predict(settings)

    def _on_run_dannce_clicked(self):
        """Handle Run DANNCE Predict button"""
        settings = self.dannce_panel.get_settings()
        self.dannce_controller.start_dannce_predict(settings)

    def _on_run_both_clicked(self):
        """Handle Run Both button"""
        settings = self.dannce_panel.get_settings()
        self.dannce_controller.start_both(settings)

    def _on_cancel_inference_clicked(self):
        """Handle DANNCE cancel button"""
        self.dannce_controller.cancel_inference()

    def _on_dannce_started(self):
        """Handle DANNCE inference started"""
        self.dannce_panel.set_inference_state(True)
        self.statusBar().showMessage("DANNCE inference running...")

    def _on_dannce_progress(self, current: int, total: int, message: str):
        """Handle DANNCE inference progress"""
        self.dannce_panel.update_progress(current, total, message)
        self.statusBar().showMessage(f"DANNCE: {message} ({current}/{total})")

    def _on_dannce_completed(self, results: dict):
        """Handle DANNCE inference completed"""
        self.dannce_panel.set_inference_state(False)
        self.dannce_panel.update_progress(100, 100, "Complete")
        self.statusBar().showMessage("DANNCE inference complete")

        # Show results visualization
        self._show_dannce_results(results)

    def _on_dannce_cancelled(self):
        """Handle DANNCE inference cancelled"""
        self.dannce_panel.set_inference_state(False)
        self.statusBar().showMessage("DANNCE inference cancelled")

    def _show_dannce_results(self, results: dict):
        """Show DANNCE results visualization in center area"""
        # Add video_folder from recording settings if not in results
        if 'video_folder' not in results and hasattr(self.recording_controller, 'recording_settings'):
            results['video_folder'] = self.recording_controller.recording_settings.get('video_folder', '')

        if self.dannce_results_widget is None:
            self.dannce_results_widget = DannceResultsWidget()
            self.dannce_results_widget.closed.connect(self._close_dannce_results)

        self.dannce_results_widget.load_results(results)

        # Hide camera grid, show results in center area
        self.camera_grid_widget.hide()
        center_layout = self.center_widget.layout()
        center_layout.addWidget(self.dannce_results_widget)
        self.dannce_results_widget.show()

    def _close_dannce_results(self):
        """Close DANNCE results and restore camera grid"""
        if self.dannce_results_widget:
            self.dannce_results_widget.hide()
            self.center_widget.layout().removeWidget(self.dannce_results_widget)
        self.camera_grid_widget.show()
        self.statusBar().showMessage("Ready")

    def _on_preview_dannce_results(self):
        """Open standalone DANNCE results preview via file dialog"""
        if self.dannce_results_widget is None:
            self.dannce_results_widget = DannceResultsWidget()
            self.dannce_results_widget.closed.connect(self._close_dannce_results)

        loaded = self.dannce_results_widget.load_from_file()
        if loaded:
            self.camera_grid_widget.hide()
            center_layout = self.center_widget.layout()
            center_layout.addWidget(self.dannce_results_widget)
            self.dannce_results_widget.show()
            self.statusBar().showMessage("Previewing DANNCE results")
