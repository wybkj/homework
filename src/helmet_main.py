"""
安全帽佩戴检测入口 - Helmet Detection Main
支持单张图片、批量目录、视频文件推理
"""

import argparse
import sys
import os
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).parent))
from helmet_detector import HelmetDetector

IMG_EXTS   = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
VIDEO_EXTS = {'.mp4', '.avi', '.mov', '.mkv', '.flv'}


def process_image(detector, img_path, output_dir):
    img = cv2.imread(str(img_path))
    if img is None:
        print(f"[WARN] 无法读取: {img_path}")
        return None

    detections = detector.detect(img)
    summary    = detector.summarize(detections)
    vis        = detector.draw(img, detections)

    out_path = output_dir / f"helmet_{img_path.stem}.jpg"
    cv2.imwrite(str(out_path), vis)

    status = "SAFE" if summary['safe'] else "VIOLATION"
    print(f"  [{status}] {img_path.name}: "
          f"检测到 {summary['total']} 人, "
          f"合规 {summary['compliant']}, "
          f"违规 {summary['violations']}")
    print(f"           → 结果图: {out_path}")
    return summary


def process_video(detector, video_path, output_dir):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"[ERROR] 无法打开视频: {video_path}")
        return

    fps    = cap.get(cv2.CAP_PROP_FPS)
    total  = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[INFO] 视频信息: {width}x{height}, {fps:.1f}fps, {total}帧, {total/fps:.1f}s")

    out_path = output_dir / f"helmet_{video_path.stem}.mp4"
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    writer = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))

    frame_idx   = 0
    stats_total = stats_compliant = stats_violation = 0
    violation_frames = 0

    print(f"[INFO] 开始处理视频...")
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        detections = detector.detect(frame)
        summary    = detector.summarize(detections)
        vis        = detector.draw(frame, detections)

        # 左下角帧号
        cv2.putText(vis, f"Frame {frame_idx+1}/{total}", (8, height - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        writer.write(vis)

        stats_total     += summary['total']
        stats_compliant += summary['compliant']
        stats_violation += summary['violations']
        if not summary['safe']:
            violation_frames += 1

        frame_idx += 1
        if frame_idx % 100 == 0:
            print(f"  进度: {frame_idx}/{total} 帧 ({frame_idx/total*100:.0f}%)")

    cap.release()
    writer.release()

    avg_total     = stats_total     / total if total else 0
    avg_compliant = stats_compliant / total if total else 0
    avg_violation = stats_violation / total if total else 0

    print("-" * 50)
    print(f"[完成] 视频已保存: {out_path}")
    print(f"  总帧数: {total}")
    print(f"  违规帧数: {violation_frames} ({violation_frames/total*100:.1f}%)")
    print(f"  每帧平均检测人数: {avg_total:.1f}")
    print(f"  每帧平均合规: {avg_compliant:.1f}")
    print(f"  每帧平均违规: {avg_violation:.1f}")


def main():
    parser = argparse.ArgumentParser(description='安全帽佩戴检测')
    parser.add_argument('input',  help='图片路径、视频路径或包含图片的目录')
    parser.add_argument('--model',     default='models/helmet_best.pt',
                        help='模型路径 (default: models/helmet_best.pt)')
    parser.add_argument('--threshold', type=float, default=0.45,
                        help='置信度阈值 (default: 0.45)')
    parser.add_argument('--output',    default='output/videos',
                        help='视频输出目录 (default: output/videos)；图片输出到 output/screenshots')
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    os.chdir(project_root)

    model_path = Path(args.model)
    if not model_path.exists():
        print(f"[ERROR] 模型文件不存在: {model_path}")
        sys.exit(1)

    detector = HelmetDetector(str(model_path), confidence=args.threshold)
    print(f"[INFO] 模型已加载: {model_path}")
    print(f"[INFO] 置信度阈值: {args.threshold}")
    print("-" * 50)

    input_path = Path(args.input)

    if input_path.is_file():
        suffix = input_path.suffix.lower()
        if suffix in VIDEO_EXTS:
            video_out = Path(args.output)
            video_out.mkdir(parents=True, exist_ok=True)
            process_video(detector, input_path, video_out)
        elif suffix in IMG_EXTS:
            img_out = Path('output/screenshots')
            img_out.mkdir(parents=True, exist_ok=True)
            process_image(detector, input_path, img_out)
        else:
            print(f"[ERROR] 不支持的文件格式: {suffix}")
            sys.exit(1)

    elif input_path.is_dir():
        images = sorted(p for p in input_path.iterdir() if p.suffix.lower() in IMG_EXTS)
        if not images:
            print(f"[ERROR] 目录中没有找到图片: {input_path}")
            sys.exit(1)
        img_out = Path('output/screenshots')
        img_out.mkdir(parents=True, exist_ok=True)
        print(f"[INFO] 找到 {len(images)} 张图片")
        total = {'total': 0, 'compliant': 0, 'violations': 0}
        for img_path in images:
            s = process_image(detector, img_path, img_out)
            if s:
                for k in total:
                    total[k] += s[k]
        print("-" * 50)
        print(f"[汇总] 共处理 {len(images)} 张图片")
        print(f"       检测到人员: {total['total']} 人")
        print(f"       合规: {total['compliant']} 人  违规: {total['violations']} 人")
        if total['total'] > 0:
            print(f"       违规率: {total['violations']/total['total']*100:.1f}%")

    else:
        print(f"[ERROR] 路径不存在: {input_path}")
        sys.exit(1)


if __name__ == '__main__':
    main()
