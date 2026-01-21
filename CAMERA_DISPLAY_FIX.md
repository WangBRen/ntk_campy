# Camera Display Fix / 相机显示修复

## 问题描述 / Problem Description

连接相机后，相机预览网格中所有视图显示"No Signal"，没有显示实时画面。
After connecting cameras, all camera preview grids show "No Signal" with no live video feed.

## 根本原因 / Root Cause

1. **布局切换时widget状态问题** / Widget state issues during layout switching
   - 当从2x2切换到2x3布局时，相机视图widget被重新组织到新的splitter中
   - Widget可能没有正确触发重绘和更新
   
2. **"No Signal"文本没有被清除** / "No Signal" text not cleared
   - QLabel的setText和setPixmap可能在某些情况下没有正确互相清除
   - 导致即使有图像数据，文本仍然覆盖在上面

## 修复内容 / Fixes Applied

### 1. 更新 `camera_view_widget.py`

在`update_frame()`方法中，设置pixmap之前显式清除文本：

```python
def update_frame(self, image: QImage, stretch_to_fill: bool = False):
    if image and not image.isNull():
        # Clear any existing text first (important for "No Signal" text)
        self.image_label.setText("")  # ← 新增：显式清除文本
        
        # Scale image to fit label
        pixmap = QPixmap.fromImage(image)
        ...
        self.image_label.setPixmap(scaled_pixmap)
```

**作用** / Purpose:
- 确保"No Signal"文本在显示图像前被完全清除
- Ensures "No Signal" text is fully cleared before displaying images

### 2. 更新 `camera_grid_widget.py`

在布局创建后强制更新所有widget：

```python
def _create_2x2_layout(self):
    # ... 创建布局 ...
    
    # Force update to ensure widgets render correctly after layout change
    for i in range(4):
        self.camera_views[i].update()
        self.camera_views[i].repaint()  # ← 新增：强制重绘

def _create_2x3_layout(self):
    # ... 创建布局 ...
    
    # Force update to ensure widgets render correctly after layout change
    for i in range(6):
        self.camera_views[i].update()
        self.camera_views[i].repaint()  # ← 新增：强制重绘
```

**作用** / Purpose:
- 确保widget在布局切换后立即重绘
- Ensures widgets are immediately redrawn after layout changes

### 3. 更新 `main_window.py`

#### 3a. 在布局更新后刷新所有相机视图

```python
def _update_camera_grid_layout(self):
    # ... 设置布局 ...
    
    # Force layout to process events and update
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()  # ← 新增：处理待处理事件
    
    # Refresh all camera views
    for idx in self.camera_manager.connected_cameras.keys():
        view = self.camera_grid_widget.get_camera_view(idx)
        if view:
            view.update()
            view.repaint()  # ← 新增：刷新每个视图
```

**作用** / Purpose:
- 确保Qt事件循环处理完布局更改
- 强制刷新所有已连接相机的视图
- Ensures Qt event loop processes layout changes
- Forces refresh of all connected camera views

#### 3b. 添加调试日志

```python
def _on_frame_ready(self, index: int, image, fps: float):
    view = self.camera_grid_widget.get_camera_view(index)
    if view:
        # ... 更新帧 ...
    else:
        logging.warning(f"Camera view for index {index} not found")  # ← 新增：警告日志
```

**作用** / Purpose:
- 帮助诊断相机视图获取失败的问题
- Helps diagnose camera view retrieval failures

### 4. 更新 `run_gui.sh`

添加文件描述符限制检查和自动增加：

```bash
# Check and increase file descriptor limit for multi-camera support
CURRENT_LIMIT=$(ulimit -n)
RECOMMENDED_LIMIT=4096

if [ "$CURRENT_LIMIT" -lt "$RECOMMENDED_LIMIT" ]; then
    echo "Increasing file descriptor limit to $RECOMMENDED_LIMIT..."
    ulimit -n $RECOMMENDED_LIMIT 2>/dev/null
    # ... 检查是否成功 ...
fi
```

**作用** / Purpose:
- 自动增加文件描述符限制以支持6个相机
- 避免"Too many open files"错误
- Automatically increases file descriptor limit for 6 cameras
- Avoids "Too many open files" errors

## 测试步骤 / Testing Steps

### 1. 重启GUI

```bash
cd /home/user/Workspace/3D_reconstruction/campy_gui
./run_gui.sh
```

### 2. 连接相机 / Connect Cameras

