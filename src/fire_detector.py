"""
火灾/烟雾检测模块 - Fire Detector
使用预训练的 YOLOv8 分割模型检测火焰和烟雾
模型来源: raidavid/yolov8_fire_and_smoke (Hugging Face)
"""

import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO


class FireDetector:
    # 置信度较低以提高低画质视频的召回率
    def __init__(self, model_path='models/fire_smoke_shou.pt', confidence=0.35):
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"火焰检测模型文件不存在: {model_path}\n"
                f"请从 Hugging Face (raidavid/yolov8_fire_and_smoke) 下载模型文件，\n"
                f"并放置到 models/ 目录下"
            )
        try:
            self.model = YOLO(model_path)
        except Exception as e:
            raise RuntimeError(
                f"无法加载火焰检测模型: {model_path}\n"
                f"原始错误: {e}"
            )
        self.confidence = confidence
        self.class_names = self.model.names  # {0: 'Fire', 1: 'Smoke'}

    def detect(self, frame):
        """
        对单帧进行火焰/烟雾检测。

        Returns:
            list of dict: 每个检测结果包含 bbox / confidence / mask / center
        """
        results = self.model(frame, verbose=False)
        detections = []

        for result in results:
            boxes = result.boxes
            masks = result.masks  # 分割掩码，可能为 None

            for i, box in enumerate(boxes):
                conf = float(box.conf[0])
                if conf < self.confidence:
                    continue

                x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                cls_id = int(box.cls[0])
                label = self.class_names.get(cls_id, 'fire')

                # 尝试获取分割掩码
                mask = None
                if masks is not None and i < len(masks.data):
                    mask_raw = masks.data[i].cpu().numpy()
                    mask = cv2.resize(
                        (mask_raw * 255).astype(np.uint8),
                        (frame.shape[1], frame.shape[0]),
                        interpolation=cv2.INTER_NEAREST
                    )

                detections.append({
                    'bbox': (x1, y1, x2, y2),
                    'confidence': conf,
                    'class_id': cls_id,
                    'label': label,
                    'center': ((x1 + x2) // 2, (y1 + y2) // 2),
                    'mask': mask,
                })

        return detections

    # Fire=橙红, Smoke=灰黄
    COLORS = {'Fire': (0, 60, 255), 'Smoke': (30, 200, 255)}

    def draw(self, frame, detections):
        """在帧上绘制检测结果（边界框 + 分割掩码）"""
        if not detections:
            return frame

        vis = frame.copy()

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            conf  = det['confidence']
            label = det['label']
            color = self.COLORS.get(label, (0, 165, 255))

            # 分割掩码叠加
            if det['mask'] is not None:
                overlay = vis.copy()
                overlay[det['mask'] > 128] = color
                cv2.addWeighted(overlay, 0.35, vis, 0.65, 0, vis)

            # 边界框
            cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)

            # 标签
            label_text = f"{label.upper()} {conf:.2f}"
            (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
            cv2.rectangle(vis, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(vis, label_text, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        return vis
