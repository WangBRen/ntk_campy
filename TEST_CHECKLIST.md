# 测试清单 / Test Checklist

## 🔧 修复内容总结 / Fix Summary

修复了以下问题：
- ✅ 相机连接后显示"No Signal"而不是实时画面
- ✅ 布局切换时widget没有正确更新
- ✅ 文件描述符限制导致无法连接5-6个相机

## 📋 测试清单 / Testing Steps

### 步骤 1: 启动GUI / Step 1: Launch GUI

```bash
cd /home/user/Workspace/3D_reconstruction/campy_gui
./run_gui.sh
```

**预期输出** / Expected Output:
```
==================================================
  CamPy Multi-Camera Recording System - GUI
==================================================

Using: python3.8
Python 3.8.13

Current file descriptor limit: 1024
Increasing file descriptor limit to 4096 for multi-camera support...
File descriptor limit increased to 4096

Launching CamPy GUI...
```

- [ ] 看到文件描述符限制增加消息
- [ ] GUI成功启动

### 步骤 2: 连接第1个相机 / Step 2: Connect Camera 1

1. 在左侧相机列表选择第1个相机
2. 点击工具栏的"Connect"按钮或双击相机

**预期结果** / Expected:
- [ ] 相机列表中相机变绿色
- [ ] Camera 0视图显示**实时画面**（不是"No Signal"）
- [ ] 显示分辨率信息（如"1024x1104"）
- [ ] 显示FPS（如"10.0 fps"）

### 步骤 3: 连接相机2-4 / Step 3: Connect Cameras 2-4

重复上述步骤连接相机2、3、4

**预期结果** / Expected:
- [ ] 所有4个相机都显示实时画面
- [ ] 保持2x2布局
- [ ] 每个视图都显示正确的FPS和分辨率

**布局应该是** / Layout Should Be:
```
┌──────────┬──────────┐
│ Camera 0 │ Camera 1 │
│ [画面]   │ [画面]   │
├──────────┼──────────┤
│ Camera 2 │ Camera 3 │
│ [画面]   │ [画面]   │
└──────────┴──────────┘
```

### 步骤 4: 连接第5个相机 / Step 4: Connect Camera 5

连接第5个相机

**预期结果** / Expected:
- [ ] 布局**自动切换**到2x3（3列）
- [ ] 所有5个相机都显示实时画面
- [ ] 没有崩溃或错误
- [ ] 日志显示: "Camera grid layout: 2x3 (for 5 connected cameras)"

### 步骤 5: 连接第6个相机 / Step 5: Connect Camera 6

连接第6个相机

**预期结果** / Expected:
- [ ] 保持2x3布局
- [ ] 所有6个相机都显示实时画面
- [ ] GPU分配面板显示6个相机的GPU选项

**最终布局应该是** / Final Layout Should Be:
```
┌─────────┬─────────┬─────────┐
│ Camera0 │ Camera1 │ Camera2 │
│ [画面]  │ [画面]  │ [画面]  │
├─────────┼─────────┼─────────┤
│ Camera3 │ Camera4 │ Camera5 │
│ [画面]  │ [画面]  │ [画面]  │
└─────────┴─────────┴─────────┘
```

### 步骤 6: 功能验证 / Step 6: Function Verification

#### 6.1 GPU分配 / GPU Assignment

在右侧Recording Settings面板检查:
- [ ] "GPU Assignment"区域显示6个相机
- [ ] 每个相机都有GPU下拉选项
- [ ] 可以为每个相机选择不同的GPU

#### 6.2 相机视图调整 / Camera View Resizing

尝试拖动splitter调整视图大小:
- [ ] 可以调整列宽度
- [ ] 可以调整行高度
- [ ] 画面随视图大小缩放

#### 6.3 状态信息 / Status Information

检查每个相机视图底部:
- [ ] 显示分辨率（如"1024x1104"）
- [ ] 显示实时FPS（如"10.0 fps"）
- [ ] FPS计数器在更新