1. 连接第1个相机 → 应该看到实时画面
2. 连接第2、3、4个相机 → 都应该显示实时画面（2x2布局）
3. 连接第5个相机 → 应该自动切换到2x3布局，所有相机都显示画面
4. 连接第6个相机 → 保持2x3布局，所有相机都显示画面

### 3. 验证功能 / Verify Functions

- ✅ 所有相机视图显示实时画面（不再是"No Signal"）
- ✅ FPS计数器更新
- ✅ 分辨率信息显示正确
- ✅ 布局自动切换（4相机=2x2，6相机=2x3）
- ✅ 相机视图可以手动调整大小

## 检查日志 / Check Logs

如果仍然有问题，检查日志：

```bash
tail -f log/campy_gui_*.log
```

查找以下信息：
- "Created 2x2 camera grid layout" 或 "Created 2x3 camera grid layout"
- "Camera views refreshed after layout change"
- "Auto-started streaming for camera X"
- 任何警告或错误信息

## 系统限制修复 / System Limits Fix

如果看到"Too many open files"错误，永久修复方法：

```bash
# 编辑系统限制配置
sudo nano /etc/security/limits.conf

# 添加以下行（替换 'user' 为你的用户名）：
user soft nofile 4096
user hard nofile 8192

# 保存并退出，然后重新登录
```

## 预期结果 / Expected Results

### 成功状态 / Success State

```
┌─────────────┬─────────────┬─────────────┐
│  Camera 0   │  Camera 1   │  Camera 2   │
│ [实时画面]  │ [实时画面]  │ [实时画面]  │
│ 1024x1104   │ 1024x1104   │ 1024x1104   │
│ 10.0 fps    │ 10.0 fps    │ 10.0 fps    │
├─────────────┼─────────────┼─────────────┤
│  Camera 3   │  Camera 4   │  Camera 5   │
│ [实时画面]  │ [实时画面]  │ [实时画面]  │
│ 1024x1104   │ 1024x1104   │ 1024x1104   │
│ 10.0 fps    │ 10.0 fps    │ 10.0 fps    │
└─────────────┴─────────────┴─────────────┘
```

### 关键指标 / Key Metrics

- **FPS**: 应该显示~10 fps（display stream的帧率）
- **分辨率**: 应该匹配.pfs文件中的设置
- **延迟**: 实时画面应该没有明显延迟

## 故障排除 / Troubleshooting

### 问题1: 某些相机显示画面，其他显示"No Signal"

**可能原因**:
- 相机没有正确连接
- 流式传输没有启动

**解决方案**:
```bash
# 检查日志
grep "Auto-started streaming" log/campy_gui_*.log

# 应该看到所有相机的启动信息
```

### 问题2: 画面冻结或更新缓慢

**可能原因**:
- CPU/GPU负载过高
- 网络或USB带宽不足

**解决方案**:
- 检查系统资源：`htop` 或 `nvidia-smi`
- 降低display FPS（Camera Settings面板）

### 问题3: 布局切换后所有画面消失

**可能原因**:
- 布局切换时信号连接断开
- Widget重绘问题

**解决方案**:
- 断开并重新连接相机
- 重启GUI

## 修改的文件清单 / Modified Files

- ✅ `campy/gui/widgets/camera_view_widget.py` - 清除文本修复
- ✅ `campy/gui/widgets/camera_grid_widget.py` - 布局切换修复
- ✅ `campy/gui/main_window.py` - 刷新逻辑和日志
- ✅ `run_gui.sh` - 文件描述符限制检查

## 版本信息 / Version

- **修复日期** / Fix Date: 2025-12-17
- **GUI版本** / GUI Version: 2.0.1
- **Python**: 3.8+
- **PyQt6**: 6.x

## 后续改进建议 / Future Improvements

1. **性能优化** / Performance
   - 使用QPixmapCache缓存缩放后的图像
   - 考虑使用GPU加速图像缩放

2. **错误恢复** / Error Recovery
   - 自动检测和恢复冻结的相机流
   - 添加"刷新视图"按钮

3. **用户体验** / UX
   - 添加相机状态指示器（连接中/流式传输/错误）
   - 显示数据传输速率

## 相关文档 / Related Documentation

- `DYNAMIC_CAMERA_LAYOUT.md` - 动态布局功能文档
- `DYNAMIC_CAMERA_LAYOUT_EN.md` - Dynamic layout documentation (English)
- `CAMERA_LAYOUT_QUICK_REF.md` - 快速参考卡 / Quick reference

