"""
DANNCE Pose Estimation Panel
Right sidebar panel for DANNCE 3D pose inference configuration and control.

Workflow: com-predict → dannce-predict (two-step CLI pipeline)
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout, QLineEdit,
    QPushButton, QHBoxLayout, QLabel, QComboBox, QSpinBox,
    QProgressBar, QScrollArea, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
import logging


class DanncePanel(QWidget):
    """Panel for DANNCE 3D pose estimation inference settings and controls"""

    # Signals
    run_com_requested = pyqtSignal()
    run_dannce_requested = pyqtSignal()
    run_both_requested = pyqtSignal()
    cancel_inference_requested = pyqtSignal()
    preview_results_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # State
        self._can_run = False
        self._is_running = False

        self._init_ui()

    def _init_ui(self):
        """Initialize UI"""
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
        header = QLabel("DANNCE Pose Estimation")
        header.setStyleSheet("font-weight: bold; font-size: 14px; padding: 5px;")
        layout.addWidget(header)

        # Config files group
        layout.addWidget(self._create_config_group())

        # Runtime settings group
        layout.addWidget(self._create_runtime_group())

        # Input group (auto-populated)
        layout.addWidget(self._create_input_group())

        # Stretch
        layout.addStretch()

        # Control buttons and progress
        layout.addWidget(self._create_controls())

        scroll.setWidget(content)
        main_layout.addWidget(scroll)

    def _create_config_group(self) -> QGroupBox:
        """Create DANNCE config files group"""
        group = QGroupBox("DANNCE Configuration")
        layout = QFormLayout(group)

        # Working directory (where io.yaml lives)
        workdir_layout = QHBoxLayout()
        self.workdir_edit = QLineEdit()
        self.workdir_edit.setPlaceholderText("Directory containing io.yaml")
        self.workdir_btn = QPushButton("Browse...")
        self.workdir_btn.clicked.connect(self._browse_workdir)
        workdir_layout.addWidget(self.workdir_edit)
        workdir_layout.addWidget(self.workdir_btn)
        layout.addRow("Working Dir:", workdir_layout)

        # COM config file
        com_layout = QHBoxLayout()
        self.com_config_edit = QLineEdit()
        self.com_config_edit.setPlaceholderText("./configs/com_mouse_config.yaml")
        self.com_config_btn = QPushButton("Browse...")
        self.com_config_btn.clicked.connect(self._browse_com_config)
        com_layout.addWidget(self.com_config_edit)
        com_layout.addWidget(self.com_config_btn)
        layout.addRow("COM Config:", com_layout)

        # DANNCE config file
        dannce_layout = QHBoxLayout()
        self.dannce_config_edit = QLineEdit()
        self.dannce_config_edit.setPlaceholderText("./configs/dannce_mouse_config.yaml")
        self.dannce_config_btn = QPushButton("Browse...")
        self.dannce_config_btn.clicked.connect(self._browse_dannce_config)
        dannce_layout.addWidget(self.dannce_config_edit)
        dannce_layout.addWidget(self.dannce_config_btn)
        layout.addRow("DANNCE Config:", dannce_layout)

        return group

    def _create_runtime_group(self) -> QGroupBox:
        """Create runtime settings group"""
        group = QGroupBox("Runtime Settings")
        layout = QFormLayout(group)

        # GPU IDs (string, e.g. "0", "0,1", "1,2")
        self.gpu_ids_edit = QLineEdit()
        self.gpu_ids_edit.setText("0")
        self.gpu_ids_edit.setPlaceholderText("e.g. 0 or 0,1 or 1,2")
        self.gpu_ids_edit.setToolTip("GPU device IDs, comma-separated for multi-GPU")
        layout.addRow("GPU ID(s):", self.gpu_ids_edit)

        # Conda environment name
        self.conda_env_edit = QLineEdit()
        self.conda_env_edit.setText("dannce")
        self.conda_env_edit.setPlaceholderText("e.g. dannce")
        self.conda_env_edit.setToolTip("Conda environment with DANNCE installed (executed via conda run)")
        layout.addRow("Conda Env:", self.conda_env_edit)

        # Max samples override (0 = use config default)
        self.max_samples_spin = QSpinBox()
        self.max_samples_spin.setRange(0, 999999)
        self.max_samples_spin.setValue(0)
        self.max_samples_spin.setSpecialValueText("Use config default")
        self.max_samples_spin.setKeyboardTracking(True)
        self.max_samples_spin.setToolTip("Override max_num_samples (0 = use value from config)")
        layout.addRow("Max Samples:", self.max_samples_spin)

        return group

    def _create_input_group(self) -> QGroupBox:
        """Create input information group"""
        group = QGroupBox("Recording Input")
        layout = QFormLayout(group)

        # Video folder (editable, can be auto-populated or manually browsed)
        video_layout = QHBoxLayout()
        self.video_folder_edit = QLineEdit()
        self.video_folder_edit.setPlaceholderText("Auto-populated or browse manually")
        self.video_folder_edit.textChanged.connect(self._on_video_folder_changed)
        self.video_folder_btn = QPushButton("Browse...")
        self.video_folder_btn.clicked.connect(self._browse_video_folder)
        video_layout.addWidget(self.video_folder_edit)
        video_layout.addWidget(self.video_folder_btn)
        layout.addRow("Video Folder:", video_layout)

        # Camera count
        self.camera_count_label = QLabel("No recording available")
        self.camera_count_label.setStyleSheet("color: #95a5a6; font-style: italic;")
        layout.addRow("Cameras:", self.camera_count_label)

        return group

    def _create_controls(self) -> QWidget:
        """Create control buttons and progress bar"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 10, 0, 0)

        # Progress bar (hidden initially)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Idle")
        self.status_label.setStyleSheet("color: #95a5a6; font-style: italic; padding: 2px;")
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        # Shared button style for run buttons
        run_btn_style = """
            QPushButton {
                background-color: %s;
                color: white;
                font-size: 13px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: %s;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """

        # Run COM Predict button
        self.run_com_btn = QPushButton("Run COM Predict")
        self.run_com_btn.setMinimumHeight(40)
        self.run_com_btn.setStyleSheet(run_btn_style % ("#8e44ad", "#9b59b6"))
        self.run_com_btn.setEnabled(False)
        self.run_com_btn.clicked.connect(self._on_run_com_clicked)
        layout.addWidget(self.run_com_btn)

        # Run DANNCE Predict button
        self.run_dannce_btn = QPushButton("Run DANNCE Predict")
        self.run_dannce_btn.setMinimumHeight(40)
        self.run_dannce_btn.setStyleSheet(run_btn_style % ("#2980b9", "#3498db"))
        self.run_dannce_btn.setEnabled(False)
        self.run_dannce_btn.clicked.connect(self._on_run_dannce_clicked)
        layout.addWidget(self.run_dannce_btn)

        # Run Both button
        self.run_both_btn = QPushButton("Run Both (COM + DANNCE)")
        self.run_both_btn.setMinimumHeight(40)
        self.run_both_btn.setStyleSheet(run_btn_style % ("#d35400", "#e67e22"))
        self.run_both_btn.setEnabled(False)
        self.run_both_btn.clicked.connect(self._on_run_both_clicked)
        layout.addWidget(self.run_both_btn)

        # Cancel button (hidden initially)
        self.cancel_btn = QPushButton("CANCEL")
        self.cancel_btn.setMinimumHeight(50)
        self.cancel_btn.setStyleSheet("""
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
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        layout.addWidget(self.cancel_btn)

        # Preview results button (always enabled, independent of inference)
        self.preview_btn = QPushButton("Preview DANNCE Results")
        self.preview_btn.setMinimumHeight(40)
        self.preview_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 13px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        self.preview_btn.clicked.connect(self._on_preview_clicked)
        layout.addWidget(self.preview_btn)

        return widget

    # ---- Browse dialogs ----

    def _browse_workdir(self):
        """Browse for working directory (must contain io.yaml)"""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select DANNCE Working Directory (contains io.yaml)",
            self.workdir_edit.text() or ".",
            QFileDialog.Option.ShowDirsOnly
        )
        if directory:
            self.workdir_edit.setText(directory)

    def _browse_com_config(self):
        """Browse for COM config file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select COM Config",
            self.com_config_edit.text() or self.workdir_edit.text() or ".",
            "YAML Files (*.yaml *.yml);;All Files (*)"
        )
        if filepath:
            self.com_config_edit.setText(filepath)

    def _browse_dannce_config(self):
        """Browse for DANNCE config file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select DANNCE Config",
            self.dannce_config_edit.text() or self.workdir_edit.text() or ".",
            "YAML Files (*.yaml *.yml);;All Files (*)"
        )
        if filepath:
            self.dannce_config_edit.setText(filepath)

    def _browse_video_folder(self):
        """Browse for video recording folder"""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Video Recording Folder",
            self.video_folder_edit.text() or ".",
            QFileDialog.Option.ShowDirsOnly
        )
        if directory:
            self.video_folder_edit.setText(directory)

    def _on_video_folder_changed(self, text: str):
        """Handle video folder text change - update camera count and enable state"""
        import os
        text = text.strip()
        if text and os.path.isdir(text):
            camera_dirs = [d for d in os.listdir(text)
                           if os.path.isdir(os.path.join(text, d)) and d.startswith("Camera")]
            count = len(camera_dirs)
            if count > 0:
                self.camera_count_label.setText(f"{count} cameras detected")
                self.camera_count_label.setStyleSheet("color: #27ae60; font-weight: bold;")
                self.set_enabled_state(True)
            else:
                self.camera_count_label.setText("No Camera* subdirectories found")
                self.camera_count_label.setStyleSheet("color: #e67e22;")
                self.set_enabled_state(True)
        else:
            self.camera_count_label.setText("No recording available")
            self.camera_count_label.setStyleSheet("color: #95a5a6; font-style: italic;")
            if not self._can_run:
                self.run_com_btn.setEnabled(False)
                self.run_dannce_btn.setEnabled(False)
                self.run_both_btn.setEnabled(False)

    # ---- Button handlers ----

    def _on_run_com_clicked(self):
        self.run_com_requested.emit()

    def _on_run_dannce_clicked(self):
        self.run_dannce_requested.emit()

    def _on_run_both_clicked(self):
        self.run_both_requested.emit()

    def _on_cancel_clicked(self):
        self.cancel_inference_requested.emit()

    def _on_preview_clicked(self):
        self.preview_results_requested.emit()

    # ---- Public API ----

    def set_video_folder(self, path: str):
        """Set the video folder path (called after recording stops or manually)"""
        self.video_folder_edit.setText(path)

    def set_enabled_state(self, can_run: bool):
        """Enable or disable the Run buttons"""
        self._can_run = can_run
        enabled = can_run and not self._is_running
        self.run_com_btn.setEnabled(enabled)
        self.run_dannce_btn.setEnabled(enabled)
        self.run_both_btn.setEnabled(enabled)

    def set_inference_state(self, running: bool):
        """Update UI for inference running/stopped state"""
        self._is_running = running
        self.run_com_btn.setVisible(not running)
        self.run_dannce_btn.setVisible(not running)
        self.run_both_btn.setVisible(not running)
        self.cancel_btn.setVisible(running)
        self.progress_bar.setVisible(running)
        self.status_label.setVisible(running)

        if not running:
            enabled = self._can_run
            self.run_com_btn.setEnabled(enabled)
            self.run_dannce_btn.setEnabled(enabled)
            self.run_both_btn.setEnabled(enabled)
            self.progress_bar.setValue(0)
            self.status_label.setText("Idle")

    def update_progress(self, current: int, total: int, message: str):
        """Update progress bar and status label"""
        if total > 0:
            percent = int(current * 100 / total)
            self.progress_bar.setValue(percent)
        self.status_label.setText(message)
        self.status_label.setVisible(True)

    def get_settings(self) -> dict:
        """Get current DANNCE inference settings"""
        return {
            'workdir': self.workdir_edit.text(),
            'com_config': self.com_config_edit.text(),
            'dannce_config': self.dannce_config_edit.text(),
            'gpu_ids': self.gpu_ids_edit.text().strip(),
            'max_num_samples': self.max_samples_spin.value(),
            'video_folder': self.video_folder_edit.text(),
            'conda_env': self.conda_env_edit.text().strip() or 'dannce',
        }
