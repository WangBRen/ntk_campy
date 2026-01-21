"""
Camera Controller
Per-camera control with QThread for frame grabbing
"""

from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker
from PyQt6.QtGui import QImage
import numpy as np
import time
import logging
from typing import Tuple


class CameraController(QThread):
    """Thread for controlling individual camera frame grabbing"""
    
    # Signals
    frame_ready = pyqtSignal(int, QImage, float)  # camera_index, image, fps
    error_occurred = pyqtSignal(str)
    
    def __init__(self, camera_index: int, camera_instance, cam_params: dict, software_trigger: bool = False, video_writer=None):
        super().__init__()
        self.camera_index = camera_index
        self.camera = camera_instance
        self.cam_params = cam_params
        self.software_trigger = software_trigger  # True = software trigger, False = hardware trigger
        self.video_writer = video_writer  # Direct reference to VideoWriter (for recording mode)
        
        # Thread control
        self.running = False
        self.mutex = QMutex()
        
        # Recording mode flag (True = recording, False = streaming)
        self.is_recording = False
        
        # FPS calculation
        self.frame_count = 0
        self.start_time = None
        self.last_fps_time = None
        self.fps = 0.0
        self.display_frame_counter = 0  # For throttling display during recording
    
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
        with QMutexLocker(self.mutex):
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
        self.start_time = time.time()
        self.last_fps_time = self.start_time
        
        logging.info(f"Camera {self.camera_index} thread started, software_trigger={self.software_trigger}, is_recording={self.is_recording}")
        
        while True:
            # Check if we should stop
            with QMutexLocker(self.mutex):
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
                    # Log first frame
                    if self.frame_count == 0:
                        logging.info(f"Camera {self.camera_index} grabbed first frame successfully")
                    
                    # Recording mode: write directly to video_writer
                    if self.is_recording and self.video_writer:
                        # Get raw array and hardware timestamp
                        img_array = grab_result.Array
                        # CRITICAL: Use hardware timestamp from camera (not system time)
                        # TimeStamp is in nanoseconds, convert to seconds for consistency
                        hardware_timestamp = grab_result.TimeStamp * 1e-9
                        self.video_writer.add_frame(img_array, hardware_timestamp)
                        
                        # For display: convert every Nth frame
                        # Throttle display updates
                        if not hasattr(self, 'display_frame_counter'):
                            self.display_frame_counter = 0
                        self.display_frame_counter += 1
                        
                        # Display every 6th frame (60fps -> 10fps display)
                        if self.display_frame_counter % 6 == 0:
                            qimage = self._convert_to_qimage(grab_result)
                            self.frame_ready.emit(self.camera_index, qimage, self.fps)
                    else:
                        # Streaming mode: emit every frame
                        qimage = self._convert_to_qimage(grab_result)
                        if self.frame_count == 0:
                            logging.info(f"Camera {self.camera_index} emitting first frame to GUI")
                        self.frame_ready.emit(self.camera_index, qimage, self.fps)
                    
                    # Update FPS
                    self.frame_count += 1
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
            if self.frame_count == 0:
                logging.info(f"Camera {self.camera_index} pixel type: {pixel_type}, is_bayer={is_bayer}, is_recording={self.is_recording}")
            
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

