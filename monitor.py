import os
import time
import socket
import subprocess
import logging
import psutil
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

CPU_THRESHOLD = float(os.getenv("CPU_THRESHOLD", 85.0))
RAM_THRESHOLD = float(os.getenv("RAM_THRESHOLD", 85.0))
DISK_THRESHOLD = float(os.getenv("DISK_THRESHOLD", 90.0))
DISK_PATH = os.getenv("DISK_PATH", "/")

CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", 60))
ALERT_COOLDOWN = int(os.getenv("ALERT_COOLDOWN", 1800))  # 30 minutes
SERVICES_TO_WATCH = [
    s.strip() for s in os.getenv("WATCH_SERVICES", "ssh,docker").split(",") if s.strip()
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

last_alert_times: dict[str, float] = {}
HOSTNAME = socket.gethostname()


def send_telegram_alert(message: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        logging.error("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set.")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        logging.info("Alert sent to Telegram.")
    except requests.RequestException as exc:
        logging.error(f"Failed to send Telegram message: {exc}")


def can_send_alert(alert_key: str) -> bool:
    now = time.time()
    last_time = last_alert_times.get(alert_key, 0)
    if now - last_time >= ALERT_COOLDOWN:
        last_alert_times[alert_key] = now
        return True
    return False


def clear_alert(alert_key: str) -> None:
    if alert_key in last_alert_times:
        del last_alert_times[alert_key]


def is_service_active(service_name: str) -> bool:
    result = subprocess.run(
        ["systemctl", "is-active", "--quiet", service_name],
        check=False,
    )
    return result.returncode == 0


def check_system() -> None:
    alerts = []

    # 1. CPU Check
    cpu_usage = psutil.cpu_percent(interval=1)
    if cpu_usage >= CPU_THRESHOLD:
        if can_send_alert("cpu"):
            alerts.append(f"🔥 <b>High CPU Usage:</b> {cpu_usage:.1f}% (threshold: {CPU_THRESHOLD}%)")
    else:
        clear_alert("cpu")

    # 2. RAM Check
    ram_usage = psutil.virtual_memory().percent
    if ram_usage >= RAM_THRESHOLD:
        if can_send_alert("ram"):
            alerts.append(f"🧠 <b>High RAM Usage:</b> {ram_usage:.1f}% (threshold: {RAM_THRESHOLD}%)")
    else:
        clear_alert("ram")

    # 3. Disk Check
    disk_usage = psutil.disk_usage(DISK_PATH).percent
    if disk_usage >= DISK_THRESHOLD:
        if can_send_alert("disk"):
            alerts.append(f"💾 <b>Low Disk Space ({DISK_PATH}):</b> {disk_usage:.1f}% used")
    else:
        clear_alert("disk")

    # 4. Systemd Services Check
    for service in SERVICES_TO_WATCH:
        key = f"service_{service}"
        if not is_service_active(service):
            if can_send_alert(key):
                alerts.append(f"🚨 <b>Service Down:</b> <code>{service}</code> is not active!")
        else:
            clear_alert(key)

    if alerts:
        header = f"⚠️ <b>Server Alert — {HOSTNAME}</b>\n\n"
        send_telegram_alert(header + "\n".join(alerts))


def main() -> None:
    logging.info(f"Starting server health monitor on {HOSTNAME}...")
    send_telegram_alert(f"✅ <b>Monitor Started</b> on <code>{HOSTNAME}</code>")

    while True:
        try:
            check_system()
        except Exception as exc:
            logging.exception(f"Unexpected error during check: {exc}")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()