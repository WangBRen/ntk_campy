# CamPy GUI Specification

## 1. Overview

Transform the command-line CamPy application into a PyQt-based GUI application for multi-camera video recording with Basler cameras, maintaining the core functionality while providing an intuitive graphical interface similar to Pylon Viewer.

### 1.1 Current Command-Line Workflow
```bash
# Step 1: Start camera recording
cam-acquire ./configs/campy_config_4cams_big.yaml

# Step 2: Start Arduino trigger (in separate terminal)
python utils/arduino_trigger.py <expected_frequency>

# Step 3: Wait for recording to finish
# Step 4: Stop Arduino trigger (Ctrl+C to reset pin 2 to LOW)
```

### 1.2 Design Philosophy
- **Direct Integration**: Refactor core campy modules for direct GUI integration (not CLI wrapper)
- **Pylon-Like Interface**: UI design inspired by Basler Pylon Viewer
- **Cross-Platform**: Support both Windows and Linux environments
- **Synchronized Recording**: Enforce matching camera settings for synchronized multi-camera recording
- **Dual Trigger Modes**: 
  - Software trigger for flexible streaming (per-camera frame rates)
  - Hardware trigger for precise synchronized recording

---

## 2. System Architecture

### 2.1 Architecture Overview
```
┌───────────────────────────────────────────────────────────────────────────┐
│                 PyQt Main Window (Fullscreen/Maximized)                   │
├──────────────┬──────────────────────────────────────────┬─────────────────┤
│   Left       ║     Center Content Area                  ║   Right         │
│   Sidebar    ║     (2x2 Camera Grid)                    ║   Sidebar       │
│  (20% width) ║     (60% width)                          ║  (20% width)    │
│              ║                                           ║                 │
│ - Camera     ║  ┌──────────┬──────────┐                ║ - Recording     │
│   List       ║  │ Camera1  │ Camera2  │                ║   Settings      │
│              ║  │ View     │ View     │                ║                 │
│ - Camera     ║  ├──────────┼──────────┤                ║ - GPU           │
│   Settings   ║  │ Camera3  │ Camera4  │                ║   Assignment    │
│              ║  │ View     │ View     │                ║                 │
│              ║  └──────────┴──────────┘                ║ - Quality       │
│ Collapsible  ║  Fullscreen expandable                  ║ Collapsible     │
│ Resizable    ║  Dynamic 2x2 grid                       ║ Resizable       │
└──────────────┴──────────────────────────────────────────┴─────────────────┘
         ▲          ║ = Draggable splitter handles                ▲
         │                                                         │
    ┌────┴─────────────────────────────────────────────────────────┴────┐
    │                Core CamPy Modules (Refactored)                    │
    │      - Camera Management  - Video Writer  - Trigger Ctrl          │
    └───────────────────────────────────────────────────────────────────┘
```

### 2.2 Threading Model
- **Main Thread**: PyQt event loop, UI updates
- **Camera Threads**: One thread per camera for frame grabbing (using QThread)
- **Writer Threads**: One thread per camera for video encoding (FFmpeg pipes)
- **Display Timer**: QTimer for updating frame displays at configured rates
- **Arduino Thread**: Separate thread for Arduino trigger control

### 2.3 Integration with Existing Code
**Modules to Refactor:**
- `campy/cameras/basler.py` → Wrap into camera controller class
- `campy/cameras/unicam.py` → Abstract for GUI camera management
- `campy/writer.py` → Integrate with recording state machine
- `campy/trigger/arduino.py` → Integrate trigger lifecycle management
- `campy/configurator.py` → Add GUI-based config management

**New GUI Modules:**
- `campy/gui/main_window.py` → Main application window
- `campy/gui/camera_widget.py` → Individual camera view widget
- `campy/gui/camera_manager.py` → Camera lifecycle management
- `campy/gui/recording_controller.py` → Recording state machine
- `campy/gui/config_manager.py` → Configuration save/load/presets
- `campy/gui/arduino_controller.py` → Arduino trigger integration

---

## 3. User Interface Components

### 3.1 Main Window Layout
- **Window Title**: "CamPy - Multi-Camera Recording System"
- **Default Size**: Fullscreen (maximized to current monitor dimensions)
- **Window State**: Starts maximized but resizable and movable
- **Layout**: Three-panel design (left sidebar, center content, right sidebar)
- **Sidebar Behavior**: 
  - Both sidebars are collapsible to maximize camera view area
  - Default width: 20% of window width each
  - Manually resizable by dragging the splitter handles between panels
  - Resize handles visible on hover at panel edges

### 3.2 Top Toolbar

#### 3.2.1 Connection Control
**Button 1: Connect/Disconnect Camera**
- **Icon**: Power plug icon
- **Label**: "Connect" / "Disconnect"
- **State Logic**:
  - Disabled: No camera selected in left sidebar
  - Enabled: Camera selected
  - Toggle behavior:
    - OFF → ON: Connect to selected camera, create camera instance
    - ON → OFF: Disconnect camera, release resources
- **Visual Feedback**:
  - Connected: Button highlighted, camera name turns black in sidebar
  - Disconnected: Button normal, camera name turns grey in sidebar

#### 3.2.2 Streaming Control
**Button 2: Start/Stop Streaming**
- **Icon**: Video camera icon
- **Label**: "Stream" / "Stop Stream"
- **State Logic**:
  - Disabled: No camera connected OR recording in progress
  - Enabled: Camera connected and not recording
  - Toggle behavior:
    - OFF → ON: Start software-triggered frame grabbing and display
    - ON → OFF: Stop frame streaming
- **Trigger Mode**: Software trigger with per-camera configurable frame rate
- **Frame Rate**: Use individual camera's `displayFrameRate` setting from left sidebar

#### 3.2.3 Additional Toolbar Buttons
**Button 3: Load Configuration**
- Load saved camera configuration preset from JSON/YAML file
- Update all camera settings and UI elements

**Button 4: Save Configuration**
- Save current camera configurations as preset
- Include all camera settings, GPU assignments, recording settings

**Button 5: Refresh Cameras**
- Re-enumerate connected cameras
- Update camera list in left sidebar

**Button 6: Toggle Left Sidebar**
- Icon: Left panel icon
- Keyboard shortcut: `Ctrl+1` or `F1`
- Toggle visibility of left sidebar

**Button 7: Toggle Right Sidebar**
- Icon: Right panel icon
- Keyboard shortcut: `Ctrl+2` or `F2`
- Toggle visibility of right sidebar

---

### 3.3 Left Sidebar (Collapsible, Default Width: 20% of window)

**Sizing Behavior**:
- **Default Width**: 20% of main window width
- **Manual Resize**: User can drag the splitter handle (vertical line) at the right edge
- **Minimum Width**: 200px (to ensure usability)
- **Maximum Width**: 40% of window width (to preserve center area)
- **Resize Handle**: Visible on hover, shows resize cursor (↔)

