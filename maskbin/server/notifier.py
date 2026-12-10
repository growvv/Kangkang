import smtplib
from email.mime.text import MIMEText
from email.header import Header
import config


def send_full_alert(total_masks, capacity_percent, distance_cm):
    """快满时通过 QQ 邮箱发通知。未配置邮箱则跳过。"""
    if not (config.SMTP_USER and config.SMTP_PASS and config.MAIL_TO):
        print("[notify] 未配置邮箱，跳过发送（请在 .env 里填 SMTP_USER/SMTP_PASS/MAIL_TO）")
        return False

    subject = "『康康』垃圾桶快满了，请及时清运"
    html = f"""
    <h2 style="color:#d32f2f;">⚠ 垃圾桶快满警告</h2>
    <ul>
      <li>当前容量：<b>{capacity_percent:.0f}%</b></li>
      <li>累计回收口罩：<b>{total_masks}</b> 个</li>
      <li>距桶口：<b>{distance_cm:.1f}</b> cm</li>
      <li>请及时清运并清空垃圾桶。</li>
    </ul>
    """
    msg = MIMEText(html, "html", "utf-8")
    msg["Subject"] = Header(subject, "utf-8")
    msg["From"] = config.SMTP_USER
    msg["To"] = config.MAIL_TO

    try:
        # timeout=10 防止外网 SMTP 不通时无限卡住
        server = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=10)
        server.login(config.SMTP_USER, config.SMTP_PASS)
        server.sendmail(config.SMTP_USER, [config.MAIL_TO], msg.as_string())
        server.quit()
        print("[notify] 邮件已发送")
        return True
    except Exception as e:
        print("[notify] 发送失败:", e)
        return False
