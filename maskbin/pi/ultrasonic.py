"""HC-SR04 超声波测距（用 gpiozero）。"""
from gpiozero import DistanceSensor
import config

_sensor = None


def get_sensor():
    global _sensor
    if _sensor is None:
        # DistanceSensor: distance 单位是米，max_distance 给大一点避免报错
        _sensor = DistanceSensor(echo=config.ECHO_PIN, trigger=config.TRIG_PIN, max_distance=2.0)
    return _sensor


def read_distance_cm():
    """返回距离(cm)，读取失败返回 None。"""
    try:
        return round(get_sensor().distance * 100, 1)
    except Exception as e:
        print("[ultrasonic] 读取失败:", e)
        return None
