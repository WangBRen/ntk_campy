"""
Arduino Controller
Manages Arduino serial communication for hardware trigger
"""

from PyQt6.QtCore import QObject, pyqtSignal
import serial
import serial.tools.list_ports
import time
import logging
import platform


class ArduinoController(QObject):
    """Controls Arduino for camera hardware trigger"""
    
    # Signals
    connected = pyqtSignal(str)  # port
    disconnected = pyqtSignal()
    trigger_started = pyqtSignal(int)  # frequency
    trigger_stopped = pyqtSignal()
    ports_enumerated = pyqtSignal(list)  # list of available ports
    error_occurred = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.arduino = None
        self.is_connected = False
        self.is_triggering = False
        self.current_port = None
        self.current_frequency = 0
        self.current_pin = 2  # Default pin
    
    def enumerate_ports(self) -> list:
        """
        Enumerate available serial ports
        Returns list of port descriptions
        """
        try:
            ports = []
            available_ports = serial.tools.list_ports.comports()
            
            for port in available_ports:
                # Format: "port - description"
                port_info = {
                    'port': port.device,
                    'description': port.description,
                    'hwid': port.hwid
                }
                
                # Filter for Arduino-like devices
                desc_lower = port.description.lower()
                if any(keyword in desc_lower for keyword in ['arduino', 'usb', 'serial', 'acm', 'ch340']):
                    ports.append(port_info)
            
            # If no Arduino-like ports found, include all ports
            if not ports:
                ports = [
                    {
                        'port': port.device,
                        'description': port.description,
                        'hwid': port.hwid
                    }
                    for port in available_ports
                ]
            
            self.ports_enumerated.emit(ports)
            return ports
            
        except Exception as e:
            error_msg = f"Failed to enumerate serial ports: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return []
    
    def connect(self, port: str, baud_rate: int = 9600) -> bool:
        """
        Connect to Arduino on specified port
        
        Args:
            port: Serial port (e.g., '/dev/ttyACM0' or 'COM3')
            baud_rate: Baud rate (default 9600)
        
        Returns:
            True if connection successful
        """
        try:
            if self.is_connected:
                self.disconnect()
            
            # Open serial connection
            self.arduino = serial.Serial(port, baud_rate, timeout=2)
            time.sleep(2)  # Wait for Arduino to reset after connection
            
            self.is_connected = True
            self.current_port = port
            
            logging.info(f"Connected to Arduino on {port}")
            self.connected.emit(port)
            
            # Read any initial messages
            while self.arduino.in_waiting > 0:
                try:
                    response = self.arduino.readline().decode().strip()
                    logging.debug(f"Arduino: {response}")
                except:
                    pass
            
            return True
            
        except serial.SerialException as e:
            error_msg = f"Failed to connect to Arduino on {port}: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
        except Exception as e:
            error_msg = f"Unexpected error connecting to Arduino: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def disconnect(self):
        """Disconnect from Arduino"""
        try:
            if self.is_triggering:
                self.stop_trigger()
            
            if self.arduino and self.arduino.is_open:
                self.arduino.close()
                logging.info("Disconnected from Arduino")
            
            self.is_connected = False
            self.current_port = None
            self.disconnected.emit()
            
        except Exception as e:
            logging.error(f"Error disconnecting Arduino: {e}")
    
    def start_trigger(self, frequency: float, pin: int = 2) -> bool:
        """
        Start hardware trigger square wave
        
        Args:
            frequency: Trigger frequency in Hz
            pin: Digital pin number (default 2)
        
        Returns:
            True if trigger started successfully
        """
        try:
            if not self.is_connected:
                self.error_occurred.emit("Arduino not connected")
                return False
            
            if self.is_triggering:
                self.stop_trigger()
                time.sleep(0.1)
            
            # Send square wave command
            freq_int = int(round(frequency))
            command = f"SQWAVE,{pin},{freq_int}\n"
            self.arduino.write(command.encode())
            
            logging.info(f"Sent Arduino command: {command.strip()}")
            
            # Wait for and read response
            time.sleep(0.5)
            response_received = False
            while self.arduino.in_waiting > 0:
                try:
                    response = self.arduino.readline().decode().strip()
                    logging.info(f"Arduino response: {response}")
                    response_received = True
                except:
                    pass
            
            self.is_triggering = True
            self.current_frequency = freq_int
            self.current_pin = pin
            
            self.trigger_started.emit(freq_int)
            return True
            
        except Exception as e:
            error_msg = f"Failed to start Arduino trigger: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def stop_trigger(self) -> bool:
        """
        Stop hardware trigger and reset pin to LOW
        
        Returns:
            True if trigger stopped successfully
        """
        try:
            if not self.is_connected:
                return True
            
            if not self.is_triggering:
                return True
            
            # Send stop command
            command = "STOP\n"
            self.arduino.write(command.encode())
            
            logging.info("Sent Arduino STOP command")
            
            # Wait for and read response
            time.sleep(0.5)
            while self.arduino.in_waiting > 0:
                try:
                    response = self.arduino.readline().decode().strip()
                    logging.info(f"Arduino response: {response}")
                except:
                    pass
            
            self.is_triggering = False
            self.current_frequency = 0
            
            self.trigger_stopped.emit()
            return True
            
        except Exception as e:
            error_msg = f"Failed to stop Arduino trigger: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def calibrate(self, calibration_factor: float) -> bool:
        """
        Send calibration factor to Arduino
        
        Args:
            calibration_factor: Clock calibration (measured_freq / target_freq)
        
        Returns:
            True if calibration sent successfully
        """
        try:
            if not self.is_connected:
                self.error_occurred.emit("Arduino not connected")
                return False
            
            command = f"CALIBRATE,{calibration_factor:.6f}\n"
            self.arduino.write(command.encode())
            
            logging.info(f"Sent Arduino calibration: {command.strip()}")
            
            # Wait for and read response
            time.sleep(0.5)
            while self.arduino.in_waiting > 0:
                try:
                    response = self.arduino.readline().decode().strip()
                    logging.info(f"Arduino response: {response}")
                except:
                    pass
            
            return True
            
        except Exception as e:
            error_msg = f"Failed to calibrate Arduino: {e}"
            logging.error(error_msg)
            self.error_occurred.emit(error_msg)
            return False
    
    def get_default_port(self) -> str:
        """
        Get default Arduino port based on platform
        
        Returns:
            Default port string or empty string if not found
        """
        system = platform.system()
        
        if system == "Linux":
            # Try common Linux Arduino ports
            candidates = ["/dev/ttyACM0", "/dev/ttyUSB0", "/dev/ttyACM1"]
        elif system == "Windows":
            # Try common Windows COM ports
            candidates = ["COM3", "COM4", "COM5"]
        elif system == "Darwin":  # macOS
            candidates = ["/dev/cu.usbmodem*", "/dev/cu.usbserial*"]
        else:
            return ""
        
        # Check which ports actually exist
        available_ports = [p.device for p in serial.tools.list_ports.comports()]
        
        for candidate in candidates:
            if candidate in available_ports:
                return candidate
        
        # Return first available port if no default found
        if available_ports:
            return available_ports[0]
        
        return ""
    
    def get_status(self) -> dict:
        """Get current Arduino status"""
        return {
            'connected': self.is_connected,
            'triggering': self.is_triggering,
            'port': self.current_port,
            'frequency': self.current_frequency,
            'pin': self.current_pin
        }

