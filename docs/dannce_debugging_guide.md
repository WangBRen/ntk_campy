# DANNCE 模块使用与调试指南

本文档为 CamPy 中 DANNCE 3D 姿态估计模块提供使用说明和系统化的调试步骤。

---

## 1. 模块架构概览

DANNCE 模块由三部分组成：

| 组件 | 文件 | 职责 |
|------|------|------|
| **DannceController** | `campy/gui/controllers/dannce_controller.py` | 通过 QProcess + `conda run` 执行 DANNCE CLI 命令 |
| **DanncePanel** | `campy/gui/widgets/dannce_panel.py` | 配置界面（工作目录、配置文件、conda 环境、GPU、进度条） |
| **DannceResultsWidget** | `campy/gui/widgets/dannce_results_widget.py` | 3D 骨架可视化 + 视频帧回放（独立预览功能） |

**数据流：**
```
GUI(DanncePanel)
  ├─ [Run COM Predict]    → DannceController.start_com_predict()
  ├─ [Run DANNCE Predict] → DannceController.start_dannce_predict()
  └─ [Run Both]           → DannceController.start_both()
                                    ↓
                        QProcess: conda run -n dannce --no-banner <command>
                                    ↓
                        readyReadStandardOutput → 解析进度 (N/M 模式)
                        finished → 收集结果 / 启动下一步
                                    ↓
                        inference_completed 信号 → DannceResultsWidget(结果)
```

**关键设计决策：**
- DANNCE 需要 Python 3.7，而 CamPy GUI 使用 PyQt6（需要 Python 3.8+）
- 因此通过 `conda run -n <env_name>` 在独立的 conda 环境中执行 DANNCE 命令
- GUI 项目只负责管理配置文件和输入输出路径，不维护 DANNCE 推理代码
- COM predict 和 DANNCE predict 可以**独立运行**或**顺序执行**

---

## 2. 环境准备

### 2.1 创建 DANNCE conda 环境

```bash
# 创建独立的 DANNCE 环境
conda create -n dannce python=3.7 -y
conda activate dannce

# 安装 DANNCE（根据实际项目安装方式）
pip install dannce
# 或从源码安装
# git clone https://github.com/spoonsso/dannce.git
# cd dannce && pip install -e .

# 验证安装
com-predict --help
dannce-predict --help
```

### 2.2 验证 conda run 可用

```bash
# 在任意环境下测试 conda run
conda run -n dannce --no-banner python --version
# 应输出 Python 3.7.x

conda run -n dannce --no-banner com-predict --help
# 应显示 com-predict 的帮助信息
```

### 2.3 GPU 环境检查

```bash
# 在 dannce 环境中检查
conda run -n dannce --no-banner python -c "import tensorflow as tf; print(tf.config.list_physical_devices('GPU'))"

# 检查 NVIDIA 驱动
nvidia-smi
```

---

## 3. GUI 使用说明

### 3.1 配置面板字段说明

| 字段 | 说明 | 示例 |
|------|------|------|
| **Working Dir** | 包含 `io.yaml` 的 DANNCE 项目目录 | `/data/dannce_project/` |
| **COM Config** | COM 网络配置文件（绝对或相对于 workdir） | `./configs/com_mouse_config.yaml` |
| **DANNCE Config** | DANNCE 网络配置文件 | `./configs/dannce_mouse_config.yaml` |
| **GPU ID(s)** | GPU 设备号，设置 `CUDA_VISIBLE_DEVICES` | `0` 或 `0,1` |
| **Conda Env** | 安装了 DANNCE 的 conda 环境名称 | `dannce` |
| **Max Samples** | 覆盖最大处理帧数（0 = 使用配置默认值） | `3600` |
| **Video Folder** | CamPy 录制输出文件夹（含 Camera* 子目录） | `/data/recordings/2024-01-01/` |

### 3.2 三个运行按钮

| 按钮 | 功能 | 执行的命令 |
|------|------|-----------|
| **Run COM Predict** | 仅运行质心预测 | `conda run -n dannce --no-banner com-predict <com_config>` |
| **Run DANNCE Predict** | 仅运行 3D 姿态预测 | `conda run -n dannce --no-banner dannce-predict <dannce_config>` |
| **Run Both** | 顺序执行 COM → DANNCE | 先执行 com-predict，成功后自动执行 dannce-predict |

**典型工作流：**
1. 先用 "Run COM Predict" 单独运行 COM，验证质心检测效果
2. COM 成功后，用 "Run DANNCE Predict" 运行 3D 姿态估计
3. 或直接用 "Run Both" 一键完成两步

