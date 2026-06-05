"""
区域识别模块 - Zone Detector
功能：自动识别视频中的安全区域（绿色）和警戒线（黄色）
"""

import cv2
import numpy as np
import json
import argparse
from pathlib import Path


class ZoneDetector:
    def __init__(self):
        # HSV颜色范围 - 绿色（安全区域）
        self.green_lower = np.array([35, 40, 40])
        self.green_upper = np.array([85, 255, 255])

        # HSV颜色范围 - 黄色（警戒线）
        self.yellow_lower = np.array([20, 100, 100])
        self.yellow_upper = np.array([35, 255, 255])

    def extract_first_frame(self, video_path):
        """提取视频首帧"""
        if not Path(video_path).exists():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            cap.release()
            raise IOError(f"无法打开视频文件（可能格式不支持或文件损坏）: {video_path}")

        ret, frame = cap.read()
        cap.release()

        if not ret:
            raise ValueError(f"无法从视频读取帧数据: {video_path}")

        return frame

    def detect_green_zone(self, frame):
        """检测绿色安全区域"""
        # 转换到HSV颜色空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # 创建绿色掩码
        green_mask = cv2.inRange(hsv, self.green_lower, self.green_upper)

        # 形态学操作：闭运算，填充小孔
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
        green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_CLOSE, kernel)

        # 开运算：去除噪点
        kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_OPEN, kernel_open)

        # 查找轮廓
        contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            print("警告: 未检测到绿色区域")
            return None, green_mask

        # 选择最大的轮廓作为安全区域
        safe_zone_contour = max(contours, key=cv2.contourArea)

        # 简化轮廓
        epsilon = 0.01 * cv2.arcLength(safe_zone_contour, True)
        safe_zone_contour = cv2.approxPolyDP(safe_zone_contour, epsilon, True)

        return safe_zone_contour, green_mask

    def detect_forbidden_zone(self, frame, safe_zone):
        """
        检测禁止区域：绿色安全通道左侧两条黄线之间的灰色走廊。

        算法：逐行扫描，在绿色区域左边界左侧 [MIN_OFFSET, MAX_CORRIDOR] 像素范围内
        查找黄色像素最左侧位置，作为禁止区域的左边界。
        右边界为绿色区域的左边界。
        """
        MAX_CORRIDOR = 500  # 走廊最大宽度（像素），超出视为生产区
        MIN_OFFSET   = 15   # 离绿色边界最小偏移，避开边界噪声

        height, width = frame.shape[:2]
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # 黄色掩码，纵向闭运算连接断裂线段
        yellow_mask = cv2.inRange(hsv, self.yellow_lower, self.yellow_upper)
        kv = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 80))
        yellow_closed = cv2.morphologyEx(yellow_mask, cv2.MORPH_CLOSE, kv)

        # 绿色区域逐行左边界
        green_fill = np.zeros((height, width), dtype=np.uint8)
        cv2.fillPoly(green_fill, [safe_zone], 255)

        right_pts = []  # 右边界：绿色左边
        left_pts  = []  # 左边界：黄线位置

        for y in range(height):
            green_cols = np.where(green_fill[y] > 0)[0]
            if len(green_cols) == 0:
                continue
            gx = int(green_cols[0])

            x_lo = max(0, gx - MAX_CORRIDOR)
            x_hi = max(0, gx - MIN_OFFSET)
            if x_lo >= x_hi:
                continue

            yellow_row = yellow_closed[y, x_lo:x_hi]
            yellow_cols = np.where(yellow_row > 0)[0]
            if len(yellow_cols) == 0:
                continue

            left_pts.append([x_lo + int(yellow_cols[0]), y])
            right_pts.append([gx, y])

        if len(left_pts) < 4:
            print("警告: 禁止区域检测点不足，回退到绿色区域左侧固定偏移")
            return None

        # 下采样后拼成封闭多边形：左边从上到下 + 右边从下到上
        step = 20
        left_arr  = np.array(left_pts[::step],  dtype=np.int32)
        right_arr = np.array(right_pts[::step], dtype=np.int32)
        forbidden_polygon = np.vstack([left_arr, right_arr[::-1]])

        print(f"[OK] 检测到禁止区域，顶点数: {len(forbidden_polygon)}")
        return forbidden_polygon

    def visualize_zones(self, frame, safe_zone, forbidden_zone):
        """可视化检测结果"""
        vis_frame = frame.copy()
        overlay   = frame.copy()

        # 禁止区域红色半透明填充
        if forbidden_zone is not None:
            cv2.fillPoly(overlay, [forbidden_zone], (0, 0, 200))
            cv2.addWeighted(overlay, 0.35, vis_frame, 0.65, 0, vis_frame)
            cv2.polylines(vis_frame, [forbidden_zone], True, (0, 0, 255), 3)
            cx = int(np.mean(forbidden_zone[:, 0]))
            cy = int(np.mean(forbidden_zone[:, 1]))
            cv2.putText(vis_frame, "Forbidden Zone", (cx - 120, cy),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        # 安全区域绿色边框
        if safe_zone is not None:
            cv2.drawContours(vis_frame, [safe_zone], -1, (0, 255, 0), 3)
            cv2.putText(vis_frame, "Safe Zone",
                        tuple(safe_zone[0][0]),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        return vis_frame

    def save_zones_config(self, safe_zone, forbidden_zone, output_path):
        """保存区域配置到JSON文件"""
        config = {
            "safe_zone": safe_zone.reshape(-1, 2).tolist() if safe_zone is not None else [],
            "forbidden_zone": forbidden_zone.tolist() if forbidden_zone is not None else [],
            "description": {
                "safe_zone": "绿色安全通道的多边形顶点坐标",
                "forbidden_zone": "两条黄线之间禁止进入区域的多边形顶点坐标"
            }
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        print(f"[OK] 区域配置已保存到: {output_path}")

    def process_video(self, video_path, output_config_path, visualize=True,
                      manual_forbidden=None):
        """
        处理视频并提取区域信息。

        Args:
            manual_forbidden: 手动标注的禁止区域顶点列表，格式 [[x,y], ...]。
                              提供时直接使用，跳过颜色分割，避免误识别。
        """
        print(f"正在处理视频: {video_path}")

        # 提取首帧
        frame = self.extract_first_frame(video_path)
        print(f"[OK] 视频尺寸: {frame.shape[1]}x{frame.shape[0]}")

        # 检测绿色安全区域
        safe_zone, green_mask = self.detect_green_zone(frame)
        if safe_zone is not None:
            print(f"[OK] 检测到安全区域，顶点数: {len(safe_zone)}")

        # 禁止区域：优先使用手动标注，否则自动颜色分割
        if manual_forbidden is not None:
            forbidden_zone = np.array(manual_forbidden, dtype=np.int32)
            print(f"[OK] 使用手动标注禁止区域，顶点数: {len(forbidden_zone)}")
        elif safe_zone is not None:
            forbidden_zone = self.detect_forbidden_zone(frame, safe_zone)
        else:
            print("警告: 无法检测禁止区域（安全区域未识别）")
            forbidden_zone = None

        # 保存配置
        self.save_zones_config(safe_zone, forbidden_zone, output_config_path)

        # 可视化
        if visualize:
            vis_frame = self.visualize_zones(frame, safe_zone, forbidden_zone)

            scale = 0.5
            vis_small = cv2.resize(vis_frame, None, fx=scale, fy=scale)
            green_vis = cv2.resize(cv2.cvtColor(green_mask, cv2.COLOR_GRAY2BGR),
                                   None, fx=scale, fy=scale)
            combined = np.hstack([vis_small, green_vis])

            output_dir = Path(output_config_path).parent.parent / "output" / "screenshots"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_image = output_dir / "zone_detection_result.jpg"
            cv2.imwrite(str(output_image), combined)
            print(f"[OK] 可视化结果已保存到: {output_image}")

        return safe_zone, forbidden_zone


def main():
    parser = argparse.ArgumentParser(description='区域识别模块')
    parser.add_argument('--video', type=str, required=True, help='输入视频路径')
    parser.add_argument('--output', type=str, default='config/zones.json', help='输出配置文件路径')
    parser.add_argument('--no-visualize', action='store_true', help='不生成可视化结果')
    parser.add_argument(
        '--manual-forbidden', type=str, default=None,
        help='手动标注禁止区域顶点，格式: "x1,y1 x2,y2 x3,y3 x4,y4"'
    )

    args = parser.parse_args()

    # 解析手动顶点
    manual_forbidden = None
    if args.manual_forbidden:
        try:
            manual_forbidden = [
                [int(v) for v in pt.split(',')]
                for pt in args.manual_forbidden.strip().split()
            ]
            print(f"使用手动标注顶点: {manual_forbidden}")
        except ValueError:
            parser.error('--manual-forbidden 格式错误，示例: "1256,0 1395,0 1736,1080 1011,1080"')

    detector = ZoneDetector()
    try:
        detector.process_video(
            video_path=args.video,
            output_config_path=args.output,
            visualize=not args.no_visualize,
            manual_forbidden=manual_forbidden,
        )
    except (FileNotFoundError, IOError, ValueError) as e:
        print(f"\n区域识别失败: {e}")
        return 1


if __name__ == "__main__":
    main()
