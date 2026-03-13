"""
Recording Panel
Right sidebar panel for recording configuration and control
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout, QLineEdit,
    QPushButton, QHBoxLayout, QLabel, QComboBox, QSlider,
    QRadioButton, QSpinBox, QCheckBox, QTableWidget, QScrollArea,
    QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from campy.gui.utils.gpu_detector import GPUDetector
import logging


class RecordingPanel(QWidget):
    """Panel for recording settings and controls"""
    
    # Signals
    start_recording_requested = pyqtSignal()
    stop_recording_requested = pyqtSignal()
    settings_changed = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # GPU detector
        self.gpu_detector = GPUDetector()
        self.available_gpus = []
        self.gpu_combos = {}  # {camera_index: QComboBox}
        
        self._init_ui()
    
    def _init_ui(self):
        """Initialize UI"""
        # Main layout with scroll area
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Content widget
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(10)
        
        # Header
        header = QLabel("Recording Settings")
        header.setStyleSheet("font-weight: bold; font-size: 14px; padding: 5px;")
        layout.addWidget(header)
        
        # Output configuration group
        layout.addWidget(self._create_output_group())
        
        # Compression settings group
        layout.addWidget(self._create_compression_group())
        
        # GPU assignment group (placeholder for Phase 7)
        layout.addWidget(self._create_gpu_group())
        
        # Arduino trigger group (placeholder for Phase 5)
        layout.addWidget(self._create_arduino_group())
        
        # Add stretch
        layout.addStretch()
        
        # Recording control buttons
        layout.addWidget(self._create_recording_controls())
        
        # Set content widget
        scroll.setWidget(content)
        main_layout.addWidget(scroll)
    
    def _create_output_group(self) -> QGroupBox:
        """Create output configuration group"""
        group = QGroupBox("Output Configuration")
        layout = QFormLayout(group)
        
        # Video output directory
        dir_layout = QHBoxLayout()
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText("/path/to/videos")
        self.output_dir_btn = QPushButton("Browse...")
        self.output_dir_btn.clicked.connect(self._browse_output_directory)
        dir_layout.addWidget(self.output_dir_edit)
        dir_layout.addWidget(self.output_dir_btn)
        layout.addRow("Output Directory:", dir_layout)
        
        # Video filename
        self.filename_edit = QLineEdit()
        self.filename_edit.setText("0.mp4")
        layout.addRow("Video Filename:", self.filename_edit)
        
        # Recording FPS
        self.recording_fps_spin = QSpinBox()
        self.recording_fps_spin.setRange(1, 200)
        self.recording_fps_spin.setValue(60)
        self.recording_fps_spin.setSuffix(" fps")
        self.recording_fps_spin.setKeyboardTracking(True)  # Enable numpad input
        layout.addRow("Recording FPS:", self.recording_fps_spin)

        # Preview during recording
        self.preview_during_recording_check = QCheckBox("Enable preview during recording")
        self.preview_during_recording_check.setChecked(False)
        layout.addRow(self.preview_during_recording_check)

        self.preview_fps_spin = QSpinBox()
        self.preview_fps_spin.setRange(1, 30)
        self.preview_fps_spin.setValue(2)
        self.preview_fps_spin.setSuffix(" fps")
        self.preview_fps_spin.setKeyboardTracking(True)
        self.preview_fps_spin.setEnabled(False)
        layout.addRow("Recording Preview FPS:", self.preview_fps_spin)

        self.preview_during_recording_check.toggled.connect(self.preview_fps_spin.setEnabled)
        
        # Recording duration mode
        self.duration_fixed_radio = QRadioButton("Fixed Duration:")
        self.duration_manual_radio = QRadioButton("Manual Control")
        self.duration_fixed_radio.setChecked(True)
        
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 36000)
        self.duration_spin.setValue(60)
        self.duration_spin.setSuffix(" seconds")
        self.duration_spin.setKeyboardTracking(True)  # Enable numpad input
        
        layout.addRow(self.duration_fixed_radio, self.duration_spin)
        layout.addRow(self.duration_manual_radio, None)
        
        return group
    
    def _create_compression_group(self) -> QGroupBox:
        """Create compression settings group"""
        group = QGroupBox("Compression Settings")
        layout = QFormLayout(group)
        
        # Codec
        self.codec_combo = QComboBox()
        self.codec_combo.addItems(["h264", "h265"])
        layout.addRow("Codec:", self.codec_combo)
        
        # Quality slider
        quality_layout = QHBoxLayout()
        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(0, 51)
        self.quality_slider.setValue(20)
        self.quality_label = QLabel("20")
        self.quality_slider.valueChanged.connect(
            lambda v: self.quality_label.setText(str(v))
        )
        quality_layout.addWidget(self.quality_slider)
        quality_layout.addWidget(self.quality_label)
        layout.addRow("Quality (0=best):", quality_layout)
        
        # Pixel format input
        self.pix_fmt_in_combo = QComboBox()
        self.pix_fmt_in_combo.addItems(["bayer_bggr8", "rgb24", "gray"])
        layout.addRow("Pixel Format In:", self.pix_fmt_in_combo)
        
        # Pixel format output
        self.pix_fmt_out_combo = QComboBox()
        self.pix_fmt_out_combo.addItems(["yuv420p", "rgb0", "bgr0"])
        layout.addRow("Pixel Format Out:", self.pix_fmt_out_combo)
        
        return group
    
    def _create_gpu_group(self) -> QGroupBox:
        """Create GPU assignment group with dynamic detection"""
        self.gpu_group = QGroupBox("GPU Assignment")
        self.gpu_layout = QFormLayout(self.gpu_group)
        
        # Detect available GPUs
        try:
            self.available_gpus = self.gpu_detector.detect_gpus()
            logging.info(f"Detected {len(self.available_gpus)} GPU options")
        except Exception as e:
            logging.error(f"Failed to detect GPUs: {e}")
            self.available_gpus = [{
                'id': -1,
                'name': 'CPU (No GPU)',
                'type': 'cpu',
                'memory': None,
                'encoder': 'libx264/libx265'
            }]
        
        # Show placeholder initially
        self.gpu_placeholder = QLabel("No cameras connected")
        self.gpu_placeholder.setStyleSheet("color: #95a5a6; font-style: italic;")
        self.gpu_layout.addRow(self.gpu_placeholder)
        
        return self.gpu_group
    
    def _create_arduino_group(self) -> QGroupBox:
        """Create Arduino trigger group (Phase 5 will implement)"""
        group = QGroupBox("Arduino Trigger")
        layout = QFormLayout(group)
        
        # Enable checkbox
        self.arduino_enable_check = QCheckBox("Enable Arduino Trigger")
        layout.addRow(self.arduino_enable_check)
        
        # Serial port (disabled for now)
        self.serial_port_combo = QComboBox()
        self.serial_port_combo.setEnabled(False)
        layout.addRow("Serial Port:", self.serial_port_combo)
        
        # Baud rate
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "115200"])
        self.baud_combo.setEnabled(False)
        layout.addRow("Baud Rate:", self.baud_combo)
        
        # Trigger pin
        self.trigger_pin_spin = QSpinBox()
        self.trigger_pin_spin.setRange(2, 13)
        self.trigger_pin_spin.setValue(2)
        self.trigger_pin_spin.setEnabled(False)
        layout.addRow("Trigger Pin:", self.trigger_pin_spin)
        
        # Connect enable checkbox to controls
        self.arduino_enable_check.toggled.connect(self.serial_port_combo.setEnabled)
        self.arduino_enable_check.toggled.connect(self.baud_combo.setEnabled)
        self.arduino_enable_check.toggled.connect(self.trigger_pin_spin.setEnabled)
        
        return group
    
    def _create_recording_controls(self) -> QWidget:
        """Create recording control buttons"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 10, 0, 0)
        
        # Start recording button
        self.start_btn = QPushButton("START RECORDING")
        self.start_btn.setMinimumHeight(50)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.start_btn.clicked.connect(self._on_start_clicked)
        layout.addWidget(self.start_btn)
        
        # Stop recording button (hidden initially)
        self.stop_btn = QPushButton("STOP RECORDING")
        self.stop_btn.setMinimumHeight(50)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.stop_btn.clicked.connect(self._on_stop_clicked)
        self.stop_btn.setVisible(False)
        layout.addWidget(self.stop_btn)
        
        return widget
    
    def _browse_output_directory(self):
        """Open directory browser for output directory"""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Output Directory",
            self.output_dir_edit.text() or "./videos",
            QFileDialog.Option.ShowDirsOnly
        )
        if directory:
            self.output_dir_edit.setText(directory)
    
    def _on_start_clicked(self):
        """Handle start recording button click"""
        self.start_recording_requested.emit()
    
    def _on_stop_clicked(self):
        """Handle stop recording button click"""
        self.stop_recording_requested.emit()
    
    def set_recording_state(self, recording: bool):
        """Update UI for recording state"""
        self.start_btn.setVisible(not recording)
        self.stop_btn.setVisible(recording)
        
        # Reset button style when recording stops
        if not recording:
            self._reset_start_button_style()
    
    def set_warmup_state(self, seconds_remaining: int):
        """Update button to show warmup progress"""
        if seconds_remaining > 0:
            # Show warmup state with yellow background and countdown
            self.start_btn.setText(f"WARMING UP... {seconds_remaining}s")
            self.start_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f39c12;
                    color: white;
                    font-size: 14px;
                    font-weight: bold;
                    border-radius: 5px;
                }
                QPushButton:disabled {
                    background-color: #95a5a6;
                }
            """)
            self.start_btn.setEnabled(False)
        else:
            # Warmup complete, switch to recording state
            self._set_recording_active_style()
    
    def set_stopping_state(self):
        """Update button to show stopping/flushing state"""
        self.stop_btn.setText("FLUSHING BUFFER...")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
        """)
        self.stop_btn.setEnabled(False)
    
    def _set_recording_active_style(self):
        """Set button style for active recording"""
        self.start_btn.setVisible(False)
        self.stop_btn.setVisible(True)
        self.stop_btn.setText("STOP RECORDING")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.stop_btn.setEnabled(True)
    
    def _reset_start_button_style(self):
        """Reset start button to original style"""
        self.start_btn.setText("START RECORDING")
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.start_btn.setEnabled(True)
        self.stop_btn.setVisible(False)
    
    def update_serial_ports(self, ports: list):
        """Update serial port dropdown with available ports"""
        current = self.serial_port_combo.currentText()
        self.serial_port_combo.clear()
        
        for port_info in ports:
            port = port_info.get('port', '')
            description = port_info.get('description', '')
            display_text = f"{port} - {description}" if description else port
            self.serial_port_combo.addItem(display_text, port)
        
        # Try to restore previous selection
        index = self.serial_port_combo.findText(current)
        if index >= 0:
            self.serial_port_combo.setCurrentIndex(index)
    
    def update_gpu_assignments(self, connected_cameras: dict):
        """
        Update GPU assignment dropdowns based on connected cameras
        Args:
            connected_cameras: dict of {camera_index: camera_params}
        """
        # Clear existing GPU combo boxes
        for i in reversed(range(self.gpu_layout.count())):
            widget = self.gpu_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        self.gpu_combos.clear()
        
        if len(connected_cameras) == 0:
            # Show placeholder
            self.gpu_placeholder = QLabel("No cameras connected")
            self.gpu_placeholder.setStyleSheet("color: #95a5a6; font-style: italic;")
            self.gpu_layout.addRow(self.gpu_placeholder)
        else:
            # Create dropdown for each camera
            for idx in sorted(connected_cameras.keys()):
                # Always use "Camera {idx}" format for clarity
                cam_label = f"Camera {idx}:"
                
                gpu_combo = QComboBox()
                
                # Populate with available GPUs
                for gpu in self.available_gpus:
                    display_name = f"[{gpu['type'].upper()}] {gpu['name']}"
                    gpu_combo.addItem(display_name, userData=gpu)
                
                # Set default to first GPU (not CPU)
                # If GPUs are available, use GPU 0; otherwise use CPU
                if len(self.available_gpus) > 1:
                    # Assume first entry is CPU (-1), second is GPU 0
                    gpu_combo.setCurrentIndex(1)
                else:
                    # Only CPU available
                    gpu_combo.setCurrentIndex(0)
                
                # Store reference
                self.gpu_combos[idx] = gpu_combo
                
                # Add to layout
                self.gpu_layout.addRow(cam_label, gpu_combo)
            
            logging.info(f"Updated GPU assignments for {len(connected_cameras)} cameras")
    
    def get_gpu_assignments(self) -> dict:
        """Get current GPU assignments for all cameras"""
        assignments = {}
        
        for cam_idx, combo in self.gpu_combos.items():
            gpu_info = combo.currentData()
            if gpu_info:
                assignments[cam_idx] = {
                    'gpu_id': gpu_info['id'],
                    'gpu_type': gpu_info['type'],
                    'gpu_name': gpu_info['name']
                }
        
        return assignments
    
    def get_settings(self) -> dict:
        """Get current recording settings"""
        # Extract port from combo text (format: "port - description")
        serial_port_text = self.serial_port_combo.currentText()
        serial_port = serial_port_text.split(' - ')[0] if ' - ' in serial_port_text else serial_port_text
        
        return {
            'video_folder': self.output_dir_edit.text(),
            'video_filename': self.filename_edit.text(),
            'trigger_frequency': self.recording_fps_spin.value(),  # <-- 添加这一行
            'duration_mode': 'fixed' if self.duration_fixed_radio.isChecked() else 'manual',
            'duration_seconds': self.duration_spin.value(),
            'codec': self.codec_combo.currentText(),
            'quality': self.quality_slider.value(),
            'pixel_format_input': self.pix_fmt_in_combo.currentText(),
            'pixel_format_output': self.pix_fmt_out_combo.currentText(),
            'gpu_assignments': self.get_gpu_assignments(),  # Phase 7: Include GPU assignments
            'display_during_recording': self.preview_during_recording_check.isChecked(),
            'recording_preview_fps': self.preview_fps_spin.value(),
            'arduino_enabled': self.arduino_enable_check.isChecked(),
            'serial_port': serial_port,
            'baud_rate': int(self.baud_combo.currentText()) if self.baud_combo.currentText() else 9600,
            'trigger_pin': self.trigger_pin_spin.value()
        }
