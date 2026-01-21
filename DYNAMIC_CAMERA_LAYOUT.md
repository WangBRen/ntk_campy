# 动态相机布局支持

## 概述

CamPy GUI现在支持根据连接的相机数量自动调整布局：
- **4个相机或更少**：使用2x2网格布局
- **5-6个相机**：自动切换到2x3网格布局

## 主要更新

### 1. 相机网格Widget (`camera_grid_widget.py`)

#### 新增功能
- **动态布局切换**：支持2x2和2x3两种布局
- **自动调整**：根据连接的相机数量自动切换布局
- **6个相机视图**：扩展到最多支持6个相机同时显示

#### 新增方法
```python
def set_camera_count(count: int)
    # 设置相机数量并自动调整布局
    # count <= 4: 使用2x2布局
    # count <= 6: 使用2x3布局

def _create_2x2_layout()
    # 创建2x2网格布局（4相机）
    # 布局：Camera0  Camera1
    #       Camera2  Camera3

def _create_2x3_layout()
    # 创建2x3网格布局（6相机）
    # 布局：Camera0  Camera1  Camera2
    #       Camera3  Camera4  Camera5

def _clear_layout()
    # 清除当前布局，为切换布局做准备
```

#### 布局结构

**2x2布局（4相机）：**
```
┌─────────────┬─────────────┐
│  Camera 0   │  Camera 1   │
├─────────────┼─────────────┤
│  Camera 2   │  Camera 3   │
└─────────────┴─────────────┘
```

**2x3布局（6相机）：**
```
┌─────────┬─────────┬─────────┐
│ Camera0 │ Camera1 │ Camera2 │
├─────────┼─────────┼─────────┤
│ Camera3 │ Camera4 │ Camera5 │
└─────────┴─────────┴─────────┘
```

### 2. 主窗口 (`main_window.py`)

#### 新增方法
```python
def _update_camera_grid_layout()
    # 根据连接的相机数量更新网格布局
    # 在相机连接/断开时自动调用
```

#### 更新的事件处理
- `_on_camera_connected()`: 
  - 自动更新相机视图名称
  - 调用`_update_camera_grid_layout()`更新布局
  
- `_on_camera_disconnected()`:
  - 调用`_update_camera_grid_layout()`更新布局

### 3. GPU分配 (`recording_panel.py`)

#### 已有的动态支持
- `update_gpu_assignments()`方法已经支持动态数量的相机
- 会自动为所有连接的相机创建GPU分配下拉框
- 支持1-6个相机（理论上可以支持更多）

#### GPU分配界面
连接6个相机时，GPU分配面板会显示：
```
GPU Assignment
├─ Camera 0: [GPU 下拉框]
├─ Camera 1: [GPU 下拉框]
├─ Camera 2: [GPU 下拉框]
├─ Camera 3: [GPU 下拉框]
├─ Camera 4: [GPU 下拉框]
└─ Camera 5: [GPU 下拉框]
```

### 4. 配置文件

#### 新增6相机配置示例
- `configs/6cams.yaml`: 6相机配置示例
- GPU分配示例：`gpuID: [0,1,0,1,0,1]` (在2个GPU间轮流分配)

#### 配置参数
```yaml
numCams: 6
cameraSelection: [0,1,2,3,4,5]
cameraNames: ["Camera1","Camera2","Camera3","Camera4","Camera5","Camera6"]
gpuID: [0,1,0,1,0,1]
```

## 使用方法

### 基本使用
1. 启动GUI：`python -m campy.gui.app` 或 `./run_gui.sh`
2. 连接相机（通过相机列表）
3. GUI会自动检测连接的相机数量并调整布局：
   - 1-4个相机：2x2布局
   - 5-6个相机：2x3布局

### 动态切换演示
```python
# 连接4个相机 -> 自动使用2x2布局
connect_camera(0)
connect_camera(1)
connect_camera(2)
connect_camera(3)  # 此时显示2x2网格

# 再连接2个相机 -> 自动切换到2x3布局
connect_camera(4)
connect_camera(5)  # 此时自动切换到2x3网格
```

### GPU分配建议

**单GPU系统：**
```yaml
gpuID: [0,0,0,0,0,0]  # 所有相机使用GPU 0
```

**双GPU系统：**
```yaml
gpuID: [0,1,0,1,0,1]  # 交替分配到GPU 0和1
```

**三GPU系统：**
```yaml
gpuID: [0,1,2,0,1,2]  # 轮流分配到GPU 0、1、2
```

## 技术细节

### 布局切换机制
1. 相机连接/断开时触发`_update_camera_grid_layout()`
2. 检查当前连接的相机数量
3. 如果需要，调用`camera_grid_widget.set_camera_count()`
4. Widget内部创建新的splitter布局
5. 保持相机视图实例不变，只重新组织布局

### 全屏模式
- 全屏模式支持所有6个相机
- 在2x2和2x3布局中都能正确进入/退出全屏
- 全屏时自动记住原始布局，退出时恢复

### 性能优化
- 只在需要时切换布局（避免重复创建）
- 相机视图Widget重用，不会因布局切换而重建
- GPU分配动态更新，不影响现有连接

## 限制

- 最大支持6个相机同时显示
- 如果连接超过6个相机，只显示前6个，会显示警告对话框
- 建议配置：
  - 4相机：2x2布局，推荐至少1个GPU
  - 6相机：2x3布局，推荐至少2个GPU以获得最佳性能

## 兼容性

- 向后兼容：现有的4相机配置仍然有效
- 配置文件：支持`.yaml`格式（旧版本）和`.json`格式（新版本）
- 自动检测：无需手动配置布局模式，完全自动

## 测试建议

### 测试场景1：4相机系统
1. 连接4个相机
2. 验证2x2布局显示正确
3. 测试录制功能
4. 验证GPU分配正确应用

### 测试场景2：6相机系统
1. 连接6个相机
2. 验证2x3布局自动切换
3. 测试所有相机视图正常显示
4. 验证GPU分配扩展到6个相机
5. 测试录制功能

### 测试场景3：动态切换
1. 先连接3个相机（2x2布局）
2. 再连接第4、5、6个相机
3. 验证在连接第5个相机时自动切换到2x3布局
4. 断开相机，验证布局切换回2x2

## 故障排除

### 问题：连接6个相机后布局没有切换
- 检查日志：`log/campy_gui_*.log`
- 验证相机是否真正连接（查看相机列表状态）
- 重启GUI

### 问题：GPU分配选项没有显示6个相机
- 确保所有相机都已连接（相机列表中显示绿色）
- 检查recording panel的GPU Assignment区域
- 如果只显示"No cameras connected"，请先连接相机

### 问题：某些相机视图显示黑屏
- 检查相机是否正在流式传输
- 查看日志中的错误信息
- 验证.pfs配置文件路径正确

## 更新日期

2025-12-17

## 相关文件

- `campy/gui/widgets/camera_grid_widget.py` - 相机网格Widget
- `campy/gui/main_window.py` - 主窗口
- `campy/gui/widgets/recording_panel.py` - 录制面板
- `configs/6cams.yaml` - 6相机配置示例

