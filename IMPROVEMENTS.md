# 工程化改进记录

**日期**: 2026-06-03
**范围**: 错误处理与系统健壮性
**改动量**: 7 个源文件修改，1 个配置文件新增，+209/-59 行

---

## 1. 模型加载错误处理

### 问题

`PersonDetector` 和 `FireDetector` 在初始化时直接调用 `YOLO()`，如果模型文件不存在或损坏，抛出的底层异常缺乏上下文，用户无法知道如何修复。

`FireDetector` 使用的 `fire_smoke_shou.pt` 来自 Hugging Face，ultralytics 无法自动下载；`PersonDetector` 使用的 `yolov8n.pt` 虽可自动下载，但网络断开时同样崩溃。

### 改动

**`src/person_detector.py`** — 模型加载前先检查本地文件是否存在，打印提示信息告知用户即将自动下载。加载过程包裹 `try/except`，失败时抛出包含修复指引的 `RuntimeError`：

```python
model_path = Path(model_name)
if not model_path.exists():
    print(f"模型文件不存在: {model_name}")
    print(f"ultralytics 将尝试自动下载，请确保网络连接正常...")

try:
    self.model = YOLO(model_name)
except Exception as e:
    raise RuntimeError(
        f"无法加载模型: {model_name}\n"
        f"如果是从 Hugging Face 下载，请手动放置模型文件到 models/ 目录\n"
        f"原始错误: {e}"
    )
```

同时在 `test_detector()` 函数中增加了视频文件存在性检查：

```python
video_path = Path(args.video)
if not video_path.exists():
    print(f"错误: 视频文件不存在: {args.video}")
    return
cap = cv2.VideoCapture(args.video)
if not cap.isOpened():
    print(f"错误: 无法打开视频文件: {args.video}")
    return
```

**`src/fire_detector.py`** — 增加文件存在性检查和 `try/except`，错误信息中明确指向模型下载来源：

```python
if not Path(model_path).exists():
    raise FileNotFoundError(
        f"火焰检测模型文件不存在: {model_path}\n"
        f"请从 Hugging Face (raidavid/yolov8_fire_and_smoke) 下载模型文件，\n"
        f"并放置到 models/ 目录下"
    )
try:
    self.model = YOLO(model_path)
except Exception as e:
    raise RuntimeError(f"无法加载火焰检测模型: {model_path}\n原始错误: {e}")
```

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| yolov8n.pt 不存在 | ultralytics 底层异常，无上下文 | "模型文件不存在，将自动下载" |
| 下载失败（无网络） | `ConnectionError` traceback | "无法加载模型，请手动放置到 models/" |
| fire_smoke_shou.pt 不存在 | `FileNotFoundError` traceback | "请从 Hugging Face (raidavid/...) 下载" |

---

## 2. 配置文件加载三层校验

### 问题

`AlarmSystem.load_zones()` 在三个环节可能崩溃：

1. 配置文件不存在 → `FileNotFoundError`
2. JSON 格式损坏 → `JSONDecodeError`
3. `safe_zone` 字段缺失或顶点不足 → `KeyError` 或下游 OpenCV 异常

原代码没有任何防御性检查。

### 改动

**`src/alarm_system.py`** — 实现三层逐级校验，每层都提供明确的修复指引：

```
文件存在? → JSON 格式正确? → safe_zone 数据有效?
     ↓              ↓                   ↓
FileNotFoundError  ValueError    ValueError + 修复指引
```

```python
# 第一层：文件存在性
if not Path(config_path).exists():
    raise FileNotFoundError(
        f"区域配置文件不存在: {config_path}\n"
        f"请先运行区域识别模块生成配置:\n"
        f"  python src/zone_detector.py --video <视频路径>"
    )

# 第二层：JSON 格式校验
try:
    config = json.load(f)
except json.JSONDecodeError as e:
    raise ValueError(
        f"区域配置文件格式错误: {config_path}\n"
        f"请重新运行区域识别模块生成配置\n"
        f"原始错误: {e}"
    )

# 第三层：数据有效性校验
if 'safe_zone' not in config or len(config['safe_zone']) < 3:
    raise ValueError(
        f"区域配置中缺少有效的 safe_zone: {config_path}\n"
        f"safe_zone 至少需要 3 个顶点"
    )
```

