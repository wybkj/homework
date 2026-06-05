"""
主程序 - 工地危险告警系统
整合区域识别、人员检测和告警系统
"""

import cv2
import argparse
import time
from pathlib import Path
from person_detector import PersonDetector
from alarm_system import AlarmSystem


def process_video(video_path, zones_config, output_video, output_log,
                 confidence=0.5, alarm_threshold=5, save_violations=True):
    """
    处理视频，检测人员闯入

    Args:
        video_path: 输入视频路径
        zones_config: 区域配置文件路径
        output_video: 输出视频路径
        output_log: 输出日志路径
        confidence: 人员检测置信度阈值
        alarm_threshold: 告警触发阈值（连续帧数）
        save_violations: 是否保存违规截图
    """
    print(f"\n{'='*60}")
    print(f"工地危险告警系统 - 人员闯入检测")
    print(f"{'='*60}\n")

    # 初始化检测器和告警系统
    print("1. 初始化系统...")
    person_detector = PersonDetector(confidence_threshold=confidence)
    alarm_system = AlarmSystem(zones_config, alarm_threshold=alarm_threshold)

    # 打开视频
    print(f"\n2. 打开视频: {video_path}")
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")

    # 获取视频属性
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps

    print(f"   分辨率: {width}x{height}")
    print(f"   帧率: {fps} FPS")
    print(f"   总帧数: {total_frames}")
    print(f"   时长: {duration:.2f} 秒")

    # 创建输出目录
    output_video_path = Path(output_video)
    output_video_path.parent.mkdir(parents=True, exist_ok=True)

    output_log_path = Path(output_log)
    output_log_path.parent.mkdir(parents=True, exist_ok=True)

    # 创建视频写入器
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_video_path), fourcc, fps, (width, height))

    # 处理视频
    print(f"\n3. 开始处理视频...")
    frame_count = 0
    start_time = time.time()

    violation_screenshots_dir = output_video_path.parent.parent / "screenshots" / Path(video_path).stem
    if save_violations:
        violation_screenshots_dir.mkdir(parents=True, exist_ok=True)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        timestamp = frame_count / fps

        # 检测人员
        persons = person_detector.detect_persons(frame)

        # 检查位置并判断告警
        violations, safe_persons = alarm_system.check_persons(persons, frame_count, timestamp)

        # 更新追踪状态（分配 track_id、更新轨迹、收集热力图数据）
        alarm_system.update_tracks(persons, frame_count)

        # 绘制区域
        frame = alarm_system.draw_zones(frame)

        # 绘制历史轨迹线
        frame = alarm_system.draw_trails(frame, frame_count)

        # 绘制人员检测结果（含 track_id 标签）
        frame = alarm_system.draw_persons_with_status(frame, violations, safe_persons)

        # 绘制告警状态
        frame = alarm_system.draw_alarm_status(frame, violations, safe_persons, frame_count)

        # 保存违规截图
        if save_violations and len(violations) > 0 and alarm_system.alarm_active:
            if frame_count % 30 == 0:  # 每30帧保存一次
                screenshot_path = violation_screenshots_dir / f"violation_frame_{frame_count:05d}.jpg"
                cv2.imwrite(str(screenshot_path), frame)

        # 写入输出视频
        out.write(frame)

        # 显示进度
        if frame_count % 30 == 0:
            progress = frame_count / total_frames * 100
            elapsed = time.time() - start_time
            fps_actual = frame_count / elapsed if elapsed > 0 else 0
            print(f"   进度: {frame_count}/{total_frames} ({progress:.1f}%) | "
                  f"处理速度: {fps_actual:.1f} FPS")

    # 释放资源
    cap.release()
    out.release()

    # 保存告警日志
    print(f"\n4. 保存结果...")
    alarm_system.save_alarm_log(output_log_path)

    # 生成违规热力图
    if len(alarm_system.violation_points) > 0:
        print(f"\n5. 生成违规热力图...")
        cap2 = cv2.VideoCapture(str(video_path))
        ret, bg_frame = cap2.read()
        cap2.release()
        if ret:
            heatmap_path = output_video_path.parent.parent / "screenshots" / f"{Path(video_path).stem}_heatmap.jpg"
            alarm_system.generate_heatmap(bg_frame, str(heatmap_path))

    # 统计信息
    processing_time = time.time() - start_time
    stats = alarm_system.get_statistics()

    print(f"\n{'='*60}")
    print(f"处理完成!")
    print(f"{'='*60}")
    print(f"处理时间: {processing_time:.2f} 秒")
    print(f"平均处理速度: {frame_count/processing_time:.2f} FPS")
    print(f"总告警次数: {stats['total_alarms']}")
    print(f"追踪人员数: {stats['total_tracks']}")
    print(f"违规位置点数: {stats['violation_points']}")
    print(f"\n输出文件:")
    print(f"  视频: {output_video_path}")
    print(f"  日志: {output_log_path}")
    if save_violations and stats['total_alarms'] > 0:
        print(f"  截图: {violation_screenshots_dir}")
    print(f"{'='*60}\n")


