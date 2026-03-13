"""
Camera Controller
Per-camera control with QThread for frame grabbing
"""

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage
import numpy as np
import time
import logging
import threading
from typing import Tuple


class CameraController(QThread):
    """Thread for controlling individual camera frame grabbing"""
    
    # Signals
    frame_ready = pyqtSignal(int, QImage, float)  # camera_index, image, fps
    error_occurred = pyqtSignal(str)
    
    def __init__(self, camera_index: int, camera_instance, cam_params: dict, software_trigger: bool = False, video_writer=None, barrier=None, all_cameras_ready_event=None):
        super().__init__()
        self.camera_index = camera_index
        self.camera = camera_instance
        self.cam_params = cam_params
        self.software_trigger = software_trigger
        self.video_writer = video_writer
        self.barrier = barrier
        self.all_cameras_ready_event = all_cameras_ready_event
        
        # Thread control
        self.running = False
        self._lock = threading.Lock()
        
        # Recording mode flag (True = recording, False = streaming)
        self.is_recording = False
        
        # FPS calculation
        self.frame_count = 0  # Backward compat: used for per-second FPS counting only
        self.total_frames = 0
        self.start_time = None
        self.last_fps_time = None
        self.fps = 0.0
        self.display_frame_counter = 0  # For throttling display during recording
        self.first_frame_logged = False
        self.pixel_info_logged = False
        self.display_interval = None  # Computed once during recording
    
    def start_streaming(self):
        """Start streaming in software trigger mode"""
        try:
            # Configure for software trigger
            self.camera.TriggerMode.SetValue('Off')
            self.camera.AcquisitionFrameRateEnable.SetValue(True)
            self.camera.AcquisitionFrameRate.SetValue(
                self.cam_params.get('displayFrameRate', 10.0)
            )
            
            # Start grabbing
            from campy.cameras import basler
            success = basler.StartGrabbing(self.camera)
            
            if success:
                self.running = True
                self.start()  # Start the thread
                return True
            else:
                self.error_occurred.emit(f"Failed to start grabbing on camera {self.camera_index}")
                return False
                
        except Exception as e:
            error_msg = f"Failed to start streaming camera {self.camera_index}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def stop_streaming(self):
        """Stop streaming"""
        with self._lock:
            self.running = False
        
        # Wait for thread to finish
        self.wait(2000)  # 2 second timeout
        
        # Stop camera grabbing
        try:
            if self.camera.IsGrabbing():
                self.camera.StopGrabbing()
        except Exception as e:
            logging.error(f"Error stopping grabbing: {e}")
    
    def run(self):
        """Thread run method - grab frames continuously"""
        from campy.cameras import basler
        import pypylon.pylon as pylon
        
        self.frame_count = 0
        self.total_frames = 0
        self.start_time = time.time()
        self.last_fps_time = self.start_time
        self.first_frame_logged = False
        self.pixel_info_logged = False
        
        logging.info(f"Camera {self.camera_index} thread started, software_trigger={self.software_trigger}, is_recording={self.is_recording}")

        # Synchronization point for recording mode
        if self.is_recording and self.barrier:
            try:
                logging.info(f"Camera {self.camera_index} waiting at barrier.")
                # Wait for all camera threads to be ready
                thread_id = self.barrier.wait(timeout=10)
                logging.info(f"Camera {self.camera_index} passed barrier.")

                # The first thread to pass the barrier (thread_id == 0) signals the main thread
                if thread_id == 0:
                    logging.info("All cameras are ready. Thread 0 is setting the event.")
                    self.all_cameras_ready_event.set()

            except threading.BrokenBarrierError:
                error_msg = f"Camera {self.camera_index} failed: barrier broke. Not all cameras started correctly."
                logging.error(error_msg)
                self.error_occurred.emit(error_msg)
                return # Stop thread execution
            except Exception as e:
                error_msg = f"Camera {self.camera_index} encountered an error during barrier sync: {e}"
                logging.error(error_msg)
                self.error_occurred.emit(error_msg)
                return

        while True:
            # Check if we should stop
            with self._lock:
                if not self.running:
                    break
            
            try:
                # For software trigger mode, just execute trigger immediately
                # Let the camera's frame rate controller handle timing
                if self.software_trigger:
                    # Execute software trigger (camera will wait based on its frame rate setting)
                    self.camera.TriggerSoftware.Execute()
                
                # Grab frame (timeout 5000ms)
                # Camera will deliver frame when ready according to its frame rate setting
                grab_result = self.camera.RetrieveResult(
                    5000, 
                    pylon.TimeoutHandling_ThrowException
                )
                
                if grab_result.GrabSucceeded():
                    # Log first frame with detailed info
                    if not self.first_frame_logged:
                        logging.info(f"Camera {self.camera_index} grabbed first frame successfully")
                        logging.info(f"  Frame size: {grab_result.Width}x{grab_result.Height}")
                        logging.info(f"  Pixel type: {grab_result.PixelType}")
                        logging.info(f"  Array shape: {grab_result.Array.shape}")
                        logging.info(f"  Array dtype: {grab_result.Array.dtype}")
                        logging.info(f"  Array size (bytes): {grab_result.Array.nbytes}")
                        self.first_frame_logged = True

                    # Recording mode: write directly to video_writer
                    if self.is_recording and self.video_writer:
                        # CRITICAL: Force immediate deep copy of frame data
                        # grab_result.Array is a view into driver's buffer
                        # Use np.array() with copy=True to force immediate copy
                        import numpy as np
                        img_array = np.array(grab_result.Array, copy=True, order='C')

                        # DIAGNOSTIC: Log frame info periodically
                        if self.total_frames % 1000 == 0 and self.total_frames > 0:
                            logging.info(f"Camera {self.camera_index} frame {self.total_frames}: shape={img_array.shape}, bytes={img_array.nbytes}")

                        # CRITICAL: Use hardware timestamp from camera (not system time)
                        # TimeStamp is in nanoseconds, convert to seconds for consistency
                        hardware_timestamp = grab_result.TimeStamp * 1e-9
                        self.video_writer.add_frame(img_array, hardware_timestamp)
                        
                        # For display: convert every Nth frame
                        # Throttle display updates
                        if not self.cam_params.get('displayDuringRecording', True):
                            continue
                        if not hasattr(self, 'display_frame_counter'):
                            self.display_frame_counter = 0
                        self.display_frame_counter += 1
                        
                        # Compute display interval once (target display fps from settings)
                        if self.display_interval is None:
                            recording_fps = float(self.cam_params.get('frameRate', 60.0))
                            if self.is_recording:
                                display_fps = float(self.cam_params.get('recordingPreviewFps', 2))
                            else:
                                display_fps = float(self.cam_params.get('displayFrameRate', 10.0))

                            if display_fps <= 0:
                                self.display_interval = None
                            else:
                                self.display_interval = max(1, int(round(recording_fps / display_fps)))

                            logging.info(
                                f"Camera {self.camera_index} display interval set to {self.display_interval} "
                                f"(recording_fps={recording_fps}, display_fps={display_fps})"
                            )

                        # Display every Nth frame to keep UI responsive
                        if self.display_interval and self.display_frame_counter % self.display_interval == 0:
                            qimage = self._convert_to_qimage(grab_result)
                            self.frame_ready.emit(self.camera_index, qimage, self.fps)
                    else:
                        # Streaming mode: emit every frame
                        qimage = self._convert_to_qimage(grab_result)
                        if not self.first_frame_logged:
                            logging.info(f"Camera {self.camera_index} emitting first frame to GUI")
                        self.frame_ready.emit(self.camera_index, qimage, self.fps)
                    
                    # Update FPS
                    self.frame_count += 1
                    self.total_frames += 1
                    current_time = time.time()
                    time_diff = current_time - self.last_fps_time
                    
                    if time_diff >= 1.0:  # Update FPS every second
                        self.fps = self.frame_count / time_diff
                        self.frame_count = 0
                        self.last_fps_time = current_time
                
                # Release grab result
                grab_result.Release()
                
            except Exception as e:
                # Log error but continue trying
                logging.warning(f"Frame grab error on camera {self.camera_index}: {e}")
    
    def _convert_to_qimage(self, grab_result) -> QImage:
        """Convert grab result to QImage"""
        try:
            import pypylon.pylon as pylon
            
            # Get the pixel format from the grab result
            pixel_type = grab_result.PixelType
            
            # Check if this is a Bayer format using PyPylon's pixel type
            is_bayer = (
                pixel_type == pylon.PixelType_BayerBG8 or
                pixel_type == pylon.PixelType_BayerGB8 or
                pixel_type == pylon.PixelType_BayerGR8 or
                pixel_type == pylon.PixelType_BayerRG8
            )
            
            # Log pixel format for first frame
            if not self.pixel_info_logged:
                logging.info(f"Camera {self.camera_index} pixel type: {pixel_type}, is_bayer={is_bayer}, is_recording={self.is_recording}")
                self.pixel_info_logged = True
            
            if is_bayer:
                # For recording: keep Bayer as raw grayscale for efficiency
                # For streaming: convert to RGB for proper display
                if self.is_recording:
                    # Keep raw Bayer for recording
                    img_array = grab_result.Array
                    height, width = img_array.shape
                    img_array = np.ascontiguousarray(img_array)
                    qimage = QImage(
                        img_array.data,
                        width,
                        height,
                        width,
                        QImage.Format.Format_Grayscale8
                    )
                    qimage = qimage.copy()  # Ensure data survives after Release()
                else:
                    # Convert Bayer to RGB for streaming display
                    qimage = self._convert_bayer_to_qimage(grab_result)
            else:
                # For non-Bayer formats, extract the array directly
                img_array = grab_result.Array
                
                if len(img_array.shape) == 2:
                    # Grayscale image
                    height, width = img_array.shape
                    img_array = np.ascontiguousarray(img_array)
                    qimage = QImage(
                        img_array.data,
                        width,
                        height,
                        width,
                        QImage.Format.Format_Grayscale8
                    )
                elif len(img_array.shape) == 3 and img_array.shape[2] == 3:
                    # RGB image
                    height, width, channels = img_array.shape
                    img_array = np.ascontiguousarray(img_array)
                    bytes_per_line = width * channels
                    qimage = QImage(
                        img_array.data,
                        width,
                        height,
                        bytes_per_line,
                        QImage.Format.Format_RGB888
                    )
                else:
                    # Unknown format, create dummy image
                    qimage = QImage(640, 480, QImage.Format.Format_RGB888)
                    qimage.fill(0)
                    return qimage
                
                qimage = qimage.copy()  # Make a copy to ensure data persists
            
            return qimage
            
        except Exception as e:
            logging.error(f"Error converting image: {e}")
            import traceback
            traceback.print_exc()
            # Return dummy image on error
            qimage = QImage(640, 480, QImage.Format.Format_RGB888)
            qimage.fill(0)
            return qimage
    
    def _convert_bayer_to_qimage(self, grab_result) -> QImage:
        """Convert Bayer pattern to RGB QImage using PyPylon's converter"""
        try:
            import pypylon.pylon as pylon
            
            # Use PyPylon's built-in Bayer to RGB converter
            converter = pylon.ImageFormatConverter()
            converter.OutputPixelFormat = pylon.PixelType_RGB8packed
            
            # Convert the grab result to RGB
            converted_result = converter.Convert(grab_result)
            rgb_array = converted_result.Array
            
            # Ensure contiguous array for QImage
            rgb_array = np.ascontiguousarray(rgb_array)
            
            # Create QImage
            height, width, channels = rgb_array.shape
            bytes_per_line = width * channels
            qimage = QImage(
                rgb_array.data,
                width,
                height,
                bytes_per_line,
                QImage.Format.Format_RGB888
            )
            
            return qimage.copy()
            
        except Exception as e:
            logging.error(f"Error converting Bayer pattern using PyPylon: {e}")
            # Fallback: try to get raw array and treat as grayscale
            try:
                img_array = grab_result.Array
                height, width = img_array.shape if len(img_array.shape) == 2 else img_array.shape[:2]
                qimage = QImage(
                    img_array.data,
                    width,
                    height,
                    width,
                    QImage.Format.Format_Grayscale8
                )
                return qimage.copy()
            except:
                # Return a blank image as last resort
                qimage = QImage(640, 480, QImage.Format.Format_RGB888)
                qimage.fill(0)
                return qimage

