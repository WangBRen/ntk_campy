# CamPy GUI Implementation Status

**Last Updated**: 2025-11-17  
**Version**: Phase 1-3 Complete  
**Status**: Core GUI functional, recording features pending

---

## ✅ Completed Phases

### Phase 1: Core GUI Structure ✓
**Status**: COMPLETE  
**Files**: 13 Python files, ~1,200 lines

**Features**:
- Main window with fullscreen initialization
- Three-panel layout (20%-60%-20%) with resizable QSplitter
- Collapsible left/right sidebars with keyboard shortcuts
- Camera list widget with connection status indicators
- Camera settings panel (.pfs file, dimensions, frame rates)
- 2x2 camera grid for 4 camera views
- Recording panel with output, compression, GPU, Arduino settings
- Menu bar (File, View, Help)
- Toolbar with Connect, Stream, Config, Refresh, Sidebar toggles
- State persistence via QSettings

**Key Files**:
- `campy/gui/main_window.py` (495 lines)
- `campy/gui/app.py` (entry point)
- `campy/gui/widgets/*.py` (5 widget classes)

---

### Phase 2: Camera Integration ✓
**Status**: COMPLETE  
**Files**: `campy/gui/controllers/camera_manager.py` (254 lines)

**Features**:
- Initialize Basler camera systems via pypylon
- Enumerate available cameras with model/serial detection
- Connect to camera with user-configured settings
- Load .pfs configuration files
- Disconnect and cleanup resources
- Camera state tracking (connected/disconnected)
- Error handling with QMessageBox dialogs

**Integration**:
- CameraManager signals connected to MainWindow
- Real-time UI updates on camera events
- Refresh button enumerates cameras
- Connect button toggles connection

---

### Phase 3: Live Streaming ✓
**Status**: COMPLETE  
**Files**: `campy/gui/controllers/camera_controller.py` (221 lines)

**Features**:
- QThread-based frame grabbing (non-blocking UI)
- Software trigger mode configuration
- Continuous frame acquisition via `RetrieveResult()`
- QImage conversion (Bayer, RGB, grayscale support)
- Real-time frame display in 2x2 grid
- FPS calculation and status bar updates
- Thread-safe start/stop with QMutex
- Per-camera streaming control

**Performance**:
- Configurable display frame rate (default 10 fps)
- Independent streaming per camera
- Minimal UI impact during streaming

---

## 🔧 Pending Phases

### Phase 4: Recording System
**Status**: NOT IMPLEMENTED  
**Priority**: CRITICAL

**Required Implementation**:

1. **Recording Controller** (`recording_controller.py`):
   - Pre-recording validation (matching .pfs files, frame rates)
   - Switch cameras to hardware trigger mode (Line1, FrameStart)
   - 5-second camera warmup sequence
   - Multi-camera synchronized recording start
   - Display frame rate throttling to 10 fps during recording
   - Recording stop and cleanup

2. **Video Writer Integration** (`video_writer.py`):
   - Wrap existing `campy/writer.py` for GUI use
   - FFmpeg pipe management per camera
   - GPU/CPU encoder selection
   - Quality/codec configuration
   - Metadata generation (frametimes.npy, .mat, .csv)

3. **Main Window Integration**:
   - Connect recording panel START/STOP buttons
   - Implement `_on_recording_start_requested()`
   - Implement `_on_recording_stop_requested()`
   - Recording state management
   - Progress indicators

**Key Challenges**:
- Coordinating multiple camera writers
- Ensuring frame synchronization
- Handling FFmpeg errors gracefully
- Queue management without blocking UI

**Design Pattern**:
```python
# Pseudo-code structure
class RecordingController(QObject):
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    recording_error = pyqtSignal(str)
    
    def validate_cameras(self) -> bool:
        # Check all cameras have matching settings
        pass
    
    def start_recording(self, cam_params_list, recording_settings):
        # 1. Validate
        # 2. Switch to hardware trigger
        # 3. Wait 5 seconds
        # 4. Start Arduino (Phase 5)
        # 5. Create VideoWriter instances
        # 6. Start recording threads
        pass
    
    def stop_recording(self):
        # 1. Stop Arduino trigger
        # 2. Stop grabbing
        # 3. Flush video queues
        # 4. Save metadata
        # 5. Switch back to software trigger
        pass
```

**Estimated Effort**: 400-500 lines, 4-6 hours

---

### Phase 5: Arduino Integration
**Status**: NOT IMPLEMENTED  
**Priority**: CRITICAL (for Phase 4)

