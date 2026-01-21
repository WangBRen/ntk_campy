# Dynamic Camera Layout Support

## Overview

CamPy GUI now supports automatic layout adjustment based on the number of connected cameras:
- **4 cameras or less**: Uses 2x2 grid layout
- **5-6 cameras**: Automatically switches to 2x3 grid layout

## Key Updates

### 1. Camera Grid Widget (`camera_grid_widget.py`)

**New Features:**
- Dynamic layout switching between 2x2 and 2x3 grids
- Automatic adjustment based on connected camera count
- Extended support for up to 6 simultaneous camera views

**Layout Structures:**

**2x2 Layout (4 cameras):**
```
┌─────────────┬─────────────┐
│  Camera 0   │  Camera 1   │
├─────────────┼─────────────┤
│  Camera 2   │  Camera 3   │
└─────────────┴─────────────┘
```

**2x3 Layout (6 cameras):**
```
┌─────────┬─────────┬─────────┐
│ Camera0 │ Camera1 │ Camera2 │
├─────────┼─────────┼─────────┤
│ Camera3 │ Camera4 │ Camera5 │
└─────────┴─────────┴─────────┘
```

**New Methods:**
- `set_camera_count(count)`: Set camera count and automatically adjust layout
- `_create_2x2_layout()`: Create 2x2 grid for 4 cameras
- `_create_2x3_layout()`: Create 2x3 grid for 6 cameras
- `_clear_layout()`: Clear current layout before switching

### 2. Main Window (`main_window.py`)

**New Method:**
- `_update_camera_grid_layout()`: Updates grid layout based on connected camera count

**Updated Event Handlers:**
- `_on_camera_connected()`: Automatically updates camera view names and layout
- `_on_camera_disconnected()`: Updates layout when cameras disconnect

### 3. GPU Assignment (`recording_panel.py`)

**Already Dynamic:**
- `update_gpu_assignments()` already supports dynamic camera counts
- Automatically creates GPU assignment dropdowns for all connected cameras
- Supports 1-6 cameras (theoretically more)

**GPU Assignment Panel (6 cameras):**
```
GPU Assignment
├─ Camera 0: [GPU Dropdown]
├─ Camera 1: [GPU Dropdown]
├─ Camera 2: [GPU Dropdown]
├─ Camera 3: [GPU Dropdown]
├─ Camera 4: [GPU Dropdown]
└─ Camera 5: [GPU Dropdown]
```

### 4. Configuration Files

**New 6-Camera Configuration:**
- `configs/6cams.yaml`: 6-camera configuration example
- GPU assignment example: `gpuID: [0,1,0,1,0,1]` (alternating between 2 GPUs)

## Usage

### Basic Usage
1. Launch GUI: `python -m campy.gui.app` or `./run_gui.sh`
2. Connect cameras through the camera list
3. GUI automatically detects camera count and adjusts layout:
   - 1-4 cameras: 2x2 layout
   - 5-6 cameras: 2x3 layout

### Dynamic Switching Example
```python
# Connect 4 cameras -> automatically uses 2x2 layout
connect_camera(0)
connect_camera(1)
connect_camera(2)
connect_camera(3)  # Now showing 2x2 grid

# Connect 2 more cameras -> automatically switches to 2x3 layout
connect_camera(4)
connect_camera(5)  # Now showing 2x3 grid
```

### GPU Assignment Recommendations

**Single GPU System:**
```yaml
gpuID: [0,0,0,0,0,0]  # All cameras use GPU 0
```

**Dual GPU System:**
```yaml
gpuID: [0,1,0,1,0,1]  # Alternate between GPU 0 and 1
```

**Triple GPU System:**
```yaml
gpuID: [0,1,2,0,1,2]  # Rotate through GPU 0, 1, 2
```

## Technical Details

### Layout Switching Mechanism
1. Camera connect/disconnect triggers `_update_camera_grid_layout()`
2. Checks current connected camera count
3. Calls `camera_grid_widget.set_camera_count()` if needed
4. Widget internally creates new splitter layout
5. Camera view instances remain unchanged, only layout is reorganized

### Fullscreen Mode
- Fullscreen mode supports all 6 cameras
- Works correctly in both 2x2 and 2x3 layouts
- Remembers original layout when entering fullscreen, restores on exit

### Performance Optimization
- Layout switching only occurs when needed (avoids redundant creation)
- Camera view widgets are reused, not rebuilt on layout switch
- GPU assignments update dynamically without affecting existing connections

## Limitations

- Maximum support for 6 simultaneous camera displays
- If more than 6 cameras are connected, only first 6 are displayed (warning shown)
- Recommended configurations:
  - 4 cameras: 2x2 layout, minimum 1 GPU recommended
  - 6 cameras: 2x3 layout, minimum 2 GPUs recommended for optimal performance

## Compatibility

- Backward compatible: existing 4-camera configurations still work
- Configuration files: supports both `.yaml` (legacy) and `.json` (new) formats
- Auto-detection: no manual layout mode configuration needed, fully automatic

## Testing Scenarios

### Scenario 1: 4-Camera System
1. Connect 4 cameras
2. Verify 2x2 layout displays correctly
3. Test recording functionality
4. Verify GPU assignments are correctly applied

### Scenario 2: 6-Camera System
1. Connect 6 cameras
2. Verify automatic switch to 2x3 layout
3. Test all camera views display properly
4. Verify GPU assignments extend to 6 cameras
5. Test recording functionality

### Scenario 3: Dynamic Switching
1. Connect 3 cameras first (2x2 layout)
2. Connect 4th, 5th, 6th cameras
3. Verify automatic switch to 2x3 layout when 5th camera connects
4. Disconnect cameras, verify switch back to 2x2

## Troubleshooting

### Issue: Layout doesn't switch after connecting 6 cameras
- Check logs: `log/campy_gui_*.log`
- Verify cameras are truly connected (green status in camera list)
- Restart GUI

### Issue: GPU assignment options don't show 6 cameras
- Ensure all cameras are connected (green in camera list)
- Check recording panel's GPU Assignment section
- If showing "No cameras connected", connect cameras first

### Issue: Some camera views show black screen
- Check if camera is streaming
- Review error messages in logs
- Verify .pfs configuration file path is correct

## Files Modified

- `campy/gui/widgets/camera_grid_widget.py` - Camera grid widget
- `campy/gui/main_window.py` - Main window
- `campy/gui/widgets/recording_panel.py` - Recording panel (already supported dynamic count)
- `configs/6cams.yaml` - New 6-camera configuration example

## Date

2025-12-17