此外增加了 `forbidden_zone` 顶点数不足时的自动降级逻辑——顶点少于 3 个时自动置为 `None`，回退到"安全区域外即违规"的旧判定策略，而非崩溃：

```python
if self.forbidden_zone is not None and len(self.forbidden_zone) >= 3:
    # 正常使用禁止区域判定
elif self.forbidden_zone is not None:
    print(f"警告: 禁止区域顶点不足 ({len(self.forbidden_zone)} 个)，回退到安全区域外判定")
    self.forbidden_zone = None
```

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| zones.json 不存在 | `FileNotFoundError` 无指引 | "请先运行 zone_detector.py" |
| zones.json 格式损坏 | `JSONDecodeError` 无指引 | "请重新运行区域识别模块" |
| safe_zone 缺失 | `KeyError` traceback | "safe_zone 至少需要 3 个顶点" |
| forbidden_zone 顶点不足 | OpenCV 崩溃 | 自动回退到安全区域外判定 |

---

## 3. 视频 I/O 全链路保护

### 问题

所有处理视频的模块在调用 `cv2.VideoCapture()` 后只检查了 `cap.isOpened()`，但未提前检查文件是否存在。如果文件路径错误，用户看到的是 "无法打开视频" 而非 "文件不存在"，排查方向错误。

批量处理中单个视频失败会导致整个批量中断。

### 改动

涉及文件：`src/main.py`、`src/fire_main.py`、`src/zone_detector.py`、`src/person_detector.py`

**统一的文件存在性 + 打开状态检查**（所有模块一致）：

```python
# 文件存在性检查
if not Path(video_path).exists():
    raise FileNotFoundError(f"视频文件不存在: {video_path}")

# 打开状态检查
cap = cv2.VideoCapture(str(video_path))
if not cap.isOpened():
    raise IOError(f"无法打开视频文件（可能格式不支持或文件损坏）: {video_path}")
```

错误类型统一为语义准确的 `FileNotFoundError` 和 `IOError`，替换原来笼统的 `ValueError`，方便上层按类型区分处理。

**批量处理容错**（`src/main.py`）：

单个视频调用包裹 `try/except`，区分已知异常和未知异常：

```python
try:
    process_video(...)
except (FileNotFoundError, IOError, RuntimeError, ValueError) as e:
    print(f"\n处理失败: {e}")
    return 1
except Exception as e:
    print(f"\n未预期的错误: {e}")
    return 1
```

数据集目录不存在或为空时提前返回，避免后续无意义的处理：

```python
if not dataset_path.exists():
    print(f"错误: 数据集目录不存在: {dataset_dir}")
    return
if not video_files:
    print(f"错误: 数据集目录中没有 .mp4 视频文件: {dataset_dir}")
    return
```

**批量处理容错**（`src/fire_main.py`）：

循环中每个视频独立 `try/except`，失败后继续处理下一个，最终报告成功/失败数：

```python
success = 0
for vid in videos:
    try:
        process_video(...)
        success += 1
    except (FileNotFoundError, IOError, RuntimeError) as e:
        print(f"\n处理失败 [{vid.name}]: {e}")
    except Exception as e:
        print(f"\n未预期的错误 [{vid.name}]: {e}")

print(f"处理完成: {success}/{len(videos)} 个视频成功")
```

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| 视频路径错误 | "无法打开视频" | "视频文件不存在: /path/to/video" |
| 文件损坏/不支持的编码 | "无法打开视频" | "无法打开视频文件（可能格式不支持或文件损坏）" |
| 批量中第3个视频失败 | 全部中断 | 继续处理第4、5个，最后统计 4/5 成功 |

---

## 4. safe_zone 为 None 的防御性判断

### 问题

`zone_detector.py` 的 `process_video()` 在绿色区域识别失败时 `safe_zone = None`，但紧接着调用 `detect_forbidden_zone(frame, safe_zone)`。该函数内部执行 `cv2.fillPoly(green_fill, [safe_zone], 255)`，当 `safe_zone` 为 `None` 时传入 `[None]`，OpenCV 直接崩溃。

### 改动

**`src/zone_detector.py`** — 在调用 `detect_forbidden_zone()` 前增加判断：

