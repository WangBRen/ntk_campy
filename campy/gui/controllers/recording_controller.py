"""
Recording Controller
Orchestrates multi-camera synchronized recording with hardware trigger
"""

from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from PyQt6.QtWidgets import QMessageBox
from campy.gui.controllers.video_writer import VideoWriter
from campy.gui.controllers.camera_controller import CameraController
from campy.gui.utils.disk_monitor import DiskMonitor
import logging
import time
import os
import sys
import hashlib
import numpy as np
from typing import Tuple
from functools import partial


class RecordingController(QObject):
    """Manages multi-camera synchronized recording"""
    
    # Signals
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    recording_progress = pyqtSignal(int, int)  # camera_index, frame_count
    validation_failed = pyqtSignal(str)  # error message
    error_occurred = pyqtSignal(str)
    warmup_progress = pyqtSignal(int)  # seconds remaining
    frame_for_display = pyqtSignal(int, object)  # camera_index, QImage for display
    stopping_recording = pyqtSignal()  # Signal when stopping/flushing begins
    sync_validation_completed = pyqtSignal(dict)  # Synchronization validation results
    
    def __init__(self, camera_manager, arduino_controller=None):
        super().__init__()
        self.camera_manager = camera_manager
        self.arduino_controller = arduino_controller
        
        # Recording state
        self.is_recording = False
        self.video_writers = {}  # {camera_index: VideoWriter}
        self.recording_controllers = {}  # {camera_index: CameraController}
        
        # Warmup timer
        self.warmup_timer = None
        self.warmup_remaining = 0
        
        # Frame count tracking for duration
        self.target_frame_count = None  # Target frames per camera
        self.camera_frame_counts = {}  # {camera_index: frame_count}
        self.recording_start_time = None
        
        # Display frame throttling
        self.last_display_frame = {}  # {camera_index: frame_number}
        self.display_frame_counter = {}  # {camera_index: counter}
        
        # Progress update timer
        self.progress_timer = None
        
        # Recording settings
        self.recording_settings = {}
    
    def _compute_file_hash(self, filepath: str) -> str:
        """
        Compute MD5 hash of a file for content comparison
        Returns empty string if file doesn't exist or can't be read
        """
        if not filepath or not os.path.exists(filepath):
            return ""
        
        try:
            md5_hash = hashlib.md5()
            with open(filepath, 'rb') as f:
                # Read in chunks for memory efficiency with large files
                for chunk in iter(lambda: f.read(4096), b""):
                    md5_hash.update(chunk)
            return md5_hash.hexdigest()
        except Exception as e:
            logging.error(f"Error computing hash for {filepath}: {e}")
            return ""
    
    def validate_cameras(self) -> Tuple[bool, list]:
        """
        Validate that all connected cameras have matching settings
        Returns: (is_valid, list_of_errors)
        """
        errors = []
        connected_cameras = self.camera_manager.connected_cameras
        
        # Check 1: Cameras connected
        if len(connected_cameras) == 0:
            errors.append("No cameras connected. Please connect at least one camera.")
            return False, errors
        
        # Check 2: Output folder exists
        video_folder = self.recording_settings.get('video_folder', '')
        if not video_folder:
            errors.append("Output directory not specified")
        elif not os.path.isdir(video_folder):
            errors.append(f"Output directory does not exist: {video_folder}")
        
        # Check 3: Disk space (Phase 8)
        if video_folder and os.path.isdir(video_folder):
            # Get first camera params for estimation
            first_params = list(connected_cameras.values())[0]
            resolution = (
                first_params.get('frameWidth', 1920),
                first_params.get('frameHeight', 1200)
            )
            frame_rate = first_params.get('frameRate', 60.0)
            duration = self.recording_settings.get('duration_seconds', 60)
            codec = self.recording_settings.get('codec', 'h264')
            quality = self.recording_settings.get('quality', 20)
            
            is_sufficient, space_msg = DiskMonitor.check_recording_space(
                video_folder,
                len(connected_cameras),
                frame_rate,
                duration,
                resolution,
                codec,
                quality
            )
            
            if not is_sufficient:
                errors.append(f"Disk space issue: {space_msg}")
        
        # Check 4: Camera settings consistency
        if len(connected_cameras) > 1:
            # Get settings from first camera
            first_idx = list(connected_cameras.keys())[0]
            first_params = connected_cameras[first_idx]
            
            reference_settings = {
                'frameWidth': first_params.get('frameWidth'),
                'frameHeight': first_params.get('frameHeight'),
                'frameRate': first_params.get('frameRate'),
                'cameraSettings': first_params.get('cameraSettings'),
                'cameraSettingsHash': self._compute_file_hash(first_params.get('cameraSettings'))
            }
            
            # Compare with all other cameras
            for idx, cam_params in connected_cameras.items():
                if idx == first_idx:
                    continue
                
                # Check frame dimensions
                if cam_params.get('frameWidth') != reference_settings['frameWidth']:
                    errors.append(
                        f"Camera {idx}: Frame width {cam_params.get('frameWidth')} != "
                        f"reference {reference_settings['frameWidth']}"
                    )
                
                if cam_params.get('frameHeight') != reference_settings['frameHeight']:
                    errors.append(
                        f"Camera {idx}: Frame height {cam_params.get('frameHeight')} != "
                        f"reference {reference_settings['frameHeight']}"
                    )
                
                # Check frame rate
                if cam_params.get('frameRate') != reference_settings['frameRate']:
                    errors.append(
                        f"Camera {idx}: Frame rate {cam_params.get('frameRate')} != "
                        f"reference {reference_settings['frameRate']}"
                    )
                
                # Check .pfs file content
                cam_settings_hash = self._compute_file_hash(cam_params.get('cameraSettings'))
                if cam_settings_hash != reference_settings['cameraSettingsHash']:
                    errors.append(
                        f"Camera {idx}: Settings file content differs from reference camera"
                    )
        
        return (len(errors) == 0, errors)
    
    def start_recording(self, recording_settings: dict):
        """
        Start multi-camera synchronized recording
        
        Steps:
        1. Validate all cameras
        2. Stop any streaming
        3. Switch to hardware trigger mode
        4. Start 5-second warmup
        5. Start Arduino trigger (if enabled)
        6. Start recording on all cameras
        """
        try:
            self.recording_settings = recording_settings
            
            # Step 1: Validate cameras (Phase 8: Returns list of errors)
            is_valid, errors = self.validate_cameras()
            if not is_valid:
                # Emit first error as message (for backward compatibility)
                # The signal handler can access the full list if needed
                error_summary = f"{len(errors)} validation issue(s) found"
                self.validation_failed.emit(error_summary)
                # Log all errors
                for error in errors:
                    logging.warning(f"Validation error: {error}")
                return False
            
            # Step 2: Stop all streaming
            for idx in list(self.camera_manager.camera_controllers.keys()):
                logging.info(f"Stopping streaming on camera {idx} for recording")
                self.camera_manager.stop_streaming(idx)
            
            # Step 3: Configure trigger mode based on Arduino enable status
            arduino_enabled = self.recording_settings.get('arduino_enabled', False)
            recording_fps = self.recording_settings.get('trigger_frequency', 60)
            
            if arduino_enabled:
                logging.info("Switching cameras to hardware trigger mode (Arduino enabled)")
                for idx, cam_params in self.camera_manager.connected_cameras.items():
                    camera = cam_params['camera_instance']
                    self._configure_hardware_trigger(camera)
            else:
                logging.info(f"Using free-running mode at {recording_fps} FPS (Arduino disabled)")
                for idx, cam_params in self.camera_manager.connected_cameras.items():
                    camera = cam_params['camera_instance']
                    # Set to free-running mode with frame rate control
                    camera.TriggerMode.SetValue('Off')
                    camera.AcquisitionFrameRateEnable.SetValue(True)
                    camera.AcquisitionFrameRate.SetValue(recording_fps)
                    logging.info(f"Camera {idx}: TriggerMode=Off, FPS={recording_fps}")
            
            # Step 4: Start warmup sequence
            self._start_warmup()
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to start recording: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def _configure_hardware_trigger(self, camera):
        """Configure camera for hardware trigger on Line1, FrameStart"""
        try:
            # CRITICAL: Disable camera's internal frame rate limiter for hardware trigger
            # Camera must accept external triggers at their actual frequency
            camera.AcquisitionFrameRateEnable.SetValue(False)
            
            # Set trigger mode to On
            camera.TriggerMode.SetValue('On')
            
            # Set trigger source to Line1
            camera.TriggerSource.SetValue('Line1')
            
            # Set trigger activation to RisingEdge
            camera.TriggerActivation.SetValue('RisingEdge')
            
            # Set trigger selector to FrameStart
            camera.TriggerSelector.SetValue('FrameStart')
            
            logging.info("Configured camera for hardware trigger: Line1, FrameStart, RisingEdge, FrameRate disabled")
            
        except Exception as e:
            logging.error(f"Failed to configure hardware trigger: {e}")
            raise
    
    
    def _start_warmup(self):
        """Start 5-second camera warmup sequence"""
        self.warmup_remaining = 5
        self.warmup_timer = QTimer()
        self.warmup_timer.timeout.connect(self._warmup_tick)
        self.warmup_timer.start(1000)  # 1 second intervals
        logging.info("Starting 5-second camera warmup")
        self.warmup_progress.emit(self.warmup_remaining)
    
    def _warmup_tick(self):
        """Handle warmup timer tick"""
        self.warmup_remaining -= 1
        self.warmup_progress.emit(self.warmup_remaining)
        
        if self.warmup_remaining <= 0:
            self.warmup_timer.stop()
            self.warmup_timer = None
            self._warmup_complete()
    
    def _warmup_complete(self):
        """Warmup complete, start actual recording"""
        try:
            logging.info("Warmup complete, starting recording")
            
            # Start trigger based on mode
            arduino_enabled = self.recording_settings.get('arduino_enabled', False)
            if arduino_enabled and self.arduino_controller:
                # Hardware trigger mode
                if self.arduino_controller.is_connected:
                    trigger_freq = self.recording_settings.get('trigger_frequency', 60)
                    trigger_pin = self.recording_settings.get('trigger_pin', 2)
                    
                    logging.info(f"Starting Arduino hardware trigger: {trigger_freq} Hz on pin {trigger_pin}")
                    self.arduino_controller.start_trigger(trigger_freq, trigger_pin)
                else:
                    logging.warning("Arduino enabled but not connected")
            else:
                # Software trigger mode - triggers will be sent by camera controllers
                logging.info("Using software trigger mode - cameras will trigger at recording FPS")
            
            # Calculate target frame count for fixed duration mode (BEFORE creating writers)
            if self.recording_settings.get('duration_mode') == 'fixed':
                duration_seconds = self.recording_settings.get('duration_seconds', 60)
                fps = self.recording_settings.get('trigger_frequency', 60)
                self.target_frame_count = int(duration_seconds * fps)
                logging.info(f"Fixed duration: {duration_seconds}s at {fps} FPS = {self.target_frame_count} frames per camera")
            else:
                self.target_frame_count = None
                logging.info("Manual recording mode - recording until stopped")
            
            # Create video writers for all connected cameras
            for idx, cam_params in self.camera_manager.connected_cameras.items():
                # Build recording params
                rec_params = self._build_recording_params(idx, cam_params)
                
                logging.info(f"Creating writer for camera {idx}: output={rec_params.get('videoFolder')}/{rec_params.get('cameraName')}")
                
                # Create video writer with target frame count
                writer = VideoWriter(idx, rec_params, target_frame_count=self.target_frame_count)
                writer.frames_written.connect(
                    lambda count, i=idx: self.recording_progress.emit(i, count)
                )
                writer.error_occurred.connect(self.error_occurred.emit)
                
                # Start writer
                if writer.start_recording():
                    self.video_writers[idx] = writer
                    # Flush any stale frames from queue before recording
                    writer.flush_queue()
                    logging.info(f"Writer {idx} started successfully and queue flushed")
                else:
                    raise Exception(f"Failed to start writer for camera {idx}")
            
            # Initialize display frame counters
            self.last_display_frame = {}
            self.display_frame_counter = {}
            for idx in self.camera_manager.connected_cameras.keys():
                self.display_frame_counter[idx] = 0
                self.last_display_frame[idx] = 0
            
            # Create recording controllers (frame grabbers)
            arduino_enabled = self.recording_settings.get('arduino_enabled', False)
            for idx, cam_params in self.camera_manager.connected_cameras.items():
                camera = cam_params['camera_instance']
                
                # Create controller for recording with direct VideoWriter connection
                # CRITICAL: Pass VideoWriter directly to avoid signal/slot threading issues
                # CRITICAL: software_trigger must be False for hardware trigger mode
                # When software_trigger=True, CameraController will execute TriggerSoftware
                writer = self.video_writers[idx]
                controller = CameraController(idx, camera, cam_params, software_trigger=False, video_writer=writer)
                controller.is_recording = True  # Set recording mode (keep Bayer raw for performance)
                logging.info(f"Created controller for camera {idx}, hardware_trigger={'enabled' if arduino_enabled else 'disabled (free-running)'}, direct writer connection")
                
                # Connect frame signal for display only (frames are written directly to video_writer)
                controller.frame_ready.connect(
                    partial(self._on_recording_display_frame_only, idx)
                )
                controller.error_occurred.connect(self.error_occurred.emit)
                
                # Start grabbing (will receive hardware triggers)
                from campy.cameras import basler
                basler.StartGrabbing(camera)
                
                # Start the recording thread
                controller.running = True
                controller.start()
                
                self.recording_controllers[idx] = controller
            
            self.is_recording = True
            self.recording_start_time = time.time()
            
            # Initialize frame count tracking
            self.camera_frame_counts = {}
            for idx in self.video_writers.keys():
                self.camera_frame_counts[idx] = 0
            
            # Start progress update timer
            self._start_progress_timer()
            
            self.recording_started.emit()
            logging.info(f"Recording started on {len(self.video_writers)} cameras")
            
        except Exception as e:
            error_msg = f"Failed to start recording after warmup: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            self._cleanup_recording()
    
    def _on_recording_display_frame_only(self, camera_idx: int, cam_idx_from_signal: int, image, fps=None):
        """Handle frame for display only during recording (frames are written directly by CameraController)"""
        try:
            # Emit for display
            self.frame_for_display.emit(camera_idx, image)
            
            # Update frame count tracking (frame count is now from video_writer)
            # Note: VideoWriter now handles auto-stop when reaching target frame count
            if camera_idx in self.video_writers:
                writer = self.video_writers[camera_idx]
                current_count = writer.frame_count
                self.camera_frame_counts[camera_idx] = current_count
            
        except Exception as e:
            logging.error(f"Error processing display frame from camera {camera_idx}: {e}")
    
    def _build_recording_params(self, camera_index: int, cam_params: dict) -> dict:
        """Build parameters for video writer"""
        rec_params = cam_params.copy()
        
        # Override with recording settings from UI
        rec_params['videoFolder'] = self.recording_settings.get('video_folder', './videos')
        rec_params['videoFilename'] = self.recording_settings.get('video_filename', f'video_{camera_index}.mp4')
        rec_params['cameraName'] = f"Camera{camera_index + 1}"  # Use Camera1, Camera2, Camera3, Camera4 as subdirectory names
        rec_params['codec'] = self.recording_settings.get('codec', 'h264')
        rec_params['quality'] = self.recording_settings.get('quality', 20)
        rec_params['preset'] = self.recording_settings.get('preset', 'None')
        
        # Extract GPU settings from gpu_assignments
        gpu_assignments = self.recording_settings.get('gpu_assignments', {})
        if camera_index in gpu_assignments:
            gpu_info = gpu_assignments[camera_index]
            rec_params['gpuID'] = gpu_info.get('gpu_id', -1)
            rec_params['gpuMake'] = gpu_info.get('gpu_type', 'cpu')
            logging.info(f"Camera {camera_index}: Using GPU {rec_params['gpuID']} ({rec_params['gpuMake']})")
        else:
            rec_params['gpuID'] = -1
            rec_params['gpuMake'] = 'cpu'
            logging.info(f"Camera {camera_index}: Using CPU encoding (no GPU assigned)")
        
        rec_params['pixelFormatOutput'] = self.recording_settings.get('pixel_format_output', 'yuv420p')
        rec_params['pixelFormatInput'] = self.recording_settings.get('pixel_format_input', 'bayer_bggr8')
        rec_params['ffmpegLogLevel'] = self.recording_settings.get('ffmpeg_log_level', 'warning')
        
        return rec_params
    
    def _start_progress_timer(self):
        """Start timer for progress updates (UI only, not for stopping)"""
        # Create timer that fires every 0.5 seconds to update progress display
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self._progress_tick)
        self.progress_timer.start(500)  # 500ms intervals for smooth progress
    
    def _progress_tick(self):
        """Handle progress timer tick - updates UI with frame counts"""
        if not self.is_recording:
            return
        
        # Get current progress
        if len(self.camera_frame_counts) > 0:
            # Use first camera's frame count for progress display
            first_cam_idx = list(self.camera_frame_counts.keys())[0]
            current_frames = self.camera_frame_counts.get(first_cam_idx, 0)
            
            # Emit progress update with frame count
            self.recording_progress.emit(-1, current_frames)  # -1 indicates overall progress
    
    def get_recording_time_info(self) -> dict:
        """Get current recording info for progress display (frame-based)"""
        if not self.is_recording:
            return {'current_frames': 0, 'target_frames': 0, 'mode': 'manual', 'fps': 60}
        
        # Get current frame count (use first camera)
        current_frames = 0
        if len(self.camera_frame_counts) > 0:
            first_cam_idx = list(self.camera_frame_counts.keys())[0]
            current_frames = self.camera_frame_counts.get(first_cam_idx, 0)
        
        mode = self.recording_settings.get('duration_mode', 'manual')
        fps = self.recording_settings.get('trigger_frequency', 60)
        
        return {
            'current_frames': current_frames,
            'target_frames': self.target_frame_count or 0,
            'mode': mode,
            'fps': fps
        }
    
    def stop_recording(self):
        """Stop multi-camera recording"""
        try:
            if not self.is_recording:
                return
            
            logging.info("Stopping recording")
            
            # Emit stopping signal for UI update
            self.stopping_recording.emit()
            
            # Stop progress timer if active
            if self.progress_timer:
                self.progress_timer.stop()
                self.progress_timer = None
            
            # Stop Arduino trigger first
            if self.recording_settings.get('arduino_enabled', False) and self.arduino_controller:
                if self.arduino_controller.is_triggering:
                    logging.info("Stopping Arduino trigger")
                    self.arduino_controller.stop_trigger()
            
            # Stop all recording controllers
            for idx, controller in self.recording_controllers.items():
                logging.info(f"Stopping recording controller for camera {idx}")
                controller.stop_streaming()
            
            # Stop all video writers (they will flush queues)
            for idx, writer in self.video_writers.items():
                logging.info(f"Stopping video writer for camera {idx}")
                writer.stop_recording()
            
            # Wait for writers to finish
            for writer in self.video_writers.values():
                writer.wait(10000)  # 10 second timeout
            
            # Cleanup
            self._cleanup_recording()
            
            # Switch cameras back to software trigger mode
            for idx, cam_params in self.camera_manager.connected_cameras.items():
                camera = cam_params['camera_instance']
                try:
                    camera.TriggerMode.SetValue('Off')
                    logging.info(f"Camera {idx} switched back to software trigger")
                except Exception as e:
                    logging.error(f"Error switching camera {idx} back to software trigger: {e}")
            
            self.is_recording = False
            self.recording_stopped.emit()
            logging.info("Recording stopped successfully")
            
            # Run synchronization validation after recording completes
            self._run_sync_validation()
            
        except Exception as e:
            error_msg = f"Error stopping recording: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
    
    def _cleanup_recording(self):
        """Clean up recording resources"""
        self.recording_controllers.clear()
        self.video_writers.clear()
        
        if self.warmup_timer:
            self.warmup_timer.stop()
            self.warmup_timer = None
    
    def get_recording_status(self) -> dict:
        """Get current recording status"""
        if not self.is_recording:
            return {'recording': False}
        
        status = {
            'recording': True,
            'cameras': len(self.video_writers),
            'queue_sizes': {}
        }
        
        for idx, writer in self.video_writers.items():
            status['queue_sizes'][idx] = writer.get_queue_size()
        
        return status
    
    def _run_sync_validation(self):
        """Run synchronization validation after recording completes"""
        try:
            # Get the video folder path
            video_folder = self.recording_settings.get('video_folder', '')
            if not video_folder or not os.path.isdir(video_folder):
                logging.warning("Cannot run sync validation: video folder not found")
                return
            
            # Check if we have multiple cameras
            if len(self.camera_manager.connected_cameras) < 2:
                logging.info("Sync validation skipped: less than 2 cameras")
                return
            
            # Import the validation function
            # Add utils directory to path if not already there
            utils_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'utils')
            if utils_dir not in sys.path:
                sys.path.insert(0, utils_dir)
            
            from cal_frametime_dif import calculate_sync_statistics
            
            # Run validation with milliseconds unit
            logging.info(f"Running synchronization validation on {video_folder}")
            result = calculate_sync_statistics(video_folder, reference=None, time_unit='ms')
            
            # Emit results
            self.sync_validation_completed.emit(result)
            
        except Exception as e:
            error_msg = f"Error during sync validation: {e}"
            logging.error(error_msg)
            # Don't emit error to avoid disrupting the recording workflow
            # Just log it

