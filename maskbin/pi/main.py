"""主循环：
1. 超声波持续测距，定期上报容量
2. 检测到距离明显变小（有东西落下）→ 拍照 → YOLO 识别是不是口罩 → 上报
"""
import time

import requests
import config
from ultrasonic import read_distance_cm
from detector import detect_mask
from camera import capture


def post(kind, distance_cm=None):
    try:
        requests.post(
            f"{config.SERVER_URL}/api/report",
            json={"kind": kind, "distance_cm": distance_cm},
            timeout=5,
        )
    except Exception as e:
        print(f"[main] 上报失败({kind}):", e)


def loop():
    prev_distance = None
    last_level_time = 0.0

    while True:
        d = read_distance_cm()
        now = time.time()

        # 1) 周期性上报容量
        if now - last_level_time >= config.LEVEL_INTERVAL:
            post("level", d)
            last_level_time = now

        # 2) 有东西落下 → 拍照识别
        if d is not None and prev_distance is not None:
            drop = prev_distance - d
            if drop >= config.DROP_DELTA:
                time.sleep(1.0)          # 等物体落稳
                settled = read_distance_cm()
                img = capture()
                if img:
                    is_mask, conf = detect_mask(img)
                    print(f"[main] 识别: mask={is_mask}, conf={conf:.2f}")
                    post("mask" if is_mask else "other", settled)
                prev_distance = settled  # 更新基准，避免同一物体重复触发

        if d is not None:
            prev_distance = d
        time.sleep(0.5)


if __name__ == "__main__":
    loop()