def batch_process(dataset_dir, zones_config, output_dir):
    """批量处理所有视频"""
    dataset_path = Path(dataset_dir)
    video_files = list(dataset_path.glob("*.mp4"))

    print(f"\n找到 {len(video_files)} 个视频文件")

    for i, video_file in enumerate(video_files, 1):
        print(f"\n\n{'#'*60}")
        print(f"处理视频 {i}/{len(video_files)}: {video_file.name}")
        print(f"{'#'*60}")

        output_video = Path(output_dir) / "videos" / f"{video_file.stem}_processed.mp4"
        output_log = Path(output_dir) / "logs" / f"{video_file.stem}_log.csv"

        try:
            process_video(
                video_path=str(video_file),
                zones_config=zones_config,
                output_video=str(output_video),
                output_log=str(output_log)
            )
        except Exception as e:
            print(f"❌ 处理失败: {e}")
            continue

    print(f"\n\n{'='*60}")
    print(f"批量处理完成! 共处理 {len(video_files)} 个视频")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description='工地危险告警系统 - 人员闯入检测',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 处理单个视频
  python main.py --video dataset/personnel-intrusion-detection/0_te10.mp4

  # 批量处理所有视频
  python main.py --batch

  # 自定义参数
  python main.py --video dataset/personnel-intrusion-detection/0_te10.mp4 \\
                 --confidence 0.6 --alarm-threshold 10
        """
    )

    parser.add_argument('--video', type=str, help='输入视频路径')
    parser.add_argument('--batch', action='store_true', help='批量处理所有视频')
    parser.add_argument('--zones-config', type=str, default='config/zones.json',
                       help='区域配置文件路径 (默认: config/zones.json)')
    parser.add_argument('--output-dir', type=str, default='output',
                       help='输出目录 (默认: output)')
    parser.add_argument('--confidence', type=float, default=0.5,
                       help='人员检测置信度阈值 (默认: 0.5)')
    parser.add_argument('--alarm-threshold', type=int, default=5,
                       help='告警触发阈值-连续帧数 (默认: 5)')
    parser.add_argument('--no-save-violations', action='store_true',
                       help='不保存违规截图')

    args = parser.parse_args()

    # 检查参数
    if not args.batch and not args.video:
        parser.error("请指定 --video 或 --batch")

    # 检查区域配置文件
    if not Path(args.zones_config).exists():
        print(f"❌ 区域配置文件不存在: {args.zones_config}")
        print(f"请先运行区域识别模块:")
        print(f"  python src/zone_detector.py --video <视频路径>")
        return

    # 批量处理
    if args.batch:
        dataset_dir = "dataset/personnel-intrusion-detection"
        batch_process(dataset_dir, args.zones_config, args.output_dir)
    # 单个视频处理
    else:
        video_name = Path(args.video).stem
        output_video = Path(args.output_dir) / "videos" / f"{video_name}_processed.mp4"
        output_log = Path(args.output_dir) / "logs" / f"{video_name}_log.csv"

        process_video(
            video_path=args.video,
            zones_config=args.zones_config,
            output_video=str(output_video),
            output_log=str(output_log),
            confidence=args.confidence,
            alarm_threshold=args.alarm_threshold,
            save_violations=not args.no_save_violations
        )


if __name__ == "__main__":
    main()
