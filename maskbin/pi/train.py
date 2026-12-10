"""在 PC（有 GPU 最好）上训练口罩检测模型，产出 mask_model.pt。

数据集需整理成 YOLO 格式，配合 mask.yaml：
  dataset/
    images/train/*.jpg
    images/val/*.jpg
    labels/train/*.txt   (每张图对应一个 txt，格式: class x_center y_center w h，归一化)
    labels/val/*.txt
"""
from ultralytics import YOLO

model = YOLO("yolov8n.pt")                 # 预训练权重（自动下载）
model.train(data="mask.yaml", epochs=80, imgsz=640, batch=16)

# 训练完成后，把 runs/detect/train/weights/best.pt 复制为 mask_model.pt 放到树莓派