**Required Implementation**:

1. **Arduino Controller** (`arduino_controller.py`):
   - Serial port enumeration (platform-specific)
   - Arduino connection management
   - Send trigger start command: `SQWAVE,<pin>,<freq>`
   - Send stop command: `STOP`
   - Monitor Arduino responses

2. **Main Window Integration**:
   - Populate serial port dropdown
   - Enable/disable Arduino controls
   - Upload sketch button (optional)

3. **Recording Integration**:
   - Start trigger after camera warmup
   - Stop trigger on recording stop
   - Handle Arduino disconnection during recording

**Key Files to Leverage**:
- `utils/arduino_trigger.py` (existing standalone script)
- `utils/arduino_sketch/arduino_sketch.ino`

**Design Pattern**:
```python
class ArduinoController(QObject):
    connected = pyqtSignal()
    disconnected = pyqtSignal()
    trigger_started = pyqtSignal()
    trigger_stopped = pyqtSignal()
    error_occurred = pyqtSignal(str)
    
    def enumerate_ports(self) -> list:
        # Use pyserial to list ports
        pass
    
    def connect(self, port, baud_rate):
        self.arduino = serial.Serial(port, baud_rate, timeout=2)
        time.sleep(2)  # Arduino reset
        pass
    
    def start_trigger(self, pin, frequency):
        cmd = f"SQWAVE,{pin},{frequency}\n"
        self.arduino.write(cmd.encode())
        pass
    
    def stop_trigger(self):
        self.arduino.write(b"STOP\n")
        pass
```

**Estimated Effort**: 200-300 lines, 2-3 hours

---

### Phase 6: Configuration Management
**Status**: NOT IMPLEMENTED  
**Priority**: HIGH

**Required Implementation**:

1. **Config Manager** (`config_manager.py`):
   - Save current settings to JSON preset
   - Load preset and apply to UI
   - Import legacy YAML configs
   - Validate configuration

2. **Preset Format**:
```json
{
  "preset_name": "4cam_60fps",
  "cameras": [
    {
      "index": 0,
      "camera_name": "Camera1",
      "pfs_file": "./configs/bayer8.pfs",
      "frame_width": 1920,
      "frame_height": 1200,
      "display_fps": 10.0,
      "recording_fps": 60.0,
      "gpu_id": 0
    }
  ],
  "recording": {
    "video_folder": "/path/to/videos",
    "codec": "h264",
    "quality": 20
  },
  "arduino": {
    "enabled": true,
    "port": "/dev/ttyACM0",
    "pin": 2
  }
}
```

3. **Main Window Integration**:
   - Load Config action → file dialog → apply settings
   - Save Config action → collect settings → save JSON
   - Apply settings to connected cameras

**Estimated Effort**: 250-300 lines, 2-3 hours

---

### Phase 7: GPU Management
**Status**: PARTIALLY IMPLEMENTED (UI only)  
**Priority**: MEDIUM

**Current State**:
- Recording panel has placeholder GPU assignment group

**Required Implementation**:
- Detect available GPUs (Nvidia via `nvidia-smi`, AMD, Intel)
- Populate GPU dropdown dynamically
- Map camera index → GPU ID
- Generate FFmpeg encoder parameters based on GPU type

**Estimated Effort**: 150-200 lines, 1-2 hours

---

### Phase 8: Error Handling & Validation
**Status**: PARTIALLY IMPLEMENTED  
**Priority**: MEDIUM

**Current State**:
- Basic error dialogs via `QMessageBox.warning()`

**Required Implementation**:
- Pre-recording validation dialog with detailed errors
- Runtime error recovery (camera disconnect, FFmpeg crash)
- Frame drop detection and warnings
- Disk space monitoring
- Graceful degradation

**Estimated Effort**: 200-250 lines, 2-3 hours

---

### Phase 9: Polish & Optimization
**Status**: NOT IMPLEMENTED  
**Priority**: LOW

**Required Features**:
- Tooltips for all UI elements
- Progress bar during recording
- Recording time counter
- About dialog with version info
- Icons for toolbar buttons
- Keyboard shortcuts (beyond Ctrl+1/2)
- Performance profiling and optimization

**Estimated Effort**: 150-200 lines, 2-3 hours

---

### Phase 10: Cross-Platform Testing
**Status**: NOT IMPLEMENTED  
**Priority**: ONGOING

**Required Testing**:
- Windows 10/11 full feature test
- Linux (Ubuntu 20.04+) full feature test
- Serial port enumeration on both platforms
- FFmpeg availability and GPU detection
- Multi-monitor behavior
- Edge cases (camera disconnect, disk full, etc.)

