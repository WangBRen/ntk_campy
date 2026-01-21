#!/usr/bin/env python3
"""
Automated Multi-Camera Recording Script for Campy

This script automates the entire workflow for synchronized multi-camera recording:
1. Activates conda environment (must be pre-activated)
2. Converts PFS file format
3. Updates YAML configuration
4. Starts campy-acquire
5. Triggers Arduino for hardware synchronization
6. Monitors recording process
7. Verifies synchronization

Usage:
    python run_campy_recording.py \
        --pfs configs/60fps_5k_expo.pfs \
        --config configs/4cams.yaml \
        --output /home/user/Videos/test_recording \
        --framerate 60 \
        --duration 300 \
        --arduino-port /dev/ttyACM0
"""

import os
import sys
import argparse
import subprocess
import time
import signal
import logging
import re
import yaml
import shutil
from datetime import datetime
from pathlib import Path
from typing import Tuple, Optional


class CampyRecordingAutomation:
    """Main automation class for campy recording workflow"""
    
    def __init__(self, args):
        self.args = args
        self.logger = None
        self.temp_pfs_path = None
        self.campy_process = None
        self.arduino_process = None
        self.interrupted = False
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle Ctrl+C and termination signals"""
        if not self.interrupted:
            self.interrupted = True
            self.logger.warning("Interrupt signal received. Cleaning up...")
            self.cleanup()
            sys.exit(1)
    
    def setup_logging(self):
        """Setup logging to both file and console"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if self.args.log_file:
            log_file = self.args.log_file
        else:
            log_file = f"campy_recording_{timestamp}.log"
        
        # Create logger
        self.logger = logging.getLogger('CampyRecording')
        self.logger.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter('[%(asctime)s] %(levelname)s: %(message)s',
                                     datefmt='%Y-%m-%d %H:%M:%S')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        self.logger.info("=" * 60)
        self.logger.info("Campy Recording Automation Started")
        self.logger.info("=" * 60)
        self.logger.info(f"Log file: {log_file}")
    
    def validate_environment(self):
        """Validate that conda environment is activated"""
        self.logger.info("Validating environment...")
        
        # Check if conda environment is activated
        conda_env = os.environ.get('CONDA_DEFAULT_ENV', '')
        if 'campy' not in conda_env.lower():
            self.logger.warning(f"Current conda environment: {conda_env}")
            self.logger.warning("Expected 'campy' environment. Please activate: conda activate campy")
        else:
            self.logger.info(f"Conda environment: {conda_env}")
        
        # Check if campy-acquire is available
        try:
            result = subprocess.run(['which', 'campy-acquire'], 
                                   capture_output=True, text=True)
            if result.returncode == 0:
                self.logger.info(f"campy-acquire found: {result.stdout.strip()}")
            else:
                self.logger.error("campy-acquire not found in PATH")
                sys.exit(1)
        except Exception as e:
            self.logger.error(f"Error checking campy-acquire: {e}")
            sys.exit(1)
    
    def validate_inputs(self):
        """Validate input files and parameters"""
        self.logger.info("Validating input parameters...")
        
        # Check PFS file exists
        if not os.path.exists(self.args.pfs):
            self.logger.error(f"PFS file not found: {self.args.pfs}")
            sys.exit(1)
        
        # Check config file exists
        if not os.path.exists(self.args.config):
            self.logger.error(f"Config file not found: {self.args.config}")
            sys.exit(1)
        
        # Check Arduino port exists (Linux)
        if not os.path.exists(self.args.arduino_port):
            self.logger.warning(f"Arduino port not found: {self.args.arduino_port}")
            self.logger.warning("Continuing anyway, but trigger may fail...")
        
        # Validate framerate
        if self.args.framerate <= 0 or self.args.framerate > 1000:
            self.logger.error(f"Invalid framerate: {self.args.framerate}")
            sys.exit(1)
        
        # Validate duration
        if self.args.duration <= 0:
            self.logger.error(f"Invalid duration: {self.args.duration}")
            sys.exit(1)
        
        self.logger.info("Input validation passed")
        self.logger.info(f"  PFS File: {self.args.pfs}")
        self.logger.info(f"  Config: {self.args.config}")
        self.logger.info(f"  Output: {self.args.output}")
        self.logger.info(f"  Frame Rate: {self.args.framerate} Hz")
        self.logger.info(f"  Duration: {self.args.duration} seconds")
        self.logger.info(f"  Arduino Port: {self.args.arduino_port}")
        self.logger.info(f"  Arduino Pin: {self.args.arduino_pin}")
    
    def convert_pfs(self) -> str:
        """Convert PFS file to required format"""
        self.logger.info("Converting PFS file format...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.temp_pfs_path = f"/tmp/campy_converted_{timestamp}.pfs"
        
        try:
            # Use the existing convert_pfs.py utility
            cmd = [
                'python', 'utils/convert_pfs.py',
                '-i', self.args.pfs,
                '-o', self.temp_pfs_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                self.logger.error(f"PFS conversion failed: {result.stderr}")
                sys.exit(1)
            
            self.logger.info(f"PFS converted successfully: {self.temp_pfs_path}")
            return self.temp_pfs_path
            
        except Exception as e:
            self.logger.error(f"Error converting PFS: {e}")
            sys.exit(1)
    
    def extract_resolution_from_pfs(self, pfs_path: str) -> Tuple[int, int]:
        """Extract Width and Height from PFS file"""
        self.logger.info("Extracting resolution from PFS file...")
        
        width = None
        height = None
        
        try:
            with open(pfs_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    # Match pattern: Width\t<value> or Height\t<value>
                    match = re.match(r'^(Width|Height)\t(\d+)', line)
                    if match:
                        param = match.group(1)
                        value = int(match.group(2))
                        
                        if param == 'Width':
                            width = value
                        elif param == 'Height':
                            height = value
                    
                    # Stop if both found
                    if width is not None and height is not None:
                        break
            
            if width is None or height is None:
                self.logger.error("Could not extract Width and Height from PFS file")
                sys.exit(1)
            
            self.logger.info(f"Extracted resolution: {width} x {height}")
            return width, height
            
        except Exception as e:
            self.logger.error(f"Error reading PFS file: {e}")
            sys.exit(1)
    
    def update_yaml_config(self, width: int, height: int):
        """Update YAML configuration file in-place"""
        self.logger.info("Updating YAML configuration...")
        
        try:
            # Read YAML file
            with open(self.args.config, 'r') as f:
                config = yaml.safe_load(f)
            
            # Update parameters
            config['videoFolder'] = self.args.output
            config['frameRate'] = self.args.framerate
            config['recTimeInSec'] = self.args.duration
            config['cameraSettings'] = self.temp_pfs_path
            config['frameWidth'] = width
            config['frameHeight'] = height
            
            # Write back to file
            with open(self.args.config, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, sort_keys=False)
            
            self.logger.info("YAML configuration updated successfully")
            self.logger.info(f"  videoFolder: {config['videoFolder']}")
            self.logger.info(f"  frameRate: {config['frameRate']}")
            self.logger.info(f"  recTimeInSec: {config['recTimeInSec']}")
            self.logger.info(f"  cameraSettings: {config['cameraSettings']}")
            self.logger.info(f"  frameWidth: {config['frameWidth']}")
            self.logger.info(f"  frameHeight: {config['frameHeight']}")
            
        except Exception as e:
            self.logger.error(f"Error updating YAML config: {e}")
            sys.exit(1)
    
    def start_campy_acquire(self):
        """Start campy-acquire process"""
        self.logger.info("Starting campy-acquire...")
        
        try:
            cmd = ['campy-acquire', self.args.config]
            
            self.campy_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            self.logger.info(f"campy-acquire started (PID: {self.campy_process.pid})")
            
        except Exception as e:
            self.logger.error(f"Error starting campy-acquire: {e}")
            sys.exit(1)
    
    def start_arduino_trigger(self):
        """Start Arduino trigger process"""
        self.logger.info(f"Starting Arduino trigger at {self.args.framerate} Hz...")
        
        try:
            cmd = [
                'python', 'utils/arduino_trigger.py',
                str(self.args.framerate),
                self.args.arduino_port,
                '-p', str(self.args.arduino_pin)
            ]
            
            self.arduino_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            self.logger.info(f"Arduino trigger started (PID: {self.arduino_process.pid})")
            
        except Exception as e:
            self.logger.error(f"Error starting Arduino trigger: {e}")
            self.logger.error("Stopping campy-acquire...")
            if self.campy_process:
                self.campy_process.terminate()
            sys.exit(1)
    
    def monitor_campy_process(self):
        """Monitor campy-acquire process until completion"""
        self.logger.info("Monitoring recording process...")
        self.logger.info(f"Expected duration: {self.args.duration} seconds")
        
        try:
            start_time = time.time()
            
            # Read output in real-time
            while True:
                # Check if process has terminated
                if self.campy_process.poll() is not None:
                    break
                
                # Read output line
                line = self.campy_process.stdout.readline()
                if line:
                    self.logger.info(f"[campy-acquire] {line.strip()}")
                
                # Safety timeout (duration + 60 seconds buffer)
                elapsed = time.time() - start_time
                if elapsed > (self.args.duration + 60):
                    self.logger.warning("Recording exceeded expected duration + buffer")
                    break
                
                time.sleep(0.1)
            
            # Get return code
            return_code = self.campy_process.wait()
            
            if return_code == 0:
                self.logger.info("campy-acquire completed successfully")
            else:
                self.logger.error(f"campy-acquire exited with code {return_code}")
            
        except Exception as e:
            self.logger.error(f"Error monitoring campy-acquire: {e}")
    
    def stop_arduino_trigger(self):
        """Stop Arduino trigger process"""
        self.logger.info("Stopping Arduino trigger...")
        
        try:
            if self.arduino_process and self.arduino_process.poll() is None:
                # Send SIGINT (Ctrl+C) for graceful shutdown
                self.arduino_process.send_signal(signal.SIGINT)
                
                # Wait for process to exit
                try:
                    self.arduino_process.wait(timeout=5)
                    self.logger.info("Arduino trigger stopped gracefully")
                except subprocess.TimeoutExpired:
                    self.logger.warning("Arduino trigger did not stop gracefully, terminating...")
                    self.arduino_process.terminate()
                    self.arduino_process.wait(timeout=5)
                
        except Exception as e:
            self.logger.error(f"Error stopping Arduino trigger: {e}")
    
    def verify_synchronization(self):
        """Run synchronization verification"""
        self.logger.info("Verifying camera synchronization...")
        
        try:
            cmd = [
                'python', 'utils/cal_frametime_dif.py',
                self.args.output
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.logger.info("Synchronization verification completed")
                # Log the output
                for line in result.stdout.split('\n'):
                    if line.strip():
                        self.logger.info(f"[sync-check] {line}")
            else:
                self.logger.warning("Synchronization verification encountered issues")
                self.logger.warning(result.stderr)
                
        except Exception as e:
            self.logger.error(f"Error running synchronization check: {e}")
    
    def cleanup(self):
        """Cleanup temporary files and processes"""
        self.logger.info("Cleaning up...")
        
        # Stop processes if still running
        if self.arduino_process and self.arduino_process.poll() is None:
            try:
                self.arduino_process.terminate()
                self.arduino_process.wait(timeout=5)
            except:
                pass
        
        if self.campy_process and self.campy_process.poll() is None:
            try:
                self.campy_process.terminate()
                self.campy_process.wait(timeout=5)
            except:
                pass
        
        # Remove temporary PFS file
        if self.temp_pfs_path and os.path.exists(self.temp_pfs_path):
            try:
                os.remove(self.temp_pfs_path)
                self.logger.info(f"Removed temporary PFS file: {self.temp_pfs_path}")
            except Exception as e:
                self.logger.warning(f"Could not remove temp PFS file: {e}")
    
    def run(self):
        """Main workflow execution"""
        try:
            # Setup
            self.setup_logging()
            self.validate_environment()
            self.validate_inputs()
            
            # Convert PFS and extract resolution
            converted_pfs = self.convert_pfs()
            width, height = self.extract_resolution_from_pfs(converted_pfs)
            
            # Update configuration
            self.update_yaml_config(width, height)
            
            # Start recording
            self.start_campy_acquire()
            
            # Wait for initialization
            self.logger.info("Waiting 5 seconds for camera initialization...")
            time.sleep(5)
            
            # Start trigger
            self.start_arduino_trigger()
            
            # Monitor recording
            self.monitor_campy_process()
            
            # Stop trigger
            self.stop_arduino_trigger()
            
            # Verify synchronization
            self.verify_synchronization()
            
            # Success
            self.logger.info("=" * 60)
            self.logger.info("Recording Complete!")
            self.logger.info(f"Videos saved to: {self.args.output}")
            self.logger.info("=" * 60)
            
        except Exception as e:
            self.logger.error(f"Fatal error: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            sys.exit(1)
        
        finally:
            # Cleanup
            if not self.interrupted:
                self.cleanup()


def parse_arguments():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description='Automated multi-camera recording with campy',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s --pfs configs/60fps_5k_expo.pfs --config configs/4cams.yaml \\
           --output /home/user/Videos/test --framerate 60 --duration 20 \\
           --arduino-port /dev/ttyACM0

  %(prog)s --pfs configs/my_settings.pfs --config configs/my_config.yaml \\
           --output /home/user/Videos/recording --framerate 120 --duration 300 \\
           --arduino-port /dev/ttyUSB0 --arduino-pin 3 \\
           --log-file my_recording.log
        '''
    )
    
    parser.add_argument('--pfs', required=True,
                       help='Camera settings PFS file path')
    parser.add_argument('--config', required=True,
                       help='Recording configuration YAML file path')
    parser.add_argument('--output', required=True,
                       help='Output video folder path')
    parser.add_argument('--framerate', type=int, required=True,
                       help='Recording frame rate in Hz')
    parser.add_argument('--duration', type=int, required=True,
                       help='Recording duration in seconds')
    parser.add_argument('--arduino-port', required=True,
                       help='Arduino serial port (e.g., /dev/ttyACM0 or COM3)')
    parser.add_argument('--arduino-pin', type=int, default=2,
                       help='Arduino trigger pin number (default: 2)')
    parser.add_argument('--log-file', type=str, default=None,
                       help='Log file path (default: campy_recording_<timestamp>.log)')
    
    return parser.parse_args()


def main():
    """Main entry point"""
    args = parse_arguments()
    automation = CampyRecordingAutomation(args)
    automation.run()


if __name__ == "__main__":
    main()