### 步骤 7: 断开相机测试 / Step 7: Disconnect Test

断开相机5和6（剩余4个）:
- [ ] 布局自动切换回2x2
- [ ] 剩余4个相机仍显示画面
- [ ] Camera 4和5视图隐藏

## 🐛 如果测试失败 / If Tests Fail

### 问题: 仍然显示"No Signal"

**检查日志**:
```bash
tail -50 log/campy_gui_*.log | grep -E "(streaming|frame|Camera grid)"
```

**查找**:
- "Auto-started streaming for camera X"消息
- "Camera grid layout: 2x3"消息
- 任何错误或警告

### 问题: "Too many open files"错误

**临时解决**:
```bash
ulimit -n 4096
./run_gui.sh
```

**永久解决**:
```bash
sudo nano /etc/security/limits.conf
# 添加:
user soft nofile 4096
user hard nofile 8192
# 保存，重新登录
```

### 问题: 相机连接但黑屏

**可能原因**:
1. 相机没有开始流式传输
2. .pfs配置文件有问题
3. 相机权限问题

**解决步骤**:
```bash
# 1. 检查相机权限
ls -l /dev/bus/usb/*/*

# 2. 验证.pfs文件存在
ls -l configs/*.pfs

# 3. 重启GUI
```

## 📊 日志检查 / Log Verification

成功连接6个相机后，日志应该包含:

```
12:XX:XX - root - INFO - Created 2x2 camera grid layout
12:XX:XX - root - INFO - Auto-started streaming for camera 0
12:XX:XX - root - INFO - Auto-started streaming for camera 1
12:XX:XX - root - INFO - Auto-started streaming for camera 2
12:XX:XX - root - INFO - Auto-started streaming for camera 3
12:XX:XX - root - INFO - Camera grid layout: 2x2 (for 4 connected cameras)
12:XX:XX - root - INFO - Auto-started streaming for camera 4
12:XX:XX - root - INFO - Camera grid layout: 2x3 (for 5 connected cameras)
12:XX:XX - root - INFO - Camera views refreshed after layout change
12:XX:XX - root - INFO - Auto-started streaming for camera 5
12:XX:XX - root - INFO - Camera grid layout: 2x3 (for 6 connected cameras)
12:XX:XX - root - INFO - Camera views refreshed after layout change
```

## ✅ 成功标准 / Success Criteria

### 必须满足 / Must Have:
- ✅ 所有连接的相机都显示实时画面（不是"No Signal"）
- ✅ 连接5-6个相机时自动切换到2x3布局
- ✅ GPU分配面板显示所有相机
- ✅ FPS计数器正常更新
- ✅ 没有崩溃或错误

### 应该满足 / Should Have:
- ✅ 画面流畅，无明显延迟
- ✅ 可以手动调整视图大小
- ✅ 状态信息（分辨率、FPS）正确显示

## 📸 参考截图 / Reference Screenshots

### 正确的6相机布局 / Correct 6-Camera Layout:
- 3列 × 2行 = 6个相机视图
- 每个视图都显示实时画面
- 底部显示分辨率和FPS
- 右侧GPU Assignment显示6个相机

### 错误的状态 / Incorrect State:
- ❌ 显示"No Signal"文本
- ❌ 黑屏或冻结画面
- ❌ 缺少FPS或分辨率信息

## 🔄 测试完成后 / After Testing

如果所有测试通过:
- [ ] 标记所有复选框为完成
- [ ] 保存此文件作为测试记录
- [ ] 可以开始使用录制功能

如果有测试失败:
- [ ] 记录失败的步骤
- [ ] 检查日志文件
- [ ] 参考`CAMERA_DISPLAY_FIX.md`的故障排除部分

## 📝 测试记录 / Test Record

**测试日期** / Test Date: ________________

**测试人员** / Tester: ________________

**相机数量** / Number of Cameras: ______

**结果** / Result: ☐ 通过 / Pass  ☐ 失败 / Fail

**备注** / Notes:
_______________________________________________
_______________________________________________
_______________________________________________

