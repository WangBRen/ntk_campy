"""
Camera Manager Controller
Manages camera enumeration, connection, and state tracking
"""

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QImage
from campy.cameras import unicam
from campy import configurator
from campy.gui.controllers.camera_controller import CameraController
import logging
import tempfile
import os
import re


class CameraManager(QObject):
    """Manages all cameras in the system"""
    
    # Signals
    cameras_enumerated = pyqtSignal(list)  # List of camera info dicts
    camera_connected = pyqtSignal(int, dict)  # index, camera_params
    camera_disconnected = pyqtSignal(int)
    streaming_started = pyqtSignal(int)  # camera index
    streaming_stopped = pyqtSignal(int)  # camera index
    frame_ready = pyqtSignal(int, QImage, float)  # index, image, fps
    error_occurred = pyqtSignal(str)  # error message
    
    def __init__(self):
        super().__init__()
        self.systems = None
        self.params = None
        self.connected_cameras = {}  # {index: camera_params}
        self.camera_controllers = {}  # {index: CameraController}
        self.temp_pfs_files = []  # Track temp files for cleanup
    
    def initialize_systems(self):
        """Initialize camera systems"""
        try:
            # Create minimal params for system initialization
            self.params = configurator.DefaultParams()
            self.params['cameraMake'] = 'basler'
            
            # Load camera systems
            self.systems = unicam.LoadSystems(self.params)
            self.systems = unicam.GetDeviceList(self.systems, self.params)
            
            return True
        except Exception as e:
            error_msg = f"Failed to initialize camera systems: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def enumerate_cameras(self):
        """Enumerate available cameras"""
        try:
            if not self.systems:
                if not self.initialize_systems():
                    return []
            
            camera_list = []
            make = 'basler'
            
            if make in self.systems and 'deviceList' in self.systems[make]:
                device_list = self.systems[make]['deviceList']
                serials = self.systems[make]['serials']
                
                for i, (device, serial) in enumerate(zip(device_list, serials)):
                    # Get camera model name
                    model_name = device.GetModelName()
                    
                    camera_info = {
                        'index': i,
                        'name': f"Camera{i+1}",
                        'model': model_name,
                        'serial': serial,
                        'make': make,
                        'connected': i in self.connected_cameras
                    }
                    camera_list.append(camera_info)
            
            self.cameras_enumerated.emit(camera_list)
            return camera_list
            
        except Exception as e:
            error_msg = f"Failed to enumerate cameras: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return []
    
    def connect_camera(self, index: int, settings: dict):
        """Connect to camera by index"""
        try:
            if index in self.connected_cameras:
                self.error_occurred.emit(f"Camera {index} already connected")
                return False
            
            # Build camera params
            cam_params = self._build_camera_params(index, settings)
            
            # Load device
            cam_params = unicam.LoadDevice(self.systems, self.params, cam_params)
            
            # Import camera module
            from campy.cameras import basler
            
            # Open camera
            camera, cam_params = basler.OpenCamera(cam_params)
            
            # CRITICAL: Get actual frame dimensions from camera after loading .pfs
            # The .pfs file may have different Width/Height than UI settings
            # This prevents FFmpeg frame size mismatch errors
            actual_width = camera.Width.GetValue()
            actual_height = camera.Height.GetValue()
            if actual_width != cam_params['frameWidth'] or actual_height != cam_params['frameHeight']:
                logging.warning(f"Camera {index} actual resolution ({actual_width}x{actual_height}) differs from UI settings ({cam_params['frameWidth']}x{cam_params['frameHeight']})")
                cam_params['frameWidth'] = actual_width
                cam_params['frameHeight'] = actual_height
                logging.info(f"Updated camera {index} to actual resolution: {actual_width}x{actual_height}")
            
            # Store camera info
            cam_params['camera_instance'] = camera
            self.connected_cameras[index] = cam_params
            
            # Emit success
            self.camera_connected.emit(index, cam_params)
            return True
            
        except Exception as e:
            error_msg = f"Failed to connect camera {index}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def disconnect_camera(self, index: int):
        """Disconnect camera by index"""
        try:
            if index not in self.connected_cameras:
                return True
            
            # CRITICAL: Stop streaming first to release camera resources
            # This ensures the camera controller thread is stopped and 
            # the camera is no longer being grabbed before disconnection
            if self.is_streaming(index):
                logging.info(f"Stopping streaming for camera {index} before disconnect")
                self.stop_streaming(index)
            
            cam_params = self.connected_cameras[index]
            camera = cam_params.get('camera_instance')
            
            if camera:
                from campy.cameras import basler
                basler.CloseCamera(cam_params, camera)
            
            del self.connected_cameras[index]
            self.camera_disconnected.emit(index)
            return True
            
        except Exception as e:
            error_msg = f"Failed to disconnect camera {index}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def _build_camera_params(self, index: int, settings: dict) -> dict:
        """Build camera parameters dictionary"""
        cam_params = self.params.copy()
        cam_params['n_cam'] = index
        cam_params['cameraSelection'] = index
        cam_params['cameraName'] = settings.get('camera_name', f"Camera{index+1}")
        
        # Convert PFS file format if needed
        original_pfs = settings.get('pfs_file', self.params['cameraSettings'])
        if original_pfs and os.path.exists(original_pfs):
            converted_pfs = self._convert_pfs_format(original_pfs)
            cam_params['cameraSettings'] = converted_pfs
        else:
            cam_params['cameraSettings'] = original_pfs
        
        cam_params['frameWidth'] = settings.get('frame_width', 1920)
        cam_params['frameHeight'] = settings.get('frame_height', 1200)
        cam_params['frameRate'] = settings.get('recording_fps', 60.0)
        cam_params['displayFrameRate'] = settings.get('display_fps', 10.0)
        
        # Set pixel format for Bayer pattern detection
        # Default to bayer_bggr8 if not specified (common for Basler cameras)
        if 'pixelFormatInput' not in cam_params:
            cam_params['pixelFormatInput'] = 'bayer_bggr8'
        
        # Get device from systems
        make = 'basler'
        cam_idx = index
        if make in self.systems and 'deviceList' in self.systems[make]:
            device_list = self.systems[make]['deviceList']
            if cam_idx < len(device_list):
                cam_params['device'] = device_list[cam_idx]
                cam_params['cameraSerialNo'] = self.systems[make]['serials'][cam_idx]
        
        return cam_params
    
    def get_camera_params(self, index: int):
        """Get parameters for connected camera"""
        return self.connected_cameras.get(index)
    
    def is_camera_connected(self, index: int) -> bool:
        """Check if camera is connected"""
        return index in self.connected_cameras
    
    def start_streaming(self, index: int) -> bool:
        """Start streaming from camera"""
        try:
            if index not in self.connected_cameras:
                self.error_occurred.emit(f"Camera {index} not connected")
                return False
            
            if index in self.camera_controllers:
                self.error_occurred.emit(f"Camera {index} already streaming")
                return False
            
            # Get camera params
            cam_params = self.connected_cameras[index]
            camera = cam_params['camera_instance']
            
            # Create camera controller
            controller = CameraController(index, camera, cam_params)
            
            # Connect signals
            controller.frame_ready.connect(self.frame_ready.emit)
            controller.error_occurred.connect(self.error_occurred.emit)
            
            # Start streaming
            if controller.start_streaming():
                self.camera_controllers[index] = controller
                self.streaming_started.emit(index)
                return True
            else:
                return False
                
        except Exception as e:
            error_msg = f"Failed to start streaming camera {index}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def stop_streaming(self, index: int) -> bool:
        """Stop streaming from camera"""
        try:
            if index not in self.camera_controllers:
                return True
            
            # Stop controller
            controller = self.camera_controllers[index]
            controller.stop_streaming()
            
            # Remove from dict
            del self.camera_controllers[index]
            
            self.streaming_stopped.emit(index)
            return True
            
        except Exception as e:
            error_msg = f"Failed to stop streaming camera {index}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def is_streaming(self, index: int) -> bool:
        """Check if camera is streaming"""
        return index in self.camera_controllers
    
    def _convert_pfs_format(self, pfs_file_path: str) -> str:
        """
        Convert newer .pfs format (v3.5.0) to older format (v3.1.0)
        
        New format: FeatureName	{Selector=Value}	FeatureValue
        Old format: Selector	Value
                    FeatureName	FeatureValue
        
        Args:
            pfs_file_path: Path to original .pfs file
        
        Returns:
            Path to converted .pfs file (temp file if conversion needed)
        """
        try:
            # Read the file
            with open(pfs_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            converted_lines = []
            needs_conversion = False
            
            # Pattern to match new format: FeatureName	{Selector=Value}	FeatureValue
            # Can have multiple selectors: {Selector1=Value1	Selector2=Value2}
            pattern = re.compile(r'^(\w+)\t\{([^}]+)\}\t(.+)$')
            
            for line in lines:
                match = pattern.match(line)
                
                if match:
                    needs_conversion = True
                    feature_name = match.group(1)
                    selectors_str = match.group(2)
                    feature_value = match.group(3)
                    
                    # Parse selectors (can be multiple separated by tabs or spaces)
                    # Example: "ROIZoneSelector=Zone0" or "ColorTransformationSelector=RGBtoRGB	ColorTransformationValueSelector=Gain00"
                    selector_pairs = re.findall(r'(\w+)=(\w+)', selectors_str)
                    
                    # Add selector lines first
                    for selector_name, selector_value in selector_pairs:
                        converted_lines.append(f"{selector_name}\t{selector_value}\n")
                    
                    # Then add the feature line
                    converted_lines.append(f"{feature_name}\t{feature_value}\n")
                else:
                    # Keep line as-is
                    converted_lines.append(line)
            
            if not needs_conversion:
                # File is already in old format, no conversion needed
                logging.info(f"PFS file is already in old format: {pfs_file_path}")
                return pfs_file_path
            
            # Create temporary file with converted content
            temp_fd, temp_path = tempfile.mkstemp(suffix='.pfs', text=True)
            try:
                with os.fdopen(temp_fd, 'w', encoding='utf-8') as temp_file:
                    temp_file.writelines(converted_lines)
                
                self.temp_pfs_files.append(temp_path)
                logging.info(f"Converted PFS file from v3.5.0 to v3.1.0 format: {temp_path}")
                return temp_path
                
            except Exception as e:
                os.close(temp_fd)
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                raise
            
        except Exception as e:
            logging.error(f"Error converting PFS file format: {e}")
            # Return original file if conversion fails
            return pfs_file_path
    
    def shutdown(self):
        """Shutdown all cameras and systems"""
        try:
            # Stop all streaming
            for index in list(self.camera_controllers.keys()):
                self.stop_streaming(index)
            
            # Disconnect all cameras
            for index in list(self.connected_cameras.keys()):
                self.disconnect_camera(index)
            
            # Close systems
            if self.systems and self.params:
                unicam.CloseSystems(self.systems, self.params)
            
            # Clean up temporary PFS files
            for temp_file in self.temp_pfs_files:
                try:
                    if os.path.exists(temp_file):
                        os.unlink(temp_file)
                        logging.debug(f"Removed temporary PFS file: {temp_file}")
                except Exception as e:
                    logging.warning(f"Failed to remove temporary PFS file {temp_file}: {e}")
            
            self.temp_pfs_files.clear()
                
        except Exception as e:
            logging.error(f"Error during shutdown: {e}")

