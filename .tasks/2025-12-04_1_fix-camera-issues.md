# Context
File name: 2025-12-04_1_fix-camera-issues.md
Created at: 2025-12-04_12:47:15
Created by: user
Main branch: N/A (not a git repository)
Task Branch: N/A
Yolo Mode: Off

# Task Description
修复以下4个问题：

1. 当用户断开相机连接时，程序应该释放该特定相机相关的所有资源。否则，当用户断开连接并想要再次连接到该特定相机时，会弹出错误"camera <index> already streaming"。

2. 当用户从相机流式传输帧时，用户应该能够右键单击程序中的帧。然后弹出浮动菜单显示"Enter Full Screen"，它应该使用户能够全屏查看特定相机的帧。类似地，当用户在全屏视图中再次右键单击时，应该弹出一个浮动菜单显示"Exit Full Screen"。它将使用户能够恢复到2x2网格中的默认视图。

3. 当用户完成多个相机的录制后，程序应该运行`utils/cal_frametime_dif.py`来验证不同相机录制之间的同步。然后在qt gui中将结果打印为弹出消息。

4. 当用户读取相机设置.pfs文件时。然后相机设置面板中的参数`Frame Width`和`Frame Height`应该更改为.pfs文件中的`Width`和`Height`。

# Project Overview
这是一个基于Qt的多相机录制和控制GUI应用程序，使用PyQt来管理多个相机的流式传输、录制和设置。

⚠️ WARNING: NEVER MODIFY THIS SECTION ⚠️
RIPER-5协议核心规则：
- 必须在每个响应开头声明当前模式
- 不能在没有明确许可的情况下在模式之间转换
- 在EXECUTE模式下，必须100%遵循计划
- 在REVIEW模式下，必须标记即使是最小的偏差
- 没有权力在声明的模式之外做出独立决定
⚠️ WARNING: NEVER MODIFY THIS SECTION ⚠️

# Analysis

## 问题1：相机断开连接时未正确释放资源

**现状分析：**
- `camera_manager.py` 的 `disconnect_camera()` 方法（125-146行）：
  - 调用 `basler.CloseCamera()` 关闭相机
  - 从 `connected_cameras` 字典中删除相机
  - 发出 `camera_disconnected` 信号
- **问题根源**：`disconnect_camera()` 没有检查并停止正在运行的 streaming controller
  - 如果相机正在streaming，`camera_controllers` 字典中仍有该相机的controller
  - controller的线程仍在运行并持有相机资源
  - 再次连接时，相机仍然被之前的controller占用

**需要修复：**
- 在 `disconnect_camera()` 中添加逻辑，先调用 `stop_streaming()` 来停止并清理controller

## 问题2：相机视图缺少右键菜单和全屏功能

**现状分析：**
- `camera_view_widget.py`（1-103行）：
  - 已经有 `contextMenuEvent()` 方法（101-103行）
  - 发出 `right_clicked` 信号
- `camera_grid_widget.py`（1-71行）：
  - 接收 `right_clicked` 信号并转发为 `camera_view_clicked` 信号（69-71行）
  - 但没有在主窗口中连接和处理
- `main_window.py`：
  - 没有连接 `camera_view_clicked` 信号
  - 没有实现全屏功能

**需要实现：**
- 在 `main_window.py` 中连接 `camera_view_clicked` 信号
- 实现右键菜单显示"Enter Full Screen"/"Exit Full Screen"
- 实现全屏视图功能：隐藏其他相机视图，放大选中的相机视图
- 实现退出全屏功能：恢复2x2网格布局

## 问题3：录制完成后未运行同步验证脚本

**现状分析：**
- `recording_controller.py` 的 `stop_recording()` 方法（547-602行）：
  - 停止录制
  - 刷新缓冲区
  - 发出 `recording_stopped` 信号
  - 但没有运行同步验证
- `utils/cal_frametime_dif.py` 已存在，可以验证多相机同步
  - 需要传入录制视频的基础目录
  - 分析各个Camera*子目录中的 `frametimes.npy` 文件

**需要实现：**
- 在 `recording_stopped` 信号处理中，调用 `cal_frametime_dif.py` 脚本
- 将脚本输出解析并显示在QMessageBox中
- 考虑异常情况：frametimes.npy文件不存在、只有一个相机等

## 问题4：读取.pfs文件时未更新Frame Width/Height

