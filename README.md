# CamPy - Multi-Camera Recording System

[![Version](https://img.shields.io/badge/version-2.0.1-blue.svg)](https://github.com/ksseverson57/campy)
[![Python](https://img.shields.io/badge/python-3.7%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Python package for synchronized multi-camera video recording with **real-time hardware-accelerated video compression** and debayering using FFmpeg. Now featuring a **professional PyQt6 GUI** for easy camera management and recording.

## 🎯 Key Features

- **🖥️ Modern GUI Interface**: PyQt6-based application with intuitive controls
- **📹 Multi-Camera Support**: Record from multiple Basler/FLIR cameras simultaneously
- **⚡ Hardware Acceleration**: GPU-accelerated video encoding (Nvidia/AMD/Intel)
- **🔄 Synchronized Recording**: Hardware trigger support via Arduino for frame-perfect sync
- **📊 Live Preview**: Real-time camera streaming with configurable frame rates
- **💾 Flexible Configuration**: Save/load recording presets, YAML compatibility
- **🎚️ Per-Camera Control**: Individual camera settings and GPU assignment
- **📈 Metadata Generation**: Automatic frametimes and recording metadata export

## 🎬 Two Interfaces Available

### 1. **GUI Application** (Recommended)
Professional graphical interface with:
- Live camera preview in 2x2 grid
- Point-and-click camera configuration
- Visual feedback and progress indicators
- Collapsible sidebars and resizable panels

### 2. **Command-Line Interface**
Traditional CLI for automation and scripting

---

## 📋 Table of Contents

- [Hardware/Software Requirements](#hardwaresoftware-requirements)
- [Installation](#installation)
- [Quick Start - GUI](#quick-start---gui)
- [Quick Start - CLI](#quick-start---cli)
- [GUI Features](#gui-features)
- [Configuration](#configuration)
- [Arduino Trigger Setup](#arduino-trigger-setup)
- [Advanced Usage](#advanced-usage)
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)
- [Authors & Credits](#authors--credits)

---

## 💻 Hardware/Software Requirements

### Required
- **Cameras**: Basler and/or FLIR machine vision camera(s)
- **OS**: Windows 10/11 or Linux (Ubuntu 20.04+)
- **Python**: 3.7 or higher
- **FFmpeg**: With hardware encoding support

### Optional
- **GPU**: Nvidia/AMD/Intel for hardware encoding
  - See [Nvidia GPU Support Matrix](https://developer.nvidia.com/video-encode-decode-gpu-support-matrix)
- **Arduino/Teensy**: For synchronized triggering across cameras

---

## 🚀 Installation

### Step 1: Update Graphics Drivers
Ensure you have the latest GPU drivers for hardware encoding support.

### Step 2: Create Python Environment
```bash
# Using Anaconda (recommended)
conda create -n campy python=3.7 imageio-ffmpeg matplotlib -c conda-forge
conda activate campy
pip install -U setuptools
```

### Step 3: Install Camera Software

#### For Basler Cameras:
1. Install [Basler Pylon](https://www.baslerweb.com/en/downloads/software-downloads/) with Developer options
2. Install pypylon:

**Windows:**
```bash
pip install pypylon
```

**Linux:**
```bash
conda install swig
git clone https://github.com/basler/pypylon.git
python ./pypylon/setup.py install
```

#### For FLIR Cameras:
1. Download and install [Spinnaker SDK](https://www.flir.com/support-center/iis/machine-vision/downloads/spinnaker-sdk-and-firmware-download/)
2. Install PySpin wheel (included in Spinnaker download):
```bash
pip3 install spinnaker_python-*.whl
```

### Step 4: Install CamPy
```bash
git clone https://github.com/ksseverson57/campy.git
cd campy
pip install -e .
```

---

## 🎮 Quick Start - GUI

### Launch GUI Application
```bash
campy-gui
```

### Basic Workflow

1. **📷 Detect Cameras**
   - Click **Refresh** button to enumerate connected cameras
   - Cameras appear in left sidebar (grey = disconnected)

2. **🔌 Connect to Camera**
   - Select camera from list
   - Configure settings (optional):
     - Load `.pfs` file (Pylon settings)
     - Set frame dimensions
     - Set display/recording frame rates
   - Click **Connect** button
   - Camera name turns black when connected

3. **👁️ Preview Stream**
   - Click **Stream** to start live preview
   - Video appears in 2x2 grid
   - Adjust display FPS if needed
   - Click **Stop Stream** when done

4. **🎬 Record Video**
   - Connect all desired cameras
   - Configure recording settings (right sidebar):
     - Output directory and filename
     - Recording duration (fixed or manual)
     - Codec and quality settings
     - GPU assignments per camera
   - Enable Arduino trigger (optional)
   - Click **START RECORDING**
   - Click **STOP RECORDING** to finish

5. **💾 Save Configuration**
   - File → Save Configuration
   - Load saved presets anytime
   - Import/export YAML configs for CLI compatibility

### GUI Screenshot Overview
```
┌─────────────────────────────────────────────────────────────────────┐
│ CamPy - Multi-Camera Recording System                   [_][□][×]   │
├─────────────────────────────────────────────────────────────────────┤
│ [Connect] [Stream] [Load] [Save] [Refresh] [◧][◨]                  │
├──────────┬───────────────────────────────────────────┬──────────────┤
│ Cameras  │           Camera Preview Grid             │  Recording   │
│ (20%)    │              (2x2 Layout)                 │   (20%)      │
│          │                                            │              │
│ ● Camera1│  ┌─────────────┬─────────────┐           │ Output:      │
│ ● Camera2│  │  Camera1    │  Camera2    │           │ [./videos]   │
│   Camera3│  │  [Live]     │  [Live]     │           │              │
│   Camera4│  │             │             │           │ Duration:    │
│          │  ├─────────────┼─────────────┤           │ [60] sec     │
│ Settings │  │  Camera3    │  Camera4    │           │              │
│          │  │  [No Signal]│  [No Signal]│           │ Quality: [20]│
│ .pfs:    │  │             │             │           │              │
│ [Browse] │  └─────────────┴─────────────┘           │ GPU Assign:  │
│          │                                            │ Cam1 [GPU0]  │
│ Size:    │                                            │ Cam2 [GPU0]  │
│ 1920x1200│                                            │              │
│          │                                            │ ☑ Arduino    │
│ FPS:     │                                            │ [/dev/ttyACM]│
│ Disp: 10 │                                            │              │
│ Rec:  60 │                                            │ [START       │
│          │                                            │  RECORDING]  │
└──────────┴────────────────────────────────────────────┴──────────────┘
│ Ready | 4 cameras detected | Arduino connected                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## ⌨️ Quick Start - CLI

### Basic Recording
```bash
campy-acquire ./configs/campy_config.yaml
```

### With Arduino Trigger
```bash
# Terminal 1: Start recording
campy-acquire ./configs/campy_config.yaml

# Terminal 2: Start trigger (in separate terminal)
python utils/arduino_trigger.py 60  # 60 Hz trigger frequency
```

### Stop Recording
- Press `Ctrl+C` in the campy-acquire terminal
- Wait for graceful shutdown
- Stop Arduino trigger: Press `Ctrl+C` in trigger terminal

---

## ✨ GUI Features

### Window Management
- **Fullscreen Start**: Opens maximized on current monitor
- **Collapsible Sidebars**: Hide panels to maximize camera view (`Ctrl+1`, `Ctrl+2`)
- **Resizable Panels**: Drag splitter handles to adjust layout (20%-60%-20% default)
- **State Persistence**: Remembers window size, panel widths, collapse state

### Camera Control
- **Auto-Detection**: Enumerate all connected Basler cameras
- **Individual Connection**: Connect/disconnect cameras independently
- **Live Streaming**: Software trigger mode with adjustable FPS
- **Multi-Camera Preview**: Up to 4 cameras in 2x2 grid

### Recording Features
- **Pre-Recording Validation**: Checks for matching camera settings
- **Hardware Trigger Mode**: Synchronized recording via external trigger
- **5-Second Warmup**: Camera stabilization before recording starts
- **Display Throttling**: Limits preview to 10 FPS during recording to reduce CPU load
- **Metadata Export**: Generates `frametimes.npy`, `frametimes.mat`, `metadata.csv`

### Arduino Integration
- **Auto Port Detection**: Lists available serial ports
- **Trigger Control**: Automatic start/stop synchronized with recording
- **Pin Configuration**: Select trigger pin and frequency
- **Status Monitoring**: Real-time connection and trigger status

### Configuration Management
- **Save Presets**: Store complete setup as JSON
- **Load Presets**: Restore previous configurations
- **YAML Import**: Import legacy CLI configs
- **YAML Export**: Export GUI config for CLI use

---

## ⚙️ Configuration

### GUI Configuration
Settings are configured through the GUI interface. Save configurations via:
```
File → Save Configuration
```

### CLI Configuration
Edit YAML config files (examples in `configs/` folder):

```yaml
# Example: configs/4cams.yaml
numCams: 4
cameraNames: ["Camera1", "Camera2", "Camera3", "Camera4"]
cameraSettings: "./configs/60fps_5k_expo.pfs"

# Frame settings
frameWidth: 1920
frameHeight: 1200
frameRate: 60

# Recording
videoFolder: "./videos"
videoFilename: "0.mp4"
recTimeInSec: 3600  # 1 hour

# Compression
codec: "h264"
quality: 20
pixelFormatInput: "bayer_bggr8"
pixelFormatOutput: "yuv420p"
gpuID: [0, 0, 1, 1]  # Distribute across 2 GPUs

# Arduino trigger
startArduino: True
serialPort: "/dev/ttyACM0"
```

View all parameters:
```bash
campy-acquire --help
```

---

## 🎛️ Arduino Trigger Setup

### Hardware Setup
1. Download [Arduino IDE](https://www.arduino.cc/en/software)
   - For Teensy: Install [Teensyduino](https://www.pjrc.com/teensy/teensyduino.html)
2. Connect Arduino and note port (e.g., `COM3` or `/dev/ttyACM0`)
3. Upload sketch:
   - **GUI**: Use file browser to select `utils/arduino_sketch/arduino_sketch.ino`
   - **CLI**: Open in Arduino IDE and upload manually

### Wiring
```
Arduino Pin 2 (or configured pin) → Camera Trigger Input (Line 1)
GND → Camera GND
```

### Usage

#### In GUI:
1. Enable "Use Arduino Trigger" checkbox
2. Select serial port from dropdown
3. Set trigger pin (default: 2)
4. Recording automatically starts/stops trigger

#### In CLI:
Configure in YAML:
```yaml
startArduino: True
serialPort: "/dev/ttyACM0"  # Linux
# serialPort: "COM3"         # Windows
```

---

## 🔧 Advanced Usage

### FFmpeg Configuration

#### Check Hardware Support
```bash
ffmpeg -codecs | grep h264
```

Look for:
- `h264_nvenc` (Nvidia)
- `h264_amf` (AMD)
- `h264_qsv` (Intel)

#### Compile FFmpeg with GPU Support (Linux)

**Nvidia:**
```bash
git clone https://git.videolan.org/git/ffmpeg/nv-codec-headers.git
cd nv-codec-headers && sudo make install && cd ..
```

**Intel:**
```bash
sudo apt-get install libva-dev libmfx-dev libx264-dev libx265-dev libnuma-dev
```

**AMD:**
```bash
git clone https://github.com/GPUOpen-LibrariesAndSDKs/AMF.git
sudo cp -r ./AMF/amf/public/include/core /usr/include/AMF
sudo cp -r ./AMF/amf/public/include/components /usr/include/AMF
```

**Compile FFmpeg:**
```bash
git clone https://git.ffmpeg.org/ffmpeg.git
cd ffmpeg
sudo ./configure \
  --enable-cuda --enable-cuvid --enable-nvdec --enable-nvenc --enable-nonfree \
  --extra-cflags=-I/usr/local/cuda/include \
  --extra-ldflags=-L/usr/local/cuda/lib64 \
  --enable-gpl --enable-libx264 --enable-libx265 --enable-libmfx \
  --enable-amf
sudo make -j -s
sudo cp ./ffmpeg /usr/bin/
```

Then in config:
```yaml
ffmpegPath: "/usr/bin/ffmpeg"
```

### GPU Detection and Assignment

The GUI provides manual GPU assignment. For automatic detection:

```python
# Check available GPUs
nvidia-smi  # Nvidia GPUs
```

Assign cameras to GPUs in recording panel or YAML:
```yaml
gpuID: [0, 0, 1, 1]  # Cameras 1-2 use GPU 0, Cameras 3-4 use GPU 1
```

### Recording Quality Settings

| Quality | CRF/QP Value | File Size | Use Case |
|---------|--------------|-----------|----------|
| Lossless | 0 | Huge | Archival |
| Very High | 10 | Very Large | Analysis |
| High | 20 | Large | Default |
| Medium | 30 | Medium | Preview |
| Low | 40 | Small | Testing |

---

## 📚 Documentation

Comprehensive documentation available:
- **[GUI.md](GUI.md)**: Complete GUI specification (1,608 lines)
- **[GUI_README.md](GUI_README.md)**: GUI quick start guide
- **[IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)**: Development roadmap
- **[FINAL_IMPLEMENTATION_REPORT.md](FINAL_IMPLEMENTATION_REPORT.md)**: Implementation summary

---

## 🐛 Troubleshooting

### Camera Issues
**Problem**: No cameras detected
- Check camera is connected and powered
- Verify Pylon/Spinnaker installation
- Try refreshing in GUI or re-running CLI

**Problem**: Camera connection fails
- Ensure `.pfs` file path is correct
- Check camera is not in use by another application
- Verify USB bandwidth is sufficient for multiple cameras

### Recording Issues
**Problem**: FFmpeg pipe error
- Enable debug logging:
  ```yaml
  ffmpegLogLevel: "warning"
  ```
- Check FFmpeg has codec support: `ffmpeg -codecs`
- Verify sufficient disk space and write permissions

**Problem**: Frame drops
- Reduce recording frame rate
- Use hardware encoding (GPU)
- Increase USB buffer sizes
- Check CPU/GPU usage

### Arduino Issues
**Problem**: Cannot connect to Arduino
- Verify port is correct: `ls /dev/tty*` (Linux) or Device Manager (Windows)
- Check sketch is uploaded
- On Linux, add user to dialout group:
  ```bash
  sudo usermod -a -G dialout $USER
  # Log out and log back in
  ```

**Problem**: Trigger not working
- Check wiring (Pin 2 → Camera Line 1, GND → GND)
- Verify Arduino serial monitor is closed
- Check camera is in hardware trigger mode

### GUI Issues
**Problem**: GUI won't start
- Check PyQt6 installation: `pip install PyQt6`
- Check logs in `log/` folder
- Run test: `python test_gui_phase1.py`

**Problem**: Sidebar won't resize
- Click and drag the splitter handle (thin line between panels)
- Use keyboard shortcuts: `Ctrl+1` (left), `Ctrl+2` (right)

---

## 👥 Authors & Credits

### Authors
- **Kyle Severson** - Original development (2019-2021)
- **Diego Aldarondo** - Contributions
- **Iris Odstrcil** - Contributions

### Special Thanks
- Tim Dunn
- David Hildebrand
- Vincent Prevosto
- Manuel Levy
- Paul Thompson

### GUI Implementation
- Developed November 2025
- Total: ~3,600 lines of code
- 19 Python modules
- Full MVP implementation (Phases 1-6 complete)

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details

---

## 🚀 Project Status

| Component | Status | Version |
|-----------|--------|---------|
| CLI Application | ✅ Stable | 2.0.1 |
| GUI Application | ✅ MVP Complete | 2.0.1 |
| Basler Support | ✅ Full | - |
| FLIR Support | ✅ Full | - |
| Arduino Integration | ✅ Full | - |
| Windows Support | ✅ Tested | - |
| Linux Support | ✅ Tested | - |

**Latest Update**: December 2025

---

## 🔗 Quick Links

- [Installation](#installation)
- [GUI Quick Start](#quick-start---gui)
- [CLI Quick Start](#quick-start---cli)
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)

---

**For bug reports and feature requests, please check the documentation files or examine the code in `campy/gui/` for implementation details.**
