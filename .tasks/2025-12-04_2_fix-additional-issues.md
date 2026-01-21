# Context
File name: 2025-12-04_2_fix-additional-issues.md
Created at: 2025-12-04_13:05:00
Created by: user
Main branch: N/A (not a git repository)
Task Branch: N/A
Yolo Mode: Off

# Task Description
修复以下6个新发现的问题：

1. 移除菜单栏File菜单中的Export和Import YAML配置功能（未使用的功能）

2. GUI中的Load Config和Save Config按钮无响应，需要连接到File菜单的相应功能

3. 退出全屏后2x2网格布局不均匀，每个单元格的宽度和高度应该相同

4. 启用用户拖动2x2网格单元格之间的边距来调整单元格大小

5. 录制时GUI显示的颜色错误：真实红色显示为蓝色，真实蓝色显示为黄色（Bayer格式转换问题）

6. 使用Arduino硬件触发录制时，每个相机的视频包含其他相机的帧（帧交叉混乱）：
   - Camera1的视频：第1帧是camera1，第2帧是camera2，第3帧是camera3，第4帧是camera4
   - 预期：每个相机的视频应该只包含该相机的帧

# Project Overview
基于Qt的多相机录制和控制GUI应用程序

⚠️ WARNING: NEVER MODIFY THIS SECTION ⚠️
RIPER-5协议核心规则：
- 必须在每个响应开头声明当前模式
- 不能在没有明确许可的情况下在模式之间转换
- 在EXECUTE模式下，必须100%遵循计划
- 在REVIEW模式下，必须标记即使是最小的偏差
⚠️ WARNING: NEVER MODIFY THIS SECTION ⚠️

# Analysis

## 问题1：移除YAML导入导出菜单项
**位置：** `campy/gui/main_window.py` 第237-243行
- 存在 "Import YAML Config" 和 "Export to YAML" 菜单项
- 已连接到 `_on_import_yaml_clicked` 和 `_on_export_yaml_clicked` 方法
- 需要删除这些菜单项和相关方法

## 问题2：Load/Save Config按钮无响应
**位置：** `campy/gui/main_window.py` 第291-298行
- Toolbar中创建了 `load_config_action` 和 `save_config_action`
- 但这些action没有连接到任何槽函数
- 菜单栏中的同名action已连接到 `_on_load_config_clicked` 和 `_on_save_config_clicked`
- **根本原因：** toolbar中的action未连接信号

## 问题3：退出全屏后网格布局不均匀
**位置：** `campy/gui/widgets/camera_grid_widget.py` exit_fullscreen()方法
- QGridLayout的addWidget不会自动均分单元格大小
- 需要设置row/column的stretch factor来确保均匀分布
- **根本原因：** 没有设置layout的行列stretch

## 问题4：启用网格单元格边距拖动调整大小
**当前实现：** 使用QGridLayout，不支持拖动调整
- QGridLayout不支持用户交互式调整单元格大小
- 需要重构为使用QSplitter嵌套方案
- **解决方案：** 使用两个QSplitter（一个水平，两个垂直）形成2x2可调整网格

## 问题5：录制时颜色显示错误（红蓝互换）
**位置：** `campy/gui/main_window.py` 第737行
- 当前使用 `cv2.COLOR_BayerBG2BGR` 固定转换
- 但实际Bayer pattern可能是RG而非BG
- **症状：** 红色显示为蓝色，蓝色显示为黄色
- **根本原因：** Bayer pattern不匹配，应该使用 `COLOR_BayerRG2BGR`

## 问题6：硬件触发录制帧混乱（最严重）⚠️
**位置：** `campy/gui/controllers/recording_controller.py` 第363-365行
```python
controller.frame_ready.connect(
    lambda cam_idx, img, fps, writer_idx=idx: self._on_recording_frame(writer_idx, cam_idx, img)
)
```
- **Python lambda闭包陷阱！** 循环中的lambda捕获的是循环结束后的idx值
- 所有controller的lambda都使用同一个writer_idx（最后一个idx）
- **结果：** 所有相机的帧都被发送到同一个writer，然后轮流被不同相机覆盖
- **正确做法：** 使用functools.partial或创建独立的槽函数

