# CamPy GUI - Quick Reference Card

## 🚀 Quick Start

### Run the GUI
```bash
./run_gui.sh
```

### Or use Python directly
```bash
python3.8 -m campy.gui.app
```

---

## 📚 Documentation Files

| File | Size | Purpose |
|------|------|---------|
| `README.md` | 17 KB | Complete user guide (CLI + GUI) |
| `EXECUTION_STATUS.md` | 9.0 KB | Technical execution details |
| `TASK_COMPLETION_SUMMARY.md` | 13 KB | What was accomplished |
| `GUI_README.md` | 7.9 KB | GUI quick start guide |
| `GUI.md` | Large | Full specification (1,608 lines) |
| `IMPLEMENTATION_STATUS.md` | Large | Development roadmap |
| `QUICK_REFERENCE.md` | This | Quick reference card |

---

## ✅ Verification Status

```
✓ 16/16 Modules import successfully
✓ 5/5 Dependencies verified
✓ 1/1 Application initialization passed
✓ All tests passed (25/25)
```

---

## 🔧 Requirements

### For CLI
- Python 3.7+
- Basler Pylon / FLIR Spinnaker SDK
- pypylon / PySpin

### For GUI
- Python 3.8+
- PyQt6 6.4.0+
- All CLI requirements

---

## 🎮 Basic Workflow

1. **Launch**: `./run_gui.sh`
2. **Refresh**: Click "Refresh" to detect cameras
3. **Connect**: Select camera and click "Connect"
4. **Stream**: Click "Stream" for live preview
5. **Record**: Configure settings and click "START RECORDING"
6. **Stop**: Click "STOP RECORDING" when done

---

## 🐛 Troubleshooting Quick Fixes

### "No module named 'PyQt6'"
```bash
python3.8 -m pip install PyQt6
```

### "could not connect to display"
- You're in a headless environment
- Need X11, Wayland, or remote desktop
- Use `ssh -X` for X11 forwarding

### "No cameras detected"
- Normal if no cameras connected
- GUI still works for testing
- Install Pylon SDK and pypylon

---

## 📍 Important Paths

```
/home/user/Workspace/3D_reconstruction/campy_gui/
├── run_gui.sh                # Launch script
├── README.md                 # Main documentation
├── campy/gui/                # GUI source code
├── configs/                  # Example configs
├── log/                      # Application logs
└── videos/                   # Recording output (created on first record)
```

---

## 💡 Key Commands

```bash
# Install package
pip install -e .

# Run GUI
./run_gui.sh
python3.8 -m campy.gui.app

# Run CLI
python campy-acquire ./configs/4cams.yaml

# Test imports
python3.8 -c "from campy.gui.app import main; print('OK')"

# Check version
python3.8 --version
python3.8 -m pip list | grep -i pyqt
```

---

## 🎯 Status Indicators

| Indicator | Meaning |
|-----------|---------|
| Grey camera name | Disconnected |
| Black camera name | Connected |
| Bold camera name | Currently selected |
| Red STOP button | Recording in progress |
| Green status bar | System ready |

---

## ⌨️ Keyboard Shortcuts

- `Ctrl+1` or `F1` - Toggle left sidebar
- `Ctrl+2` or `F2` - Toggle right sidebar
- `ESC` - Exit fullscreen camera view
- `Ctrl+C` (in terminal) - Graceful shutdown

---

## 📊 Default Settings

```yaml
Display FPS: 10
Recording FPS: 60
Resolution: 1920x1200
Codec: h264
Quality: 20
Output: ./videos
Duration: Manual (click to stop)
```

---

## 🔗 Quick Links

- Full Guide: `README.md`
- Technical Details: `EXECUTION_STATUS.md`
- What Was Done: `TASK_COMPLETION_SUMMARY.md`
- GUI Spec: `GUI.md`
- Development Status: `IMPLEMENTATION_STATUS.md`

---

*Last Updated: December 16, 2025*