**Collapse/Expand Behavior**:
- **Toggle Button**: Small arrow button (◀/▶) at the right edge of sidebar header
- **Keyboard Shortcut**: `Ctrl+1` or `F1` to toggle left sidebar
- **Collapsed State**: 
  - Sidebar width reduces to ~30px showing only vertical "Cameras" label
  - Settings are preserved but hidden
  - Camera view area expands to fill the space
- **Expanded State**: Restores to last user-set width (default 20%)
- **State Persistence**: Remember collapse state and custom width between sessions

#### 3.3.1 Camera List (Upper 50%)
**Purpose**: Display available Basler cameras

**Layout**:
```
┌─────────────────────────────┐
│  Available Cameras          │
├─────────────────────────────┤
│  ● Camera1 (12345678)       │  ← Grey = disconnected
│  ● Camera2 (12345679)       │  ← Black = connected
│  ● Camera3 (12345680)       │
│  ● Camera4 (12345681)       │
│                             │
└─────────────────────────────┘
```

**Behavior**:
- **Format**: `<CameraName> (<SerialNumber>)`
- **Color Coding**:
  - Grey text: Camera enumerated but not connected
  - Black text: Camera connected and active
  - Bold text: Currently selected camera
- **Selection**: Single-click to select camera
- **Context Menu** (right-click):
  - "Connect" / "Disconnect"
  - "Rename Camera"
  - "View Device Info"

**Data Source**: 
- Enumerate devices via `pypylon.pylon.TlFactory.GetInstance().EnumerateDevices()`
- Display model name and serial number

#### 3.3.2 Camera Settings (Lower 50%)
**Purpose**: Configure selected camera parameters

**Settings Fields**:

1. **Camera Name** (Text Input)
   - Default: "Camera1", "Camera2", etc.
   - User can rename for clarity
   - Used in video folder naming: `<videoFolder>/<cameraName>/`

2. **Camera Settings File** (.pfs)
   - File path input with "Browse..." button
   - Format: Basler Pylon Feature Stream (.pfs)
   - Example: `./configs/bayer8_3dot5ms_explosure_1920x1200.pfs`
   - **Validation**: Check file exists and is valid .pfs
   - **Pre-Recording Check**: All activated cameras must use identical .pfs file for synchronized recording

3. **Frame Width** (Integer Input)
   - Default: 1920 pixels
   - Range: Camera-dependent (e.g., 640-1920)
   - Read from .pfs file, can be overridden

4. **Frame Height** (Integer Input)
   - Default: 1200 pixels
   - Range: Camera-dependent (e.g., 480-1200)
   - Read from .pfs file, can be overridden

5. **Display Frame Rate** (Float Input)
   - Default: 10 fps
   - Range: 1-100 fps
   - Purpose: Frame rate for live preview during streaming
   - **Streaming Mode**: Each camera can have different display rate
   - **Recording Mode**: Fixed to 10 fps for all cameras to prevent system overload

6. **Recording Frame Rate** (Float Input)
   - Default: 60 fps
   - Range: 1-200 fps (camera-dependent)
   - Purpose: Actual recording frame rate (hardware trigger frequency)
   - **Important**: Must match Arduino trigger frequency
   - **Synchronized Recording**: All cameras must use same recording frame rate

**Layout Example**:
```
┌─────────────────────────────┐
│  Camera Settings            │
├─────────────────────────────┤
│  Camera Name:               │
│  [Camera1____________]      │
│                             │
│  Camera Settings (.pfs):    │
│  [/path/to/file.pfs][Browse]│
│                             │
│  Frame Width:  [1920    ]   │
│  Frame Height: [1200    ]   │
│                             │
│  Display FPS:  [10.0    ]   │
│  Recording FPS:[60.0    ]   │
│                             │
│  [Apply to Selected]        │
└─────────────────────────────┘
```

---

### 3.4 Center Content Area (2x2 Camera Grid)

#### 3.4.1 Grid Layout
**Design**: 2x2 grid for 4 camera views (optimized for 4-camera setup)

```
┌─────────────────────────┬─────────────────────────┐
│  Camera1 (12345678)  ▼  │  Camera2 (12345679)  ▼  │
│ ┌─────────────────────┐ │ ┌─────────────────────┐ │
│ │                     │ │ │                     │ │
│ │   Camera View       │ │ │   Camera View       │ │
│ │                     │ │ │                     │ │
│ └─────────────────────┘ │ └─────────────────────┘ │
│ 1920x1200 | 60.0 fps    │ 1920x1200 | 60.0 fps    │
├─────────────────────────┼─────────────────────────┤
│  Camera3 (12345680)  ▼  │  Camera4 (12345681)  ▼  │
│ ┌─────────────────────┐ │ ┌─────────────────────┐ │
│ │                     │ │ │                     │ │
│ │   Camera View       │ │ │   Camera View       │ │
│ │                     │ │ │                     │ │
│ └─────────────────────┘ │ └─────────────────────┘ │
│ 1920x1200 | 60.0 fps    │ 1920x1200 | 60.0 fps    │
└─────────────────────────┴─────────────────────────┘
```

#### 3.4.2 Camera View Widget
Each grid cell contains:

1. **Tab Header**
   - Camera name and serial number
   - Dropdown menu (▼) for quick actions

2. **Image Display Area**
   - QLabel or QGraphicsView for frame display
   - Maintains aspect ratio
   - Auto-scales to fit cell size
   - Shows "No Signal" overlay when not streaming
   - Shows live frames when streaming

3. **Status Bar (below view)**
   - **Left**: Resolution (e.g., "1920x1200")
   - **Right**: Current FPS (e.g., "60.0 fps" or "10.0 fps")
   - **Additional Info**: Recording indicator (red dot when recording)

4. **Context Menu** (right-click on view)
   - "Enter Fullscreen" → Expand view to fill entire center area
   - "Exit Fullscreen" → Restore to 2x2 grid (only shown in fullscreen)
   - "Snapshot" → Save current frame as image
   - "Camera Info" → Show detailed camera information

#### 3.4.3 Fullscreen Mode
- **Activation**: Right-click on camera view → "Enter Fullscreen"
- **Display**: Single camera view fills entire center area
- **Exit**: Right-click → "Exit Fullscreen" or press ESC key
- **Status Bar**: Remains visible at bottom

---

### 3.5 Right Sidebar (Collapsible, Default Width: 20% of window)

**Sizing Behavior**:
- **Default Width**: 20% of main window width
- **Manual Resize**: User can drag the splitter handle (vertical line) at the left edge
- **Minimum Width**: 200px (to ensure all controls are visible)
- **Maximum Width**: 40% of window width (to preserve center area)
- **Resize Handle**: Visible on hover, shows resize cursor (↔)

**Collapse/Expand Behavior**:
- **Toggle Button**: Small arrow button (▶/◀) at the left edge of sidebar header
- **Keyboard Shortcut**: `Ctrl+2` or `F2` to toggle right sidebar
- **Collapsed State**: 
  - Sidebar width reduces to ~30px showing only vertical "Recording" label
  - Settings are preserved but hidden
  - Camera view area expands to fill the space
