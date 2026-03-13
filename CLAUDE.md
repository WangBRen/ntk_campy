# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CamPy is a multi-camera recording system for synchronized video capture from Basler and FLIR machine vision cameras with hardware-accelerated video compression. It provides both a CLI and a PyQt6 GUI interface.

**Key Technologies:**
- Python 3.7+
- PyQt6 for GUI
- FFmpeg for hardware-accelerated video encoding (Nvidia/AMD/Intel GPU support)
- pypylon (Basler cameras) and PySpin (FLIR cameras)
- Arduino/Teensy for hardware trigger synchronization

## Development Commands

### Installation
```bash
# Create environment
conda create -n campy python=3.7 imageio-ffmpeg matplotlib -c conda-forge
conda activate campy
pip install -U setuptools

# Install in development mode
pip install -e .
```

### Running the Application
```bash
# Launch GUI
campy-gui

# Launch CLI
campy-acquire ./configs/campy_config.yaml
```

### Testing
```bash
# Test GUI Phase 1
python test_gui_phase1.py
```

## Architecture

### Core Design Pattern

CamPy uses a **multiprocessing producer-consumer architecture** for parallel camera acquisition:

1. **Main Process** (`campy.py`): Spawns one process per camera using `multiprocessing.spawn`
2. **Per-Camera Process** (`AcquireOneCamera`):
   - **Producer Thread**: Grabs frames from camera (`unicam.GrabFrames`)
   - **Consumer Process**: Writes frames to FFmpeg pipe (`writer.WriteFrames`)
   - **Queues**: `writeQueue` (frame data), `dispQueue` (display), `stopReadQueue`, `stopWriteQueue`

### Module Responsibilities

**Camera Abstraction (`campy/cameras/`):**
- `unicam.py`: Unified camera API that abstracts Basler/FLIR/Emulation cameras
- `basler.py`, `flir.py`, `emu.py`: Camera-specific implementations
- Pattern: `unicam` imports the appropriate camera module based on `cameraMake` parameter

**Configuration (`configurator.py`):**
- `DefaultParams()`: Defines all default parameters
- `ConfigureParams()`: Parses YAML config and CLI args, merges with defaults
- `ConfigureCamParams()`: Creates per-camera parameter dictionaries from global params
- Parameters can be strings (applied to all cameras) or lists (per-camera assignment)

**Video Encoding (`writer.py`):**
- `OpenWriter()`: Configures FFmpeg pipeline with GPU-specific parameters
- Supports CPU (libx264/libx265) and GPU encoding (h264_nvenc, h264_amf, h264_qsv)
- `WriteFrames()`: Main consumer loop that pipes frames to FFmpeg

**Trigger System (`campy/trigger/`):**
- `arduino.py`: Serial communication with Arduino for hardware trigger
- `trigger.py`: Trigger lifecycle management (start/stop)
- Arduino sketch: `utils/arduino_sketch/arduino_sketch.ino`

### GUI Architecture

**MVC-Style Pattern:**

**Main Window** (`gui/main_window.py`):
- Three-panel layout: left sidebar (camera list/settings), center (2x2 camera grid), right sidebar (recording controls)
- Manages all controllers and connects signals between components
- Collapsible sidebars with keyboard shortcuts (Ctrl+1, Ctrl+2)

**Controllers** (`gui/controllers/`):
- `camera_manager.py`: Camera lifecycle (enumerate, connect, stream, disconnect)
- `recording_controller.py`: Recording state machine with validation and warmup
- `arduino_controller.py`: Arduino trigger integration
- `config_manager.py`: Save/load configuration presets (JSON/YAML)
- `video_writer.py`: Per-camera FFmpeg writer threads

**Widgets** (`gui/widgets/`):
- `camera_list_widget.py`: Sidebar camera list with selection
- `camera_settings_panel.py`: Per-camera settings (PFS file, dimensions, FPS)
- `camera_grid_widget.py`: 2x2 grid of camera views with dynamic layout
- `camera_view_widget.py`: Individual camera display with QLabel
- `recording_panel.py`: Recording controls, GPU assignment, Arduino settings