```python
if manual_forbidden is not None:
    forbidden_zone = np.array(manual_forbidden, dtype=np.int32)
elif safe_zone is not None:
    forbidden_zone = self.detect_forbidden_zone(frame, safe_zone)
else:
    print("警告: 无法检测禁止区域（安全区域未识别）")
    forbidden_zone = None
```

同时在 `extract_first_frame()` 中增加了文件存在性和 `cap.isOpened()` 检查：

```python
if not Path(video_path).exists():
    raise FileNotFoundError(f"视频文件不存在: {video_path}")

cap = cv2.VideoCapture(video_path)
if not cap.isOpened():
    cap.release()
    raise IOError(f"无法打开视频文件（可能格式不支持或文件损坏）: {video_path}")
```

并在 `main()` 函数中增加了异常捕获：

```python
try:
    detector.process_video(...)
except (FileNotFoundError, IOError, ValueError) as e:
    print(f"\n区域识别失败: {e}")
    return 1
```

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| 光照极差，绿色区域未识别 | OpenCV `fillPoly` 崩溃 | 打印警告，跳过禁止区域检测，继续保存配置 |
| 视频文件不存在 | `ValueError` traceback | "视频文件不存在: ..." |

---

## 5. 视频类别判定解耦

### 问题

`generate_report.py` 中视频类别的判断硬编码在文件名前缀的 `if/elif` 分支上（`0_` = 违规、`4_` = 安全）。这带来三个问题：

1. 新增视频类别必须修改代码中分散在多处的 `startswith` 判断
2. 文件名前缀是隐式约定，没有任何地方明确记录其含义
3. 测试报告中的统计分组同样绑定了文件名前缀字符串

### 改动

**新增 `config/video_classes.json`** — 将映射规则外置为独立的配置文件：

```json
{
  "classes": [
    {
      "prefix": "0_",
      "class_name": "Class 0 (违规)",
      "description": "人员闯入禁止区域",
      "expected_alarm": true
    },
    {
      "prefix": "4_",
      "class_name": "Class 4 (安全)",
      "description": "人员在安全通道内行走",
      "expected_alarm": false
    }
  ]
}
```

**`src/generate_report.py`** — 原 4 分支 `if/elif` 替换为配置驱动的查找函数：

```python
def load_video_classes(config_path='config/video_classes.json'):
    """加载视频类别配置，文件不存在时返回 None（回退到默认规则）"""
    if not Path(config_path).exists():
        return None
    with open(config_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('classes', [])

def classify_video(video_name, classes_config):
    """根据配置判断视频类别，配置为空时回退到硬编码规则"""
    if classes_config is None:
        if video_name.startswith('0_'):
            return 'Class 0 (违规)', True
        elif video_name.startswith('4_'):
            return 'Class 4 (安全)', False
        return '未知', None

    for cls in classes_config:
        if video_name.startswith(cls['prefix']):
            return cls['class_name'], cls['expected_alarm']
    return '未知', None
```

测试报告的统计分组也从按前缀分组改为按 `expected_alarm` 字段分组：

```python
# 改动前
class_0_videos = [r for r in results if r['video_name'].startswith('0_')]
class_4_videos = [r for r in results if r['video_name'].startswith('4_')]

# 改动后
alarm_videos = [r for r in results if r['expected_alarm'] is True]
safe_videos = [r for r in results if r['expected_alarm'] is False]
```

新增了日志目录和文件的空值检查：

```python
if not logs_dir.exists():
    print(f"错误: 日志目录不存在: {logs_dir}")
    print(f"请先运行检测系统生成日志")
    return
if not log_files:
    print(f"错误: 日志目录中没有 CSV 文件: {logs_dir}")
    return
```

以及 CSV 解析的异常处理：

```python
try:
    with open(log_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        alarms = list(reader)
except (csv.Error, UnicodeDecodeError) as e:
    print(f"警告: 无法读取日志文件 {log_file.name}: {e}")
    continue
```

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| 新增 Class 2 视频类别 | 修改 3 处代码中的 `if/elif` | 在 JSON 中新增一条配置 |
| 想知道 `0_` 前缀的含义 | 需要阅读代码逻辑 | 直接看 JSON 的 `description` 字段 |
| 配置文件不存在 | 不适用 | 自动回退到旧硬编码规则 |
| 日志目录为空 | `FileNotFoundError` | "请先运行检测系统生成日志" |

---

## 6. 告警详情表动态字段适配

### 问题

