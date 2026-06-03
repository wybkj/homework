"""
火灾检测主程序
对 dataset/fire-detection/ 下的视频进行批量火焰/烟雾检测，生成标注视频和日志
"""

import cv2
import csv
import time
import argparse
import numpy as np
from pathlib import Path
from fire_detector import FireDetector


# 检测到火焰后需要连续多少帧才触发告警（防止单帧误报）
ALARM_FRAMES = 3

# 颜色常量
COLOR_SAFE  = (0, 200, 0)    # 绿色：无火焰
COLOR_ALARM = (0, 0, 255)    # 红色：告警


def draw_status_bar(frame, alarm_active, fire_count, frame_no, counter, threshold):
    """在顶部绘制状态栏"""
    h, w = frame.shape[:2]
    cv2.rectangle(frame, (0, 0), (w, 90), (0, 0, 0), -1)
    cv2.rectangle(frame, (0, 0), (w, 90), (255, 255, 255), 1)

    if alarm_active:
        status = "FIRE DETECTED"
        color = COLOR_ALARM
        if (frame_no // 4) % 2 == 0:
            cv2.rectangle(frame, (0, 0), (w, 90), COLOR_ALARM, 4)
    else:
        status = "NO FIRE"
        color = COLOR_SAFE

    cv2.putText(frame, status, (20, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 1.6, color, 3)
    cv2.putText(frame, f"Frame:{frame_no}  Detections:{fire_count}  "
                       f"Counter:{counter}/{threshold}",
                (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    return frame


def process_video(video_path, output_video, output_log,
                  confidence=0.35, alarm_threshold=ALARM_FRAMES):
    name = Path(video_path).name
    print(f"\n{'='*55}")
    print(f"处理: {name}")
    print(f"{'='*55}")

    detector = FireDetector(confidence=confidence)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise IOError(f"无法打开视频文件（可能格式不支持或文件损坏）: {video_path}")

    fps    = cap.get(cv2.CAP_PROP_FPS) or 15
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total  = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"分辨率: {width}x{height}  FPS: {fps:.0f}  总帧数: {total}")

    Path(output_video).parent.mkdir(parents=True, exist_ok=True)
    Path(output_log).parent.mkdir(parents=True, exist_ok=True)
    out = cv2.VideoWriter(output_video,
                          cv2.VideoWriter_fourcc(*'mp4v'),
                          fps, (width, height))

    alarm_counter  = 0
    alarm_active   = False
    alarm_history  = []
    frame_no       = 0
    t0             = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame_no += 1
        timestamp = frame_no / fps

        detections = detector.detect(frame)

        # 告警逻辑：连续帧计数
        if detections:
            alarm_counter += 1
        else:
            alarm_counter = max(0, alarm_counter - 1)

        if alarm_counter >= alarm_threshold and not alarm_active:
            alarm_active = True
            alarm_history.append({
                'frame': frame_no, 'timestamp': f'{timestamp:.2f}',
                'detections': len(detections),
                'max_conf': f'{max(d["confidence"] for d in detections):.2f}'
            })
            print(f"  [FIRE] 告警! 帧 {frame_no} ({timestamp:.1f}s)  "
                  f"检测数:{len(detections)}  "
                  f"最高置信度:{alarm_history[-1]['max_conf']}")

        if alarm_counter == 0 and alarm_active:
            alarm_active = False
            print(f"  [OK]  告警解除 帧 {frame_no}")

        # 绘制
        frame = detector.draw(frame, detections)
        frame = draw_status_bar(frame, alarm_active, len(detections),
                                frame_no, alarm_counter, alarm_threshold)
        out.write(frame)

        if frame_no % 100 == 0:
            elapsed = time.time() - t0
            print(f"  进度 {frame_no}/{total} ({frame_no/total*100:.0f}%) "
                  f"  {frame_no/elapsed:.1f} FPS")

    cap.release()
    out.release()

    # 保存日志
    with open(output_log, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['frame', 'timestamp',
                                               'detections', 'max_conf'])
        writer.writeheader()
        writer.writerows(alarm_history)

    elapsed = time.time() - t0
    print(f"\n完成: {frame_no}帧 / {elapsed:.1f}s  告警次数:{len(alarm_history)}")
    print(f"  输出视频: {output_video}")
    print(f"  告警日志: {output_log}")
    return alarm_history


def main():
    parser = argparse.ArgumentParser(description='火灾检测系统')
    parser.add_argument('--video', type=str, help='单个视频路径')
    parser.add_argument('--batch', action='store_true',
                        help='批量处理 dataset/fire-detection/ 下所有视频')
    parser.add_argument('--confidence', type=float, default=0.35,
                        help='置信度阈值 (默认 0.35)')
    parser.add_argument('--alarm-threshold', type=int, default=ALARM_FRAMES,
                        help=f'连续帧告警阈值 (默认 {ALARM_FRAMES})')
    args = parser.parse_args()

    if not args.batch and not args.video:
        parser.error('请指定 --video 或 --batch')

    if args.video and not Path(args.video).exists():
        print(f"错误: 视频文件不存在: {args.video}")
        return 1

    videos = (list(Path('dataset/fire-detection').glob('*.avi'))
              if args.batch else [Path(args.video)])
    videos = [v for v in videos if not v.name.endswith(':Zone.Identifier')]

    if not videos:
        src = 'dataset/fire-detection/' if args.batch else args.video
        print(f"错误: 未找到可处理的视频文件: {src}")
        return 1

    success = 0
    for vid in videos:
        stem = vid.stem
        try:
            process_video(
                video_path=str(vid),
                output_video=f'output/videos/fire_{stem}_processed.mp4',
                output_log=f'output/logs/fire_{stem}_log.csv',
                confidence=args.confidence,
                alarm_threshold=args.alarm_threshold,
            )
            success += 1
        except (FileNotFoundError, IOError, RuntimeError) as e:
            print(f"\n处理失败 [{vid.name}]: {e}")
        except Exception as e:
            print(f"\n未预期的错误 [{vid.name}]: {e}")

    print(f"\n{'='*55}")
    print(f"处理完成: {success}/{len(videos)} 个视频成功")
    if success < len(videos):
        print(f"         {len(videos) - success} 个视频失败")
    print(f"{'='*55}")


if __name__ == '__main__':
    main()