### 3.3 预览结果

结果预览是**独立功能**，不依赖推理是否刚完成：

- **方法 1：** 点击面板上的 "Preview DANNCE Results" 按钮
- **方法 2：** 菜单栏 Tools → Preview DANNCE Results（快捷键 Ctrl+D）
- **方法 3：** 在结果可视化窗口中点击 "Open File..." 按钮

预览步骤：
1. 选择 `save_data_*.mat` 文件
2. （可选）选择视频文件夹以叠加显示
3. 使用播放控件浏览 3D 骨架和视频帧

---

## 4. 常见问题与排查

### 4.1 按钮灰色/不可用

**原因：** 按钮需要有效的 Video Folder 才会启用。

**解决：**
1. 完成一次录制（自动填充 Video Folder），或
2. 手动浏览选择包含 `Camera*` 子目录的文件夹

### 4.2 Settings 验证失败

| 错误信息 | 原因 | 解决方案 |
|----------|------|----------|
| `Working directory is required` | 未填写工作目录 | 浏览选择包含 `io.yaml` 的目录 |
| `io.yaml not found in working directory` | 工作目录下缺少 `io.yaml` | 确认路径正确，参考 `configs/io.yaml` 模板 |
| `COM config not found` | COM 配置文件路径错误 | 支持绝对路径或相对于 workdir 的路径 |
| `DANNCE config not found` | DANNCE 配置文件路径错误 | 同上 |
| `Video folder is required` | 没有可用的录制数据 | 手动浏览选择或先完成录制 |
| `Conda environment name is required` | Conda 环境名为空 | 填写安装了 DANNCE 的环境名（默认 `dannce`） |

**手动验证：**
```bash
# 检查工作目录结构
ls /path/to/workdir/
# 应包含: io.yaml, COM/, DANNCE/, configs/ 等

# 检查配置文件
cat /path/to/workdir/io.yaml
cat /path/to/configs/com_mouse_config.yaml
```

### 4.3 "Failed to start conda" 错误

**原因：** QProcess 无法找到 conda 命令。

**排查：**
```bash
# 检查 conda 是否在 PATH 中
which conda        # Linux/Mac
where conda        # Windows

# 如果 conda 不在 PATH 中，需要初始化
conda init bash    # Linux
conda init cmd.exe # Windows（然后重启终端）
```

**Windows 特别注意：**
- 确保从 Anaconda Prompt 或已初始化 conda 的终端启动 GUI
- 或者在系统环境变量中添加 conda 路径

### 4.4 推理过程中失败（非零退出码）

**错误：** `COM Predict failed (exit code X): ...` 或 `DANNCE Predict failed (exit code X): ...`

**排查步骤：**

1. **查看错误信息** — GUI 显示最后 30 行 stderr，完整日志在：
   ```
   log/campy_gui_TIMESTAMP.log
   ```

2. **常见退出码：**
   - `exit code 1`：配置或文件路径问题
   - `exit code 137`：OOM（内存不足），减小 `batch_size` 或 `nvox`
   - `exit code -9`/`-15`：被系统或用户 kill

3. **分步骤手动调试：**
   ```bash
   # 在终端中手动运行相同的命令
   conda run -n dannce --no-banner com-predict /path/to/com_config.yaml

   # COM 成功后
   conda run -n dannce --no-banner dannce-predict /path/to/dannce_config.yaml
   ```

4. **GPU 相关问题：**
   ```bash
   # 指定 GPU 运行
   CUDA_VISIBLE_DEVICES=0 conda run -n dannce --no-banner com-predict config.yaml
   ```

### 4.5 进度条不更新

**原因：** 进度解析依赖 DANNCE/COM stdout 输出中的 `N/M` 模式（如 `Processing sample 100/3600`）。

**排查：**
1. 不同版本的 DANNCE 输出格式可能不同，进度解析跳过不影响推理结果
2. 启用 DEBUG 日志查看原始输出：
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```
3. 关键日志标记搜索 `"DANNCE stdout:"` 查看实际输出

### 4.6 取消推理后进程残留

```bash
# 查找残留进程
ps aux | grep dannce        # Linux
tasklist | findstr dannce   # Windows

# 强制清理
kill -9 <PID>               # Linux
taskkill /F /PID <PID>      # Windows
```

取消操作使用 `QProcess.kill()` 强制终止进程。如果 DANNCE 内部又派生了子进程，可能需要手动清理。

---

## 5. 结果可视化问题

### 5.1 "No DANNCE output file found"

**排查：**
```bash
# 检查输出目录
ls /path/to/workdir/DANNCE/predict_results/save_data_*.mat

