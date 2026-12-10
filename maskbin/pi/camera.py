"""拍一张照片，返回文件路径。兼容新老树莓派系统。"""
import os
import subprocess

CAPTURE_PATH = "/tmp/maskbin_capture.jpg"

_COMMANDS = [
    ["libcamera-still", "-o", CAPTURE_PATH, "-t", "1", "--nopreview"],  # Bookworm 新系统
    ["raspistill", "-o", CAPTURE_PATH, "-t", "1"],                      # 旧系统
]


def capture(path=CAPTURE_PATH):
    for cmd in _COMMANDS:
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=10)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return path
        except Exception:
            continue
    print("[camera] 拍照失败：未找到可用的相机命令")
    return None
