# Campy Recording Automation - Implementation Summary

## Overview

Created a complete automation solution for multi-camera synchronized recording with campy. The implementation provides both automated and manual workflows.

## Files Created/Modified

### 1. `run_campy_recording.py` (NEW)
**Main automation script** - Handles the complete recording workflow automatically.

**Features:**
- Validates environment and inputs
- Converts PFS file format automatically
- Extracts resolution from PFS
- Updates YAML configuration in-place
- Manages campy-acquire and arduino_trigger processes
- Real-time output logging
- Synchronization verification
- Automatic cleanup of temporary files
- Graceful shutdown on interruption

**Dependencies:** (all included in campy environment)
- PyYAML (already in setup.py requirements)
- Standard library modules

### 2. `example_recording.sh` (NEW)
**Example shell script** - Demonstrates how to use the automation script.

**Features:**
- Activates conda environment
- Sets recording parameters
- Calls Python automation script
- Provides clear success/failure feedback
- Creates timestamped output folders

### 3. `INSTRUCTION.md` (UPDATED)
**Enhanced user documentation** - Added comprehensive automation guide.

**Updates:**
- Added automated script section at the top
- Detailed parameter reference
- Usage examples
- Log file format documentation
- Updated Quick Reference with both automated and manual workflows
- Added troubleshooting for automation script

### 4. `AUTOMATION_SUMMARY.md` (NEW - this file)
**Implementation documentation** - Summary of automation implementation.

## Usage Examples

### Basic Usage (Automated)

```bash
conda activate campy

python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/test_recording \
  --framerate 60 \
  --duration 20 \
  --arduino-port /dev/ttyACM0
```

### Using the Example Script

```bash
# Edit example_recording.sh to customize parameters
vi example_recording.sh

# Run the script
./example_recording.sh
```

### Custom Log File

```bash
python run_campy_recording.py \
  --pfs configs/my_settings.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/experiment_001 \
  --framerate 120 \
  --duration 3600 \
  --arduino-port /dev/ttyUSB0 \
  --arduino-pin 3 \
  --log-file logs/experiment_001.log
```

## Script Parameters

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `--pfs` | Yes | - | Camera settings PFS file path |
| `--config` | Yes | - | Recording configuration YAML file |
| `--output` | Yes | - | Output video folder |
| `--framerate` | Yes | - | Frame rate in Hz (1-1000) |
| `--duration` | Yes | - | Recording duration in seconds |
| `--arduino-port` | Yes | - | Arduino serial port |
| `--arduino-pin` | No | 2 | Arduino trigger pin |
| `--log-file` | No | auto | Custom log file path |

## Workflow Comparison

### Automated Workflow (1 command)
1. Run `python run_campy_recording.py` with parameters
2. Wait for completion
3. Review log file and synchronization results

### Manual Workflow (6+ commands)
1. Activate conda environment
2. Convert PFS file
3. Extract resolution from PFS
4. Edit YAML configuration manually
5. Start campy-acquire (Terminal 1)
6. Wait 5 seconds
7. Start arduino_trigger (Terminal 2)
8. Monitor both terminals
9. Stop arduino_trigger
10. Stop campy-acquire
11. Verify synchronization
12. Clean up temp files

**Time saved:** ~5-10 minutes per recording session
**Error reduction:** Eliminates manual YAML editing errors

## Technical Implementation Details

### PFS Processing
- Calls existing `utils/convert_pfs.py`
- Parses converted PFS for Width/Height
- Creates temporary file in `/tmp/` directory
- Automatic cleanup on exit

### YAML Modification
- Uses PyYAML for safe parsing
- Updates 6 parameters: videoFolder, frameRate, recTimeInSec, cameraSettings, frameWidth, frameHeight
- Preserves all other configuration
- Modifies in-place (no backup created)

### Process Management
- subprocess.Popen for background processes
- Real-time stdout/stderr capture
- Monitors campy-acquire exit status
- 5-second initialization delay
- Graceful shutdown with SIGINT

### Logging
- Dual output: file + console
- Timestamped entries: `[YYYY-MM-DD HH:MM:SS] LEVEL: message`
- Captures all process output
- Synchronization results included
- Default filename: `campy_recording_YYYYMMDD_HHMMSS.log`

### Error Handling
- Input validation before execution
- Environment verification
- File existence checks
- Process failure detection
- Cleanup on interruption (Ctrl+C)
- Detailed error messages

## Testing Recommendations

### Test 1: Short Recording
```bash
python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /tmp/test_recording \
  --framerate 10 \
  --duration 5 \
  --arduino-port /dev/ttyACM0
```
**Expected:** 5-second recording at 10 fps, ~50 frames per camera

### Test 2: Interruption Handling
```bash
# Start recording, then press Ctrl+C after 2-3 seconds
python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /tmp/test_interrupt \
  --framerate 60 \
  --duration 30 \
  --arduino-port /dev/ttyACM0
```
**Expected:** Graceful shutdown, temp files removed, partial recording preserved

### Test 3: Invalid Inputs
```bash
python run_campy_recording.py \
  --pfs configs/nonexistent.pfs \
  --config configs/4cams.yaml \
  --output /tmp/test_error \
  --framerate 60 \
  --duration 10 \
  --arduino-port /dev/ttyACM0
```
**Expected:** Clear error message, no processes started

## Maintenance

### Future Enhancements
- Auto-detect Arduino port (scan `/dev/ttyACM*`)
- Support for multiple output formats
- Email notification on completion
- Web interface for remote monitoring
- Integration with data pipeline

### Dependencies to Monitor
- PyYAML compatibility (currently using version in campy env)
- Arduino trigger protocol changes
- Campy-acquire output format changes

## Troubleshooting

### Script won't run
- Check conda environment: `echo $CONDA_DEFAULT_ENV`
- Verify Python version: `python --version` (should be 3.7+)
- Check file permissions: `chmod +x run_campy_recording.py`

### Processes don't start
- Review log file for detailed errors
- Verify campy-acquire is in PATH: `which campy-acquire`
- Check Arduino connection: `ls -l /dev/ttyACM*`

### YAML not updating
- Verify YAML file has write permissions
- Check YAML syntax before running script
- Backup important configurations before testing

## Benefits

✅ **Reduced human error** - No manual YAML editing
✅ **Faster setup** - 1 command vs 10+ manual steps
✅ **Better logging** - Complete audit trail
✅ **Easier debugging** - All output captured
✅ **Reproducible** - Same parameters every time
✅ **Safer** - Automatic cleanup and error handling

## Integration with Existing Workflow

The automation script **does not replace** existing tools:
- Uses `utils/convert_pfs.py` for PFS conversion
- Uses `utils/arduino_trigger.py` for triggering
- Uses `utils/cal_frametime_dif.py` for verification
- Uses existing YAML configuration files

It **orchestrates** these tools automatically with proper parameter management.

## Documentation Updates

All documentation has been updated to reflect the automation:
- `INSTRUCTION.md` - Complete usage guide
- `example_recording.sh` - Practical example
- This file - Technical implementation details

Users can choose between:
1. **Automated workflow** - For routine recordings
2. **Manual workflow** - For advanced control/debugging

Both workflows are fully documented and supported.

