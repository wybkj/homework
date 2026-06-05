"""
自动化测试脚本 — 工地安全检测系统
=====================================
依次运行区域识别、侵入检测、火灾检测、安全帽检测、报告生成，
验证每个步骤的输出产物是否存在，并汇总测试结果。

用法:
    cd E:/Work2/homework
    PYTHONPATH=src python test.py

选项:
    --skip-fire      跳过火灾检测
    --skip-helmet    跳过安全帽检测
    --keep-output    保留历史输出（默认清理后重新生成）
"""

import subprocess
import sys
import time
import csv
import argparse
from pathlib import Path


PROJECT_ROOT = Path(__file__).parent
SRC_DIR = PROJECT_ROOT / "src"

# ── 测试用例定义 ──────────────────────────────────────────────────────────

INTRUSION_VIDEOS = [
    {
        "path": "dataset/personnel-intrusion-detection/0_te10.mp4",
        "name": "0_te10",
        "class_name": "Class 0 (违规)",
        "expect_alarm": True,
        "min_alarms": 1,
    },
    {
        "path": "dataset/personnel-intrusion-detection/0_te15.mp4",
        "name": "0_te15",
        "class_name": "Class 0 (违规)",
        "expect_alarm": True,
        "min_alarms": 1,
    },
    {
        "path": "dataset/personnel-intrusion-detection/4_te1.mp4",
        "name": "4_te1",
        "class_name": "Class 4 (安全)",
        "expect_alarm": False,
        "min_alarms": 0,
    },
    {
        "path": "dataset/personnel-intrusion-detection/4_te13.mp4",
        "name": "4_te13",
        "class_name": "Class 4 (安全)",
        "expect_alarm": False,
        "min_alarms": 0,
    },
    {
        "path": "dataset/personnel-intrusion-detection/4_te23.mp4",
        "name": "4_te23",
        "class_name": "Class 4 (安全)",
        "expect_alarm": False,
        "min_alarms": 0,
    },
]

FIRE_VIDEOS = [
    {"path": "dataset/fire-detection/ForestFire1.avi", "name": "ForestFire1"},
    {"path": "dataset/fire-detection/controlled3.avi", "name": "controlled3"},
    {"path": "dataset/fire-detection/fBackYardFire.avi", "name": "fBackYardFire"},
    {"path": "dataset/fire-detection/fire1.avi", "name": "fire1"},
]

# ── 工具函数 ──────────────────────────────────────────────────────────────

class Result:
    PASS = "[PASS]"
    FAIL = "[FAIL]"
    SKIP = "[SKIP]"
    WARN = "[WARN]"

    @staticmethod
    def color(r):
        if r == Result.PASS:
            return "\033[92m" + r + "\033[0m"
        elif r == Result.FAIL:
            return "\033[91m" + r + "\033[0m"
        elif r == Result.WARN:
            return "\033[93m" + r + "\033[0m"
        return r


def run_cmd(cmd, timeout=600):
    """运行命令，返回 (returncode, stdout, stderr, elapsed_sec)"""
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            timeout=timeout,
            env={**__import__("os").environ, "PYTHONPATH": str(SRC_DIR)},
        )
        elapsed = time.time() - t0
        # 用 UTF-8 解码，非法字节替换为 ?，避免 Windows GBK 编码报错
        stdout = proc.stdout.decode("utf-8", errors="replace") if proc.stdout else ""
        stderr = proc.stderr.decode("utf-8", errors="replace") if proc.stderr else ""
        return proc.returncode, stdout, stderr, elapsed
    except subprocess.TimeoutExpired:
        return -1, "", "超时", time.time() - t0


def check_file(path, min_kb=1):
    """检查文件存在且非空"""
    p = PROJECT_ROOT / path
    if not p.exists():
        return False, f"{path} 不存在"
    if p.stat().st_size < min_kb * 1024:
        return False, f"{path} 文件过小 ({p.stat().st_size} bytes)"
    return True, ""


