"""
告警系统模块 - Alarm System
功能：判断人员位置，触发告警，记录日志，人员追踪，轨迹绘制，热力图生成
"""

import cv2
import numpy as np
import json
import csv
from datetime import datetime
from pathlib import Path


class AlarmSystem:
    def __init__(self, zones_config_path, alarm_threshold=5,
                 trail_length=45, track_max_distance=80):
        """
        初始化告警系统

        Args:
            zones_config_path: 区域配置文件路径
            alarm_threshold: 连续多少帧检测到违规才触发告警
            trail_length: 轨迹保留的最大帧数
            track_max_distance: 帧间匹配的最大像素距离
        """
        self.alarm_threshold = alarm_threshold
        self.violation_counter = 0
        self.alarm_active = False
        self.alarm_history = []

        # 简单追踪相关
        self.next_track_id = 1
        self.tracks = {}            # tid -> {positions, last_seen, is_violator}
        self.max_trail_length = trail_length
        self.track_max_distance = track_max_distance

        # 热力图数据收集
        self.violation_points = []  # [(x, y), ...] 所有违规中心点

        # 加载区域配置
        self.load_zones(zones_config_path)

        print(f"[OK] 告警系统初始化完成")
        print(f"  告警阈值: {alarm_threshold} 帧")
        print(f"  安全区域顶点数: {len(self.safe_zone)}")
        print(f"  轨迹长度: {trail_length} 帧")
        print(f"  追踪距离: {track_max_distance} px")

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
            return cv2.pointPolygonTest(self.safe_zone, point, False) < 0
        fz = self.forbidden_zone.reshape(-1, 1, 2)
        return cv2.pointPolygonTest(fz, (float(point[0]), float(point[1])), False) >= 0

    def check_persons(self, persons, frame_number, timestamp):
        """
        检查所有人员的位置

        Returns:
            violations: 禁止区域内的人员列表
            safe_persons: 未进入禁止区域的人员列表
        """
        violations = []
        safe_persons = []

        for person in persons:
            center = person['center']
            if self.is_in_forbidden_zone(center):
                person['violation'] = True
                violations.append(person)
            else:
                person['violation'] = False
                safe_persons.append(person)

        # 更新违规计数器
        if len(violations) > 0:
            self.violation_counter += 1
        else:
            self.violation_counter = max(0, self.violation_counter - 1)

        # 判断是否触发告警
        if self.violation_counter >= self.alarm_threshold and not self.alarm_active:
            self.alarm_active = True
            self.log_alarm(frame_number, timestamp, len(violations))
            print(f"[WARN] 告警触发! 帧号: {frame_number}, 违规人数: {len(violations)}")

        # 判断是否解除告警
        if len(violations) == 0 and self.alarm_active:
            if self.violation_counter == 0:
                self.alarm_active = False
                print(f"[OK] 告警解除! 帧号: {frame_number}")

        return violations, safe_persons

    def update_tracks(self, persons, frame_number):
        """
        简单最近邻追踪：为每个人员分配/维持 track_id，
        更新轨迹历史，收集违规热力图数据。
        """
        matched_track_ids = set()

        for person in persons:
            cx, cy = person['center']

            # 在上一帧活跃的 track 中找最近匹配
            best_id = None
            best_dist = self.track_max_distance

            for tid, track in self.tracks.items():
                if tid in matched_track_ids:
                    continue
                if track['last_seen'] < frame_number - 1:
                    continue
                tx, ty = track['positions'][-1]
                dist = ((cx - tx) ** 2 + (cy - ty) ** 2) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_id = tid

            if best_id is not None:
                # 匹配到已有 track
                track = self.tracks[best_id]
                track['positions'].append((cx, cy))
                track['last_seen'] = frame_number
                track['is_violator'] = person.get('violation', False)
                person['track_id'] = best_id
                matched_track_ids.add(best_id)
            else:
                # 新建 track
                new_id = self.next_track_id
                self.next_track_id += 1
                self.tracks[new_id] = {
                    'positions': [(cx, cy)],
                    'last_seen': frame_number,
                    'is_violator': person.get('violation', False),
                }
                person['track_id'] = new_id

        # 清理超过 30 帧未出现的 track
        stale = [tid for tid, t in self.tracks.items()
                 if frame_number - t['last_seen'] > 30]
        for tid in stale:
            del self.tracks[tid]

        # 限制每条轨迹的最大长度
        for track in self.tracks.values():
            if len(track['positions']) > self.max_trail_length:
                track['positions'] = track['positions'][-self.max_trail_length:]

        # 收集违规点（用于热力图）
        for person in persons:
            if person.get('violation'):
                self.violation_points.append(person['center'])

    # ── 轨迹线颜色配置 ──
    TRAIL_SAFE_COLOR  = (0, 255, 0)    # 绿色轨迹 = 安全
    TRAIL_ALARM_COLOR = (0, 0, 255)    # 红色轨迹 = 违规

    def draw_trails(self, frame, frame_number):
        """绘制所有人员的历史轨迹线（渐隐效果）"""
        overlay = frame.copy()

        for tid, track in self.tracks.items():
            positions = track['positions']
            if len(positions) < 2:
                continue

            base_color = self.TRAIL_ALARM_COLOR if track['is_violator'] else self.TRAIL_SAFE_COLOR
            n = len(positions)
            max_alpha = 0.85  # 最新点的透明度
            min_alpha = 0.10  # 最旧点的透明度

            for i in range(n - 1):
                p1 = positions[i]
                p2 = positions[i + 1]
                # 越旧的线段越透明
                alpha = min_alpha + (max_alpha - min_alpha) * (i / (n - 1))
                thickness = max(1, int(3 * (i / (n - 1))))
                color = tuple(int(c * alpha) for c in base_color)
                cv2.line(overlay, p1, p2, color, thickness)

            # 在最新位置画一个小圆点标记当前位置
            latest = positions[-1]
            cv2.circle(overlay, latest, 4, base_color, -1)

        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        return frame

    # ── 人员标签颜色 ──
    LABEL_SAFE_COLOR  = (0, 200, 0)
    LABEL_ALARM_COLOR = (0, 0, 220)

    def draw_persons_with_status(self, frame, violations, safe_persons):
        """绘制人员检测结果，含 track_id 标签"""
        all_persons = [(p, True) for p in violations] + [(p, False) for p in safe_persons]

        for person, is_violation in all_persons:
            x1, y1, x2, y2 = person['bbox']
            center_x, center_y = person['center']
            confidence = person['confidence']
            track_id = person.get('track_id', '?')

            if is_violation:
                color = self.LABEL_ALARM_COLOR
                status = '!'
                box_thick = 3
                radius = 8
            else:
                color = self.LABEL_SAFE_COLOR
                status = 'S'
                box_thick = 2
                radius = 5

            # 边界框
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, box_thick)
            # 中心点
            cv2.circle(frame, (center_x, center_y), radius, color, -1)

            # 标签: P{id}[状态] {置信度}
            label = f"P{track_id}[{status}] {confidence:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
            cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(frame, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        return frame

    def draw_alarm_status(self, frame, violations, safe_persons, frame_number):
        """绘制告警状态信息"""
        height, width = frame.shape[:2]

        # 状态栏背景
        cv2.rectangle(frame, (0, 0), (width, 110), (0, 0, 0), -1)
        cv2.rectangle(frame, (0, 0), (width, 110), (255, 255, 255), 2)

        # 告警状态
        if self.alarm_active:
            status_text = "[WARN] ALARM ACTIVE"
            status_color = (0, 0, 255)
            if (frame_number // 5) % 2 == 0:
                cv2.rectangle(frame, (0, 0), (width, 110), (0, 0, 255), 5)
        else:
            status_text = "[OK] SAFE"
            status_color = (0, 255, 0)

        cv2.putText(frame, status_text, (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.1, status_color, 3)

        # 统计信息
        info_text = f"Frame:{frame_number} | Tracked:{len(self.tracks)} | "
        info_text += f"Violations:{len(violations)} | Safe:{len(safe_persons)}"
        cv2.putText(frame, info_text, (20, 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 2)

        # 违规计数器
        counter_text = f"Counter: {self.violation_counter}/{self.alarm_threshold}"
        cv2.putText(frame, counter_text, (width - 300, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (220, 220, 220), 2)

        # 热力图数据计数
        heat_text = f"Heatmap pts: {len(self.violation_points)}"
        cv2.putText(frame, heat_text, (width - 300, 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1)

        return frame

    def draw_zones(self, frame):
        """在图像上绘制区域"""
        # 禁止区域红色半透明
        if self.forbidden_zone is not None and len(self.forbidden_zone) >= 3:
            overlay = frame.copy()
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

    def generate_heatmap(self, background_frame, output_path):
        """
        生成违规热力图并保存。

        Args:
            background_frame: 用作背景的帧（BGR格式）
            output_path: 输出图片路径
        """
        if not self.violation_points:
            print("没有违规数据，跳过热力图生成")
            return None

        h, w = background_frame.shape[:2]
        heatmap = np.zeros((h, w), dtype=np.float32)

        # 将违规点叠加到热力图，每个点加 1
        for x, y in self.violation_points:
            if 0 <= x < w and 0 <= y < h:
                heatmap[y, x] += 1.0

        # 高斯模糊产生扩散效果
        heatmap = cv2.GaussianBlur(heatmap, (101, 101), 0)
        # 归一化到 0-255
        if heatmap.max() > 0:
            heatmap = (heatmap / heatmap.max() * 255).astype(np.uint8)
        else:
            heatmap = heatmap.astype(np.uint8)

        # 应用颜色映射（蓝→绿→黄→红）
        heatmap_color = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
        heatmap_color = cv2.addWeighted(heatmap_color, 0.6,
                                         background_frame, 0.4, 0)

        # 添加标题和图例
        title = f"Violation Heatmap ({len(self.violation_points)} points)"
        cv2.putText(heatmap_color, title, (20, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        # 保存
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), heatmap_color)
        print(f"[OK] 热力图已保存: {output_path}")
        return heatmap_color

    def log_alarm(self, frame_number, timestamp, violation_count):
        """记录告警事件"""
        alarm_event = {
            'frame_number': frame_number,
            'timestamp': timestamp,
            'time_str': datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'violation_count': violation_count
        }
        self.alarm_history.append(alarm_event)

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
            'alarm_history': self.alarm_history,
            'total_tracks': self.next_track_id - 1,
            'violation_points': len(self.violation_points),
        }
