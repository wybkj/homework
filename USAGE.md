# 工地危险告警系统 - 使用说明

## 快速开始

### 1. 创建并激活虚拟环境

```bash
python3 -m venv venv
source venv/bin/activate      # Linux / macOS
# venv\Scripts\activate       # Windows
```

激活后命令行前缀会显示 `(venv)`。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 区域识别（首次运行）

使用一个视频提取安全区域和禁止区域配置：

```bash
python src/zone_detector.py --video dataset/personnel-intrusion-detection/4_te1.mp4
```

这将生成 `config/zones.json` 配置文件（包含绿色安全区域和黄线之间的禁止区域）以及可视化结果。

### 4. 运行检测系统

**处理单个视频**:

```bash
python src/main.py --video dataset/personnel-intrusion-detection/0_te10.mp4
```

**批量处理所有视频**:

```bash
python src/main.py --batch
```

### 5. 生成测试报告

```bash
python src/generate_report.py
```

---

## 详细使用

### 区域识别模块

**功能**: 自动识别视频中的绿色安全区域，并提取两条黄线之间的禁止区域多边形

**命令**:
```bash
python src/zone_detector.py --video <视频路径> [选项]
```

**选项**:
- `--video`: 输入视频路径（必需）
- `--output`: 输出配置文件路径（默认: config/zones.json）
- `--no-visualize`: 不生成可视化结果

**输出**:
- `config/zones.json`: 区域坐标配置（含 `safe_zone` 和 `forbidden_zone`）
- `output/screenshots/zone_detection_result.jpg`: 可视化结果（绿色=安全区，红色=禁止区）

**示例**:
```bash
# 基本使用
python src/zone_detector.py --video dataset/personnel-intrusion-detection/4_te1.mp4

# 自定义输出路径
python src/zone_detector.py --video my_video.mp4 --output my_config.json
```

---

### 人员检测模块（独立测试）

**功能**: 单独测试YOLO人员检测效果

**命令**:
```bash
python src/person_detector.py --video <视频路径> [选项]
```

**选项**:
- `--video`: 输入视频路径（必需）
- `--output`: 输出视频路径（默认: output/videos/person_detection_test.mp4）
- `--confidence`: 置信度阈值（默认: 0.5）
- `--show-frames`: 显示处理进度

**示例**:
```bash
python src/person_detector.py --video dataset/personnel-intrusion-detection/4_te1.mp4 --show-frames
```

---

### 主程序（完整系统）

**功能**: 整合所有模块，进行人员闯入检测

**命令**:
```bash
python src/main.py [选项]
```

**选项**:
- `--video <路径>`: 处理单个视频
- `--batch`: 批量处理所有视频
- `--zones-config <路径>`: 区域配置文件（默认: config/zones.json）
- `--output-dir <路径>`: 输出目录（默认: output）
- `--confidence <值>`: 人员检测置信度阈值（默认: 0.5）
- `--alarm-threshold <值>`: 告警触发阈值-连续帧数（默认: 5）
- `--no-save-violations`: 不保存违规截图

**示例**:

```bash
# 处理单个视频（默认参数）
python src/main.py --video dataset/personnel-intrusion-detection/0_te10.mp4

# 自定义参数
python src/main.py --video dataset/personnel-intrusion-detection/0_te10.mp4 \
                   --confidence 0.6 \
                   --alarm-threshold 10

# 批量处理
python src/main.py --batch

# 批量处理（不保存截图）
python src/main.py --batch --no-save-violations
```

**输出**:
- `output/videos/<视频名>_processed.mp4`: 处理后的视频
- `output/logs/<视频名>_log.csv`: 告警日志
- `output/screenshots/<视频名>/`: 违规截图（每30帧保存一次）

---

### 测试报告生成

**功能**: 分析所有日志文件，生成测试报告

**命令**:
```bash
python src/generate_report.py
```

**输出**:
- `output/TEST_REPORT.md`: Markdown格式的测试报告

---

## 输出文件说明

### 1. 区域配置文件 (config/zones.json)

```json
{
  "safe_zone": [[x1, y1], [x2, y2], ...],
  "forbidden_zone": [[x1, y1], [x2, y2], ...],
  "description": { ... }
}
```

- `safe_zone`: 绿色安全通道的多边形顶点坐标
- `forbidden_zone`: 两条黄线之间禁止进入区域的多边形顶点坐标

### 2. 告警日志 (output/logs/*.csv)

```csv
frame_number,timestamp,time_str,violation_count
48,2.0,1970-01-01 08:00:02.000,1
```

- `frame_number`: 触发告警的帧号
- `timestamp`: 时间戳（秒）
- `time_str`: 格式化的时间字符串
- `violation_count`: 违规人数

### 3. 处理后的视频

视频中包含：
- 红色半透明区域：禁止区域（两条黄线之间）
- 绿色半透明区域：安全通道
- 绿色边界框：未进入禁止区的人员
- 红色边界框：在禁止区内的违规人员
- 顶部状态栏：告警状态、帧号、人数统计
- 告警时红色闪烁边框

