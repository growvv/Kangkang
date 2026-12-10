"""用 YOLOv8 识别图片里是否有口罩。"""
from ultralytics import YOLO
import config

_model = None


def get_model():
    global _model
    if _model is None:
        _model = YOLO(config.MODEL_PATH)  # 加载训练好的模型
    return _model


def detect_mask(image_path):
    """返回 (is_mask, 最高置信度)。"""
    model = get_model()
    results = model(image_path, verbose=False)
    best = 0.0
    for r in results:
        for box in r.boxes:
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            name = model.names.get(cls, str(cls))
            if name == "mask" and conf > best:
                best = conf
    return best >= config.CONF_THRESHOLD, best
