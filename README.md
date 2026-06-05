# 工地危险告警系统 - 人员闯入检测

## 项目简介

本项目实现了一个基于计算机视觉的工地安全监测系统，用于检测人员是否违规闯入危险区域。

**核心功能**:
- 自动识别安全通道（绿色区域）和禁止区域（两条黄线之间的灰色走廊）
- 实时检测人员位置
- 判断人员是否闯入禁止区域（生产区工人不触发误报）
- 触发告警并记录违规行为

## 数据集

使用论文《Video dataset for the detection of safe and unsafe behaviours in workplaces》中的数据：
- **Class 0**: Safe Walkway Violation（安全走道违规）- 人员闯入灰色禁止区域
- **Class 4**: Safe Walkway（安全走道）- 人员在绿色安全通道内行走

## 项目结构

```
homework/
├── src/
│   ├── zone_detector.py    # 区域识别模块
│   ├── person_detector.py  # 人员检测模块
│   ├── alarm_system.py     # 告警系统模块
│   ├── main.py             # 人员闯入检测主程序
│   ├── fire_detector.py    # 火灾/烟雾检测模块
│   ├── fire_main.py        # 火灾检测主程序
│   └── generate_report.py  # 报告生成
├── config/
│   └── zones.json          # 区域坐标配置
├── dataset/
│   ├── personnel-intrusion-detection/  # 人员闯入视频（5个）
│   └── fire-detection/                 # 火灾视频（4个）
├── models/
│   ├── yolov8n.pt              # 人员检测权重（自动下载）
│   └── fire_smoke_shou.pt      # 火焰烟雾检测权重
├── output/
│   ├── videos/             # 处理后的视频
│   ├── logs/               # 告警日志
│   └── screenshots/        # 截图
├── frontend/               # 前端展示页面（HTML/CSS/JS）
│   ├── index.html          # 主页面
│   ├── app.js              # 页面逻辑
│   └── style.css           # 样式
├── venv/                   # Python 虚拟环境
├── requirements.txt
├── README.md
└── USAGE.md
```

## 技术栈

- **Python 3.10**
- **OpenCV**: 图像处理和颜色分割
- **YOLOv8n**: 人员检测（COCO预训练）
- **NumPy**: 数值计算
- **前端**: HTML / CSS / JavaScript（纯静态页面，无框架依赖）

## 环境配置

### 1. 创建并激活虚拟环境

```bash
python3 -m venv venv
source venv/bin/activate      # Linux / macOS
# venv\Scripts\activate       # Windows
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

激活虚拟环境后执行以下命令：

### 人员闯入检测

### 1. 区域识别（首次运行，生成配置）

```bash
python src/zone_detector.py \
    --video dataset/personnel-intrusion-detection/4_te1.mp4 \
    --manual-forbidden "1256,0 1395,0 1736,1080 1011,1080"
```

自动识别绿色安全区域，并使用手动标注的四个顶点定义禁止区域（两条黄线之间的灰色走廊），保存到 `config/zones.json`。

### 2. 运行检测系统

```bash
python src/main.py --video dataset/personnel-intrusion-detection/0_te10.mp4
```

### 3. 批量处理所有视频

```bash
python src/main.py --batch
```

### 火灾/烟雾检测

### 4. 处理单个火灾视频

```bash
python src/fire_main.py --video dataset/fire-detection/ForestFire1.avi
```

### 5. 批量处理所有火灾视频

```bash
python src/fire_main.py --batch
```

### 6. 生成测试报告（人员闯入）

```bash
python src/generate_report.py
```

### 前端展示页面

前端是一个纯静态页面，用于可视化展示各模块的检测结果（视频回放、告警统计、截图等），无需构建工具。

#### 启动方式

由于前端通过相对路径引用 `output/` 目录下的视频和截图资源，需要**从项目根目录**启动 HTTP 服务：

```bash
# 在项目根目录下执行
python -m http.server 8080
```

然后在浏览器中访问：

```
http://localhost:8080/frontend/index.html
```

> **注意**: 请确保已先运行上述检测程序生成 `output/videos_h264/` 和 `output/screenshots/` 目录下的结果文件，否则前端页面将无法加载视频和截图。

#### 功能说明

- **人员侵入检测**: 展示各场景的检测视频、告警次数和触发帧信息
- **火焰烟雾检测**: 展示火灾视频检测结果和告警状态
- **安全帽检测**: 展示安全帽佩戴检测的视频和图片样本

## 实现原理

### 人员闯入检测
1. **区域识别**: 使用HSV颜色空间分割绿色区域，结合手动标注顶点定义禁止区域多边形
2. **人员检测**: 使用YOLOv8n预训练模型检测"person"类别
3. **位置判定**: 使用`cv2.pointPolygonTest()`判断人员中心点是否在禁止区域内
4. **告警逻辑**: 连续5帧检测到违规才触发告警，避免误报

### 火灾/烟雾检测
1. **模型**: SHOU-ISD/fire-and-smoke（YOLOv8n，Hugging Face），检测 `Fire` 和 `Smoke` 两个类别
2. **告警逻辑**: 连续3帧检测到火焰/烟雾即触发告警（单帧即触发风险高，延迟过长危险）
3. **可视化**: Fire=橙红框，Smoke=灰黄框，状态栏闪烁提示

## 输出结果

- **处理后的视频**: 带红色（违规）/绿色（安全）边界框和告警状态栏
- **告警日志**: CSV格式，记录帧号、时间戳、违规人数
- **违规截图**: 自动保存违规瞬间的画面

## 作者

本科生课程设计项目