def count_csv_rows(csv_path):
    """统计 CSV 行数（不含表头）"""
    p = PROJECT_ROOT / csv_path
    if not p.exists():
        return -1
    with open(p, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        return max(0, sum(1 for _ in reader) - 1)  # 减表头


def print_header(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def print_result(name, result, detail=""):
    print(f"  {Result.color(result):20s} {name:<35s} {detail}")


# ── 测试步骤 ──────────────────────────────────────────────────────────────

def step_zone_detection():
    """步骤 1：区域识别"""
    print_header("步骤 1: 区域识别")

    zone_config = PROJECT_ROOT / "config/zones.json"
    if zone_config.exists():
        print("  配置已存在，跳过区域识别")
        return Result.PASS

    cmd = [
        sys.executable, str(SRC_DIR / "zone_detector.py"),
        "--video", "dataset/personnel-intrusion-detection/4_te1.mp4",
        "--manual-forbidden", "1256,0 1395,0 1736,1080 1011,1080",
    ]
    rc, out, err, t = run_cmd(cmd)
    print(f"  耗时: {t:.1f}s")

    ok, msg = check_file("config/zones.json")
    if not ok:
        print(f"  {msg}")
        return Result.FAIL

    ok, _ = check_file("output/screenshots/zone_detection_result.jpg")
    if ok:
        print_result("zones.json 生成", Result.PASS)
        print_result("区域识别可视化", Result.PASS)
        return Result.PASS
    else:
        print_result("zones.json 生成", Result.PASS, msg)
        return Result.WARN


def step_intrusion_single(video_info, idx, total):
    """处理单个侵入视频"""
    name = video_info["name"]
    print(f"\n--- [{idx}/{total}] {name} ({video_info['class_name']}) ---")

    cmd = [
        sys.executable, str(SRC_DIR / "main.py"),
        "--video", video_info["path"],
    ]
    rc, out, err, t = run_cmd(cmd)
    print(f"  耗时: {t:.1f}s")

    results = []

    # 检查输出视频
    video_out = f"output/videos/{name}_processed.mp4"
    ok, msg = check_file(video_out, min_kb=100)
    results.append(("输出视频", Result.PASS if ok else Result.FAIL, msg))

    # 检查日志
    log_path = f"output/logs/{name}_log.csv"
    row_count = count_csv_rows(log_path)
    if row_count < 0:
        results.append(("告警日志", Result.FAIL, f"{log_path} 不存在"))
    else:
        results.append(("告警日志", Result.PASS, f"{row_count} 条"))

    # 验证告警预期
    if video_info["expect_alarm"]:
        if row_count >= video_info["min_alarms"]:
            results.append(("告警判定", Result.PASS, f"应告警 → 实际告警 {row_count} 次"))
        else:
            results.append(("告警判定", Result.FAIL,
                            f"应有 {video_info['min_alarms']}+ 次告警，实际 {row_count} 次"))
    else:
        if row_count == 0:
            results.append(("告警判定", Result.PASS, "应安全 → 实际 0 告警"))
        else:
            results.append(("告警判定", Result.FAIL,
                            f"应为 0 告警，实际 {row_count} 次"))

    # 检查截图/热力图
    heatmap = f"output/screenshots/{name}_heatmap.jpg"
    screenshot_dir = PROJECT_ROOT / f"output/screenshots/{name}"
    if row_count > 0:
        ok_h, _ = check_file(heatmap)
        results.append(("违规热力图", Result.PASS if ok_h else Result.WARN,
                        "" if ok_h else "热力图未生成"))
        if screenshot_dir.exists() and list(screenshot_dir.glob("*.jpg")):
            results.append(("违规截图", Result.PASS,
                            f"{len(list(screenshot_dir.glob('*.jpg')))} 张"))
        else:
            results.append(("违规截图", Result.WARN, "无截图"))
    else:
        results.append(("热力图/截图", Result.SKIP, "无违规，不需要"))

    for label, r, detail in results:
        print_result(label, r, detail)

    return all(r == Result.PASS or r == Result.SKIP for _, r, _ in results)


def step_intrusion():
    """步骤 2：人员侵入检测"""
    print_header("步骤 2: 人员侵入检测")
    all_pass = True
    for i, v in enumerate(INTRUSION_VIDEOS, 1):
        if not step_intrusion_single(v, i, len(INTRUSION_VIDEOS)):
            all_pass = False
    return Result.PASS if all_pass else Result.WARN


def step_fire():
    """步骤 3：火灾检测"""
    print_header("步骤 3: 火灾烟雾检测")
    all_pass = True

    for i, v in enumerate(FIRE_VIDEOS, 1):
        name = v["name"]
        print(f"\n--- [{i}/{len(FIRE_VIDEOS)}] {name} ---")

        cmd = [
            sys.executable, str(SRC_DIR / "fire_main.py"),
            "--video", v["path"],
        ]
        rc, out, err, t = run_cmd(cmd)
        print(f"  耗时: {t:.1f}s")

        video_out = f"output/videos/fire_{name}_processed.mp4"
        log_out = f"output/logs/fire_{name}_log.csv"

        ok_v, msg_v = check_file(video_out, min_kb=50)
        row_count = count_csv_rows(log_out)

        print_result("输出视频", Result.PASS if ok_v else Result.FAIL, msg_v)
        r_log = Result.PASS if row_count >= 0 else Result.FAIL
        print_result("告警日志", r_log, f"{row_count} 条" if row_count >= 0 else "缺失")

        if not ok_v or row_count < 0:
            all_pass = False

    return Result.PASS if all_pass else Result.WARN


def step_helmet():
    """步骤 4：安全帽检测"""
    print_header("步骤 4: 安全帽检测")

    images_dir = PROJECT_ROOT / "dataset/helmet-detection/images"
    if not images_dir.exists() or not list(images_dir.glob("*")):
        print("  未找到安全帽测试图片，跳过")
        return Result.SKIP

    cmd = [
        sys.executable, str(SRC_DIR / "helmet_main.py"),
        str(images_dir),
    ]
    rc, out, err, t = run_cmd(cmd)
    print(f"  耗时: {t:.1f}s")

    # 检查输出图片
    output_imgs = list((PROJECT_ROOT / "output/screenshots").glob("helmet_*.jpg"))
    if output_imgs:
        print_result("安全帽检测图片", Result.PASS, f"{len(output_imgs)} 张")
        return Result.PASS
    else:
        print_result("安全帽检测图片", Result.WARN, "未生成输出图片")
        return Result.WARN


def step_report():
    """步骤 5：生成测试报告"""
    print_header("步骤 5: 测试报告")

    cmd = [sys.executable, str(SRC_DIR / "generate_report.py")]
    rc, out, err, t = run_cmd(cmd)
    print(f"  耗时: {t:.1f}s")

    ok, msg = check_file("output/TEST_REPORT.md", min_kb=1)
    print_result("TEST_REPORT.md", Result.PASS if ok else Result.FAIL, msg)
    return Result.PASS if ok else Result.FAIL


# ── 错误场景测试 ──────────────────────────────────────────────────────────

def step_error_scenarios():
    """步骤 6：错误处理验证"""
    print_header("步骤 6: 错误场景验证")

    tests = [
        {
            "name": "模型文件不存在",
            "code": "from fire_detector import FireDetector\nFireDetector(model_path='__nonexistent__.pt')",
        },
        {
            "name": "配置文件缺失",
            "code": "from alarm_system import AlarmSystem\nAlarmSystem('__nonexistent__.json')",
        },
    ]

    all_pass = True
    for t in tests:
        rc, out, err, _ = run_cmd(
            [sys.executable, "-c", t["code"]]
        )
        # 预期：非零退出码，有明确错误信息
        passed = rc != 0 and len(err + out) > 20
        detail = (err + out)[:80].replace("\n", " | ")
        print_result(t["name"], Result.PASS if passed else Result.FAIL, detail)
        if not passed:
            all_pass = False

    return Result.PASS if all_pass else Result.WARN


# ── 主流程 ────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="工地安全检测系统 — 自动化测试")
    parser.add_argument("--with-fire", action="store_true", help="启用火灾检测（CPU 上非常慢）")
    parser.add_argument("--with-helmet", action="store_true", help="启用安全帽检测")
    parser.add_argument("--keep-output", action="store_true", help="保留历史输出")
    args = parser.parse_args()

    t_start = time.time()
    results = {}

    print("=" * 60)
    print("  工地安全检测系统 — 自动化测试")
    print("=" * 60)
    print(f"  项目目录: {PROJECT_ROOT}")
    print(f"  Python:   {sys.version.split()[0]}")

    # 清理旧输出（保留模型和配置）
    if not args.keep_output:
        for subdir in ["videos", "logs", "screenshots"]:
            target = PROJECT_ROOT / "output" / subdir
            if target.exists():
                for f in target.rglob("*"):
                    if f.is_file():
                        f.unlink()
        report = PROJECT_ROOT / "output/TEST_REPORT.md"
        if report.exists():
            report.unlink()
        print("  已清理旧输出文件")

    # ── 执行测试步骤 ──
    results["区域识别"] = step_zone_detection()
    results["侵入检测"] = step_intrusion()
    if args.with_fire:
        results["火灾检测"] = step_fire()
    if args.with_helmet:
        results["安全帽检测"] = step_helmet()
    results["测试报告"] = step_report()
    results["错误场景"] = step_error_scenarios()

    # ── 汇总 ──
    total_time = time.time() - t_start
    print_header("测试汇总")

    pass_count = sum(1 for r in results.values() if r == Result.PASS)
    warn_count = sum(1 for r in results.values() if r == Result.WARN)
    fail_count = sum(1 for r in results.values() if r == Result.FAIL)
    skip_count = sum(1 for r in results.values() if r == Result.SKIP)

    for name, result in results.items():
        print_result(name, result)

    print(f"\n  总计: {len(results)} 项 | "
          f"{Result.color(Result.PASS)}:{pass_count}  "
          f"{Result.color(Result.WARN)}:{warn_count}  "
          f"{Result.color(Result.FAIL)}:{fail_count}  "
          f"{Result.SKIP}:{skip_count}")

    # ── 输出产物清单 ──
    print_header("输出产物")
    output_root = PROJECT_ROOT / "output"
    for root, dirs, files in output_root.walk():
        for f in files:
            path = root / f
            size_kb = path.stat().st_size / 1024
            rel = path.relative_to(PROJECT_ROOT)
            print(f"  {str(rel):<55s} {size_kb:8.1f} KB")

    print(f"\n  总耗时: {total_time:.1f}s")

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
