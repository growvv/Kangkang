import os
from dotenv import load_dotenv

load_dotenv()  # 读取同目录 .env（不存在则忽略）

DB_PATH = os.getenv("DB_PATH", "maskbin.db")

# 容量阈值（百分比）
FULL_THRESHOLD = float(os.getenv("FULL_THRESHOLD", "90"))
HYSTERESIS = float(os.getenv("HYSTERESIS", "10"))

# 超声波标定：传感器到垃圾表面的距离
DIST_EMPTY = float(os.getenv("DIST_EMPTY", "50"))  # 空桶距离
DIST_FULL = float(os.getenv("DIST_FULL", "10"))    # 满桶距离

# 演示按钮：每投一个口罩，垃圾面升高约 2cm（容量约 +5%）
PER_MASK_CM = 2.0

# QQ 邮箱 SMTP
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.qq.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
MAIL_TO = os.getenv("MAIL_TO", "")
