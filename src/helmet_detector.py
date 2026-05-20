"""
安全帽佩戴检测模块 - Helmet Detector
使用预训练的 YOLOv8 目标检测模型检测安全帽佩戴情况
模型来源: keremberke/yolov8m-hard-hat-detection (Hugging Face)
类别: Hardhat (合规) / NO-Hardhat (违规)
"""

import cv2
import numpy as np
from ultralytics import YOLO


class HelmetDetector:
    def __init__(self, model_path='models/helmet_best.pt', confidence=0.45):
        self.model = YOLO(model_path)
        self.confidence = confidence
        self.class_names = self.model.names  # {0: 'Hardhat', 1: 'NO-Hardhat'}

    def detect(self, frame):
        """
        对单帧/图片进行安全帽检测。

        Returns:
            list of dict: 每个检测结果包含 bbox / confidence / label / compliant / center
        """
        results = self.model(frame, verbose=False)
        detections = []

        for result in results:
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf < self.confidence:
                    continue

                x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                cls_id = int(box.cls[0])
                label = self.class_names.get(cls_id, 'unknown')
                compliant = (label == 'Hardhat')

                detections.append({
                    'bbox': (x1, y1, x2, y2),
                    'confidence': conf,
                    'class_id': cls_id,
                    'label': label,
                    'compliant': compliant,
                    'center': ((x1 + x2) // 2, (y1 + y2) // 2),
                })

        return detections

    # 绿色=合规佩戴, 红色=违规未戴
    COLORS = {
        'Hardhat':    (0, 200, 0),
        'NO-Hardhat': (0, 0, 220),
    }

    def draw(self, frame, detections):
        """在图片上绘制检测框、标签和统计汇总。"""
        if not detections:
            return frame

        vis = frame.copy()
        compliant_count = sum(1 for d in detections if d['compliant'])
        violation_count = len(detections) - compliant_count

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            conf  = det['confidence']
            label = det['label']
            color = self.COLORS.get(label, (128, 128, 128))

            cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)

            display = ('HELMET' if det['compliant'] else 'NO HELMET') + f' {conf:.2f}'
            (tw, th), _ = cv2.getTextSize(display, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
            cv2.rectangle(vis, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(vis, display, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        # 右上角汇总
        summary = f'Compliant: {compliant_count}  Violation: {violation_count}'
        (sw, sh), _ = cv2.getTextSize(summary, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        x0 = vis.shape[1] - sw - 12
        cv2.rectangle(vis, (x0 - 4, 8), (vis.shape[1] - 8, sh + 16), (30, 30, 30), -1)
        cv2.putText(vis, summary, (x0, sh + 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 180), 2)

        return vis

    def summarize(self, detections):
        """返回检测摘要字典。"""
        compliant  = [d for d in detections if d['compliant']]
        violations = [d for d in detections if not d['compliant']]
        return {
            'total':      len(detections),
            'compliant':  len(compliant),
            'violations': len(violations),
            'safe':       len(violations) == 0,
        }
