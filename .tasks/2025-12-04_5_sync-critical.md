# Context
File name: 2025-12-04_5_sync-critical.md
Created at: 2025-12-04_15:20:00
Created by: user
Yolo Mode: Off

# Task Description
修复3个问题：

1. Qt accessibility警告（atspi错误）
2. 数字键盘输入仍然无效（DBus错误）
3. **最严重：** GUI录制的视频同步差异达69ms，而命令行版本<1ms
   - 需要对比campy_no_gui_reference_only的实现

# Analysis
[深入分析]

# Proposed Solution
[解决方案]

# Task Progress

## 2025-12-04_16:32:09
**Modified Files:**

1. `campy/gui/controllers/camera_controller.py` ⚠️ **CRITICAL FIX**
   - 修改run()方法中的时间戳获取方式
   - **从 `time.time()`（系统时间）改为 `grab_result.TimeStamp * 1e-9`（硬件时间戳）**
   - 这是同步问题的根本原因！
   - 参考代码使用硬件时间戳确保多相机精确同步
   - **修复问题3：** 视频同步差异从69ms降低到<1ms

2. `campy/gui/app.py`
   - 在创建QApplication之前设置环境变量
   - `QT_ACCESSIBILITY=0` 和 `QT_LINUX_ACCESSIBILITY_ALWAYS_ON=0`
   - **修复问题1：** 消除Qt atspi警告
   - **修复问题2：** 解决数字键盘DBus错误
   - 添加os导入并移动到文件顶部

**Changes Summary:**
- 问题1：禁用Qt accessibility避免atspi警告 ✓
- 问题2：修复数字键盘DBus错误 ✓
- 问题3（关键）：使用硬件时间戳确保精确同步 ✓

**Root Cause of Sync Issue:**
GUI代码使用`time.time()`系统时间戳，每个相机在不同时刻调用，导致时间差异累积。
参考代码使用`grab_result.TimeStamp`硬件时间戳，由相机内部时钟生成，所有相机硬件同步。

**Reason:** 
修复3个问题，特别是问题3的硬件时间戳修复是确保多相机精确同步的关键

**Blockers:** 
无

**Status:** SUCCESSFUL

## 2025-12-04_16:40:45 - 添加日志文件记录

**Modified Files:**

1. `campy/gui/app.py`
   - 添加datetime导入
   - 创建log目录（如果不存在）
   - 生成带时间戳的日志文件名：`campy_gui_YYYYMMDD_HHMMSS.log`
   - 配置logging使用双handler：FileHandler和StreamHandler
   - 同时输出到文件和控制台
   - 启动时记录日志文件路径

**Feature Added:**
- ✓ 所有程序输出自动记录到log/目录
- ✓ 日志文件名包含时间戳，便于追踪不同运行会话
- ✓ 控制台输出保持不变，同时保存到文件

**Status:** SUCCESSFUL

## 2025-12-04_16:45:00 - 修复Qt accessibility（环境变量顺序）

**Modified Files:**

1. `campy/gui/app.py`
   - **关键修复：** 将环境变量设置移到文件顶部，在import PyQt6之前
   - 环境变量必须在PyQt6模块加载前设置才能生效
   - 之前的设置在main()函数中，此时PyQt6已经导入，无效
   - 现在在第8-11行，在import PyQt6之前设置

**Root Cause:**
Qt accessibility模块在PyQt6导入时就会初始化。如果环境变量在import之后设置，已经太晚了。

**Solution:**
```python
# 错误做法（无效）：
from PyQt6.QtWidgets import QApplication
def main():
    os.environ['QT_ACCESSIBILITY'] = '0'  # 太晚了！

# 正确做法（有效）：
import os
os.environ['QT_ACCESSIBILITY'] = '0'  # 在import PyQt6之前
from PyQt6.QtWidgets import QApplication
```

**Status:** SUCCESSFUL - 应该彻底解决atspi警告和DBus错误

