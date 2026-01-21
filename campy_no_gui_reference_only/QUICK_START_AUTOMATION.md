# Quick Start: Automated Recording

## TL;DR - One Command Recording

```bash
conda activate campy

python run_campy_recording.py \
  --pfs configs/60fps_5k_expo.pfs \
  --config configs/4cams.yaml \
  --output /home/user/Videos/my_recording \
  --framerate 60 \
  --duration 300 \
  --arduino-port /dev/ttyACM0
```

**That's it!** The script handles everything automatically.

## What Happens Automatically

1. ✅ PFS file format conversion
2. ✅ Resolution extraction from PFS
3. ✅ YAML configuration update
4. ✅ campy-acquire initialization
5. ✅ 5-second wait for camera setup
6. ✅ Arduino trigger start
7. ✅ Recording monitoring
8. ✅ Process shutdown
9. ✅ Synchronization verification
10. ✅ Cleanup of temporary files
11. ✅ Detailed logging

## Required Parameters

| Parameter | What to Provide | Example |
|-----------|-----------------|---------|
| `--pfs` | Your PFS file from Pylon Viewer | `configs/60fps_5k_expo.pfs` |
| `--config` | Your YAML config file | `configs/4cams.yaml` |
| `--output` | Where to save videos | `/home/user/Videos/recording` |
| `--framerate` | Frames per second | `60` |
| `--duration` | Seconds to record | `300` |
| `--arduino-port` | Arduino connection | `/dev/ttyACM0` |

## Using the Example Script

Edit `example_recording.sh` with your parameters:

```bash
vi example_recording.sh
```

Then run:

```bash
./example_recording.sh
```

## Output

**Videos:** `<output_folder>/<CameraName>/0.mp4`

**Log file:** `campy_recording_YYYYMMDD_HHMMSS.log`

**Sync data:** Displayed in log and console

## Stopping Early

Press `Ctrl+C` - Everything cleans up automatically.

## Common Issues

**"Camera already in use"**
→ Close Pylon Viewer

**"Arduino port not found"**
→ Check: `ls /dev/ttyACM*`

**"campy-acquire not found"**
→ Run: `conda activate campy`

## Full Documentation

- **User Guide:** `INSTRUCTION.md`
- **Technical Details:** `AUTOMATION_SUMMARY.md`
- **Example:** `example_recording.sh`