- **Expanded State**: Restores to last user-set width (default 20%)
- **State Persistence**: Remember collapse state and custom width between sessions
- **Recording Active**: Sidebar can still be collapsed during recording, but settings remain locked

#### 3.5.1 Recording Settings

**Section 1: Output Configuration**

1. **Video Output Directory** (Path Input)
   - Default: `./videos` or user's Videos folder
   - Browse button to select directory
   - Creates subdirectories: `<videoFolder>/<cameraName>/`
   - Video naming convention: `<cameraName>/<videoFilename>`
   - Example structure:
     ```
     /videos/
       ├── Camera1/
       │   └── 0.mp4
       ├── Camera2/
       │   └── 0.mp4
       ├── Camera3/
       │   └── 0.mp4
       └── Camera4/
           └── 0.mp4
     ```

2. **Video Filename** (Text Input)
   - Default: "0.mp4"
   - Applied to all cameras
   - Auto-increment option for sequential recordings

3. **Recording Duration Mode** (Radio Buttons)
   - Option A: **Fixed Duration**
     - Input: Duration in seconds (integer)
     - Behavior: Auto-stop after duration elapsed
     - Default: 60 seconds
   - Option B: **Manual Control**
     - Behavior: Record until user clicks "Stop Recording"
     - Duration input disabled

**Section 2: Compression Settings**

4. **Codec** (Dropdown)
   - Options: "h264" (default), "h265"
   - Applied to all cameras

5. **Quality** (Slider + Numeric Input)
   - Range: 0-51
   - Default: 20
   - Lower = better quality, larger file
   - Label: "Quality (0=best, 51=worst)"
   - Applied to all cameras

6. **Pixel Format Input** (Dropdown)
   - Options: "bayer_bggr8", "rgb24", etc.
   - Default: From .pfs file or "bayer_bggr8"

7. **Pixel Format Output** (Dropdown)
   - Options: "yuv420p", "rgb0", "bgr0"
   - Default: "yuv420p"

**Section 3: GPU Assignment**

8. **GPU Configuration Table**
   - **Headers**: Camera | GPU
   - **Rows**: One row per connected camera
   - **GPU Column**: Dropdown per camera
     - Options: "CPU" (-1), "GPU 0", "GPU 1", ... (detected GPUs)
     - Detection: Query available CUDA devices (Nvidia) or equivalent
   - **Example**:
     ```
     Camera1  →  [GPU 0 ▼]
     Camera2  →  [GPU 0 ▼]
     Camera3  →  [GPU 1 ▼]
     Camera4  →  [GPU 1 ▼]
     ```

**Section 4: Arduino Trigger Settings**

9. **Enable Arduino Trigger** (Checkbox)
   - Default: Unchecked
   - When checked: Enable fields below
   - **Critical**: Required for synchronized recording with hardware trigger

10. **Serial Port** (Dropdown + Refresh Button)
    - Auto-detect available serial ports
    - Options: "/dev/ttyACM0", "/dev/ttyUSB0", "COM3", etc.
    - Platform-specific defaults:
      - Linux: `/dev/ttyACM0`
      - Windows: `COM3`

11. **Baud Rate** (Dropdown)
    - Options: 9600, 19200, 115200
    - Default: 9600

12. **Trigger Pin** (Integer Input)
    - Default: 2
    - Range: 2-13 (Arduino digital pins)
    - Pin used for trigger signal output

13. **Upload Arduino Sketch** (Button)
    - Opens file dialog to select Arduino sketch
    - Default: `utils/arduino_sketch/arduino_sketch.ino`
    - Uses Arduino CLI or similar to upload
    - Shows upload progress and result

**Section 5: Recording Control**

14. **Start Recording Button**
    - **Label**: "Start Recording"
    - **State**:
      - Disabled: No cameras connected
      - Enabled: At least one camera connected
    - **Pre-Recording Validation**:
      1. Check all connected cameras use identical .pfs files
      2. Check all cameras have matching recording frame rates
      3. If Arduino enabled: Check serial port connection
      4. Check output directory is writable
      5. If validation fails: Show error dialog, prevent recording
    - **Recording Start Sequence**:
      1. Switch all cameras to hardware trigger mode (Line 1, Frame Start)
      2. Wait 5 seconds for camera warmup
      3. Start Arduino trigger at configured frequency
      4. Begin video encoding for all cameras
      5. Fix display frame rate to 10 fps for all cameras
      6. Change button to "Stop Recording" (red background)

15. **Stop Recording Button** (replaces Start button during recording)
    - **Label**: "Stop Recording"
    - **Background**: Red
    - **Behavior**:
      1. Stop Arduino trigger (reset pin to LOW)
      2. Signal all cameras to stop grabbing
      3. Flush video encoder queues
      4. Close video files
      5. Save metadata (frametimes.npy, frametimes.mat, metadata.csv)
      6. Switch cameras back to software trigger mode
      7. Restore individual display frame rates
      8. Show recording summary dialog

**Layout Example**:
```
┌─────────────────────────────┐
│  Recording Settings         │
├─────────────────────────────┤
│  Output Directory:          │
│  [/path/to/videos   ][...]  │
│                             │
│  Video Filename:            │
│  [0.mp4             ]       │
│                             │
│  Recording Duration:        │
│  ◉ Fixed: [60   ] seconds   │
│  ○ Manual control           │
│                             │
│  Codec:     [h264      ▼]   │
│  Quality:   [20|========]   │
│  Pix In:    [bayer_bggr8▼]  │
│  Pix Out:   [yuv420p   ▼]   │
│                             │
│  GPU Assignment:            │
│  Camera1  [GPU 0      ▼]    │
│  Camera2  [GPU 0      ▼]    │
│  Camera3  [GPU 1      ▼]    │
│  Camera4  [GPU 1      ▼]    │
│                             │
│  ☑ Enable Arduino Trigger   │
│  Port: [/dev/ttyACM0 ▼][↻]  │
│  Baud: [9600         ▼]     │
│  Pin:  [2            ]      │
│  [Upload Sketch...]         │
│                             │
│  ┌───────────────────────┐  │
│  │  START RECORDING      │  │
│  └───────────────────────┘  │
└─────────────────────────────┘
```

---

## 4. Application Workflows

### 4.1 Camera Connection Workflow