**Threading Model:**
- Main thread: PyQt event loop
- QThread per camera: Frame grabbing during streaming
- Separate threads: FFmpeg writers during recording
- QTimer: Display updates (throttled to 10 FPS during recording)

### Configuration System

**Two Configuration Formats:**

1. **YAML** (CLI-compatible): `configs/*.yaml`
   - Used by `campy-acquire` CLI
   - Parameters can be single values or lists for per-camera assignment
   - Example: `gpuID: [0, 0, 1, 1]` assigns cameras 1-2 to GPU 0, cameras 3-4 to GPU 1

2. **JSON** (GUI presets): Saved via GUI File → Save Configuration
   - Includes all camera settings, recording parameters, Arduino config
   - Can be imported/exported between GUI and CLI formats

**Key Parameters:**
- `cameraMake`: "basler", "flir", or "emu"
- `cameraSettings`: Path to `.pfs` file (Pylon Feature Stream for Basler cameras)
- `pixelFormatInput`: "bayer_bggr8", "rgb24", "mono8"
- `pixelFormatOutput`: "yuv420p", "rgb0", "bgr0"
- `codec`: "h264" or "h265"
- `gpuID`: -1 for CPU, 0+ for GPU index
- `gpuMake`: "nvidia", "amd", or "intel"

## Important Implementation Details

### Camera Connection Flow
1. Enumerate cameras: `unicam.GetDeviceList()` → populates `systems[make]["serials"]`
2. Load device: `unicam.LoadDevice()` → assigns device to camera index
3. Open camera: `unicam.OpenCamera()` → creates camera instance, applies `.pfs` settings
4. Start grabbing: `unicam.GrabFrames()` → producer thread

### Recording Validation
Before recording starts, the GUI validates:
- All cameras have matching frame dimensions
- All cameras have matching frame rates
- All cameras are connected and ready
- Sufficient disk space available

### Hardware Trigger Mode
- **Streaming**: Uses software trigger with per-camera `displayFrameRate`
- **Recording**: Uses hardware trigger via Arduino with single global frame rate
- 5-second warmup period before recording starts (camera stabilization)
- Display throttled to 10 FPS during recording to reduce CPU load

### FFmpeg Integration
- Uses `imageio-ffmpeg` wrapper for cross-platform FFmpeg access
- Frames piped to FFmpeg stdin as raw bytes
- GPU encoding parameters differ by vendor (see `writer.py` lines 58-120)
- Metadata exported: `frametimes.npy`, `frametimes.mat`, `metadata.csv`

## Common Patterns

### Adding a New Camera Parameter
1. Add default in `configurator.DefaultParams()`
2. Add to YAML config file
3. Update `ConfigureCamParams()` to handle per-camera assignment
4. Use in camera module (e.g., `basler.py`)

### Adding a New GUI Widget
1. Create widget in `gui/widgets/`
2. Add to `main_window.py` layout
3. Create controller in `gui/controllers/` if needed
4. Connect signals in `main_window._setup_signals()`

### Debugging Camera Issues
- Enable debug logging: `ffmpegLogLevel: "warning"` in config
- Check logs in `log/campy_gui_TIMESTAMP.log`
- Verify `.pfs` file path is correct
- Ensure camera not in use by Pylon Viewer or other application

## File Structure Notes

- `campy/`: Core library modules
- `campy/gui/`: GUI-specific code (23 Python files)
- `configs/`: Example YAML configs and `.pfs` camera settings files
- `utils/`: Utility scripts (Arduino trigger, frame time analysis, video merging)
- `campy_no_gui_reference_only/`: Legacy CLI-only version (reference)

## Platform-Specific Notes

**Linux:**
- Qt accessibility disabled to prevent atspi/DBus warnings (see `gui/app.py` lines 9-12)
- User must be in `dialout` group for Arduino access: `sudo usermod -a -G dialout $USER`
- FFmpeg may need manual compilation for GPU support

**Windows:**
- Serial ports named `COM3`, `COM4`, etc.
- pypylon installs via pip
- GPU drivers must be up-to-date for hardware encoding
