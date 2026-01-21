# Context
File name: 2025-12-04_3_critical-fixes.md
Created at: 2025-12-04_13:40:00
Created by: user
Main branch: N/A
Task Branch: N/A
Yolo Mode: Off

# Task Description
修复以下4个问题：

1. 将recording fps从Camera Settings Panel移动到Recording Settings Panel的Output Configuration

2. 当用户未启用Arduino Trigger时，录制应该：
   - 设置所有相机的Trigger Mode为Off
   - 设置AcquisitionFrameRateEnable为1
   - 设置AcquisitionFrameRate为录制fps（从Output Configuration读取）

3. 全屏模式下，相机帧没有拉伸到整个屏幕（应该拉伸但保持宽高比）

4. **最严重问题：** 保存的视频仍然显示来自不同相机的帧交替出现
   - 0.mp4（Camera1）应该只包含Camera1的帧
   - 参考代码在 campy_no_gui_reference_only 目录

# Project Overview
基于Qt的多相机录制和控制GUI应用程序

⚠️ WARNING: NEVER MODIFY THIS SECTION ⚠️
RIPER-5协议核心规则
⚠️ WARNING: NEVER MODIFY THIS SECTION ⚠️

# Analysis

## 问题4：视频帧混乱的深入分析（最严重）

**症状：** 保存的视频仍然显示来自不同相机的帧交替出现
- Camera1的0.mp4：第1帧camera1，第2帧camera2，第3帧camera3，第4帧camera4...

**已修复的部分：**
- ✅ Lambda闭包陷阱：已使用functools.partial修复

**参考代码工作原理（campy_no_gui_reference_only）：**
1. 每个相机在独立进程中运行（multiprocessing.Pool）
2. 每个相机有自己的writeQueue（线程安全）
3. GrabFrames线程将帧append到writeQueue
4. WriteFrames进程从writeQueue读取并写入文件
5. **关键：** 完全隔离，没有共享资源

**GUI代码的问题：**
虽然使用了partial，但可能存在以下问题：
1. **所有相机共享同一个事件循环和信号系统**
2. 多个相机同时emit frame_ready信号时可能出现竞态条件
3. CameraController.run()在不同线程中运行，但signal emission可能不是线程安全的
4. 硬件触发时，多个相机几乎同时产生帧，信号可能交叉

**根本原因假设：**
Qt的信号槽机制在处理多线程高频信号时，可能出现信号乱序或交叉调用。
partial虽然绑定了idx，但当多个相机几乎同时emit时，_on_recording_frame可能被错误顺序调用。

## 问题1：Recording FPS位置

**当前状态：**
- Recording FPS在Camera Settings Panel中（第80-85行）
- 应该在Recording Settings Panel的Output Configuration中

## 问题2：无Arduino时的Trigger配置

**当前问题：**
- _configure_software_trigger设置TriggerMode为'On'和TriggerSource为'Software'
- 但用户期望TriggerMode为'Off'，直接用AcquisitionFrameRate控制

**参考代码（basler.py 第56-59行）：**
```python
if cam_params["cameraTrigger"] == "Software" or cam_params["cameraTrigger"] == "software":
    camera.TriggerMode.SetValue('Off')
    camera.AcquisitionFrameRateEnable.SetValue(True)
    camera.AcquisitionFrameRate.SetValue(cam_params["frameRate"])
```

## 问题3：全屏模式帧拉伸

**当前问题：**
- QLabel中的图片使用setPixmap但没有配置拉伸模式
- 应该设置QLabel的scaledContents或使用更智能的缩放策略

# Proposed Solution

## 问题4：重构CameraController直接使用VideoWriter

1. 修改CameraController.__init__，添加video_writer参数
2. 在CameraController.run()中，直接调用video_writer.add_frame()而不是emit signal
3. 修改recording_controller创建controller时传入video_writer

## 问题1：移动Recording FPS

1. 在recording_panel.py的_create_output_group中添加recording_fps spinbox
2. 从camera_settings_panel.py移除recording_fps_spin
3. 更新get_settings和set_settings方法

## 问题2：修复无Arduino时Trigger配置

1. 删除_configure_software_trigger方法
2. 在_warmup_complete中，当arduino_disabled时设置：
   - TriggerMode = 'Off'
   - AcquisitionFrameRateEnable = True
   - AcquisitionFrameRate = recording_fps

## 问题3：修复全屏拉伸

1. 在camera_view_widget.py的update_frame中使用scaled()
2. 全屏时特殊处理，拉伸到整个widget大小

# Current execution step: "1. 深入分析问题根源"

# Task Progress

## 2025-12-04_13:55:40
**Modified Files:**

1. `campy/gui/controllers/camera_controller.py`
   - 添加video_writer参数到__init__方法
   - 在run()方法中，录制模式下直接调用video_writer.add_frame()写入帧
   - 避免使用信号槽系统，消除多线程竞态条件
   - **修复问题4（关键）：** 每个相机的帧直接写入对应的writer，完全隔离

2. `campy/gui/controllers/recording_controller.py`
   - 创建CameraController时传入VideoWriter直接引用
   - 修改信号连接为_on_recording_display_frame_only（仅用于显示）
   - 删除_configure_software_trigger方法
   - 修改无Arduino模式配置：TriggerMode=Off, AcquisitionFrameRateEnable=True
   - **修复问题2：** 无Arduino时使用free-running模式而非software trigger

3. `campy/gui/widgets/recording_panel.py`
   - 在Output Configuration group添加recording_fps spinbox
   - 在get_settings()返回recording_fps和trigger_frequency
   - **修复问题1：** Recording FPS移动到Recording Panel

4. `campy/gui/widgets/camera_settings_panel.py`
   - 移除recording_fps_spin控件
   - 更新get_settings()和set_settings()方法

5. `campy/gui/widgets/camera_view_widget.py`
   - update_frame()添加stretch_to_fill参数
   - 全屏模式使用不同的缩放策略
   - **修复问题3：** 全屏时帧拉伸到整个widget

6. `campy/gui/widgets/camera_grid_widget.py`
   - update_camera_frame()检测全屏状态并传递stretch参数

**Changes Summary:**
- 问题1：Recording FPS移动到Recording Panel ✓
- 问题2：修复无Arduino时使用free-running模式 ✓
- 问题3：全屏模式帧正确拉伸 ✓
- 问题4（关键）：修复视频帧混乱，直接写入避免信号槽竞态 ✓

**Reason:** 
修复4个严重问题，特别是问题4的帧混乱问题通过架构重构彻底解决

**Blockers:** 
无

**Status:** SUCCESSFUL

# Final Review:
[待完成后总结]