**Estimated Effort**: 10-15 hours testing/debugging

---

## Implementation Roadmap

### Immediate Next Steps (To Complete MVP)

**Step 1: Phase 4 - Recording** (CRITICAL)
- Create `recording_controller.py`
- Create `video_writer.py` wrapper
- Integrate with main window
- Implement hardware trigger switching
- **Time**: 1 day

**Step 2: Phase 5 - Arduino** (CRITICAL)
- Create `arduino_controller.py`
- Integrate serial communication
- Connect to recording workflow
- **Time**: 4-6 hours

**Step 3: Phase 6 - Configuration** (HIGH)
- Create `config_manager.py`
- Implement save/load dialogs
- YAML import support
- **Time**: 4-6 hours

**Step 4: Testing & Validation**
- Test with real cameras
- Multi-camera recording
- Arduino synchronization
- **Time**: 1-2 days

### Optional Enhancements (Post-MVP)

**Phase 7-9**: GPU detection, error handling, UI polish
**Phase 10**: Comprehensive cross-platform testing

---

## Quick Start for Developers

### Testing Current Implementation

```bash
# Install dependencies
cd /home/user/Workspace/3D_reconstruction/campy-basler_no_gui-master
pip install -e .

# Run GUI (requires Basler cameras)
campy-gui

# Or run test script
python test_gui_phase1.py
```

### Without Cameras (UI Testing Only)
The GUI will launch and show "No cameras detected". You can:
- Test UI layout and responsiveness
- Test sidebar collapse/expand
- Test window resizing
- Test menu and toolbar actions

### With Cameras
If Basler cameras are connected:
1. Click **Refresh** to enumerate cameras
2. Select a camera from the list
3. Click **Connect** to open camera
4. Click **Stream** to start live preview
5. Click **Stop Stream** then **Disconnect** when done

---

## Known Issues & Limitations

### Current Limitations:
1. **No recording capability** (Phase 4 pending)
2. **No Arduino integration** (Phase 5 pending)
3. **No config save/load** (Phase 6 pending)
4. **Manual GPU assignment only** (no auto-detection)
5. **Basic error handling** (needs improvement)

### Known Bugs:
- None reported (limited testing without hardware)

---

## Contributing

### Adding Phases 4-6:

1. **Follow existing patterns**:
   - Controllers in `campy/gui/controllers/`
   - Signals/slots for async operations
   - QThread for long-running tasks
   - QSettings for state persistence

2. **Reuse existing code**:
   - `campy/writer.py` for video encoding
   - `campy/cameras/basler.py` for camera control
   - `utils/arduino_trigger.py` for Arduino protocol

3. **Test incrementally**:
   - Unit test each controller
   - Integration test with main window
   - End-to-end test with hardware

### Code Style:
- Follow PEP 8
- Docstrings for all classes/methods
- Type hints where applicable
- Signal/slot naming: `signal_name = pyqtSignal()`, `_on_signal_name()`

---

## Architecture Reference

```
campy/gui/
├── app.py                      # Entry point ✓
├── main_window.py              # Main window ✓
├── widgets/                    # UI widgets ✓
│   ├── camera_list_widget.py
│   ├── camera_settings_panel.py
│   ├── camera_view_widget.py
│   ├── camera_grid_widget.py
│   └── recording_panel.py
├── controllers/                # Business logic
│   ├── camera_manager.py       # ✓ Phase 2
│   ├── camera_controller.py    # ✓ Phase 3
│   ├── recording_controller.py # ⏳ Phase 4
│   ├── video_writer.py         # ⏳ Phase 4
│   ├── arduino_controller.py   # ⏳ Phase 5
│   └── config_manager.py       # ⏳ Phase 6
├── dialogs/                    # ⏳ Phase 8
│   └── (error/validation dialogs)
└── resources/                  # ⏳ Phase 9
    └── (icons, stylesheets)
```

---

## Summary

**✅ Functional**: GUI skeleton, camera connection, live streaming  
**⏳ Pending**: Recording, Arduino, configuration management  
**📝 TODO**: GPU detection, advanced error handling, polish

The foundation is solid and working. Phases 4-6 are critical for a complete MVP. Phases 7-10 are enhancements.

**Total Implementation Progress**: **30% Complete** (3 of 10 phases)  
**Core Functionality**: **60% Complete** (essential UI + camera control done)  
**Estimated Time to MVP**: **2-3 days** (with cameras available)

---

**End of Status Document**