# 如果使用自定义路径，检查 io.yaml 中的 dannce_predict_dir
grep dannce_predict_dir /path/to/workdir/io.yaml
```

### 5.2 .mat 文件加载失败

```bash
# 安装 scipy
pip install scipy
python -c "from scipy.io import loadmat; print('scipy OK')"
```

**数据格式验证：**
```python
from scipy.io import loadmat
data = loadmat('/path/to/save_data_AVG0.mat', squeeze_me=True)
print(data.keys())         # 应包含 'pred'
print(data['pred'].shape)  # 应为 (N, J*3) 或 (N, J, 3)
```

### 5.3 3D 骨架显示异常

- **关节点缺失：** `pred` 数据中的 NaN 值会被自动过滤
- **骨架连接错误：** 默认使用 Mouse-22 骨架（`MOUSE22_CONNECTIONS`），关节数不足时自动裁剪
- **坐标轴方向：** Y/Z 轴在显示时互换（代码中 `scatter(..., X, Z, Y)`）

### 5.4 视频帧不显示

```bash
# 安装 opencv
pip install opencv-python
```
- 视频文件必须是 `.mp4` 格式，位于 `video_folder/CameraX/` 下
- 帧号与 DANNCE 输出的 `sampleID` 字段对应

---

## 6. 配置文件要点

### io.yaml 关键字段

```yaml
# COM 输出路径
com_predict_dir: ./COM/predict_results/
com_file: './COM/predict_results/com3d0.mat'

# DANNCE 输出路径
dannce_predict_dir: ./DANNCE/predict_results/

# 预测模型权重
dannce_predict_model: ./configs/fullmodel_weights/fullmodel_end.hdf5

# 推理后端 (tf 或 torch)
predict_mode: tf

# GPU 分配（会被 GUI 中的设置覆盖）
gpu_id: "0"

# 实验数据
exp:
  - label3d_file: ./mouse_sh_dannce.mat
    com_file: ./COM/predict_results/com3d0.mat
```

### 常用调参

| 参数 | 文件 | 作用 | 调试建议 |
|------|------|------|----------|
| `max_num_samples` | com/dannce config | 最大处理帧数 | 先设小值（如 100）快速验证 |
| `batch_size` | com/dannce config | 批量大小 | OOM 时减小 |
| `nvox` | dannce config | 3D 体素分辨率 | OOM 时从 96 降到 64 |
| `crop_height/crop_width` | com config | 输入图像裁剪 | 必须是 32 的倍数 |
| `gpu_id` | io.yaml / GUI | GPU 选择 | 确认与 `nvidia-smi` 一致 |
| `log_level` | dannce config | 日志级别 | 设为 `DEBUG` 获取详细输出 |

---

## 7. 日志系统

### 日志位置
- GUI 日志：`log/campy_gui_TIMESTAMP.log`

### 日志级别
- `INFO`：推理启动/完成/结果收集
- `DEBUG`：QProcess stdout/stderr 每一行
- `ERROR`：异常和失败

### 关键日志标记
```
"Starting com_predict"           # COM 步骤启动
"Starting dannce_predict"        # DANNCE 步骤启动
"COM Predict completed"          # COM 步骤完成
"DANNCE inference completed"     # 全部完成
"failed (exit code"              # 步骤失败
"Failed to start conda"          # conda 不可用
```

---

## 8. 端到端调试流程

```
1. 环境检查
   ├─ conda 是否在 PATH 中？
   ├─ conda run -n dannce --no-banner python --version 是否正常？
   ├─ com-predict / dannce-predict 命令是否可用？
   ├─ CUDA / GPU 驱动是否正常？
   └─ scipy, opencv-python 是否已安装（在 CamPy 环境中）？

2. 文件检查
   ├─ io.yaml 是否存在于 workdir？
   ├─ COM / DANNCE 配置文件路径是否正确？
   ├─ 模型权重文件是否存在？
   └─ 视频文件夹结构是否正确（Camera* 子目录 + .mp4 文件）？

3. 单步验证（在终端中）
   ├─ conda run -n dannce --no-banner com-predict <config>
   ├─ 检查 COM/predict_results/ 输出
   ├─ conda run -n dannce --no-banner dannce-predict <config>
   └─ 检查 DANNCE/predict_results/save_data_*.mat

4. GUI 集成验证
   ├─ 先用 "Run COM Predict" 单独测试
   ├─ 成功后用 "Run DANNCE Predict" 测试
   ├─ 最后用 "Run Both" 测试完整流程
   └─ 用 "Preview DANNCE Results" 验证可视化
```