---

## 参数调优建议

### 人员检测置信度 (--confidence)

- **默认值**: 0.5
- **调高** (0.6-0.7): 减少误检，但可能漏检小目标
- **调低** (0.3-0.4): 增加检测灵敏度，但可能增加误报

### 告警阈值 (--alarm-threshold)

- **默认值**: 5帧
- **调高** (10-15): 减少瞬时误报，但响应变慢
- **调低** (3-5): 快速响应，但可能增加误报

**建议**:
- 对于高精度要求：`--confidence 0.6 --alarm-threshold 10`
- 对于快速响应：`--confidence 0.4 --alarm-threshold 3`
- 平衡设置（推荐）：`--confidence 0.5 --alarm-threshold 5`

---

## 常见问题

### Q1: 区域识别失败，未检测到绿色区域

**原因**: 光照条件差或绿色区域不明显

**解决**:
1. 选择光照良好的视频帧
2. 调整 `zone_detector.py` 中的HSV阈值：
   ```python
   self.green_lower = np.array([35, 40, 40])
   self.green_upper = np.array([85, 255, 255])
   ```

### Q2: 人员检测效果差

**原因**: 人员太小或遮挡严重

**解决**:
1. 降低置信度阈值：`--confidence 0.3`
2. 使用更大的YOLO模型（修改 `person_detector.py`）：
   ```python
   self.model = YOLO('yolov8s.pt')  # 或 yolov8m.pt
   ```

### Q3: 处理速度慢

**原因**: CPU处理，没有GPU加速

**解决**:
1. 使用最小的YOLO模型：`yolov8n.pt`（已是默认）
2. 降低视频分辨率后处理
3. 安装支持CUDA的PyTorch版本

---

## 系统要求

- **Python**: 3.10+
- **内存**: 至少4GB
- **存储**: 至少2GB（用于模型权重和输出）
- **GPU**: 可选，有GPU可加速至30+ FPS

---

## 项目结构

```
homework/
├── src/
│   ├── zone_detector.py      # 区域识别模块
│   ├── person_detector.py    # 人员检测模块
│   ├── alarm_system.py       # 告警系统模块
│   ├── main.py               # 主程序
│   └── generate_report.py    # 报告生成
├── config/
│   └── zones.json            # 区域配置
├── dataset/
│   └── personnel-intrusion-detection/  # 视频数据集
├── output/
│   ├── videos/               # 处理后的视频
│   ├── logs/                 # 告警日志
│   ├── screenshots/          # 违规截图
│   └── TEST_REPORT.md        # 测试报告
├── venv/                     # Python 虚拟环境（不提交到版本控制）
├── requirements.txt          # 依赖列表
├── README.md                 # 项目说明
└── USAGE.md                  # 本使用说明
```

---

**最后更新**: 2026-05-07


---

## 详细使用

### 区域识别模块

**功能**: 自动识别视频中的绿色安全区域和黄色警戒线

**命令**:
```bash
python src/zone_detector.py --video <视频路径> [选项]
```

**选项**:
- `--video`: 输入视频路径（必需）
- `--output`: 输出配置文件路径（默认: config/zones.json）
- `--no-visualize`: 不生成可视化结果

**输出**:
- `config/zones.json`: 区域坐标配置
- `output/screenshots/zone_detection_result.jpg`: 可视化结果

**示例**:
```bash
# 基本使用
python src/zone_detector.py --video dataset/personnel-intrusion-detection/4_te1.mp4

# 自定义输出路径
python src/zone_detector.py --video my_video.mp4 --output my_config.json
```

---

### 人员检测模块（测试）

**功能**: 测试YOLO人员检测效果

**命令**:
```bash
python src/person_detector.py --video <视频路径> [选项]
```

**选项**:
- `--video`: 输入视频路径（必需）
- `--output`: 输出视频路径（默认: output/videos/person_detection_test.mp4）
- `--confidence`: 置信度阈值（默认: 0.5）
- `--show-frames`: 显示处理进度

**示例**:
```bash
python src/person_detector.py --video dataset/personnel-intrusion-detection/4_te1.mp4 --show-frames
```

---

### 主程序（完整系统）

**功能**: 整合所有模块，进行人员闯入检测

**命令**:
```bash
python src/main.py [选项]
```

**选项**:
- `--video <路径>`: 处理单个视频
- `--batch`: 批量处理所有视频
- `--zones-config <路径>`: 区域配置文件（默认: config/zones.json）
- `--output-dir <路径>`: 输出目录（默认: output）
- `--confidence <值>`: 人员检测置信度阈值（默认: 0.5）
- `--alarm-threshold <值>`: 告警触发阈值-连续帧数（默认: 5）
- `--no-save-violations`: 不保存违规截图

**示例**:

```bash
# 处理单个视频（默认参数）
python src/main.py --video dataset/personnel-intrusion-detection/0_te10.mp4

# 自定义参数
python src/main.py --video dataset/personnel-intrusion-detection/0_te10.mp4 \
                   --confidence 0.6 \
                   --alarm-threshold 10

# 批量处理
python src/main.py --batch

# 批量处理（不保存截图）
python src/main.py --batch --no-save-violations
```

**输出**:
- `output/videos/<视频名>_processed.mp4`: 处理后的视频
- `output/logs/<视频名>_log.csv`: 告警日志
- `output/screenshots/<视频名>/`: 违规截图（每30帧保存一次）

---

### 测试报告生成

**功能**: 分析所有日志文件，生成测试报告

**命令**:
```bash
python src/generate_report.py
```

**输出**:
- `output/TEST_REPORT.md`: Markdown格式的测试报告

---

## 输出文件说明

### 1. 区域配置文件 (config/zones.json)

```json
{
  "safe_zone": [[x1, y1], [x2, y2], ...],
  "yellow_lines": [[[x1, y1], [x2, y2], ...], ...]
}
```

- `safe_zone`: 绿色安全区域的多边形顶点坐标
- `yellow_lines`: 黄色警戒线的轮廓坐标列表

### 2. 告警日志 (output/logs/*.csv)

```csv
frame_number,timestamp,time_str,violation_count
48,2.0,1970-01-01 08:00:02.000,1
```

- `frame_number`: 触发告警的帧号
- `timestamp`: 时间戳（秒）
- `time_str`: 格式化的时间字符串
- `violation_count`: 违规人数

### 3. 处理后的视频

视频中包含：
- 绿色半透明区域：安全通道
- 绿色边界框：安全区域内的人员
- 红色边界框：违规区域内的人员
- 顶部状态栏：告警状态、统计信息
- 告警时红色闪烁边框

---

## 参数调优建议

### 人员检测置信度 (--confidence)

- **默认值**: 0.5
- **调高** (0.6-0.7): 减少误检，但可能漏检小目标
- **调低** (0.3-0.4): 增加检测灵敏度，但可能增加误报

### 告警阈值 (--alarm-threshold)

- **默认值**: 5帧
- **调高** (10-15): 减少瞬时误报，但响应变慢
- **调低** (3-5): 快速响应，但可能增加误报

**建议**:
- 对于高精度要求：`--confidence 0.6 --alarm-threshold 10`
- 对于快速响应：`--confidence 0.4 --alarm-threshold 3`
- 平衡设置（推荐）：`--confidence 0.5 --alarm-threshold 5`

---

## 常见问题

### Q1: 区域识别失败，未检测到绿色区域

**原因**: 光照条件差或绿色区域不明显

**解决**:
1. 选择光照良好的视频帧
2. 调整 `zone_detector.py` 中的HSV阈值：
   ```python
   self.green_lower = np.array([35, 40, 40])
   self.green_upper = np.array([85, 255, 255])
   ```

### Q2: 人员检测效果差

**原因**: 人员太小或遮挡严重

**解决**:
1. 降低置信度阈值：`--confidence 0.3`
2. 使用更大的YOLO模型（修改 `person_detector.py`）：
   ```python
   self.model = YOLO('yolov8s.pt')  # 或 yolov8m.pt
   ```

### Q3: 误报率高（Class 4视频触发告警）

**原因**: 视频中人员在生产区域工作，不在安全通道内

**说明**: 这是系统设计的预期行为。系统检测的是"人员是否在安全区域内"，而不是"人员行为是否安全"。

**改进方向**:
1. 增加人员身份识别（工作人员 vs 访客）
2. 分析人员运动轨迹
3. 结合时间和区域规则

### Q4: 处理速度慢

**原因**: CPU处理，没有GPU加速

**解决**:
1. 使用更小的YOLO模型：`yolov8n.pt`（已是最小）
2. 降低视频分辨率
3. 安装CUDA和GPU版本的PyTorch

---

## 系统要求

- **Python**: 3.10+
- **内存**: 至少4GB
- **存储**: 至少2GB（用于模型和输出）
- **GPU**: 可选，有GPU可加速至30+ FPS

---

## 项目结构

```
homework/
├── src/
│   ├── zone_detector.py      # 区域识别模块
│   ├── person_detector.py    # 人员检测模块
│   ├── alarm_system.py       # 告警系统模块
│   ├── main.py              # 主程序
│   └── generate_report.py   # 报告生成
├── config/
│   └── zones.json           # 区域配置
├── dataset/
│   └── personnel-intrusion-detection/  # 视频数据集
├── output/
│   ├── videos/              # 处理后的视频
│   ├── logs/                # 告警日志
│   ├── screenshots/         # 违规截图
│   └── TEST_REPORT.md       # 测试报告
├── requirements.txt         # 依赖列表
├── README.md               # 项目说明
└── USAGE.md                # 本使用说明
```

---

## 技术支持

如有问题，请检查：
1. 依赖是否正确安装
2. 视频路径是否正确
3. 区域配置文件是否存在
4. Python版本是否符合要求

---

**最后更新**: 2026-05-07
