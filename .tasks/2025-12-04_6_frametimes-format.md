# Context
File name: 2025-12-04_6_frametimes-format.md
Created at: 2025-12-04_16:50:00
Created by: user

# Task Description
统一GUI生成的frametimes.npy格式与campy_no_gui_reference_only一致

# Analysis
**参考代码格式（unicam.py SaveMetadata）：**
```python
# Save frame data to numpy file
x = np.array([grabdata['frameNumber'], grabdata['timeStamp']])
np.save(npy_filename, x)
```
- 2D数组：shape = (2, num_frames)
- 第一行：frameNumber数组 [1, 2, 3, ...]
- 第二行：timeStamp数组（归零到第一帧）

**GUI原格式（video_writer.py _save_metadata）：**
```python
frame_times_array = np.array(self.frame_times)
np.save(npy_path, frame_times_array)
```
- 1D数组：只有timestamps
- 没有frame numbers
- 没有归零

# Proposed Solution
修改video_writer.py：
1. 添加frame_numbers列表
2. 每次写入帧时记录frame number（从1开始）
3. 保存时归零timestamps到第一帧
4. 创建2D数组：[frame_numbers, zeroed_times]

# Task Progress

## 2025-12-04_16:50:00
**Modified Files:**

1. `campy/gui/controllers/video_writer.py`
   - 添加 `self.frame_numbers = []` 到__init__
   - 在run()方法的帧写入处，记录frame_count到frame_numbers
   - 修改_save_metadata()方法：
     - 归零时间戳到第一帧：`zeroed_times = [t - time_first_grab for t in self.frame_times]`
     - 创建2D数组：`frame_data = np.array([self.frame_numbers, zeroed_times])`
     - 保存2D数组到frametimes.npy
     - 添加统计信息日志
     - .mat文件格式也匹配参考代码（frameNumber和timeStamp两个字段）

**Changes Summary:**
- ✓ frametimes.npy现在是2D数组 (2, num_frames)
- ✓ 第一行：frame numbers (从1开始)
- ✓ 第二行：timestamps (归零到第一帧)
- ✓ 与参考代码格式完全一致
- ✓ cal_frametime_dif.py可以正确读取

**Status:** SUCCESSFUL

