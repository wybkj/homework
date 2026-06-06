# 前端展示页面修复文档

## 问题现象

打开 `frontend/index.html` 后，点击视频卡片进入详情页，视频无法加载播放。

## 根因分析

### 原因一：视频路径指向不存在的目录

`app.js` 中所有视频 `src` 硬编码为 `../output/videos_h264/`，系统实际输出到 `output/videos/`——原项目预留了 ffmpeg 转 H.264 步骤但从未执行。

### 原因二：视频编码浏览器不兼容（核心问题）

原代码使用 `cv2.VideoWriter_fourcc(*'mp4v')` 输出视频。`mp4v` 是 MPEG-4 Part 2 编码，浏览器 `<video>` 标签只支持 H.264 (MPEG-4 Part 10 / AVC)。即使路径正确、文件存在，浏览器也无法解码播放。

### 原因三：缩略图目录缺失

`output/screenshots/thumbs/` 目录和缩略图文件均不存在，卡片显示 📹 占位符。

## 修复方案

### 修复一：视频编码改为 H.264

将 4 个源文件中的 `mp4v` 替换为 `avc1`：

| 文件 | 改动 |
|------|------|
| `src/main.py` | `fourcc = cv2.VideoWriter_fourcc(*'avc1')` |
| `src/fire_main.py` | `cv2.VideoWriter_fourcc(*'avc1')` |
| `src/helmet_main.py` | `fourcc = cv2.VideoWriter_fourcc(*'avc1')` |
| `src/person_detector.py` | `fourcc = cv2.VideoWriter_fourcc(*'avc1')` |

`avc1` = Advanced Video Coding (H.264)，浏览器 `<video>` 标签原生支持。

### 修复二：视频路径修正

`app.js` 中所有 `videos_h264` → `videos`（1处全局替换，影响9行）。

### 修复三：缩略图自动生成

从处理后视频提取首帧，缩放为 320px 缩略图保存到 `thumbs/`。

### 修复四：HTML 视频标签优化

`<source>` 标签增加 codecs 参数，显式声明 H.264：

```html
<!-- 改动前 -->
<source src="${sample.src}" type="video/mp4">

<!-- 改动后 -->
<source src="${sample.src}" type='video/mp4; codecs="avc1.42E01E"'>
```

## 改动文件清单

| 文件 | 改动 |
|------|------|
| `src/main.py` | `mp4v` → `avc1` |
| `src/fire_main.py` | `mp4v` → `avc1` |
| `src/helmet_main.py` | `mp4v` → `avc1` |
| `src/person_detector.py` | `mp4v` → `avc1` |
| `frontend/app.js` | 路径修正 + codecs 参数 |
| `output/videos/` | 5 个视频已用 avc1 重新编码 |
| `output/screenshots/thumbs/` | 5 个缩略图（新增） |

## 验证方法

```bash
cd E:/Work2/homework
python -m http.server 8080
# 浏览器访问 http://localhost:8080/frontend/index.html
# 点击侵入检测视频卡片，确认视频正常播放
```

> **注意**：火焰检测和安全帽检测的视频需运行对应模块后才会生成。
