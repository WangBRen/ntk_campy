"""
DANNCE Results Visualization Widget
Displays 3D skeleton from DANNCE save_data_*.mat output,
with video frame overlay playback.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QSlider, QSizePolicy, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QImage, QPixmap
import numpy as np
import os
import glob as globmod
import logging

# Matplotlib embedding
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


# Mouse-22 skeleton (DANNCE default for mouse)
MOUSE22_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3),        # Spine: SpineF → SpineM → SpineL → Tail1
    (3, 4), (4, 5),                 # Tail: Tail1 → Tail2 → Tail3
    (0, 6), (0, 7),                 # Shoulders: SpineF → ShoulderL/R
    (6, 8), (8, 10),               # Left arm: ShoulderL → ElbowL → WristL
    (7, 9), (9, 11),               # Right arm: ShoulderR → ElbowR → WristR
    (2, 12), (2, 13),              # Hips: SpineL → HipL/R
    (12, 14), (14, 16),            # Left leg: HipL → KneeL → AnkleL
    (13, 15), (15, 17),            # Right leg: HipR → KneeR → AnkleR
    (0, 18),                        # Nose
    (18, 19), (18, 20),            # Ears: Nose → EarL/R
    (10, 21),                       # Left hand detail (if available)
]


class DannceResultsWidget(QWidget):
    """Widget for visualizing DANNCE 3D pose estimation results"""

    closed = pyqtSignal()
    frame_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)

        # Data
        self.keypoints_3d = None  # (num_frames, num_joints, 3)
        self.sample_ids = None    # frame indices from DANNCE
        self.skeleton_connections = MOUSE22_CONNECTIONS
        self.camera_names = []
        self.video_paths = []
        self.num_frames = 0
        self.num_joints = 0
        self.current_frame = 0

        # Video capture cache
        self._video_captures = {}
        self._frame_cache = {}
        self._cache_max_size = 30

        # Playback
        self._playing = False
        self._play_timer = QTimer()
        self._play_timer.timeout.connect(self._on_play_tick)
        self._play_fps = 30

        self._init_ui()

    def _init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Top toolbar with Open File button
        toolbar = QHBoxLayout()
        open_file_btn = QPushButton("Open File...")
        open_file_btn.setToolTip("Load DANNCE results from a .mat file")
        open_file_btn.clicked.connect(self.load_from_file)
        toolbar.addWidget(open_file_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tab_widget, stretch=1)

        # 3D Skeleton tab
        self._create_3d_tab()

        # Playback controls
        controls = self._create_playback_controls()
        layout.addWidget(controls)

        # Close button
        close_btn = QPushButton("Close Results")
        close_btn.setMinimumHeight(40)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #7f8c8d;
                color: white;
                font-size: 13px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #95a5a6;
            }
        """)
        close_btn.clicked.connect(self._on_close)
        layout.addWidget(close_btn)

    def _create_3d_tab(self):
        """Create the 3D skeleton visualization tab"""
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)

        self.figure_3d = Figure(figsize=(6, 5), dpi=100)
        self.canvas_3d = FigureCanvas(self.figure_3d)
        self.canvas_3d.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.ax_3d = self.figure_3d.add_subplot(111, projection='3d')
        self.ax_3d.set_xlabel('X')
        self.ax_3d.set_ylabel('Y')
        self.ax_3d.set_zlabel('Z')
        self.ax_3d.set_title('3D Skeleton')

        tab_layout.addWidget(self.canvas_3d)
        self.tab_widget.addTab(tab, "3D Skeleton")

    def _create_2d_tab(self, camera_name: str) -> QLabel:
        """Create a 2D video overlay tab for a specific camera"""
        tab = QWidget()
        tab_layout = QVBoxLayout(tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)

        image_label = QLabel()
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        image_label.setScaledContents(False)
        image_label.setStyleSheet("background-color: black;")

        tab_layout.addWidget(image_label)
        self.tab_widget.addTab(tab, f"Video - {camera_name}")

        return image_label

    def _create_playback_controls(self) -> QWidget:
        """Create playback control bar"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(5, 5, 5, 5)

        self.prev_btn = QPushButton("<<")
        self.prev_btn.setFixedWidth(40)
        self.prev_btn.clicked.connect(self._on_prev_frame)
        layout.addWidget(self.prev_btn)

        self.play_btn = QPushButton("Play")
        self.play_btn.setFixedWidth(60)
        self.play_btn.clicked.connect(self._on_play_pause)
        layout.addWidget(self.play_btn)

        self.next_btn = QPushButton(">>")
        self.next_btn.setFixedWidth(40)
        self.next_btn.clicked.connect(self._on_next_frame)
        layout.addWidget(self.next_btn)

        self.frame_slider = QSlider(Qt.Orientation.Horizontal)
        self.frame_slider.setRange(0, 0)
        self.frame_slider.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self.frame_slider, stretch=1)

        self.frame_label = QLabel("Frame: 0 / 0")
        self.frame_label.setMinimumWidth(120)
        layout.addWidget(self.frame_label)

        return widget

    def load_from_file(self) -> bool:
        """
        Open a file dialog to select a .mat file and optional video folder.
        Returns True if data was loaded successfully.
        """
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Select DANNCE Results File",
            ".", "MAT Files (*.mat);;All Files (*)"
        )
        if not filepath:
            return False

        video_folder = QFileDialog.getExistingDirectory(
            self, "Select Video Folder (optional, cancel to skip)", "."
        )

        return self._load_and_display(filepath, video_folder or '')

    def load_results(self, results: dict):
        """
        Load DANNCE inference results.

        Args:
            results: dict from DannceController with keys like:
                'dannce_output': path to save_data_*.mat
                'dannce_predict_dir': DANNCE predict results directory
                'video_folder': CamPy recording folder
                'workdir': DANNCE working directory
        """
        # Find the DANNCE output .mat file
        dannce_output = results.get('dannce_output', '')
        if not dannce_output or not os.path.isfile(dannce_output):
            # Try to find in predict dir
            predict_dir = results.get('dannce_predict_dir', '')
            if os.path.isdir(predict_dir):
                mat_files = globmod.glob(os.path.join(predict_dir, "save_data_*.mat"))
                if mat_files:
                    dannce_output = sorted(mat_files)[-1]  # Latest

        if not dannce_output or not os.path.isfile(dannce_output):
            logging.error("No DANNCE output file found")
            QMessageBox.warning(self, "No Results",
                                "Could not find DANNCE output file (save_data_*.mat)")
            return

        video_folder = results.get('video_folder', '')
        self._load_and_display(dannce_output, video_folder)

    def _load_and_display(self, mat_path: str, video_folder: str) -> bool:
        """Shared logic: load .mat file, set up video tabs, configure slider."""
        self._load_dannce_mat(mat_path)

        if self.keypoints_3d is None:
            return False

        self._setup_video_tabs(video_folder)

        self.frame_slider.setRange(0, max(0, self.num_frames - 1))
        self.frame_slider.setValue(0)
        self.current_frame = 0
        self._update_display(0)
        return True

    def _load_dannce_mat(self, mat_path: str):
        """Load DANNCE save_data .mat file"""
        try:
            from scipy.io import loadmat
            data = loadmat(mat_path, squeeze_me=True)

            # DANNCE save_data format:
            # 'pred' - predicted 3D coordinates, shape (num_frames, num_joints*3) or (num_frames, num_joints, 3)
            # 'sampleID' - frame indices
            if 'pred' in data:
                pred = data['pred']
                if pred.ndim == 2:
                    # Reshape from (N, J*3) to (N, J, 3)
                    num_frames = pred.shape[0]
                    num_coords = pred.shape[1]
                    num_joints = num_coords // 3
                    self.keypoints_3d = pred.reshape(num_frames, num_joints, 3)
                elif pred.ndim == 3:
                    self.keypoints_3d = pred
                else:
                    logging.error(f"Unexpected pred shape: {pred.shape}")
                    return

                self.num_frames = self.keypoints_3d.shape[0]
                self.num_joints = self.keypoints_3d.shape[1]

                # Adjust skeleton connections to available joints
                self.skeleton_connections = [
                    (a, b) for a, b in MOUSE22_CONNECTIONS
                    if a < self.num_joints and b < self.num_joints
                ]

                logging.info(f"Loaded DANNCE output: {self.keypoints_3d.shape} "
                             f"({self.num_frames} frames, {self.num_joints} joints)")

            if 'sampleID' in data:
                self.sample_ids = data['sampleID']

        except ImportError:
            logging.error("scipy is required to load DANNCE .mat files. "
                          "Install with: pip install scipy")
            QMessageBox.warning(self, "Missing Dependency",
                                "scipy is required to load DANNCE results.\n"
                                "Install with: pip install scipy")
        except Exception as e:
            logging.error(f"Error loading DANNCE output: {e}")
            QMessageBox.warning(self, "Load Error",
                                f"Failed to load DANNCE output:\n{e}")

    def _setup_video_tabs(self, video_folder: str):
        """Set up video overlay tabs from recording folder"""
        self._release_video_captures()
        self._2d_labels = []
        self.video_paths = []

        # Remove old video tabs (keep tab 0 = 3D)
        while self.tab_widget.count() > 1:
            self.tab_widget.removeTab(1)

        if not video_folder or not os.path.isdir(video_folder):
            return

        # Find Camera directories
        camera_dirs = sorted([
            d for d in os.listdir(video_folder)
            if os.path.isdir(os.path.join(video_folder, d)) and d.startswith("Camera")
        ])

        for cam_dir in camera_dirs:
            cam_path = os.path.join(video_folder, cam_dir)
            video_files = globmod.glob(os.path.join(cam_path, "*.mp4"))

            if video_files:
                self.video_paths.append(video_files[0])
            else:
                self.video_paths.append(None)

            label = self._create_2d_tab(cam_dir)
            self._2d_labels.append(label)

    def _update_display(self, frame_idx: int):
        """Update all views for the given frame"""
        if frame_idx < 0 or frame_idx >= self.num_frames:
            return

        self.current_frame = frame_idx
        self.frame_label.setText(f"Frame: {frame_idx + 1} / {self.num_frames}")

        # Update 3D view
        self._update_3d_view(frame_idx)

        # Update active video tab only
        current_tab = self.tab_widget.currentIndex()
        if current_tab > 0:
            cam_idx = current_tab - 1
            self._update_video_tab(cam_idx, frame_idx)

        self.frame_changed.emit(frame_idx)

    def _update_3d_view(self, frame_idx: int):
        """Render 3D skeleton for the given frame"""
        if self.keypoints_3d is None:
            return

        self.ax_3d.cla()
        joints = self.keypoints_3d[frame_idx]  # (num_joints, 3)

        # Filter out NaN joints
        valid = ~np.any(np.isnan(joints), axis=1)

        # Plot joints
        if np.any(valid):
            self.ax_3d.scatter(
                joints[valid, 0], joints[valid, 2], joints[valid, 1],
                c='#e74c3c', s=30, alpha=0.8
            )

        # Draw bones
        for a, b in self.skeleton_connections:
            if a < len(joints) and b < len(joints) and valid[a] and valid[b]:
                self.ax_3d.plot(
                    [joints[a, 0], joints[b, 0]],
                    [joints[a, 2], joints[b, 2]],
                    [joints[a, 1], joints[b, 1]],
                    c='#2980b9', linewidth=2, alpha=0.7
                )

        # Set axis limits from valid joints
        valid_joints = joints[valid]
        if len(valid_joints) > 0:
            margin = 20  # mm margin
            for setter, dim in [(self.ax_3d.set_xlim, 0),
                                (self.ax_3d.set_ylim, 2),
                                (self.ax_3d.set_zlim, 1)]:
                lo = valid_joints[:, dim].min() - margin
                hi = valid_joints[:, dim].max() + margin
                setter([lo, hi])

        self.ax_3d.set_xlabel('X (mm)')
        self.ax_3d.set_ylabel('Z (mm)')
        self.ax_3d.set_zlabel('Y (mm)')
        self.ax_3d.set_title(f'3D Skeleton - Frame {frame_idx + 1}')

        self.canvas_3d.draw_idle()

    def _update_video_tab(self, camera_idx: int, frame_idx: int):
        """Show video frame for the given camera and frame"""
        if camera_idx >= len(self._2d_labels):
            return

        label = self._2d_labels[camera_idx]
        frame = self._get_video_frame(camera_idx, frame_idx)

        if frame is None:
            label.setText(f"No video for frame {frame_idx}")
            return

        # Convert to QImage and display
        import cv2
        if len(frame.shape) == 2:
            h, w = frame.shape
            qimage = QImage(frame.data, w, h, w, QImage.Format.Format_Grayscale8)
        else:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame_rgb.shape
            qimage = QImage(frame_rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)

        pixmap = QPixmap.fromImage(qimage)
        label_size = label.size()
        scaled = pixmap.scaled(
            label_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation
        )
        label.setPixmap(scaled)

    def _get_video_frame(self, camera_idx: int, frame_idx: int) -> np.ndarray:
        """Get a video frame, using cache when possible"""
        import cv2

        cache_key = (camera_idx, frame_idx)
        if cache_key in self._frame_cache:
            return self._frame_cache[cache_key].copy()

        if camera_idx not in self._video_captures:
            if camera_idx >= len(self.video_paths) or self.video_paths[camera_idx] is None:
                return None
            cap = cv2.VideoCapture(self.video_paths[camera_idx])
            if not cap.isOpened():
                return None
            self._video_captures[camera_idx] = cap

        cap = self._video_captures[camera_idx]
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()

        if not ret:
            return None

        # Cache
        if len(self._frame_cache) >= self._cache_max_size:
            oldest_key = next(iter(self._frame_cache))
            del self._frame_cache[oldest_key]

        self._frame_cache[cache_key] = frame.copy()
        return frame

    def _release_video_captures(self):
        """Release all video captures"""
        for cap in self._video_captures.values():
            try:
                cap.release()
            except Exception:
                pass
        self._video_captures.clear()
        self._frame_cache.clear()
        self.video_paths = []

    # ---- Playback controls ----

    def _on_tab_changed(self, index: int):
        """Update display when switching tabs"""
        self._update_display(self.current_frame)

    def _on_slider_changed(self, value: int):
        if not self._playing:
            self._update_display(value)

    def _on_prev_frame(self):
        if self.current_frame > 0:
            self.frame_slider.setValue(self.current_frame - 1)

    def _on_next_frame(self):
        if self.current_frame < self.num_frames - 1:
            self.frame_slider.setValue(self.current_frame + 1)

    def _on_play_pause(self):
        if self._playing:
            self._playing = False
            self._play_timer.stop()
            self.play_btn.setText("Play")
        else:
            self._playing = True
            self._play_timer.start(int(1000 / self._play_fps))
            self.play_btn.setText("Pause")

    def _on_play_tick(self):
        next_frame = self.current_frame + 1
        if next_frame >= self.num_frames:
            next_frame = 0
        self.frame_slider.setValue(next_frame)
        self._update_display(next_frame)

    def _on_close(self):
        self._playing = False
        self._play_timer.stop()
        self._release_video_captures()
        self.closed.emit()

    def closeEvent(self, event):
        self._playing = False
        self._play_timer.stop()
        self._release_video_captures()
        super().closeEvent(event)
