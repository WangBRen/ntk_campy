"""
Configuration Manager
Save/load GUI presets and import legacy YAML configs
"""

from PyQt6.QtCore import QObject, pyqtSignal
import json
import yaml
import os
import logging
from datetime import datetime
from typing import Tuple


class ConfigManager(QObject):
    """Manages GUI configuration presets"""
    
    # Signals
    config_loaded = pyqtSignal(dict)  # Configuration dict
    config_saved = pyqtSignal(str)  # File path
    error_occurred = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.current_config = {}
        self.config_file_path = None
    
    def save_preset(self, file_path: str, config_data: dict) -> bool:
        """
        Save current configuration to JSON preset
        
        Args:
            file_path: Path to save preset file
            config_data: Configuration dictionary
        
        Returns:
            True if saved successfully
        """
        try:
            # Add metadata
            preset = {
                'version': '1.0',
                'created': datetime.now().isoformat(),
                'preset_name': os.path.basename(file_path).replace('.json', ''),
                'config': config_data
            }
            
            # Save to JSON
            with open(file_path, 'w') as f:
                json.dump(preset, f, indent=2)
            
            logging.info(f"Saved configuration preset to {file_path}")
            self.config_file_path = file_path
            self.config_saved.emit(file_path)
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to save preset: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def load_preset(self, file_path: str) -> bool:
        """
        Load configuration from JSON preset
        
        Args:
            file_path: Path to preset file
        
        Returns:
            True if loaded successfully
        """
        try:
            with open(file_path, 'r') as f:
                preset = json.load(f)
            
            # Extract configuration
            if 'config' in preset:
                config_data = preset['config']
            else:
                # Legacy format without wrapper
                config_data = preset
            
            logging.info(f"Loaded configuration preset from {file_path}")
            self.current_config = config_data
            self.config_file_path = file_path
            self.config_loaded.emit(config_data)
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to load preset: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def import_yaml_config(self, file_path: str) -> bool:
        """
        Import legacy YAML configuration
        
        Args:
            file_path: Path to YAML config file
        
        Returns:
            True if imported successfully
        """
        try:
            with open(file_path, 'r') as f:
                yaml_config = yaml.safe_load(f)
            
            # Convert YAML to GUI config format
            gui_config = self._convert_yaml_to_gui_config(yaml_config)
            
            logging.info(f"Imported YAML configuration from {file_path}")
            self.current_config = gui_config
            self.config_loaded.emit(gui_config)
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to import YAML config: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def _convert_yaml_to_gui_config(self, yaml_config: dict) -> dict:
        """
        Convert legacy YAML config to GUI format
        
        Args:
            yaml_config: YAML configuration dict
        
        Returns:
            GUI configuration dict
        """
        gui_config = {
            'cameras': [],
            'recording': {},
            'arduino': {}
        }
        
        # Extract global settings
        num_cameras = yaml_config.get('numCameras', 1)
        
        # Camera settings
        for i in range(num_cameras):
            camera_config = {
                'index': i,
                'camera_name': f"Camera{i+1}",
                'pfs_file': yaml_config.get('cameraSettings', ''),
                'frame_width': yaml_config.get('frameWidth', 1920),
                'frame_height': yaml_config.get('frameHeight', 1200),
                'display_fps': yaml_config.get('displayFrameRate', 10.0),
                'recording_fps': yaml_config.get('frameRate', 60.0),
                'gpu_id': yaml_config.get('gpuID', -1)
            }
            gui_config['cameras'].append(camera_config)
        
        # Recording settings
        gui_config['recording'] = {
            'video_folder': yaml_config.get('videoFolder', './videos'),
            'video_filename': yaml_config.get('videoFilename', 'video.mp4'),
            'codec': yaml_config.get('codec', 'h264'),
            'quality': yaml_config.get('quality', 20),
            'preset': yaml_config.get('preset', 'None'),
            'pixel_format_input': yaml_config.get('pixelFormatInput', 'bayer_bggr8'),
            'pixel_format_output': yaml_config.get('pixelFormatOutput', 'yuv420p'),
        }
        
        # Arduino settings (if present)
        if yaml_config.get('arduinoTrigger', False):
            gui_config['arduino'] = {
                'enabled': True,
                'port': yaml_config.get('arduinoPort', '/dev/ttyACM0'),
                'baud_rate': yaml_config.get('arduinoBaudRate', 9600),
                'pin': yaml_config.get('arduinoPin', 2),
            }
        else:
            gui_config['arduino'] = {
                'enabled': False,
                'port': '/dev/ttyACM0',
                'baud_rate': 9600,
                'pin': 2,
            }
        
        return gui_config
    
    def build_config_from_gui(self, camera_settings: list, recording_settings: dict, 
                             arduino_settings: dict) -> dict:
        """
        Build configuration from current GUI state
        
        Args:
            camera_settings: List of camera setting dicts
            recording_settings: Recording settings dict
            arduino_settings: Arduino settings dict
        
        Returns:
            Complete configuration dict
        """
        return {
            'cameras': camera_settings,
            'recording': recording_settings,
            'arduino': arduino_settings
        }
    
    def apply_config_to_gui(self, config: dict) -> dict:
        """
        Extract settings from config for applying to GUI
        Returns structured dict for easy GUI updates
        """
        return {
            'cameras': config.get('cameras', []),
            'recording': config.get('recording', {}),
            'arduino': config.get('arduino', {})
        }
    
    def get_default_config(self) -> dict:
        """Get default configuration"""
        return {
            'cameras': [
                {
                    'index': 0,
                    'camera_name': 'Camera1',
                    'pfs_file': '',
                    'frame_width': 1920,
                    'frame_height': 1200,
                    'display_fps': 10.0,
                    'recording_fps': 60.0,
                    'gpu_id': -1
                }
            ],
            'recording': {
                'video_folder': './videos',
                'video_filename': 'video_{index}.mp4',
                'codec': 'h264',
                'quality': 20,
                'preset': 'None',
                'pixel_format_input': 'bayer_bggr8',
                'pixel_format_output': 'yuv420p',
            },
            'arduino': {
                'enabled': False,
                'port': '/dev/ttyACM0',
                'baud_rate': 9600,
                'pin': 2,
            }
        }
    
    def validate_config(self, config: dict) -> Tuple[bool, str]:
        """
        Validate configuration structure and values
        
        Returns:
            (is_valid, error_message)
        """
        try:
            # Check required keys
            if 'cameras' not in config:
                return False, "Missing 'cameras' section"
            
            if 'recording' not in config:
                return False, "Missing 'recording' section"
            
            # Validate cameras
            cameras = config['cameras']
            if not isinstance(cameras, list):
                return False, "'cameras' must be a list"
            
            if len(cameras) == 0:
                return False, "At least one camera must be configured"
            
            # Validate each camera
            for i, cam in enumerate(cameras):
                required_keys = ['camera_name', 'frame_width', 'frame_height', 'recording_fps']
                for key in required_keys:
                    if key not in cam:
                        return False, f"Camera {i}: missing '{key}'"
            
            # Validate recording settings
            recording = config['recording']
            if 'video_folder' not in recording:
                return False, "Recording settings: missing 'video_folder'"
            
            return True, ""
            
        except Exception as e:
            return False, f"Validation error: {e}"
    
    def export_to_yaml(self, config: dict, file_path: str) -> bool:
        """
        Export GUI config to legacy YAML format
        
        Args:
            config: GUI configuration dict
            file_path: Path to save YAML file
        
        Returns:
            True if exported successfully
        """
        try:
            # Convert GUI config to YAML format
            yaml_config = self._convert_gui_to_yaml_config(config)
            
            # Save to YAML
            with open(file_path, 'w') as f:
                yaml.dump(yaml_config, f, default_flow_style=False, indent=2)
            
            logging.info(f"Exported configuration to YAML: {file_path}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to export to YAML: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def _convert_gui_to_yaml_config(self, gui_config: dict) -> dict:
        """Convert GUI config to legacy YAML format"""
        cameras = gui_config.get('cameras', [])
        recording = gui_config.get('recording', {})
        arduino = gui_config.get('arduino', {})
        
        # Take settings from first camera (assuming all cameras have same settings)
        first_cam = cameras[0] if cameras else {}
        
        yaml_config = {
            'numCameras': len(cameras),
            'cameraSettings': first_cam.get('pfs_file', ''),
            'frameWidth': first_cam.get('frame_width', 1920),
            'frameHeight': first_cam.get('frame_height', 1200),
            'displayFrameRate': first_cam.get('display_fps', 10.0),
            'frameRate': first_cam.get('recording_fps', 60.0),
            'gpuID': first_cam.get('gpu_id', -1),
            'videoFolder': recording.get('video_folder', './videos'),
            'videoFilename': recording.get('video_filename', 'video.mp4'),
            'codec': recording.get('codec', 'h264'),
            'quality': recording.get('quality', 20),
            'preset': recording.get('preset', 'None'),
            'pixelFormatInput': recording.get('pixel_format_input', 'bayer_bggr8'),
            'pixelFormatOutput': recording.get('pixel_format_output', 'yuv420p'),
            'arduinoTrigger': arduino.get('enabled', False),
            'arduinoPort': arduino.get('port', '/dev/ttyACM0'),
            'arduinoBaudRate': arduino.get('baud_rate', 9600),
            'arduinoPin': arduino.get('pin', 2),
        }
        
        return yaml_config

