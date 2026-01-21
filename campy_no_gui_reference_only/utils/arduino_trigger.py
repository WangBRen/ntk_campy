#!/usr/bin/env python3
"""
Python script to control Arduino via serial port
Generates adjustable frequency square wave on digital pin 2
Resets pin to LOW when script is terminated

Usage:
    python arduino_trigger.py <frequency>
    python arduino_trigger.py <frequency> <port>
    
Example:
    python arduino_trigger.py 60
    python arduino_trigger.py 60 /dev/ttyACM0
"""

import serial
import time
import sys
import signal
import threading
import argparse

def setup_arduino_connection(port='/dev/ttyACM0', baudrate=9600):
    """
    Setup serial connection to Arduino
    """
    try:
        arduino = serial.Serial(port, baudrate, timeout=2)
        time.sleep(2)  # Wait for Arduino to reset
        print(f"Connected to Arduino on {port}")
        return arduino
    except serial.SerialException as e:
        print(f"Error: Could not open serial port {port}")
        print(f"Details: {e}")
        sys.exit(1)

def send_square_wave_command(arduino, frequency=80, pin=2):
    """
    Send command to Arduino to generate square wave
    
    Args:
        arduino: Serial connection object
        frequency: Target frequency in Hz (can be float for decimal precision)
        pin: Arduino digital pin number
    """
    # Convert frequency to integer for Arduino command
    freq_int = int(round(frequency))
    command = f"SQWAVE,{pin},{freq_int}\n"
    arduino.write(command.encode())
    print(f"Sent command: {command.strip()}")

    # Wait for response
    time.sleep(0.5)
    while arduino.in_waiting > 0:
        response = arduino.readline().decode().strip()
        print(f"Arduino response: {response}")

def send_stop_command(arduino):
    """
    Send command to Arduino to stop square wave and reset pin to LOW
    """
    try:
        command = "STOP\n"
        arduino.write(command.encode())
        print("Sent STOP command - resetting pin 2 to LOW")

        # Wait for response
        time.sleep(0.5)
        while arduino.in_waiting > 0:
            response = arduino.readline().decode().strip()
            print(f"Arduino response: {response}")
    except:
        print("Error sending STOP command")

def send_calibrate_command(arduino, calibration_factor):
    """
    Send calibration factor to Arduino
    
    Args:
        arduino: Serial connection object
        calibration_factor: Clock calibration factor (measured_freq / target_freq)
    """
    command = f"CALIBRATE,{calibration_factor:.6f}\n"
    arduino.write(command.encode())
    print(f"Sent calibration command: {command.strip()}")

    # Wait for response
    time.sleep(0.5)
    while arduino.in_waiting > 0:
        response = arduino.readline().decode().strip()
        print(f"Arduino response: {response}")

def cleanup(arduino):
    """
    Cleanup function to reset Arduino before exit
    """
    print("\nCleaning up...")
    if arduino and arduino.is_open:
        send_stop_command(arduino)
        arduino.close()
        print("Serial connection closed")
    sys.exit(0)

def signal_handler(signum, frame):
    """
    Handle interrupt signals
    """
    raise KeyboardInterrupt

def read_serial_messages(arduino):
    """
    Read and display incoming serial messages from Arduino
    """
    while arduino and arduino.is_open:
        try:
            if arduino.in_waiting > 0:
                response = arduino.readline().decode().strip()
                if response:
                    print(f"Arduino: {response}")
        except:
            break

def get_frequency_input():
    """
    Get frequency input from user with validation
    """
    while True:
        try:
            freq_input = input("Enter frequency in Hz (1-1000) or 'q' to quit: ").strip()

            if freq_input.lower() == 'q':
                return None

            frequency = int(freq_input)

            if 1 <= frequency <= 1000:
                return frequency
            else:
                print("Error: Frequency must be between 1 and 1000 Hz")

        except ValueError:
            print("Error: Please enter a valid number")
        except KeyboardInterrupt:
            return None

def parse_arguments():
    """
    Parse command-line arguments
    """
    parser = argparse.ArgumentParser(
        description='Control Arduino to generate precise square wave',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s 60                    # Generate 60Hz square wave on /dev/ttyACM0
  %(prog)s 120 /dev/ttyUSB0      # Generate 120Hz square wave on /dev/ttyUSB0
  %(prog)s 60 COM3               # Generate 60Hz square wave on COM3 (Windows)
        '''
    )
    
    parser.add_argument('frequency', type=float,
                        help='Target frequency in Hz (1-8000)')
    parser.add_argument('port', nargs='?', default='/dev/ttyACM0',
                        help='Serial port (default: /dev/ttyACM0)')
    parser.add_argument('-p', '--pin', type=int, default=2,
                        help='Arduino digital pin (default: 2)')
    parser.add_argument('-b', '--baudrate', type=int, default=9600,
                        help='Serial baudrate (default: 9600)')
    parser.add_argument('-c', '--calibrate', type=float, default=None,
                        help='Clock calibration factor (e.g., 1.000667 if measuring 60.04Hz for 60Hz target)')
    
    args = parser.parse_args()
    
    # Validate frequency
    if args.frequency <= 0 or args.frequency > 8000:
        parser.error("Frequency must be between 1 and 8000 Hz")
    
    # Validate pin
    if args.pin < 2 or args.pin > 13:
        parser.error("Pin must be between 2 and 13")
    
    return args

def main():
    # Parse command-line arguments
    args = parse_arguments()
    
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    arduino = None
    try:
        # Connect to Arduino
        arduino = setup_arduino_connection(args.port, args.baudrate)

        # Start serial reader thread
        serial_thread = threading.Thread(target=read_serial_messages, args=(arduino,), daemon=True)
        serial_thread.start()

        print("Arduino Precision Square Wave Controller")
        print("=" * 50)
        print(f"Target Frequency: {args.frequency} Hz")
        print(f"Serial Port: {args.port}")
        print(f"Output Pin: {args.pin}")
        print(f"Baudrate: {args.baudrate}")
        if args.calibrate:
            print(f"Calibration Factor: {args.calibrate:.6f}")
        print("=" * 50)
        
        # Send calibration command if provided
        if args.calibrate:
            print("\nSetting calibration factor...")
            send_calibrate_command(arduino, args.calibrate)
            time.sleep(0.5)
        
        print("\nStarting square wave generation...")
        print("Press Ctrl+C to stop and exit\n")

        # Send the square wave command with specified frequency
        send_square_wave_command(arduino, frequency=args.frequency, pin=args.pin)

        # Keep running until interrupted
        while True:
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nProgram interrupted by user")
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if arduino:
            cleanup(arduino)

if __name__ == "__main__":
    main()