`generate_report.py` 的告警详情表硬编码了侵入检测的 CSV 字段名：

```python
f.write(f"| {alarm['frame_number']} | {alarm['timestamp']} | "
       f"{alarm['violation_count']} |\n")
```

当 `output/logs/` 下同时存在火灾检测日志时，其 CSV 字段为 `frame`、`timestamp`、`detections`、`max_conf`，访问 `alarm['frame_number']` 触发 `KeyError`，导致整个报告生成崩溃。

### 改动

**`src/generate_report.py`** — 读取 CSV 的实际字段名后动态生成表头和内容：

```python
field_map = {
    'frame_number': '帧号', 'frame': '帧号',
    'timestamp': '时间戳(秒)',
    'violation_count': '违规人数', 'detections': '检测数',
    'max_conf': '最高置信度',
}
headers = [field_map.get(k, k) for k in alarms[0].keys()]
f.write('| ' + ' | '.join(headers) + ' |\n')
f.write('|' + '|'.join(['------'] * len(headers)) + '|\n')
for alarm in alarms:
    f.write('| ' + ' | '.join(str(v) for v in alarm.values()) + ' |\n')
```

未在 `field_map` 中映射的字段名会原样输出，保证任何新日志格式都不会导致崩溃。

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| 日志目录含侵入+火灾日志 | `KeyError: 'frame_number'` | 混合生成，字段自动适配 |
| 新增一种检测模块的日志格式 | 修改代码加 `elif` | 自动按字段名生成，未知字段原样显示 |

---

## 7. Windows GBK 控制台编码兼容

### 问题

Windows 中文系统控制台默认编码为 GBK。源码中的 Unicode 特殊字符（`✓` `✗` `⚠` `❌` `🔥`）在 `print()` 时触发 `'gbk' codec can't encode character` 错误，导致程序中断。

### 改动

全局替换所有 Python 源文件中的 Unicode 特殊字符为 ASCII 等价物：

| 原字符 | Unicode | 替换为 | 出现模块 |
|--------|---------|--------|----------|
| `✓` | U+2713 | `[OK]` | zone_detector, alarm_system, person_detector, fire_main, generate_report |
| `✗` | U+2717 | `[FAIL]` | generate_report |
| `⚠` | U+26A0 | `[WARN]` | alarm_system |
| `❌` | U+274C | `[ERROR]` | main |
| `🔥` | U+1F525 | `[FIRE]` | fire_main |

前端文件（`frontend/`）中的 emoji 不受影响，因为它们在浏览器中渲染而非控制台输出。

### 效果

| 场景 | 改动前 | 改动后 |
|------|--------|--------|
| Windows 中文系统运行 zone_detector | `'gbk' codec can't encode character '✓'` | `[OK] 视频尺寸: 1920x1080` |
| Windows 中文系统运行 main.py | 同样 GBK 编码错误 | 全部正常输出 |

---

## 验证结果

在完成所有改动后，运行了完整的侵入检测批量测试和火灾检测：

### 侵入检测

| 视频 | 类别 | 告警次数 | 结果 |
|------|------|---------|------|
| 0_te10 | Class 0 (违规) | 1 (帧#48) | [OK] 正确 |
| 0_te15 | Class 0 (违规) | 1 (帧#5, #22解除) | [OK] 正确 |
| 4_te1 | Class 4 (安全) | 0 | [OK] 正确 |
| 4_te13 | Class 4 (安全) | 0 | [OK] 正确 |
| 4_te23 | Class 4 (安全) | 0 | [OK] 正确 |

**准确率 100%**（2/2 违规检出，3/3 零误报），处理速度 12-14 FPS。

### 火灾检测

| 视频 | 结果 |
|------|------|
| ForestFire1.avi | 帧#3 检测到 4 处火焰，置信度 0.91 |

### 错误处理场景

| 测试场景 | 系统行为 |
|----------|----------|
| 模型文件缺失 | 友好提示 + 下载指引（或自动下载） |
| zones.json 不存在 | 提示运行 zone_detector.py |
| 视频文件不存在 | 明确报 "文件不存在" 而非 "无法打开" |
| 批量中某视频失败 | 继续处理其余，最终统计成功/失败数 |
| 混合日志格式 | 动态适配字段，正常生成报告 |
| Windows GBK 控制台 | 无编码错误，正常输出 |
