"""
Video Writer Controller
QThread-based wrapper around campy.writer for GUI integration
"""

from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker
from imageio_ffmpeg import write_frames
import numpy as np
import os
import time
import logging
from collections import deque


class VideoWriter(QThread):
    """Thread for writing video frames to disk using FFmpeg"""
    
    # Signals
    frames_written = pyqtSignal(int)  # Total frames written
    error_occurred = pyqtSignal(str)
    writer_closed = pyqtSignal()
    
    def __init__(self, camera_index: int, cam_params: dict, target_frame_count: int = None):
        super().__init__()
        self.camera_index = camera_index
        self.cam_params = cam_params
        self.target_frame_count = target_frame_count  # Maximum frames to record (for fixed duration)
        
        # Thread control
        self.running = False
        self.mutex = QMutex()
        
        # Frame queue
        self.frame_queue = deque(maxlen=1000)  # Buffer up to 1000 frames
        
        # Writer state
        self.writer = None
        self.frame_count = 0
        
        # Metadata (match reference code format)
        self.frame_numbers = []  # [1, 2, 3, ...]
        self.frame_times = []    # [timestamp1, timestamp2, ...]
        
    def add_frame(self, frame: np.ndarray, timestamp: float):
        """Add frame to write queue"""
        with QMutexLocker(self.mutex):
            if self.running:
                self.frame_queue.append((frame, timestamp))
    
    def flush_queue(self):
        """Clear all frames from the queue"""
        with QMutexLocker(self.mutex):
            self.frame_queue.clear()
            logging.info(f"Flushed frame queue for camera {self.camera_index}")
    
    def start_recording(self):
        """Initialize writer and start thread"""
        try:
            # Create output directory
            folder_name = os.path.join(
                self.cam_params["videoFolder"], 
                self.cam_params["cameraName"]
            )
            if not os.path.isdir(folder_name):
                os.makedirs(folder_name)
                logging.info(f"Created directory: {folder_name}")
            
            # Build full filename
            file_name = self.cam_params["videoFilename"]
            full_file_name = os.path.join(folder_name, file_name)
            
            # Build FFmpeg parameters
            gpu_params = self._build_ffmpeg_params()
            codec = self._get_codec()
            pix_fmt_out = self._get_output_pixel_format()
            
            # Use system ffmpeg instead of bundled version
            # Set environment variable to override imageio_ffmpeg's bundled binary
            ffmpeg_exe = '/usr/local/bin/ffmpeg'
            if os.path.exists(ffmpeg_exe):
                os.environ['IMAGEIO_FFMPEG_EXE'] = ffmpeg_exe
                logging.info(f"Using system ffmpeg: {ffmpeg_exe}")
            else:
                ffmpeg_exe = 'ffmpeg'  # Use bundled or system PATH
                logging.warning(f"System ffmpeg not found at /usr/local/bin/ffmpeg, using bundled version")
            
            # Log the ffmpeg command that will be executed
            pix_fmt_in = self.cam_params.get("pixelFormatInput", "bayer_bggr8")
            width = self.cam_params["frameWidth"]
            height = self.cam_params["frameHeight"]
            fps = self.cam_params["frameRate"]
            gpu_params_str = ' '.join(gpu_params)
            
            ffmpeg_cmd = (
                f"{ffmpeg_exe} -y -f rawvideo -vcodec rawvideo -s {width}x{height} "
                f"-pix_fmt {pix_fmt_in} -r {fps:.2f} -an -i - "
                f"-an -vcodec {codec} -pix_fmt {pix_fmt_out} "
                f"{gpu_params_str} {full_file_name}"
            )
            logging.info(f"FFmpeg command for camera {self.camera_index}:")
            logging.info(f"  {ffmpeg_cmd}")
            
            # Initialize writer
            self.writer = write_frames(
                full_file_name,
                (self.cam_params["frameWidth"], self.cam_params["frameHeight"]),
                fps=self.cam_params["frameRate"],
                codec=codec,
                pix_fmt_in=pix_fmt_in,
                pix_fmt_out=pix_fmt_out,
                ffmpeg_log_level=self.cam_params.get("ffmpegLogLevel", "warning"),
                input_params=["-an"],  # No audio
                output_params=gpu_params,
            )
            
            # Initialize generator
            self.writer.send(None)
            
            logging.info(f"Opened writer for {self.cam_params['cameraName']}: {full_file_name}")
            
            # Start thread
            self.running = True
            self.frame_count = 0
            self.frame_numbers = []
            self.frame_times = []
            self.start()
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to initialize writer for camera {self.camera_index}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def stop_recording(self):
        """Stop recording and close writer"""
        with QMutexLocker(self.mutex):
            self.running = False
        
        # Wait for thread to finish
        self.wait(5000)  # 5 second timeout
    
    def run(self):
        """Thread run method - write frames continuously"""
        while True:
            # Check if we should stop
            with QMutexLocker(self.mutex):
                if not self.running and len(self.frame_queue) == 0:
                    break
            
            # Write frames from queue
            try:
                if len(self.frame_queue) > 0:
                    with QMutexLocker(self.mutex):
                        frame, timestamp = self.frame_queue.popleft()
                    
                    # Send frame to writer
                    self.writer.send(frame)
                    
                    # Track metadata (match reference code format)
                    self.frame_count += 1
                    self.frame_numbers.append(self.frame_count)  # Frame numbers start at 1
                    self.frame_times.append(timestamp)
                    
                    # Check if target frame count reached
                    if self.target_frame_count is not None and self.frame_count >= self.target_frame_count:
                        logging.info(f"Camera {self.camera_index} reached target frame count {self.target_frame_count}, stopping writer")
                        with QMutexLocker(self.mutex):
                            self.running = False
                    
                    # Emit progress
                    if self.frame_count % 30 == 0:  # Every 30 frames
                        self.frames_written.emit(self.frame_count)
                else:
                    # Queue empty, yield thread briefly to avoid busy-waiting
                    self.msleep(1)  # 1ms sleep to reduce CPU usage when queue is empty
                    
            except Exception as e:
                logging.error(f"Error writing frame: {e}")
        
        # Close writer
        try:
            logging.info(f"Closing writer for camera {self.camera_index}, wrote {self.frame_count} frames")
            if self.writer:
                self.writer.close()
            
            # Save metadata
            self._save_metadata()
            
            self.writer_closed.emit()
            
        except Exception as e:
            logging.error(f"Error closing writer: {e}")
            self.error_occurred.emit(str(e))
    
    def _build_ffmpeg_params(self) -> list:
        """Build FFmpeg encoding parameters based on GPU settings"""
        gpu_params = []
        quality = str(self.cam_params.get("quality", 20))
        preset = str(self.cam_params.get("preset", "None"))
        frame_rate = str(self.cam_params["frameRate"])
        gpu_id = str(self.cam_params.get("gpuID", -1))
        gpu_make = self.cam_params.get("gpuMake", "cpu")
        
        # CPU compression
        if self.cam_params.get("gpuID", -1) == -1:
            logging.info(f"Using CPU compression for camera {self.camera_index}")
            if preset == "None":
                preset = "fast"
            gpu_params = [
                "-r:v", frame_rate,
                "-preset", preset,
                "-tune", "fastdecode",
                "-crf", quality,
                "-bufsize", "20M",
                "-maxrate", "10M",
                "-bf:v", "4",
                # "-vsync", "0",
            ]
        
        # Nvidia GPU
        elif gpu_make == "nvidia":
            logging.info(f"Using Nvidia GPU {gpu_id} for camera {self.camera_index}")
            if preset == "None":
                preset = "fast"
            gpu_params = [
                "-preset", preset,
                "-qp", quality,
                "-bf:v", "0",
                "-fps_mode", "passthrough",
                "-2pass", "0",
                "-gpu", gpu_id,
            ]
        
        # AMD GPU
        elif gpu_make == "amd":
            logging.info(f"Using AMD GPU {gpu_id} for camera {self.camera_index}")
            gpu_params = [
                "-r:v", frame_rate,
                "-usage", "lowlatency",
                "-rc", "cqp",
                "-qp_i", quality,
                "-qp_p", quality,
                "-qp_b", quality,
                "-bf:v", "0",
                "-hwaccel", "auto",
                "-hwaccel_device", gpu_id,
            ]
        
        # Intel GPU
        elif gpu_make == "intel":
            logging.info(f"Using Intel GPU {gpu_id} for camera {self.camera_index}")
            if preset == "None":
                preset = "faster"
            gpu_params = [
                "-r:v", frame_rate,
                "-bf:v", "0",
                "-preset", preset,
                "-q", str(int(quality) + 1),
            ]
        
        return gpu_params
    
    def _get_codec(self) -> str:
        """Get codec string based on GPU type"""
        codec_setting = self.cam_params.get("codec", "h264")
        gpu_id = self.cam_params.get("gpuID", -1)
        gpu_make = self.cam_params.get("gpuMake", "cpu")
        
        # CPU codecs
        if gpu_id == -1:
            if codec_setting == "h264":
                return "libx264"
            elif codec_setting == "h265":
                return "libx265"
        
        # Nvidia codecs
        elif gpu_make == "nvidia":
            if codec_setting == "h264":
                return "h264_nvenc"
            elif codec_setting == "h265":
                return "hevc_nvenc"
        
        # AMD codecs
        elif gpu_make == "amd":
            if codec_setting == "h264":
                return "h264_amf"
            elif codec_setting == "h265":
                return "hevc_amf"
        
        # Intel codecs
        elif gpu_make == "intel":
            if codec_setting == "h264":
                return "h264_qsv"
            elif codec_setting == "h265":
                return "hevc_qsv"
        
        return "libx264"  # Default fallback
    
    def _get_output_pixel_format(self) -> str:
        """Get output pixel format based on GPU type"""
        pix_fmt_out = self.cam_params.get("pixelFormatOutput", "yuv420p")
        gpu_id = self.cam_params.get("gpuID", -1)
        gpu_make = self.cam_params.get("gpuMake", "cpu")
        
        # Convert rgb0/bgr0 to yuv420p for CPU/AMD
        if (gpu_id == -1 or gpu_make == "amd") and pix_fmt_out in ["rgb0", "bgr0"]:
            return "yuv420p"
        
        # Convert to nv12 for Intel
        if gpu_make == "intel" and pix_fmt_out in ["rgb0", "bgr0"]:
            return "nv12"
        
        return pix_fmt_out
    
    def _save_metadata(self):
        """Save frame timing metadata (match reference code format)"""
        try:
            folder_name = os.path.join(
                self.cam_params["videoFolder"],
                self.cam_params["cameraName"]
            )
            
            if len(self.frame_times) == 0:
                logging.warning(f"No frames recorded for camera {self.camera_index}, skipping metadata")
                return
            
            # Save as numpy array
            import numpy as np
            
            # Zero timestamps relative to first frame (match reference code)
            time_first_grab = self.frame_times[0]
            zeroed_times = [t - time_first_grab for t in self.frame_times]
            
            # Create 2D array: [frame_numbers, timestamps] (match reference code format)
            # Reference code: x = np.array([grabdata['frameNumber'], grabdata['timeStamp']])
            frame_data = np.array([self.frame_numbers, zeroed_times])
            
            # Save .npy file (2D array format)
            npy_path = os.path.join(folder_name, "frametimes.npy")
            np.save(npy_path, frame_data)
            
            # Calculate and log statistics
            if len(zeroed_times) > 0:
                total_time = zeroed_times[-1]
                total_frames = len(self.frame_numbers)
                fps = total_frames / total_time if total_time > 0 else 0
                logging.info(f"{self.cam_params['cameraName']} saved {total_frames} frames at {fps:.1f} fps")
            
            # Save .mat file (optional, if scipy available) - match reference code
            try:
                from scipy.io import savemat
                mat_path = os.path.join(folder_name, "frametimes.mat")
                matdata = {
                    'frameNumber': self.frame_numbers,
                    'timeStamp': zeroed_times
                }
                savemat(mat_path, matdata, do_compression=True)
            except ImportError:
                logging.debug("scipy not available, skipping .mat file")
            
            logging.info(f"Saved metadata for camera {self.camera_index}")
            
        except Exception as e:
            logging.error(f"Error saving metadata: {e}")
    
    def get_queue_size(self) -> int:
        """Get current queue size"""
        return len(self.frame_queue)

