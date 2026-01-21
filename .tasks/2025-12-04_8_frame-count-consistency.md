# Context
File name: 2025-12-04_8_frame-count-consistency.md
Created at: 2025-12-04_17:30:00
Created by: user

# Task Description
修复录制时不同相机帧数不一致的问题（3611/3610/3609/3608）

# Analysis

**问题症状：**
- Camera1: 3611 frames
- Camera2: 3610 frames  
- Camera3: 3609 frames
- Camera4: 3608 frames

**期望：** 所有相机应该有完全相同的帧数（duration × fps）

**当前实现问题：**
1. RecordingController检查所有相机达到target后才stop
2. 但不同相机可能在不同时刻被检查
3. 导致有些相机多录了几帧

**参考代码做法：**
```python
# unicam.py GrabFrames:139-165
while(not stopReadQueue):
    # Grab and write frame
    frameNumber += 1
    # ...
    if frameNumber >= grabdata["numImagesToGrab"]:
        break  # 每个相机独立检查并停止
```

# Proposed Solution

**方案：** 让每个VideoWriter独立检查并停止
1. VideoWriter添加target_frame_count参数
2. 在写入帧时检查是否达到target
3. 达到后自动停止自己的writing循环
4. RecordingController移除集中式检查

# Task Progress

## 2025-12-04_17:30:00
**Modified Files:**

1. `campy/gui/controllers/video_writer.py`
   - __init__添加target_frame_count参数
   - run()方法写入帧后检查frame_count >= target_frame_count
   - 达到目标后设置self.running = False停止写入
   - 每个writer独立控制停止，确保帧数精确一致

2. `campy/gui/controllers/recording_controller.py`
   - 在创建VideoWriter前计算target_frame_count
   - 传递target_frame_count到VideoWriter构造函数
   - 移除_on_recording_display_frame_only中的集中式检查
   - 简化逻辑，让每个writer自己管理停止时机

**Root Cause:**
集中式检查导致竞态条件：当检测到"所有相机达到目标"时，有些相机可能已经多录了几帧。

**Solution:**
参考代码的独立检查模式：每个grabber/writer独立检查自己的帧数并停止，确保所有相机精确录制相同帧数。

**Changes Summary:**
- ✓ VideoWriter独立检查并停止
- ✓ 所有相机将录制完全相同的帧数
- ✓ 符合duration × fps的精确计算
- ✓ 与参考代码逻辑一致

**Status:** SUCCESSFUL

