# Context
File name: 2025-12-04_7_ffmpeg-segfault.md
Created at: 2025-12-04_17:15:00
Created by: user

# Task Description
修复使用60fps_5k_expo.pfs时FFmpeg段错误

# Analysis

**错误信息：**
```
[rawvideo @ 0x559ba8c14d40] Packet corrupt (stream = 0, dts = 162).
[rawvideo @ 0x559ba8c49e80] Invalid buffer size, packet size 589824 < expected frame_size 2304000
```

- expected frame_size 2304000 = 1920 × 1200 (GUI使用的配置值)
- actual packet size 589824 或 1966080 (相机实际输出)

**根本原因：**
GUI使用UI中设置的frameWidth/frameHeight初始化FFmpeg，但相机加载.pfs文件后实际使用的分辨率可能不同（.pfs文件中有Width/Height设置）。

**参考代码的正确做法（basler.py:61-63）：**
```python
# Load settings from Pylon features file
pylon.FeaturePersistence.Load(cam_params['cameraSettings'], camera.GetNodeMap(), False)

# Get camera information and save to cam_params for metadata
cam_params['frameWidth'] = camera.Width.GetValue()
cam_params['frameHeight'] = camera.Height.GetValue()
```

# Proposed Solution

修改 `camera_manager.py` 的 `connect_camera()` 方法：
- 在OpenCamera()后，从相机读取实际的Width和Height
- 使用 `camera.Width.GetValue()` 和 `camera.Height.GetValue()`
- 覆盖cam_params中的值
- 添加警告日志如果实际值与UI设置不同

# Task Progress

## 2025-12-04_17:15:00
**Modified Files:**

1. `campy/gui/controllers/camera_manager.py`
   - 在connect_camera()方法中，OpenCamera()之后添加代码
   - 使用 `camera.Width.GetValue()` 和 `camera.Height.GetValue()` 获取实际分辨率
   - 比较实际值与配置值，如果不同则记录警告并更新
   - 确保cam_params['frameWidth']和['frameHeight']使用相机实际值
   - **修复段错误：** FFmpeg现在使用相机实际分辨率而非UI配置值

**Root Cause:**
.pfs文件可能包含与UI设置不同的Width/Height参数。相机加载.pfs后使用文件中的值，但FFmpeg使用UI设置的值，导致帧大小不匹配。

**Solution:**
与参考代码一致，从相机硬件读取实际分辨率，确保FFmpeg使用正确的帧大小。

**Changes Summary:**
- ✓ 从相机读取实际Width和Height
- ✓ 自动更新cam_params使用实际值
- ✓ 添加警告日志提示用户分辨率差异
- ✓ 与参考代码实现一致

**Status:** SUCCESSFUL

