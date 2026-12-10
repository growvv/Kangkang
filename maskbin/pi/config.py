# ===== 树莓派配置 =====

# 云服务器后端地址（改成你服务器的 IP/域名）
SERVER_URL = "http://你的服务器IP:8000"

# HC-SR04 超声波引脚（BCM 编号）
TRIG_PIN = 23
ECHO_PIN = 24

# 测距传感器朝下（量桶内垃圾面到桶口距离）
# 有东西落下：距离明显变小（垃圾面升高）
DROP_DELTA = 3.0          # 距离减小 >= 3cm 判定有东西落下
LEVEL_INTERVAL = 20       # 每 20 秒上报一次容量测距

# YOLO 模型与识别
MODEL_PATH = "mask_model.pt"   # 训练好的 YOLOv8 口罩检测模型
CONF_THRESHOLD = 0.5           # 置信度阈值