**现状分析：**
- `camera_settings_panel.py`（1-136行）：
  - 有 `_browse_pfs_file()` 方法（94-103行）选择.pfs文件
  - 但只是设置文件路径，没有解析文件内容
  - Frame Width 和 Frame Height 的 spinbox 不会自动更新
- .pfs文件格式（configs/60fps_3.5k_expo_cropped.pfs）：
  - 第7-8行包含 `Width` 和 `Height` 参数
  - 格式：`Width	1024` 和 `Height	1108`

**需要实现：**
- 在 `_browse_pfs_file()` 或创建新方法解析.pfs文件
- 读取 Width 和 Height 值
- 自动更新 `width_spin` 和 `height_spin` 的值

# Proposed Solution

## 问题1：修复相机断开连接时的资源释放

**实施方案：**
- 修改 `campy/gui/controllers/camera_manager.py` 的 `disconnect_camera()` 方法
- 在关闭相机之前，先检查该相机是否正在streaming
- 如果正在streaming，先调用 `stop_streaming(index)` 停止并清理controller
- 然后再执行原有的关闭相机逻辑

**修改位置：** `campy/gui/controllers/camera_manager.py` 第125-146行

---

## 问题2：实现右键菜单和全屏功能

**实施方案：**

### 2.1 在 CameraGridWidget 中添加全屏支持
- 添加 `fullscreen_camera_index` 状态变量（-1表示非全屏）
- 添加 `enter_fullscreen(index)` 方法：隐藏其他3个相机视图，让选中的相机占据整个grid
- 添加 `exit_fullscreen()` 方法：恢复2x2 grid布局，显示所有相机视图

### 2.2 在 CameraViewWidget 中实现右键菜单
- 重写 `contextMenuEvent()` 方法
- 根据当前是否全屏显示不同菜单项："Enter Full Screen" 或 "Exit Full Screen"
- 需要从外部传入全屏状态信息

### 2.3 在 MainWindow 中连接信号和处理逻辑
- 连接 `camera_grid_widget.camera_view_clicked` 信号
- 实现 `_on_camera_view_right_clicked(index)` 处理函数
- 显示QMenu，根据状态显示"Enter Full Screen"或"Exit Full Screen"
- 调用 grid widget 的全屏方法

**修改文件：**
- `campy/gui/widgets/camera_grid_widget.py` 
- `campy/gui/widgets/camera_view_widget.py`
- `campy/gui/main_window.py`

---

## 问题3：录制完成后运行同步验证脚本

**实施方案：**

### 3.1 重构 cal_frametime_dif.py 脚本
- 将核心计算逻辑提取为函数 `calculate_sync_statistics(base_dir)`
- 返回结构化数据（字典）而不是打印输出
- 保持命令行接口不变（main()函数）

### 3.2 创建 SyncValidator 类（可选）或直接使用函数
- 在 `campy/gui/controllers/recording_controller.py` 中导入验证函数
- 在 `stop_recording()` 完成后调用验证
- 捕获异常（文件不存在、只有一个相机等情况）

### 3.3 在 MainWindow 中显示验证结果
- 添加新信号 `sync_validation_completed` 到 RecordingController
- 在 MainWindow 中连接信号并显示 QMessageBox
- 格式化显示同步统计信息

**修改文件：**
- `utils/cal_frametime_dif.py`
- `campy/gui/controllers/recording_controller.py`
- `campy/gui/main_window.py`

---

## 问题4：从.pfs文件自动读取分辨率参数

**实施方案：**

### 4.1 在 CameraSettingsPanel 中添加 PFS 解析方法
- 添加 `_parse_pfs_file(file_path)` 方法
- 读取.pfs文件内容
- 使用正则表达式或简单字符串匹配提取 `Width` 和 `Height` 值
- 返回字典或元组 `(width, height)`

### 4.2 修改 _browse_pfs_file() 方法
- 选择文件后，调用 `_parse_pfs_file()` 解析
- 如果成功解析到 Width 和 Height，自动更新 spinbox 值
- 如果解析失败，记录警告但不阻止用户继续

**修改文件：**
- `campy/gui/widgets/camera_settings_panel.py`

---

## 实施顺序和依赖关系

问题之间相互独立，可以按任意顺序实施。建议顺序：
1. 问题1（最简单，影响最关键）
2. 问题4（独立，影响中等）
3. 问题3（涉及脚本重构）
4. 问题2（UI改动最大，最后实施以便测试）

