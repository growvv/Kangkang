# 康康 · 智能口罩回收垃圾桶（计数 + 容量监控 + 邮件通知）

在原 README 的基础上新增：**记录投入口罩数量**、**超声波判断容量快满**、**快满时用 QQ 邮箱发通知**，并提供网页实时查看。

## 架构

```
树莓派4（采集端）
  ├─ 相机 + YOLOv8n  → 识别是不是口罩 → 计数
  ├─ HC-SR04 超声波（朝下测垃圾面） → 测容量 + 检测“有东西落下”
  └─ POST 上报 → 云服务器

云服务器（后端 FastAPI + SQLite）
  ├─ 存数据（events 表）
  ├─ 容量 >= 阈值 → QQ 邮箱发通知（去重，清空后才重新触发）
  └─ 托管网页仪表盘（实时查看数量/容量/趋势）
```

## 目录

```
maskbin/
├── server/          # 云服务器后端
│   ├── main.py      # FastAPI 接口 + 容量判断
│   ├── config.py    # 配置（读 .env）
│   ├── database.py  # SQLite
│   ├── notifier.py  # QQ 邮箱通知
│   ├── static/index.html   # 网页仪表盘（单文件）
│   └── .env.example # 配置模板
└── pi/              # 树莓派采集端
    ├── main.py      # 主循环
    ├── detector.py  # YOLOv8 识别口罩
    ├── ultrasonic.py# HC-SR04 测距
    ├── camera.py    # 拍照
    ├── train.py     # 训练口罩模型（PC 上跑）
    └── mask.yaml    # 训练数据配置
```

---

## 一、云服务器部署（后端 + 网页）

1. 装依赖（需 Python 3.10+）：
   ```bash
   cd maskbin/server
   pip install -r requirements.txt
   ```

2. 配置：
   ```bash
   cp .env.example .env
   # 编辑 .env，重点填：
   #   SMTP_USER  = 你的QQ号@qq.com
   #   SMTP_PASS  = QQ邮箱的SMTP授权码（不是登录密码！）
   #   MAIL_TO    = 收通知的邮箱
   ```

   > QQ 邮箱授权码获取：登录 QQ 邮箱 → 设置 → 账户 → 开启「SMTP 服务」→ 生成授权码。

3. 启动：
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

4. 打开 `http://服务器IP:8000` 就能看到仪表盘。

5. 生产环境建议用 `nohup` 或 `systemd`/`supervisor` 常驻，端口 8000 记得在云服务器安全组放行。

### 接口说明

| 接口 | 说明 |
|---|---|
| `POST /api/report` | 上报，body: `{"kind":"mask"\|"other"\|"level", "distance_cm": 30.5}` |
| `GET /api/summary` | 汇总：累计/今日口罩数、容量%、快满状态 |
| `GET /api/history?limit=500` | 历史事件（画图用） |
| `POST /api/clear` | 清运完成后重置提醒状态 |

---

## 二、树莓派部署（采集端）

1. 装系统依赖 + Python 包：
   ```bash
   sudo apt update
   sudo apt install -y python3-pip libgl1 libglib2.0-0   # ultralytics 依赖
   pip install -r pi/requirements.txt
   ```

2. 训练口罩模型（在 PC 上，有 GPU 最好）：
   ```bash
   # 准备数据集为 YOLO 格式，见 pi/mask.yaml
   python pi/train.py
   # 把 runs/detect/train/weights/best.pt 复制到树莓派并改名 mask_model.pt
   ```
   > 你仓库里的 `code/Raspberry/Classify/mask.zip` 和 `code/Arduino/test/picture/kouzhao.jpg` 是现成的口罩样本，可以用 labelImg/labelme 标注后转成 YOLO 格式。

3. 改配置 `pi/config.py`：
   ```python
   SERVER_URL = "http://你的服务器IP:8000"   # 改成真实地址
   TRIG_PIN / ECHO_PIN                      # 改成实际接线
   DIST_EMPTY / DIST_FULL                   # 见下方标定
   ```

4. 接线：HC-SR04 的 Trig/Echo 接对应 GPIO（BCM 编号），注意 5V 供电用分压或使用支持 3.3V 的模块。

5. 运行：
   ```bash
   python pi/main.py
   ```

---

## 三、超声波标定（重要）

超声波要**朝下装**，测「传感器到桶内垃圾面」的距离：

- `DIST_EMPTY`（空桶）：空桶时读到的大概距离，比如 50cm
- `DIST_FULL`（满桶）：满桶时读到的距离，比如 10cm

把这两个值同时填到 `server/.env` 和前端画图用的常量里（`static/index.html` 中 `capPctFromDist` 的 EMPTY/FULL）。距离越近 = 越满 = 百分比越高。

> 原 README 里的超声波是「手靠近→开盖」用的，那个朝外；**容量检测需要一个朝下的传感器**，二者用途不同。

---

## 四、完整流程

1. 有人丢口罩 → 垃圾面升高 → 超声波距离变小（≥3cm）→ 树莓派拍照
2. YOLO 识别 → 是口罩则上报 `kind=mask`，否则 `other`
3. 服务器计数入库，同时用测距算出容量百分比
4. 容量 ≥ 90% → 自动发 QQ 邮件「垃圾桶快满，请清运」，且只发一次
5. 清运后点网页「已清运，重置提醒」或调 `POST /api/clear`，下次再满重新提醒

---

## 五、与原 2020 代码的关系

- 原 `classify_process.py` 用百度云 EasyDL 识别，本方案换成 **YOLOv8 本地识别**（离线、免费、不依赖已过期的 token）。
- 原 `email_notify.js` 里「垃圾体积 86%」是写死的，本方案改为**由真实测距实时算出**。
- 原 `data2cloud.py` 直连别人的 MySQL，本方案用**自己的 SQLite**。
- 原 `code/Site` 是重型的「新零售」Vue 模板且连 mock，本方案用**单文件轻量仪表盘**替代。