## 问题严重性排序
1. **问题6（关键）：** 导致录制数据完全错误，必须立即修复
2. **问题5（重要）：** 颜色错误影响视觉验证
3. **问题4（功能增强）：** 需要重构camera_grid_widget
4. **问题3（次要）：** 视觉体验问题
5. **问题2（次要）：** 功能重复但按钮无效
6. **问题1（清理）：** 移除未使用功能

# Proposed Solution

## 实施顺序（按严重性）

1. **问题6（关键）：** 修复lambda闭包导致的帧混乱
   - 使用functools.partial替换lambda
   - 修改_on_recording_frame方法签名

2. **问题5（重要）：** 修复Bayer颜色转换
   - 动态检测Bayer pattern
   - 使用正确的OpenCV转换常量

3. **问题4（功能增强）：** 重构为QSplitter网格
   - 使用嵌套QSplitter替换QGridLayout
   - 支持用户拖动调整单元格大小

4. **问题3（次要）：** 修复退出全屏布局
   - 设置QGridLayout的行列stretch

5. **问题2（次要）：** 连接toolbar按钮信号
   - 连接load_config和save_config action

6. **问题1（清理）：** 移除YAML功能
   - 删除菜单项和相关方法

# Current execution step: "1. 代码分析阶段"

# Task Progress

## 2025-12-04_13:34:09
**Modified Files:**

1. `campy/gui/controllers/recording_controller.py`
   - 添加 `from functools import partial` 导入
   - 修复lambda闭包陷阱：使用 `partial(self._on_recording_frame, idx)` 替换lambda
   - 修改 `_on_recording_frame` 方法签名，添加可选fps参数
   - **修复问题6（关键）：** 确保每个相机的帧正确写入对应的writer

2. `campy/gui/main_window.py`
   - 修复 `_on_recording_display_frame` 方法中的Bayer转换
   - 动态检测相机的pixelFormat参数
   - 根据Bayer pattern（RG/BG/GR/GB）选择正确的OpenCV转换常量
   - 默认使用COLOR_BayerRG2BGR（修复红蓝颜色互换）
   - **修复问题5：** 录制时显示正确的颜色
   - 连接toolbar中的load_config_action和save_config_action到对应方法
   - **修复问题2：** Load Config和Save Config按钮现在可以正常工作
   - 删除Import/Export YAML菜单项和相关方法（第237-243行, 第809-839行）
   - 移除_on_load_config_clicked中的YAML文件处理
   - **修复问题1：** 清理未使用的YAML功能

3. `campy/gui/widgets/camera_grid_widget.py`
   - 完全重构为使用嵌套QSplitter替代QGridLayout
   - 使用一个水平QSplitter（main_splitter）包含两个垂直QSplitter（left_splitter, right_splitter）
   - 左侧垂直分割：Camera0（上）和Camera2（下）
   - 右侧垂直分割：Camera1（上）和Camera3（下）
   - 设置splitter handle宽度为4px，禁用collapse
   - **修复问题4：** 用户现在可以拖动单元格边距调整大小
   - 更新enter_fullscreen和exit_fullscreen方法以适配新的splitter结构
   - exit_fullscreen时重置splitter大小为均等分布（50/50）
   - **修复问题3：** 退出全屏后网格布局均匀

**Changes Summary:**
- 问题1：移除YAML导入导出菜单项 ✓
- 问题2：修复Load/Save Config按钮无响应 ✓
- 问题3：修复退出全屏后网格布局不均匀 ✓
- 问题4：启用网格单元格边距拖动调整大小 ✓
- 问题5：修复录制时颜色显示错误 ✓
- 问题6：修复硬件触发录制帧混乱问题 ✓

**Reason:** 
修复用户报告的6个问题，其中问题6（帧混乱）是最关键的数据完整性问题

**Blockers:** 
无

**Status:** SUCCESSFUL

# Final Review:
[待完成后总结]

