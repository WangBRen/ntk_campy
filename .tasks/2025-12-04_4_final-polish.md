# Context
File name: 2025-12-04_4_final-polish.md
Created at: 2025-12-04_14:00:00
Created by: user
Yolo Mode: Off

# Task Description
修复以下5个问题：

1. 移除Camera Settings中的refresh按钮和camera name（未使用）
2. 录制完成后恢复streaming显示为display FPS（现在冻结）
3. 修复数字键盘输入无效的问题
4. 添加"Connect All Cameras"按钮
5. Frametime差异计算单位从秒改为毫秒（乘1000）

# Analysis
[快速分析]

# Proposed Solution
[快速规划]

# Task Progress

## 2025-12-04_14:15:00
**Modified Files:**

1. `campy/gui/widgets/camera_settings_panel.py`
   - 移除camera name输入框（未使用）
   - get_settings()中使用默认name
   - set_settings()移除name设置
   - 所有spinbox添加setKeyboardTracking(True)启用数字键盘

2. `campy/gui/main_window.py`
   - 移除toolbar中的refresh按钮
   - 移除refresh_action信号连接
   - _on_recording_stopped()中添加重启streaming逻辑
   - 添加_on_camera_connect_requested()处理Connect All
   - 连接camera_double_clicked信号

3. `campy/gui/widgets/recording_panel.py`
   - 所有spinbox添加setKeyboardTracking(True)

4. `campy/gui/widgets/camera_list_widget.py`
   - 添加Connect All按钮到header
   - 实现_on_connect_all_clicked()方法
   - 添加必要的imports (QPushButton, QHBoxLayout, logging)

5. `utils/cal_frametime_dif.py`
   - 默认time_unit从'us'改为'ms'
   - 添加注释说明单位转换

6. `campy/gui/controllers/recording_controller.py`
   - _run_sync_validation()调用时使用time_unit='ms'

**Changes Summary:**
- 问题1：移除未使用的camera name和refresh按钮 ✓
- 问题2：录制后恢复streaming显示 ✓
- 问题3：启用数字键盘输入 ✓
- 问题4：添加Connect All按钮 ✓
- 问题5：Frametime单位改为毫秒 ✓

**Status:** SUCCESSFUL

