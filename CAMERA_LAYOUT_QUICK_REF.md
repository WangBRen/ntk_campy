# Camera Layout Quick Reference / 相机布局快速参考

## Layout Rules / 布局规则

| Connected Cameras<br/>连接的相机数 | Layout<br/>布局 | Description<br/>说明 |
|-----------------------------------|-----------------|---------------------|
| 1-4 cameras<br/>1-4个相机 | 2×2 | Two rows, two columns<br/>两行两列 |
| 5-6 cameras<br/>5-6个相机 | 2×3 | Two rows, three columns<br/>两行三列 |
| 7+ cameras<br/>7+个相机 | 2×3 | Only first 6 displayed (warning shown)<br/>仅显示前6个（显示警告） |

## Layout Diagrams / 布局示意图

### 2×2 Layout (4 cameras / 4相机)
```
╔═════════════╦═════════════╗
║  Camera 0   ║  Camera 1   ║
╠═════════════╬═════════════╣
║  Camera 2   ║  Camera 3   ║
╚═════════════╩═════════════╝
```

### 2×3 Layout (6 cameras / 6相机)
```
╔═════════╦═════════╦═════════╗
║ Camera0 ║ Camera1 ║ Camera2 ║
╠═════════╬═════════╬═════════╣
║ Camera3 ║ Camera4 ║ Camera5 ║
╚═════════╩═════════╩═════════╝
```

## GPU Assignment Examples / GPU分配示例

### Single GPU / 单GPU
```yaml
gpuID: [0,0,0,0,0,0]
```

### Dual GPU / 双GPU
```yaml
gpuID: [0,1,0,1,0,1]  # Alternate / 交替
```

### Triple GPU / 三GPU
```yaml
gpuID: [0,1,2,0,1,2]  # Rotate / 轮流
```

## Automatic Features / 自动功能

✅ **Auto Layout Switch** / 自动布局切换
- Layout changes automatically when cameras connect/disconnect
- 相机连接/断开时自动切换布局

✅ **Auto GPU Assignment Panel** / 自动GPU分配面板
- GPU dropdowns appear for all connected cameras
- 为所有连接的相机自动显示GPU下拉框

✅ **Auto Camera Naming** / 自动相机命名
- Camera views automatically show correct names
- 相机视图自动显示正确名称

## Key Files / 关键文件

| File / 文件 | Purpose / 用途 |
|------------|---------------|
| `configs/4cams.yaml` | 4-camera config example / 4相机配置示例 |
| `configs/6cams.yaml` | 6-camera config example / 6相机配置示例 |
| `DYNAMIC_CAMERA_LAYOUT.md` | Full documentation (中文) |
| `DYNAMIC_CAMERA_LAYOUT_EN.md` | Full documentation (English) |

## Testing Checklist / 测试清单

- [ ] Connect 4 cameras → verify 2×2 layout / 连接4个相机 → 验证2×2布局
- [ ] Connect 6 cameras → verify 2×3 layout / 连接6个相机 → 验证2×3布局
- [ ] Disconnect cameras → verify layout updates / 断开相机 → 验证布局更新
- [ ] Check GPU assignment panel shows all cameras / 检查GPU分配面板显示所有相机
- [ ] Test recording with 6 cameras / 测试6相机录制
- [ ] Test fullscreen mode / 测试全屏模式

## Common Commands / 常用命令

```bash
# Launch GUI / 启动GUI
python -m campy.gui.app
# or / 或
./run_gui.sh

# View logs / 查看日志
tail -f log/campy_gui_*.log

# Check GPU status / 检查GPU状态
nvidia-smi  # For NVIDIA GPUs
```

## Performance Tips / 性能建议

| Cameras / 相机数 | Min GPUs / 最少GPU | Recommended / 推荐 |
|-----------------|-------------------|-------------------|
| 1-2 | 1 | 1 |
| 3-4 | 1 | 1-2 |
| 5-6 | 1 | 2-3 |

## Troubleshooting / 故障排除

| Problem / 问题 | Solution / 解决方案 |
|---------------|-------------------|
| Layout not switching / 布局未切换 | Restart GUI / 重启GUI |
| Black camera view / 相机视图黑屏 | Check camera connection / 检查相机连接 |
| No GPU options / 无GPU选项 | Connect cameras first / 先连接相机 |
| More than 6 cameras / 超过6个相机 | Warning shown, only 6 displayed / 显示警告，仅显示6个 |

