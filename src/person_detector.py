"""
人员检测模块 - Person Detector
功能：使用YOLOv8检测视频中的人员
"""

import cv2
import numpy as np
from ultralytics import YOLO
from pathlib import Path


class PersonDetector:
    def __init__(self, model_name='yolov8n.pt', confidence_threshold=0.5):
        """
        初始化人员检测器

        Args:
            model_name: YOLO模型名称 (yolov8n.pt为最轻量级)
            confidence_threshold: 置信度阈值
        """
        model_path = Path(model_name)
        if not model_path.exists():
            print(f"模型文件不存在: {model_name}")
            print(f"ultralytics 将尝试自动下载，请确保网络连接正常...")

        print(f"正在加载YOLO模型: {model_name}")
        try:
            self.model = YOLO(model_name)
        except Exception as e:
            raise RuntimeError(
                f"无法加载模型: {model_name}\n"
                f"如果是从 Hugging Face 下载，请手动放置模型文件到 models/ 目录\n"
                f"原始错误: {e}"
            )

        self.confidence_threshold = confidence_threshold
        self.person_class_id = 0  # COCO数据集中person类别的ID为0

        print(f"模型加载完成，置信度阈值: {confidence_threshold}")

    def detect_persons(self, frame):
        """
        检测帧中的所有人员

        Args:
            frame: 输入图像帧

        Returns:
            persons: 人员列表，每个元素为 (x1, y1, x2, y2, confidence, center_x, center_y)
        """
        # 运行YOLO检测
        results = self.model(frame, verbose=False)

        persons = []

        # 解析检测结果
        for result in results:
            boxes = result.boxes

            for box in boxes:
                # 获取类别ID和置信度
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])

                # 只保留person类别且置信度高于阈值的检测
                if class_id == self.person_class_id and confidence >= self.confidence_threshold:
                    # 获取边界框坐标
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                    # 计算中心点
                    center_x = int((x1 + x2) / 2)
                    center_y = int((y1 + y2) / 2)

                    persons.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'confidence': confidence,
                        'center': (center_x, center_y)
                    })

        return persons

    def draw_detections(self, frame, persons, color=(0, 255, 0), thickness=2):
        """
        在图像上绘制检测结果

        Args:
            frame: 输入图像帧
            persons: 人员检测结果列表
            color: 边界框颜色 (B, G, R)
            thickness: 线条粗细

        Returns:
            annotated_frame: 标注后的图像
        """
        annotated_frame = frame.copy()

        for person in persons:
            x1, y1, x2, y2 = person['bbox']
            center_x, center_y = person['center']
            confidence = person['confidence']

            # 绘制边界框
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, thickness)

            # 绘制中心点
            cv2.circle(annotated_frame, (center_x, center_y), 5, color, -1)

            # 绘制置信度标签
            label = f"Person {confidence:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated_frame,
                         (x1, y1 - label_size[1] - 10),
                         (x1 + label_size[0], y1),
                         color, -1)
            cv2.putText(annotated_frame, label,
                       (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

        return annotated_frame


def test_detector():
    """测试人员检测器"""
    import argparse

    parser = argparse.ArgumentParser(description='测试人员检测模块')
    parser.add_argument('--video', type=str, required=True, help='输入视频路径')
    parser.add_argument('--output', type=str, default='output/videos/person_detection_test.mp4',
                       help='输出视频路径')
    parser.add_argument('--confidence', type=float, default=0.5, help='置信度阈值')
    parser.add_argument('--show-frames', action='store_true', help='显示处理的帧数')

    args = parser.parse_args()

    # 检查视频文件
    video_path = Path(args.video)
    if not video_path.exists():
        print(f"错误: 视频文件不存在: {args.video}")
        return

    # 创建检测器
    detector = PersonDetector(confidence_threshold=args.confidence)

    # 打开视频
    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        print(f"错误: 无法打开视频文件: {args.video}")
        return

    # 获取视频属性
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print(f"\n视频信息:")
    print(f"  分辨率: {width}x{height}")
    print(f"  帧率: {fps} FPS")
    print(f"  总帧数: {total_frames}")

    # 创建输出目录
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 创建视频写入器
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    frame_count = 0
    person_detections = []

    print(f"\n开始处理视频...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1

        # 检测人员
        persons = detector.detect_persons(frame)
        person_detections.append(len(persons))

        # 绘制检测结果
        annotated_frame = detector.draw_detections(frame, persons)

        # 添加帧信息
        info_text = f"Frame: {frame_count}/{total_frames} | Persons: {len(persons)}"
        cv2.putText(annotated_frame, info_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        # 写入输出视频
        out.write(annotated_frame)

        if args.show_frames and frame_count % 30 == 0:
            print(f"  处理进度: {frame_count}/{total_frames} ({frame_count/total_frames*100:.1f}%)")

    cap.release()
    out.release()

    # 统计信息
    avg_persons = np.mean(person_detections)
    max_persons = np.max(person_detections)
    frames_with_persons = sum(1 for x in person_detections if x > 0)

    print(f"\n[OK] 处理完成!")
    print(f"\n检测统计:")
    print(f"  总帧数: {frame_count}")
    print(f"  检测到人员的帧数: {frames_with_persons} ({frames_with_persons/frame_count*100:.1f}%)")
    print(f"  平均人数: {avg_persons:.2f}")
    print(f"  最大人数: {max_persons}")
    print(f"\n输出视频已保存到: {output_path}")


if __name__ == "__main__":
    test_detector()