```
┌─────────────────────────────────────────────────────────────┐
│  1. Application Launch                                      │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  2. Enumerate Basler Cameras                                │
│     - Call pypylon.pylon.TlFactory.GetInstance()            │
│     - EnumerateDevices()                                    │
│     - Extract model name, serial number                     │
│     - Populate left sidebar camera list (grey)              │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  3. User Selects Camera in Sidebar                          │
│     - Enable "Connect" button                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  4. User Clicks "Connect"                                   │
│     - Create InstantCamera instance                         │
│     - Open camera: camera.Open()                            │
│     - Load .pfs settings if specified                       │
│     - Update camera name to black in sidebar                │
│     - Enable "Stream" button                                │
│     - Assign camera to next available grid cell             │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  5. User Clicks "Disconnect"                                │
│     - Stop streaming if active                              │
│     - Close camera: camera.Close()                          │
│     - Update camera name to grey in sidebar                 │
│     - Disable "Stream" button                               │
│     - Clear camera from grid cell                           │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Streaming Workflow (Software Trigger)

```
┌─────────────────────────────────────────────────────────────┐
│  1. User Clicks "Stream" (camera already connected)         │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  2. Configure Camera for Software Trigger                   │
│     - camera.TriggerMode.SetValue('Off')                    │
│     - camera.AcquisitionFrameRateEnable.SetValue(True)      │
│     - camera.AcquisitionFrameRate.SetValue(displayFrameRate)│
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  3. Start Grabbing Thread                                   │
│     - camera.StartGrabbing(GrabStrategy_OneByOne)           │
│     - Create QThread for frame grabbing                     │
│     - Connect signal to update grid view                    │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  4. Continuous Frame Display Loop                           │
│     - RetrieveResult() from camera buffer                   │
│     - Convert to QImage (handle Bayer if needed)            │
│     - Emit signal with QImage                               │
│     - Main thread updates QLabel in grid cell               │
│     - Update status bar with current FPS                    │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  5. User Clicks "Stop Stream"                               │
│     - Stop grabbing thread                                  │
│     - camera.StopGrabbing()                                 │
│     - Clear view display, show "No Signal"                  │
└─────────────────────────────────────────────────────────────┘
```

### 4.3 Recording Workflow (Hardware Trigger)

```
┌─────────────────────────────────────────────────────────────┐
│  1. User Clicks "Start Recording"                           │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  2. Pre-Recording Validation                                │
│     ✓ All connected cameras have identical .pfs files       │
│     ✓ All cameras have matching recording frame rates       │
│     ✓ Arduino serial port connected (if enabled)            │
│     ✓ Output directory exists and is writable               │
│     ✗ If any check fails: Show error dialog, abort          │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  3. Configure Cameras for Hardware Trigger                  │
│     - camera.TriggerMode.SetValue('On')                     │
│     - camera.TriggerSource.SetValue('Line1')                │
│     - camera.TriggerActivation.SetValue('RisingEdge')       │
│     - camera.StartGrabbing(GrabStrategy_OneByOne)           │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  4. Camera Warmup Period                                    │
│     - Wait 5 seconds for camera stabilization               │
│     - Show countdown in UI status bar                       │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  5. Start Arduino Trigger                                   │
│     - Open serial connection to Arduino                     │
│     - Send command: "SQWAVE,<pin>,<recordingFrameRate>\n"   │
│     - Arduino generates TTL pulses on configured pin        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  6. Start Video Encoding                                    │
│     For each connected camera:                              │
│     - Create output folder: <videoFolder>/<cameraName>/     │
│     - Initialize FFmpeg writer with compression settings    │
│     - Start writer thread to consume frame queue            │
│     - Fix display frame rate to 10 fps                      │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  7. Recording Loop                                          │
│     For each camera:                                        │
│     - Grab triggered frame from camera buffer               │
│     - Add to write queue for video encoding                 │
│     - Every Nth frame: Update display (10 fps limit)        │
│     - Record timestamp and frame number                     │
│     - Update UI with recording progress                     │
│     - Check for stop signal or duration limit               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  8. User Clicks "Stop Recording" OR Duration Reached        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  9. Stop Arduino Trigger                                    │
│     - Send command: "STOP\n"                                │
│     - Arduino resets trigger pin to LOW                     │
│     - Close serial connection                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  10. Finalize Recording                                     │
│      For each camera:                                       │
│      - Signal grabbing thread to stop                       │
│      - camera.StopGrabbing()                                │
│      - Flush write queue to video file                      │
│      - Close FFmpeg writer                                  │
│      - Save metadata files:                                 │
│        * frametimes.npy (numpy array)                       │
│        * frametimes.mat (MATLAB format)                     │
│        * metadata.csv (recording parameters)                │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  11. Post-Recording Cleanup                                 │
│      - Switch cameras back to software trigger mode         │
│      - Restore individual display frame rates               │
│      - Show recording summary dialog:                       │
│        * Total frames recorded per camera                   │
│        * Actual average frame rate                          │
│        * Total recording duration                           │
│        * Output file locations                              │
└─────────────────────────────────────────────────────────────┘
```

### 4.4 Configuration Management Workflow

```
┌─────────────────────────────────────────────────────────────┐
│  Save Configuration Preset                                  │
├─────────────────────────────────────────────────────────────┤
│  1. User clicks "Save Configuration" toolbar button         │
│  2. Show "Save Preset" dialog:                              │
│     - Preset name input                                     │
│     - Description (optional)                                │
│  3. Serialize current state to JSON/YAML:                   │
│     - Camera names and .pfs file paths                      │
│     - Frame dimensions and rates                            │
│     - Recording settings (codec, quality, etc.)             │
│     - GPU assignments                                       │
│     - Arduino settings                                      │
│  4. Save to: ~/.campy/presets/<preset_name>.json            │
│  5. Add preset to "Load Configuration" menu                 │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Load Configuration Preset                                  │
├─────────────────────────────────────────────────────────────┤
│  1. User clicks "Load Configuration" toolbar button         │
│  2. Show file dialog with available presets                 │
│  3. Parse JSON/YAML configuration file                      │
│  4. Validate configuration:                                 │
│     - Check .pfs files exist                                │
│     - Verify frame dimensions are valid                     │
│     - Check serial port availability (if Arduino enabled)   │
│  5. Apply configuration to UI:                              │
│     - Update all settings in left sidebar                   │
│     - Update recording settings in right sidebar            │
│     - Update GPU assignments                                │
│  6. If cameras currently connected:                         │
│     - Prompt: "Apply settings to connected cameras?"        │
│     - If yes: Reload camera settings                        │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Legacy YAML Config Import                                  │
├─────────────────────────────────────────────────────────────┤
│  1. User selects existing campy_config.yaml file            │
│  2. Parse YAML using existing configurator.py logic         │
│  3. Map YAML parameters to GUI settings                     │
│  4. Populate UI with imported values                        │
│  5. Optionally save as new GUI preset                       │
└─────────────────────────────────────────────────────────────┘
```

---

## 5. Technical Implementation Details

### 5.1 Camera State Machine

Each camera maintains a state:

```python
class CameraState(Enum):
    DISCONNECTED = 0   # Enumerated but not connected
    CONNECTED = 1      # Connected but not streaming
    STREAMING = 2      # Actively streaming (software trigger)
    RECORDING = 3      # Recording video (hardware trigger)
