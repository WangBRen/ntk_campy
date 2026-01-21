# Quick Start Guide: Multi-Camera Synchronized Recording

This guide walks you through the complete workflow for recording synchronized video from multiple cameras using `campy-acquire`.

---

## Automated Recording Script (Recommended)

For convenience, use the automated script `run_campy_recording.py` that handles the entire workflow automatically:

```bash
conda activate campy

python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/my_recording \
  --framerate 60 \
  --duration 300 \
  --arduino-port /dev/ttyACM0 \
  --arduino-pin 2
```

This script automatically:
- Converts PFS file format
- Updates YAML configuration with your parameters
- Starts campy-acquire
- Triggers Arduino after 5-second initialization
- Monitors recording process
- Verifies synchronization
- Cleans up temporary files
- Creates detailed log file

**For manual control or troubleshooting, see the detailed workflow below.**

---

## Table of Contents
1. [Environment Setup](#1-environment-setup)
2. [Camera Configuration](#2-camera-configuration)
3. [YAML Configuration](#3-yaml-configuration)
4. [Recording Workflow](#4-recording-workflow)
5. [Verify Synchronization](#5-verify-synchronization)
6. [Troubleshooting](#troubleshooting)
7. [Automated Script Reference](#automated-script-reference)

---

## 1. Environment Setup

Before starting, activate the conda environment where campy is installed:

```bash
conda activate campy
```

**Verify installation:**
```bash
campy-acquire --help
```

Expected output should show available command-line options for campy-acquire.

---

## 2. Camera Configuration

### 2.1 Configure Camera Settings in Pylon Viewer

1. Open **Pylon Viewer** software
2. Connect and configure each camera with desired settings (exposure, gain, resolution, etc.)

### 2.2 Configure Trigger Mode (CRITICAL)

**Important:** All cameras must be configured for hardware triggering.

Set the following parameters in Pylon Viewer:

- **Trigger Mode**: `On`
- **Trigger Source**: `Line 1`
- **Trigger Selector**: `Frame Start`

### 2.3 Save Camera Features

1. In Pylon Viewer, save camera features as a `.pfs` file
2. Note the **Width** and **Height** values from your configuration

**Example:**
- Save as: `configs/my_camera_settings.pfs`
- Resolution: 1184 x 1024

### 2.4 Convert PFS File Format

Due to format differences between Pylon Viewer versions, convert the `.pfs` file:

```bash
python utils/convert_pfs.py -i configs/my_camera_settings.pfs -o configs/my_camera_settings_converted.pfs
```

**Example output:**
```
2025-11-20 10:30:15 - INFO - Successfully converted 45 lines.
2025-11-20 10:30:15 - INFO - Output saved to: configs/my_camera_settings_converted.pfs
```

---

## 3. YAML Configuration

Create or modify a configuration file (use `configs/4cams.yaml` as template).

### 3.1 Critical Parameters

#### Camera Settings
```yaml
numCams: 4                                    # Number of cameras
cameraSelection: [0,1,2,3]                   # Camera indices
cameraNames: ["Camera1","Camera2","Camera3","Camera4"]  # Camera identifiers
cameraMake: "basler"
cameraSettings: "./configs/my_camera_settings_converted.pfs"
```

#### Video Settings
```yaml
videoFolder: "/home/user/Videos/my_recording"
videoFilename: "0.mp4"
frameRate: 60                                # Must match trigger frequency
frameWidth: 1184                             # Must match PFS width
frameHeight: 1024                            # Must match PFS height
recTimeInSec: 20                             # Recording duration
```

#### GPU Assignment
```yaml
gpuID: [1,1,1,1]                             # One GPU per camera
gpuMake: "nvidia"                            # "nvidia", "amd", or "intel"
```

### 3.2 Array Length Consistency

**IMPORTANT:** These arrays must all have the same length as `numCams`:

- `cameraSelection`: `[0,1,2,3]` → 4 elements
- `cameraNames`: `["Camera1","Camera2","Camera3","Camera4"]` → 4 elements
- `gpuID`: `[1,1,1,1]` → 4 elements

### 3.3 Example Configuration

See `configs/4cams.yaml` for a complete working example.

---

## 4. Recording Workflow

### Step 1: Initialize Camera Recording

Start the camera acquisition system. This will initialize cameras and wait for hardware trigger:

```bash
campy-acquire configs/my_config.yaml
```

**Expected output:**
```
Initializing 4 cameras...
Camera1: Connected [Serial: 12345678]
Camera2: Connected [Serial: 12345679]
Camera3: Connected [Serial: 12345680]
Camera4: Connected [Serial: 12345681]
Waiting for trigger signal...
```

**Note:** Keep this terminal window running. Cameras are now waiting for Arduino trigger.

### Step 2: Start Hardware Trigger

In a **new terminal window**, start the Arduino trigger:

```bash
python utils/arduino_trigger.py <frequency> <port> -p <pin>
```

**Example:**
```bash
python utils/arduino_trigger.py 60 /dev/ttyACM0 -p 2
```

- `60`: Trigger frequency in Hz (must match `frameRate` in YAML)
- `/dev/ttyACM0`: Serial port (Linux) or `COM3` (Windows)
- `-p 2`: Arduino digital pin number (default: 2)

**Expected output:**
```
Connected to Arduino on /dev/ttyACM0
Arduino Precision Square Wave Controller
==================================================
Target Frequency: 60 Hz
Serial Port: /dev/ttyACM0
Output Pin: 2
Baudrate: 9600
==================================================

Starting square wave generation...
Press Ctrl+C to stop and exit

Arduino: Square wave started at 60 Hz on pin 2
```

### Step 3: Recording in Progress

The `campy-acquire` terminal should now show:

```
Recording started...
Frame: 1200/1200 (100%)
Camera1: 60.01 fps
Camera2: 60.01 fps
Camera3: 60.01 fps
Camera4: 60.01 fps
```

### Step 4: Stop Recording

The recording will automatically stop after `recTimeInSec` seconds, or you can manually stop:

1. Press `Ctrl+C` in the **arduino_trigger.py** terminal
2. Wait for **campy-acquire** to finish processing
3. Press `Ctrl+C` in the **campy-acquire** terminal if needed

<!-- **Important:** Always stop the trigger before stopping campy-acquire. -->

---

## 5. Verify Synchronization

After recording completes, verify that cameras are synchronized.

### 5.1 Check Output Structure

Videos are saved in the following structure:

```
<videoFolder>/
├── Camera1/
│   ├── 0.mp4           (1184x1024 @ 60fps)
│   ├── frametimes.npy
│   ├── frametimes.mat
│   └── metadata.csv
├── Camera2/
│   ├── 0.mp4
│   ├── frametimes.npy
│   ├── frametimes.mat
│   └── metadata.csv
├── Camera3/
│   └── ...
└── Camera4/
    └── ...
```

### 5.2 Validate Synchronization

Use the frame time difference calculator:

```bash
python utils/cal_frametime_dif.py /home/user/Videos/5min_video
```

**Example output:**
```
Scanning for camera directories in: /home/user/Videos/5min_video/
Found 4 camera(s): ['Camera1', 'Camera2', 'Camera3', 'Camera4']

Reference camera: Camera1

Camera1: loaded 18000 frames
Camera2: loaded 18000 frames
Camera3: loaded 18000 frames
Camera4: loaded 18000 frames

Using first 18000 frames for comparison

Synchronization summary (relative to Camera1):
         mean_diff  std_diff  max_abs_diff  min_diff  max_diff
Camera1   0.000000  0.000000      0.000000       0.0  0.000000
Camera2   0.515659  0.295351      1.023732       0.0  1.023732
Camera3   0.856755  0.498911      1.724031       0.0  1.724031
Camera4   0.992672  0.581477      2.008962       0.0  2.008962
```

**Interpretation:**
- Values are in microseconds (ms) by default
- `mean_diff`: Average time offset from reference camera
- `std_diff`: Synchronization stability
- `max_abs_diff`: Maximum synchronization error

**Good synchronization:** `max_abs_diff` < 15 ms for 60 fps recording

### 5.3 Advanced Options

Specify reference camera:
```bash
python utils/cal_frametime_dif.py /home/user/Videos/my_recording --reference Camera2
```

Change time units to milliseconds:
```bash
python utils/cal_frametime_dif.py /home/user/Videos/my_recording --unit ms
```

Save detailed differences:
```bash
python utils/cal_frametime_dif.py /home/user/Videos/my_recording --save-output
```

---

## Troubleshooting

### Camera Detection Issues

**Problem:** Cameras not detected or "Camera already in use" error

**Solution:**
1. Close Pylon Viewer software completely
2. Pylon Viewer locks cameras when open - ensure it's fully closed
3. Check camera connections and power
4. Restart the `campy-acquire` command

**Verify cameras are released:**
```bash
# Check if any Pylon processes are running
ps aux | grep -i pylon
```

### Trigger Signal Validation

**Problem:** Cameras initialized but not recording

**Solution:**
1. Verify Arduino connection:
   ```bash
   ls /dev/ttyACM*     # Linux
   ls /dev/ttyUSB*     # Linux alternative
   # Windows: Check Device Manager for COM port
   ```

2. Check trigger signal with oscilloscope:
   - Connect oscilloscope to Arduino pin (default: pin 2)
   - Expected: Square wave at specified frequency (e.g., 60 Hz)
   - Verify voltage levels match camera input requirements

3. Test Arduino connection:
   ```bash
   python utils/arduino_trigger.py 10 /dev/ttyACM0  # Test with 10 Hz
   ```

### Frame Rate Mismatch

**Problem:** Recorded video frame rate doesn't match expected

**Solution:**
1. Ensure `frameRate` in YAML matches trigger frequency
2. Verify Arduino trigger frequency with oscilloscope
3. Check that cameras can sustain the requested frame rate at given resolution

### Resolution Mismatch

**Problem:** Video encoding fails or incorrect resolution

**Solution:**
1. Verify `frameWidth` and `frameHeight` in YAML match PFS file settings
2. Re-check camera settings in Pylon Viewer
3. Ensure converted PFS file is being used (not original)

### GPU Encoding Errors

**Problem:** FFmpeg encoding fails

**Solution:**
1. Verify GPU is available:
   ```bash
   nvidia-smi  # For Nvidia GPUs
   ```

2. Check `gpuID` array in YAML matches available GPUs
3. Verify FFmpeg has GPU encoding support:
   ```bash
   ffmpeg -encoders | grep nvenc  # Nvidia
   ffmpeg -encoders | grep amf    # AMD
   ```

### Out of Sync Recordings

**Problem:** `cal_frametime_dif.py` shows large time differences

**Solution:**
1. Verify all cameras are using hardware trigger (not software trigger)
2. Check trigger cable connections
3. Ensure all cameras have Line 1 configured as trigger source
4. Verify Frame Start is set as trigger selector in all cameras
5. Check that trigger signal quality is good (use oscilloscope)
6. Check `sensorReadMode` in .pfs file is set to `Fast` to acclerate sensor.
7. Check `pixelFormatOutput` is set to `yuv420p` to avoid IO bottleneck.

### Insufficient Disk Space

**Problem:** Recording stops prematurely

**Solution:**
1. Check available disk space:
   ```bash
   df -h /home/user/Videos
   ```

2. Estimate required space:
   - 1184x1024 @ 60fps ≈ 50-100 MB/s per camera
   - 4 cameras, 20 seconds ≈ 4-8 GB total

---

## Quick Reference

### Automated Workflow (Recommended)

```bash
# Activate environment
conda activate campy

# Run automated script
python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/my_recording \
  --framerate 60 \
  --duration 300 \
  --arduino-port /dev/ttyACM0
```

### Manual Recording Workflow

```bash
# 1. Activate environment
conda activate campy

# 2. Convert PFS file (if needed)
python utils/convert_pfs.py -i configs/original.pfs -o configs/converted.pfs

# 3. Edit YAML configuration
vi configs/my_config.yaml

# 4. Start camera acquisition (Terminal 1)
campy-acquire configs/my_config.yaml

# 5. Start trigger (Terminal 2)
python utils/arduino_trigger.py 60 /dev/ttyACM0 -p 2

# 6. After recording, verify sync
python utils/cal_frametime_dif.py /home/user/Videos/my_recording
```

---

## Automated Script Reference

### Overview

The `run_campy_recording.py` script automates the entire recording workflow, eliminating manual steps and reducing potential errors.

### Parameters

| Parameter | Required | Description | Example |
|-----------|----------|-------------|---------|
| `--pfs` | Yes | Camera settings PFS file | `configs/60fps_5k_expo.pfs` |
| `--config` | Yes | Recording configuration YAML | `configs/4cams.yaml` |
| `--output` | Yes | Output video folder | `/home/user/Videos/recording` |
| `--framerate` | Yes | Recording frame rate (Hz) | `60` |
| `--duration` | Yes | Recording duration (seconds) | `300` |
| `--arduino-port` | Yes | Arduino serial port | `/dev/ttyACM0` |
| `--arduino-pin` | No | Arduino trigger pin (default: 2) | `2` |
| `--log-file` | No | Custom log file path | `my_recording.log` |

### Features

**Automatic Configuration:**
- Converts PFS file to compatible format
- Extracts resolution from PFS file
- Updates YAML with all recording parameters
- No manual YAML editing required

**Process Management:**
- Starts campy-acquire in background
- Waits 5 seconds for camera initialization
- Starts Arduino trigger automatically
- Monitors recording progress
- Stops processes gracefully after completion

**Logging:**
- Creates timestamped log file: `campy_recording_YYYYMMDD_HHMMSS.log`
- Logs all output from campy-acquire and Arduino
- Captures synchronization verification results
- Displays to console in real-time

**Safety Features:**
- Validates environment and inputs before starting
- Handles Ctrl+C gracefully (cleans up processes and temp files)
- Automatic timeout protection
- Temporary PFS files cleaned up automatically

### Example Usage

**Basic recording:**
```bash
python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/test_recording \
  --framerate 60 \
  --duration 20 \
  --arduino-port /dev/ttyACM0
```

**Long recording with custom log:**
```bash
python run_campy_recording.py \
  --pfs configs/my_camera_settings.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/experiment_001 \
  --framerate 120 \
  --duration 3600 \
  --arduino-port /dev/ttyUSB0 \
  --arduino-pin 3 \
  --log-file logs/experiment_001.log
```

### Log File Output

The script creates detailed logs with timestamps:

```
[2025-11-22 15:30:00] INFO: ============================================================
[2025-11-22 15:30:00] INFO: Campy Recording Automation Started
[2025-11-22 15:30:00] INFO: ============================================================
[2025-11-22 15:30:00] INFO: Log file: campy_recording_20251122_153000.log
[2025-11-22 15:30:00] INFO: Validating environment...
[2025-11-22 15:30:00] INFO: Conda environment: campy
[2025-11-22 15:30:00] INFO: campy-acquire found: /home/user/anaconda3/envs/campy/bin/campy-acquire
[2025-11-22 15:30:01] INFO: Validating input parameters...
[2025-11-22 15:30:01] INFO: Input validation passed
[2025-11-22 15:30:01] INFO:   PFS File: configs/60fps_5k_expo.pfs
[2025-11-22 15:30:01] INFO:   Config: configs/4cams.yaml
[2025-11-22 15:30:01] INFO:   Output: /home/user/Videos/test_recording
[2025-11-22 15:30:01] INFO:   Frame Rate: 60 Hz
[2025-11-22 15:30:01] INFO:   Duration: 20 seconds
[2025-11-22 15:30:01] INFO: Converting PFS file format...
[2025-11-22 15:30:01] INFO: PFS converted successfully: /tmp/campy_converted_20251122_153001.pfs
[2025-11-22 15:30:01] INFO: Extracting resolution from PFS file...
[2025-11-22 15:30:01] INFO: Extracted resolution: 1184 x 1024
[2025-11-22 15:30:02] INFO: Updating YAML configuration...
[2025-11-22 15:30:02] INFO: YAML configuration updated successfully
[2025-11-22 15:30:02] INFO: Starting campy-acquire...
[2025-11-22 15:30:02] INFO: campy-acquire started (PID: 12345)
[2025-11-22 15:30:02] INFO: Waiting 5 seconds for camera initialization...
[2025-11-22 15:30:07] INFO: Starting Arduino trigger at 60 Hz...
[2025-11-22 15:30:07] INFO: Arduino trigger started (PID: 12346)
[2025-11-22 15:30:07] INFO: Monitoring recording process...
[2025-11-22 15:30:08] INFO: [campy-acquire] Initializing 4 cameras...
[2025-11-22 15:30:10] INFO: [campy-acquire] Recording started...
[2025-11-22 15:30:30] INFO: [campy-acquire] Recording completed
[2025-11-22 15:30:31] INFO: campy-acquire completed successfully
[2025-11-22 15:30:31] INFO: Stopping Arduino trigger...
[2025-11-22 15:30:31] INFO: Arduino trigger stopped gracefully
[2025-11-22 15:30:31] INFO: Verifying camera synchronization...
[2025-11-22 15:30:33] INFO: [sync-check] Found 4 camera(s): ['Camera1', 'Camera2', 'Camera3', 'Camera4']
[2025-11-22 15:30:33] INFO: [sync-check] Synchronization summary (relative to Camera1):
[2025-11-22 15:30:33] INFO: [sync-check] Camera1: max_abs_diff = 0.00 μs
[2025-11-22 15:30:33] INFO: [sync-check] Camera2: max_abs_diff = 1.02 μs
[2025-11-22 15:30:33] INFO: Synchronization verification completed
[2025-11-22 15:30:33] INFO: Cleaning up...
[2025-11-22 15:30:33] INFO: Removed temporary PFS file: /tmp/campy_converted_20251122_153001.pfs
[2025-11-22 15:30:33] INFO: ============================================================
[2025-11-22 15:30:33] INFO: Recording Complete!
[2025-11-22 15:30:33] INFO: Videos saved to: /home/user/Videos/test_recording
[2025-11-22 15:30:33] INFO: ============================================================
```

### Interrupting the Script

Press `Ctrl+C` to stop recording gracefully:
- Arduino trigger stops immediately
- campy-acquire completes current frame processing
- Temporary files are cleaned up
- Partial recordings are preserved

### Troubleshooting Script Issues

**Script fails immediately:**
- Ensure conda environment is activated: `conda activate campy`
- Check all file paths are correct
- Verify Arduino port exists: `ls /dev/ttyACM*`

**Recording doesn't start:**
- Check log file for detailed error messages
- Verify cameras are not locked by Pylon Viewer
- Ensure Arduino is connected and responsive

**Synchronization issues:**
- Review troubleshooting section above
- Check log file for timing information
- Verify trigger signal with oscilloscope

---

## Additional Resources

- Main documentation: `README.md`
- Example configurations: `configs/`
- Utility scripts: `utils/`

For installation instructions and hardware requirements, see `README.md`.