# Current execution step: "准备进入EXECUTE模式"

# Implementation Checklist

## 问题1：修复相机断开连接资源释放
1. [ ] 修改 camera_manager.py disconnect_camera() 方法
2. [ ] 在断开前检查并停止streaming

## 问题2：实现右键菜单和全屏功能  
3. [ ] 在 camera_grid_widget.py 添加全屏状态变量
4. [ ] 在 camera_grid_widget.py 实现 enter_fullscreen() 方法
5. [ ] 在 camera_grid_widget.py 实现 exit_fullscreen() 方法
6. [ ] 在 camera_grid_widget.py 实现 is_fullscreen() 方法
7. [ ] 在 main_window.py _setup_signals() 连接 camera_view_clicked 信号
8. [ ] 在 main_window.py 实现 _on_camera_view_right_clicked() 方法
9. [ ] 在 main_window.py 实现右键菜单显示逻辑

## 问题3：录制完成后运行同步验证
10. [ ] 重构 cal_frametime_dif.py 提取 calculate_sync_statistics() 函数
11. [ ] 在 recording_controller.py 添加 sync_validation_completed 信号
12. [ ] 在 recording_controller.py stop_recording() 调用验证函数
13. [ ] 在 main_window.py 连接 sync_validation_completed 信号
14. [ ] 在 main_window.py 实现 _on_sync_validation_completed() 显示结果

## 问题4：从.pfs文件读取分辨率
15. [ ] 在 camera_settings_panel.py 实现 _parse_pfs_file() 方法
16. [ ] 修改 camera_settings_panel.py _browse_pfs_file() 调用解析并更新UI

# Task Progress

## 2025-12-04_13:02:01
**Modified Files:**
1. `campy/gui/controllers/camera_manager.py`
   - 修改 `disconnect_camera()` 方法
   - 添加逻辑：在断开相机前先检查并停止streaming
   - 确保相机资源被正确释放

2. `campy/gui/widgets/camera_grid_widget.py`
   - 添加 `fullscreen_camera_index` 状态变量
   - 实现 `enter_fullscreen(index)` 方法：隐藏其他相机，让选中相机占据整个grid
   - 实现 `exit_fullscreen()` 方法：恢复2x2网格布局
   - 实现 `is_fullscreen()` 和 `get_fullscreen_camera_index()` 辅助方法
   - 添加 logging 导入

3. `campy/gui/main_window.py`
   - 在 `_setup_signals()` 中连接 `camera_grid_widget.camera_view_clicked` 信号
   - 实现 `_on_camera_view_right_clicked(index)` 方法：显示右键菜单
   - 实现 `_enter_fullscreen(index)` 和 `_exit_fullscreen()` 方法
   - 连接 `recording_controller.sync_validation_completed` 信号
   - 实现 `_on_sync_validation_completed(results)` 方法：显示同步验证结果对话框

4. `utils/cal_frametime_dif.py`
   - 提取核心逻辑到 `calculate_sync_statistics()` 函数
   - 函数返回结构化的字典数据而非打印输出
   - 保持 `main()` 函数用于命令行接口
   - 支持作为模块导入或独立脚本运行

5. `campy/gui/controllers/recording_controller.py`
   - 添加 `sync_validation_completed` 信号
   - 导入 sys 模块用于路径处理
   - 在 `stop_recording()` 方法末尾调用 `_run_sync_validation()`
   - 实现 `_run_sync_validation()` 方法：调用验证函数并发出信号

6. `campy/gui/widgets/camera_settings_panel.py`
   - 添加 logging, os, re 导入
   - 实现 `_parse_pfs_file(file_path)` 方法：解析.pfs文件提取Width和Height
   - 修改 `_browse_pfs_file()` 方法：选择文件后自动解析并更新spinbox值

**Changes Summary:**
- 问题1：相机断开连接时正确释放streaming资源 ✓
- 问题2：实现右键菜单和全屏视图功能 ✓
- 问题3：录制完成后自动运行同步验证并显示结果 ✓
- 问题4：从.pfs文件自动读取并更新分辨率参数 ✓

**Reason:** 
修复用户报告的4个关键问题，提升系统稳定性和用户体验

**Blockers:** 
无

**Status:** SUCCESSFUL

# Final Review:
[待完成后总结]