```

**State Transitions**:
- DISCONNECTED → CONNECTED: User clicks "Connect"
- CONNECTED → STREAMING: User clicks "Stream"
- STREAMING → CONNECTED: User clicks "Stop Stream"
- CONNECTED → RECORDING: User clicks "Start Recording" (all cameras)
- RECORDING → CONNECTED: User clicks "Stop Recording" (all cameras)
- CONNECTED → DISCONNECTED: User clicks "Disconnect"

**Invalid Transitions**:
- STREAMING → RECORDING: Must stop streaming first
- Actually, STREAMING state auto-stops when recording starts

### 5.2 Trigger Mode Handling

**Software Trigger Mode** (for streaming):
```python
camera.TriggerMode.SetValue('Off')
camera.AcquisitionFrameRateEnable.SetValue(True)
camera.AcquisitionFrameRate.SetValue(displayFrameRate)
```

**Hardware Trigger Mode** (for recording):
```python
camera.TriggerMode.SetValue('On')
camera.TriggerSource.SetValue('Line1')  # External trigger line
camera.TriggerSelector.SetValue('FrameStart')
camera.TriggerActivation.SetValue('RisingEdge')
# Note: Frame rate controlled by Arduino trigger frequency
```

### 5.3 Frame Display Throttling

During recording, limit display updates to 10 fps to prevent system overload:

```python
display_interval = 1.0 / 10.0  # 10 fps
recording_fps = camera_settings['recordingFrameRate']
frame_skip = int(recording_fps / 10.0)

for frame_number in recording_loop:
    frame = grab_frame()
    write_queue.append(frame)  # Always write
    
    # Only update display every Nth frame
    if frame_number % frame_skip == 0:
        display_queue.append(frame)
```

### 5.4 Arduino Trigger Integration

**Arduino Sketch Requirements**:
- Located: `utils/arduino_sketch/arduino_sketch.ino`
- Serial Commands:
  - `SQWAVE,<pin>,<frequency>\n` - Start square wave
  - `STOP\n` - Stop square wave, reset pin to LOW
  - `CALIBRATE,<factor>\n` - Clock calibration (optional)

**Upload Process** (if auto-upload implemented):
- Detect Arduino CLI installation
- Command: `arduino-cli upload -p <port> -b arduino:avr:uno arduino_sketch.ino`
- Alternative: Instruct user to manually upload

**Communication Protocol**:
```python
import serial

arduino = serial.Serial(port='/dev/ttyACM0', baudrate=9600, timeout=2)
time.sleep(2)  # Wait for Arduino reset

# Start trigger at 60 Hz on pin 2
arduino.write(b"SQWAVE,2,60\n")

# Wait for response
response = arduino.readline().decode().strip()
print(response)  # "Square wave started..."

# Later: Stop trigger
arduino.write(b"STOP\n")
arduino.close()
```

### 5.5 Video Writer Configuration

Based on existing `writer.py` logic:

```python
# GPU encoding (Nvidia example)
writer_params = {
    'codec': 'h264_nvenc',
    'pix_fmt_in': 'bayer_bggr8',
    'pix_fmt_out': 'yuv420p',
    'fps': 60,
    'size': (1920, 1200),
    'output_params': [
        '-preset', 'fast',
        '-qp', '20',
        '-bf:v', '0',
        '-fps_mode', 'passthrough',
        '-gpu', '0',
    ]
}

# CPU encoding (fallback)
writer_params = {
    'codec': 'libx264',
    'pix_fmt_in': 'bayer_bggr8',
    'pix_fmt_out': 'yuv420p',
    'fps': 60,
    'size': (1920, 1200),
    'output_params': [
        '-preset', 'fast',
        '-tune', 'fastdecode',
        '-crf', '20',
    ]
}
```

### 5.6 Metadata File Generation

After recording, save metadata for each camera:

**frametimes.npy** (NumPy binary):
```python
import numpy as np
data = np.array([frame_numbers, timestamps])
np.save('frametimes.npy', data)
```

**frametimes.mat** (MATLAB format):
```python
from scipy.io import savemat
savemat('frametimes.mat', {
    'frameNumber': frame_numbers,
    'timeStamp': timestamps
})
```

**metadata.csv** (human-readable):
```csv
"key","value"
"cameraName","Camera1"
"cameraSerialNo","12345678"
"frameWidth","1920"
"frameHeight","1200"
"frameRate","60.0"
"totalFrames","3600"
"totalTime","60.0"
"codec","h264"
"quality","20"
...
```

### 5.7 Error Handling

**Pre-Recording Validation Errors**:

1. **Mismatched Camera Settings**:
   ```
   Error: Camera Settings Mismatch
   
   All cameras must use identical settings for synchronized recording.
   
   Camera1: bayer8_3dot5ms_explosure_1920x1200.pfs
   Camera2: bayer8_5ms_explosure.pfs  ← Different
   
   Please ensure all cameras use the same .pfs file.
   ```

2. **Mismatched Frame Rates**:
   ```
   Error: Frame Rate Mismatch
   
   All cameras must have the same recording frame rate.
   
   Camera1: 60.0 fps
   Camera3: 30.0 fps  ← Different
   
   Please set all cameras to the same recording frame rate.
   ```

3. **Arduino Connection Failed**:
   ```
   Error: Arduino Trigger Not Available
   
   Cannot connect to Arduino on port /dev/ttyACM0.
   
   Please check:
   - Arduino is connected
   - Correct serial port selected
   - Arduino sketch uploaded
   ```

4. **Output Directory Not Writable**:
   ```
   Error: Cannot Write to Output Directory
   
   Directory: /path/to/videos
   
   Please check:
   - Directory exists
   - You have write permissions
   - Sufficient disk space available
   ```

**Runtime Errors**:

1. **Frame Drop Detection**:
   - Monitor frame timestamps
   - If gaps > 2x expected interval: Log warning
   - Show notification in UI status bar

2. **FFmpeg Pipe Broken**:
   - Catch exception in writer thread
   - Stop recording gracefully
   - Show error dialog with FFmpeg log

3. **Camera Disconnected During Recording**:
   - Detect missing camera
   - Continue recording other cameras
   - Show notification
   - Mark failed camera in final summary

### 5.8 Collapsible Sidebar Implementation

**PyQt Implementation with Fullscreen and Percentage-Based Sizing**:
```python
from PyQt6.QtWidgets import QMainWindow, QSplitter, QWidget
from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QScreen

class CampyMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Set window to fullscreen (maximized)
        self.showMaximized()
        
        # Get screen dimensions for calculating initial sizes
        screen = QApplication.primaryScreen().geometry()
        screen_width = screen.width()
        
        # Create main splitter for three-panel layout
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(self.main_splitter)
        
        # Left sidebar
        self.left_sidebar = QWidget()
        self.left_sidebar.setMinimumWidth(30)   # Collapsed width
        # Maximum 40% of screen width
        self.left_sidebar_max_width = int(screen_width * 0.4)
        
        # Center content
        self.center_widget = QWidget()
        
        # Right sidebar
        self.right_sidebar = QWidget()
        self.right_sidebar.setMinimumWidth(30)  # Collapsed width
        self.right_sidebar_max_width = int(screen_width * 0.4)
        
        self.main_splitter.addWidget(self.left_sidebar)
        self.main_splitter.addWidget(self.center_widget)
        self.main_splitter.addWidget(self.right_sidebar)
        
        # Calculate initial sizes: 20% left, 60% center, 20% right
        left_width = int(screen_width * 0.20)
        center_width = int(screen_width * 0.60)
        right_width = int(screen_width * 0.20)
        
        # Set initial sizes [left, center, right]
        self.main_splitter.setSizes([left_width, center_width, right_width])
        
        # Store expanded widths for restoring after collapse
        self.left_sidebar_expanded_width = left_width
        self.right_sidebar_expanded_width = right_width
        
        # Enable splitter handles to be draggable
        self.main_splitter.setHandleWidth(3)
        self.main_splitter.setChildrenCollapsible(False)  # Prevent complete collapse via dragging
        
        # Style the splitter handles for better visibility on hover
        self.main_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #cccccc;
            }
            QSplitter::handle:hover {
                background-color: #999999;
            }
            QSplitter::handle:horizontal {
                width: 3px;
            }
        """)
        
        # Restore previous state if exists
        self.restore_window_state()
    
    def toggle_left_sidebar(self):
        """Toggle left sidebar collapse/expand"""
        current_sizes = self.main_splitter.sizes()
        
        if current_sizes[0] > 50:  # Currently expanded
            # Save current width before collapsing
            self.left_sidebar_expanded_width = current_sizes[0]
            # Collapse: set to 30px
            collapsed_width = 30
            self.main_splitter.setSizes([
                collapsed_width,
                current_sizes[1] + current_sizes[0] - collapsed_width,
                current_sizes[2]
            ])
        else:  # Currently collapsed
            # Expand: restore to saved width or default 20%
            if self.left_sidebar_expanded_width < 200:
                self.left_sidebar_expanded_width = int(self.width() * 0.20)
            
            self.main_splitter.setSizes([
                self.left_sidebar_expanded_width,
                current_sizes[1] - self.left_sidebar_expanded_width + current_sizes[0],
                current_sizes[2]
            ])
    
    def toggle_right_sidebar(self):
        """Toggle right sidebar collapse/expand"""
        current_sizes = self.main_splitter.sizes()
        
        if current_sizes[2] > 50:  # Currently expanded
            # Save current width before collapsing
            self.right_sidebar_expanded_width = current_sizes[2]
            # Collapse: set to 30px
            collapsed_width = 30
            self.main_splitter.setSizes([
                current_sizes[0],
                current_sizes[1] + current_sizes[2] - collapsed_width,
                collapsed_width
            ])
        else:  # Currently collapsed
            # Expand: restore to saved width or default 20%
            if self.right_sidebar_expanded_width < 200:
                self.right_sidebar_expanded_width = int(self.width() * 0.20)
            
            self.main_splitter.setSizes([
                current_sizes[0],
                current_sizes[1] - self.right_sidebar_expanded_width + current_sizes[2],
                self.right_sidebar_expanded_width
            ])
    
    def save_window_state(self):
        """Save window and splitter state"""
        settings = QSettings('CamPy', 'MainWindow')
        settings.setValue('geometry', self.saveGeometry())
        settings.setValue('windowState', self.saveState())
        settings.setValue('splitter_state', self.main_splitter.saveState())
        
        # Save sidebar widths for restoration
        current_sizes = self.main_splitter.sizes()
        settings.setValue('left_sidebar_width', current_sizes[0])
        settings.setValue('right_sidebar_width', current_sizes[2])
        settings.setValue('left_sidebar_expanded_width', self.left_sidebar_expanded_width)
        settings.setValue('right_sidebar_expanded_width', self.right_sidebar_expanded_width)
    
    def restore_window_state(self):
        """Restore window and splitter state from previous session"""
        settings = QSettings('CamPy', 'MainWindow')
        
        # Restore window geometry and state
        geometry = settings.value('geometry')
        if geometry:
            self.restoreGeometry(geometry)
        
        window_state = settings.value('windowState')
        if window_state:
            self.restoreState(window_state)
        
        # Restore splitter state
        splitter_state = settings.value('splitter_state')
        if splitter_state:
            self.main_splitter.restoreState(splitter_state)
        
        # Restore sidebar expanded widths
        left_width = settings.value('left_sidebar_expanded_width', type=int)
        if left_width:
            self.left_sidebar_expanded_width = left_width
        
        right_width = settings.value('right_sidebar_expanded_width', type=int)
        if right_width:
            self.right_sidebar_expanded_width = right_width
    
    def closeEvent(self, event):
        """Save state when window closes"""
        self.save_window_state()
        event.accept()
```

**Handling Window Resize**:
```python
def resizeEvent(self, event):
    """Update sidebar constraints when window is resized"""
    super().resizeEvent(event)
    
    # Update maximum widths based on new window size (40% of width)
    new_width = self.width()
    self.left_sidebar_max_width = int(new_width * 0.4)
    self.right_sidebar_max_width = int(new_width * 0.4)
    
    # Ensure sidebars don't exceed new maximum
    current_sizes = self.main_splitter.sizes()
    needs_adjustment = False
    
    if current_sizes[0] > self.left_sidebar_max_width:
        current_sizes[0] = self.left_sidebar_max_width
        needs_adjustment = True
    
    if current_sizes[2] > self.right_sidebar_max_width:
        current_sizes[2] = self.right_sidebar_max_width
        needs_adjustment = True
    
    if needs_adjustment:
        # Recalculate center width
        current_sizes[1] = new_width - current_sizes[0] - current_sizes[2]
        self.main_splitter.setSizes(current_sizes)
```

### 5.9 Platform-Specific Considerations

**Windows**:
- Serial ports: COM1, COM3, etc.
- FFmpeg binary: Check Anaconda installation or system PATH
- File paths: Use Windows-style paths (but Qt handles this)

**Linux**:
- Serial ports: /dev/ttyACM0, /dev/ttyUSB0, etc.
- FFmpeg binary: Check system installation or compile with GPU support
- File paths: POSIX paths
- Permissions: May need `sudo usermod -a -G dialout $USER` for serial access

**GPU Detection**:
- Nvidia: Check `nvidia-smi` or use pynvml
- AMD: Check for AMF support
- Intel: Check for QSV support

---

## 6. Configuration File Format

### 6.1 GUI Preset Format (JSON)

```json
{
  "preset_name": "4cam_60fps_recording",
  "created_at": "2025-11-17T10:30:00",
  "description": "4 camera setup at 60fps with GPU encoding",
  "cameras": [
    {
      "camera_index": 0,
      "camera_name": "Camera1",
      "camera_settings_file": "./configs/bayer8_3dot5ms_explosure_1920x1200.pfs",
      "frame_width": 1920,
      "frame_height": 1200,
      "display_frame_rate": 10.0,
      "recording_frame_rate": 60.0,
      "gpu_id": 0
    },
    {
      "camera_index": 1,
      "camera_name": "Camera2",
      "camera_settings_file": "./configs/bayer8_3dot5ms_explosure_1920x1200.pfs",
      "frame_width": 1920,
      "frame_height": 1200,
      "display_frame_rate": 10.0,
      "recording_frame_rate": 60.0,
      "gpu_id": 0
    }
  ],
  "recording": {
    "video_folder": "/home/user/Videos/campy_recordings",
    "video_filename": "0.mp4",
    "duration_mode": "fixed",
    "duration_seconds": 60,
    "codec": "h264",
    "quality": 20,
    "pixel_format_input": "bayer_bggr8",
    "pixel_format_output": "yuv420p",
    "preset": "fast"
  },
  "arduino": {
    "enabled": true,
    "serial_port": "/dev/ttyACM0",
    "baud_rate": 9600,
    "trigger_pin": 2
  }
}
```

### 6.2 Backward Compatibility with YAML

GUI should support importing legacy `campy_config.yaml` files:

```python
def import_yaml_config(yaml_path):
    """Import legacy YAML config and convert to GUI settings"""
    with open(yaml_path, 'r') as f:
        yaml_config = yaml.safe_load(f)
    
    gui_config = {
        'recording': {
            'video_folder': yaml_config['videoFolder'],
            'video_filename': yaml_config['videoFilename'],
            'duration_seconds': yaml_config.get('recTimeInSec', None),
            'codec': yaml_config['codec'],
            'quality': yaml_config['quality'],
            # ... map other fields
        },
        'cameras': []
    }
    
    # Map per-camera settings
    for i in range(yaml_config['numCams']):
        camera_config = {
            'camera_index': yaml_config['cameraSelection'][i],
            'camera_name': yaml_config['cameraNames'][i],
            'camera_settings_file': yaml_config['cameraSettings'],
            'recording_frame_rate': yaml_config['frameRate'],
            'gpu_id': yaml_config['gpuID'][i] if isinstance(yaml_config['gpuID'], list) else yaml_config['gpuID'],
            # ... map other fields
        }
        gui_config['cameras'].append(camera_config)
    
    return gui_config
```

---

## 7. Implementation Phases

### Phase 1: Core GUI Structure
- [ ] Main window initialized to fullscreen/maximized state
- [ ] Three-panel layout with QSplitter
- [ ] Left sidebar (20% width, min 200px, max 40%)
- [ ] Right sidebar (20% width, min 200px, max 40%)
- [ ] Center content area (60% width, expandable)
- [ ] Draggable splitter handles between panels (3px, visible on hover)
- [ ] Collapsible sidebar functionality for both left and right sidebars
- [ ] Sidebar state persistence between sessions (width + collapse state)
- [ ] Window resize handling to maintain percentage constraints
- [ ] Center 2x2 grid layout with dynamic resizing
- [ ] Top toolbar with basic buttons (including sidebar toggle buttons)
- [ ] Menu bar (File, Edit, View, Help)
- [ ] Keyboard shortcuts for sidebar toggling (Ctrl+1, Ctrl+2)

### Phase 2: Camera Integration
- [ ] Enumerate Basler cameras
- [ ] Camera connection/disconnection
- [ ] Load and apply .pfs settings
- [ ] Camera state management
- [ ] Grid cell assignment for connected cameras

### Phase 3: Live Streaming
- [ ] Software trigger mode configuration
- [ ] Frame grabbing thread per camera
- [ ] Frame display in grid cells
- [ ] Status bar updates (resolution, FPS)
- [ ] Fullscreen mode for individual cameras

### Phase 4: Recording System
- [ ] Hardware trigger mode configuration
- [ ] FFmpeg video writer integration
- [ ] Recording state machine
- [ ] Frame queue management
- [ ] Metadata file generation
- [ ] Display frame rate throttling during recording

### Phase 5: Arduino Trigger Integration
- [ ] Serial port enumeration
- [ ] Arduino communication protocol
- [ ] Trigger start/stop sequence
- [ ] Camera warmup delay
- [ ] Pin reset on stop
- [ ] (Optional) Arduino sketch upload

### Phase 6: Configuration Management
- [ ] Save/load configuration presets (JSON)
- [ ] Import legacy YAML configs
- [ ] Apply configuration to cameras
- [ ] Configuration validation

### Phase 7: GPU Management
- [ ] Detect available GPUs (Nvidia/AMD/Intel)
- [ ] GPU assignment UI per camera
- [ ] FFmpeg encoder parameter generation per GPU type

### Phase 8: Error Handling & Validation
- [ ] Pre-recording validation checks
- [ ] Runtime error detection and recovery
- [ ] User-friendly error dialogs
- [ ] Logging system

### Phase 9: Polish & Optimization
- [ ] Responsive UI during long operations
- [ ] Progress indicators
- [ ] Tooltips and help text
- [ ] Keyboard shortcuts
- [ ] Recording summary dialog
- [ ] Performance optimization

### Phase 10: Cross-Platform Testing
- [ ] Test on Windows
- [ ] Test on Linux
- [ ] Platform-specific adjustments
- [ ] Serial port handling differences
- [ ] FFmpeg binary detection

---

## 8. Dependencies and Requirements

### 8.1 Python Packages
```
PyQt6>=6.4.0           # GUI framework
pypylon>=2.0.0         # Basler camera API
imageio-ffmpeg>=0.4.9  # FFmpeg integration
numpy>=1.21.0          # Frame data handling
scipy>=1.7.0           # MATLAB file export
pyserial>=3.5          # Arduino communication
pyyaml>=6.0            # Config file parsing
```

### 8.2 System Requirements
- Python 3.7+
- Basler Pylon SDK (with developer options)
- FFmpeg with hardware encoding support
- Arduino IDE (for sketch upload) - optional
- GPU drivers (Nvidia CUDA / AMD AMF / Intel QSV) - optional

### 8.3 Hardware Requirements
- Basler machine vision camera(s)
- (Optional) Nvidia/AMD/Intel GPU for hardware encoding
- (Optional) Arduino/Teensy microcontroller for triggering
- Sufficient disk I/O for multi-camera recording

---

## 9. Future Enhancements (Out of Scope for Initial Release)

1. **Multi-Monitor Support**
   - Detach camera views to separate windows
   - Multi-monitor layout presets

2. **Advanced Camera Features**
   - Adjust exposure/gain in real-time during streaming
   - White balance adjustment
   - ROI (Region of Interest) configuration

3. **Recording Features**
   - Pause/resume recording
   - Multiple recording sessions without restart
   - Scheduled recording (time-based triggers)

4. **Playback Integration**
   - In-app video playback
   - Frame-by-frame analysis
   - Multi-camera synchronized playback

5. **Calibration Tools**
   - Integrated camera calibration workflow
   - Checkerboard detection
   - Export calibration parameters

6. **Remote Control**
   - Network API for remote triggering
   - Web interface for monitoring
   - Multi-machine synchronized recording

7. **Advanced Synchronization**
   - PTP (Precision Time Protocol) support
   - Genlock support
   - Sub-microsecond synchronization

8. **Data Analysis**
   - Frame timestamp analysis
   - Dropped frame detection and visualization
   - Real-time statistics dashboard

---

## 10. Testing Checklist

### 10.1 UI Operations
- [ ] Window starts maximized/fullscreen on launch
- [ ] Window can be resized and moved normally
- [ ] Collapse/expand left sidebar (button and keyboard shortcut)
- [ ] Collapse/expand right sidebar (button and keyboard shortcut)
- [ ] Manually resize left sidebar by dragging splitter handle
- [ ] Manually resize right sidebar by dragging splitter handle
- [ ] Splitter handles show hover effect (color change, cursor change)
- [ ] Sidebar minimum width constraint (200px) is enforced
- [ ] Sidebar maximum width constraint (40% of window) is enforced
- [ ] Sidebar state persists after application restart (width + collapse state)
- [ ] Camera view area properly resizes when sidebars collapse/expand
- [ ] Both sidebars can be collapsed simultaneously
- [ ] Window resizing maintains sidebar percentage constraints
- [ ] Sidebar custom widths are preserved when toggling collapse/expand
- [ ] Multi-monitor support: window opens on correct monitor

### 10.2 Camera Operations
- [ ] Enumerate cameras on startup
- [ ] Connect to single camera
- [ ] Connect to multiple cameras (2, 3, 4)
- [ ] Disconnect camera while streaming
- [ ] Disconnect camera while recording
- [ ] Hot-plug camera detection

### 10.3 Streaming
- [ ] Start streaming single camera
- [ ] Start streaming multiple cameras
- [ ] Stop streaming
- [ ] Change display frame rate during streaming
- [ ] Fullscreen mode enter/exit
- [ ] Frame rate counter accuracy

### 10.4 Recording
- [ ] Record with fixed duration (auto-stop)
- [ ] Record with manual stop
- [ ] Validate pre-recording checks (mismatched settings)
- [ ] Camera warmup delay (5 seconds)
- [ ] Display throttled to 10 fps during recording
- [ ] All video files created correctly
- [ ] Metadata files generated (npy, mat, csv)
- [ ] Video playback confirms synchronization

### 10.5 Arduino Trigger
- [ ] Serial port enumeration
- [ ] Connect to Arduino
- [ ] Start trigger at various frequencies (30, 60, 100 Hz)
- [ ] Stop trigger (pin reset to LOW)
- [ ] Trigger during recording
- [ ] Handle Arduino disconnection gracefully

### 10.6 Configuration
- [ ] Save configuration preset
- [ ] Load configuration preset
- [ ] Import legacy YAML config
- [ ] Apply configuration to connected cameras
- [ ] Configuration validation

### 10.7 Error Handling
- [ ] Invalid .pfs file path
- [ ] Mismatched camera settings before recording
- [ ] Arduino connection failure
- [ ] Output directory not writable
- [ ] Disk full during recording
- [ ] FFmpeg encoding error

### 10.8 Cross-Platform
- [ ] Windows 10/11 functionality
- [ ] Linux (Ubuntu 20.04+) functionality
- [ ] Serial port naming differences
- [ ] File path handling

---

## 11. Documentation Requirements

1. **User Manual**
   - Installation instructions (per platform)
   - Quick start guide
   - Feature descriptions with screenshots
   - Troubleshooting common issues

2. **Developer Documentation**
   - Architecture overview
   - Module descriptions
   - API documentation (auto-generated from docstrings)
   - Contribution guidelines

3. **Arduino Guide**
   - Sketch upload instructions
   - Wiring diagram for trigger connection
   - Supported Arduino boards

4. **Video Tutorial**
   - GUI walkthrough
   - Recording workflow demonstration
   - Configuration management

---

## Appendix A: Key Differences from Command-Line Version

| Aspect | Command-Line | GUI |
|--------|-------------|-----|
| **Window Mode** | N/A | Fullscreen/maximized with resizable panels |
| **Configuration** | YAML file required | Interactive settings in UI, save presets |
| **Camera Connection** | Auto-connect at start | Manual connect per camera |
| **Trigger Mode** | Fixed per config | Dynamic: software for streaming, hardware for recording |
| **Arduino Control** | Separate terminal script | Integrated into recording workflow |
| **Display** | Optional, commented out | Core feature with 2x2 grid, expandable |
| **Multi-GPU** | Config file list | Interactive assignment per camera |
| **Validation** | Runtime errors | Pre-recording validation with dialogs |
| **Monitoring** | Console logs | Real-time UI status indicators |
| **Layout** | N/A | Percentage-based (20%-60%-20%), user-adjustable |

---

## Appendix B: Reference Screenshots (Conceptual)

### Main Window Layout (Fullscreen/Maximized)
```
┌────────────────────────────────────────────────────────────────────────────┐
│ CamPy - Multi-Camera Recording System                            [_][□][×] │
├────────────────────────────────────────────────────────────────────────────┤
│ [Connect] [Stream] [⚙Config] [💾Save] [📂Load] [🔄Refresh] [◧][◨]        │
├───────────┬───────────────────────────────────────────────────┬────────────┤
│ Cameras ▶ ║                 Camera Views                      ║◀ Recording │
│  (20%)    ║                    (60%)                          ║    (20%)   │
│           │                                                   │            │
│ ● Camera1 │  ┌──────────────────┬──────────────────┐        │ Output:    │
│ ● Camera2 │  │ Camera1          │ Camera2          │        │ [/videos]  │
│   Camera3 │  │ [Live Video]     │ [Live Video]     │        │            │
│   Camera4 │  │                  │                  │        │ Filename:  │
│           │  │ 1920x1200|60fps  │ 1920x1200|60fps  │        │ [0.mp4]    │
│═══════════│  ├──────────────────┼──────────────────┤        │            │
│ Settings  │  │ Camera3          │ Camera4          │        │ Duration:  │
│           │  │ [No Signal]      │ [No Signal]      │        │ [60] sec   │
│ Name:     │  │                  │                  │        │            │
│ [Camera1] │  │                  │                  │        │ Quality:   │
│           │  └──────────────────┴──────────────────┘        │ [20]       │
│ .pfs:     │                                                   │            │
│ [Browse]  │                                                   │ GPU Assign:│
│           │                                                   │ Cam1[GPU0] │
│ Size:     │                                                   │ Cam2[GPU0] │
│ 1920x1200 │                                                   │            │
│           │                                                   │ ☑Arduino   │
│ FPS:      │                                                   │ /dev/ttyACM│
│ Disp: 10  │                                                   │            │
│ Rec:  60  │                                                   │ [START     │
│           │                                                   │  RECORDING]│
└───────────┴───────────────────────────────────────────────────┴────────────┘
│ Ready | 4 cameras detected | Arduino connected on /dev/ttyACM0             │
└────────────────────────────────────────────────────────────────────────────┘

Note: 
- ║ symbols represent draggable splitter handles (3px wide, hover to highlight)
- Sidebars show percentage of total window width
- Window opens maximized to full screen by default
- All panel widths are user-adjustable by dragging splitter handles
```

---

**End of GUI Specification Document**
