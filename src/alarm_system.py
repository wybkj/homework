"""
告警系统模块 - Alarm System
功能：判断人员位置，触发告警，记录日志
"""

import cv2
import numpy as np
import json
import csv
from datetime import datetime
from pathlib import Path


class AlarmSystem:
    def __init__(self, zones_config_path, alarm_threshold=5):
        """
        初始化告警系统

        Args:
            zones_config_path: 区域配置文件路径
            alarm_threshold: 连续多少帧检测到违规才触发告警
        """
        self.alarm_threshold = alarm_threshold
        self.violation_counter = 0
        self.alarm_active = False
        self.alarm_history = []

        # 加载区域配置
        self.load_zones(zones_config_path)

        print(f"[OK] 告警系统初始化完成")
        print(f"  告警阈值: {alarm_threshold} 帧")
        print(f"  安全区域顶点数: {len(self.safe_zone)}")
    def load_zones(self, config_path):
        """加载区域配置"""
        if not Path(config_path).exists():
            raise FileNotFoundError(
                f"区域配置文件不存在: {config_path}\n"
                f"请先运行区域识别模块生成配置:\n"
                f"  python src/zone_detector.py --video <视频路径>"
            )

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"区域配置文件格式错误: {config_path}\n"
                f"请重新运行区域识别模块生成配置\n"
                f"原始错误: {e}"
            )

        if 'safe_zone' not in config or len(config['safe_zone']) < 3:
            raise ValueError(
                f"区域配置中缺少有效的 safe_zone: {config_path}\n"
                f"safe_zone 至少需要 3 个顶点"
            )

        self.safe_zone = np.array(config['safe_zone'], dtype=np.int32)

        fz = config.get('forbidden_zone', [])
        self.forbidden_zone = np.array(fz, dtype=np.int32) if fz else None

        if self.forbidden_zone is not None and len(self.forbidden_zone) >= 3:
            print(f"区域配置加载完成: {Path(config_path).name}")
            print(f"  禁止区域顶点数: {len(self.forbidden_zone)}")
        elif self.forbidden_zone is not None:
            print(f"警告: 禁止区域顶点不足 ({len(self.forbidden_zone)} 个)，回退到安全区域外判定")
            self.forbidden_zone = None
        else:
            print("警告: 未找到禁止区域配置，将使用安全区域外判定（旧逻辑）")

    def is_in_forbidden_zone(self, point):
        """判断点是否在禁止区域（两条黄线之间）内"""
        if self.forbidden_zone is None or len(self.forbidden_zone) < 3:
            # 回退：不在安全区域即违规
            return cv2.pointPolygonTest(self.safe_zone, point, False) < 0
        fz = self.forbidden_zone.reshape(-1, 1, 2)
        return cv2.pointPolygonTest(fz, (float(point[0]), float(point[1])), False) >= 0

    def check_persons(self, persons, frame_number, timestamp):
        """
        检查所有人员的位置

        Args:
            persons: 人员检测结果列表
            frame_number: 当前帧号
            timestamp: 时间戳（秒）

        Returns:
            violations: 禁止区域内的人员列表
            safe_persons: 未进入禁止区域的人员列表
        """
        violations = []
        safe_persons = []

        for person in persons:
            center = person['center']
            if self.is_in_forbidden_zone(center):
                violations.append(person)
            else:
                safe_persons.append(person)

        # 更新违规计数器
        if len(violations) > 0:
            self.violation_counter += 1
        else:
            # 逐渐减少计数器，避免瞬间消失
            self.violation_counter = max(0, self.violation_counter - 1)

        # 判断是否触发告警
        if self.violation_counter >= self.alarm_threshold and not self.alarm_active:
            self.alarm_active = True
            self.log_alarm(frame_number, timestamp, len(violations))
            print(f"[WARN]️  告警触发! 帧号: {frame_number}, 违规人数: {len(violations)}")

        # 判断是否解除告警
        if len(violations) == 0 and self.alarm_active:
            if self.violation_counter == 0:
                self.alarm_active = False
                print(f"[OK] 告警解除! 帧号: {frame_number}")

        return violations, safe_persons

    def log_alarm(self, frame_number, timestamp, violation_count):
        """记录告警事件"""
        alarm_event = {
            'frame_number': frame_number,
            'timestamp': timestamp,
            'time_str': datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'violation_count': violation_count
        }
        self.alarm_history.append(alarm_event)

    def draw_zones(self, frame):
        """在图像上绘制区域"""
        overlay = frame.copy()

        # 禁止区域红色半透明
        if self.forbidden_zone is not None and len(self.forbidden_zone) >= 3:
            fz = self.forbidden_zone.reshape(-1, 1, 2)
            cv2.fillPoly(overlay, [fz], (0, 0, 180))
            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
            cv2.polylines(frame, [fz], True, (0, 0, 255), 2)

        # 安全区域绿色半透明
        overlay2 = frame.copy()
        cv2.fillPoly(overlay2, [self.safe_zone], (0, 255, 0))
        cv2.addWeighted(overlay2, 0.15, frame, 0.85, 0, frame)
        cv2.polylines(frame, [self.safe_zone], True, (0, 255, 0), 2)

        return frame

    def draw_persons_with_status(self, frame, violations, safe_persons):
        """绘制人员检测结果，区分安全和违规"""
        # 绘制安全人员（绿色）
        for person in safe_persons:
            x1, y1, x2, y2 = person['bbox']
            center_x, center_y = person['center']
            confidence = person['confidence']

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.circle(frame, (center_x, center_y), 5, (0, 255, 0), -1)

            label = f"Safe {confidence:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # 绘制违规人员（红色）
        for person in violations:
            x1, y1, x2, y2 = person['bbox']
            center_x, center_y = person['center']
            confidence = person['confidence']

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
            cv2.circle(frame, (center_x, center_y), 8, (0, 0, 255), -1)

            label = f"VIOLATION {confidence:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        return frame

    def draw_alarm_status(self, frame, violations, safe_persons, frame_number):
        """绘制告警状态信息"""
        height, width = frame.shape[:2]

        # 状态栏背景
        cv2.rectangle(frame, (0, 0), (width, 100), (0, 0, 0), -1)
        cv2.rectangle(frame, (0, 0), (width, 100), (255, 255, 255), 2)

        # 告警状态
        if self.alarm_active:
            status_text = "[WARN]️ ALARM ACTIVE"
            status_color = (0, 0, 255)
            # 闪烁效果
            if (frame_number // 5) % 2 == 0:
                cv2.rectangle(frame, (0, 0), (width, 100), (0, 0, 255), 5)
        else:
            status_text = "[OK] SAFE"
            status_color = (0, 255, 0)

        cv2.putText(frame, status_text, (20, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, status_color, 3)

        # 统计信息
        info_text = f"Frame: {frame_number} | Violations: {len(violations)} | Safe: {len(safe_persons)}"
        cv2.putText(frame, info_text, (20, 75),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        # 违规计数器
        counter_text = f"Counter: {self.violation_counter}/{self.alarm_threshold}"
        cv2.putText(frame, counter_text, (width - 300, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        return frame

    def save_alarm_log(self, output_path):
        """保存告警日志到CSV文件"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['frame_number', 'timestamp', 'time_str', 'violation_count'])
            writer.writeheader()
            writer.writerows(self.alarm_history)

        print(f"[OK] 告警日志已保存: {output_path}")
        print(f"  总告警次数: {len(self.alarm_history)}")

    def get_statistics(self):
        """获取统计信息"""
        return {
            'total_alarms': len(self.alarm_history),
            'alarm_history': self.alarm_history
        }
