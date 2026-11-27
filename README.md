# Linux Server Health Monitor Bot

A lightweight Python daemon for monitoring Linux server health (CPU, RAM, disk usage, and critical `systemd` services) with real-time Telegram alerts and built-in alert cooldowns to prevent notification spam.

## Features
- **Resource Monitoring:** Tracks CPU, Memory, and Disk utilization using `psutil`.
- **Service Watchdog:** Checks `systemd` unit statuses (e.g., `ssh`, `docker`, `nginx`).
- **Alert Cooldown:** Prevents alert flooding during prolonged load spikes while immediately resetting once metrics recover.
- **Systemd Ready:** Includes a ready-to-use `.service` file for reliable background execution and auto-restart on boot.

## Quick Start

### 1. Clone the repository
```bash
git clone [https://github.com/YOUR_USERNAME/linux-server-health-bot.git](https://github.com/YOUR_USERNAME/linux-server-health-bot.git) /opt/linux-server-health-bot
cd /opt/linux-server-health-bot
```

### 2. Set up virtual environment and dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment variables
```bash
cp .env.example .env
nano .env
```
Fill in your `TELEGRAM_BOT_TOKEN` (from [@BotFather](https://t.me/BotFather)) and `TELEGRAM_CHAT_ID`.

### 4. Run as a systemd service
```bash
sudo cp server-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now server-monitor.service
```

Check service status and logs:
```bash
sudo systemctl status server-monitor.service
journalctl -u server-monitor.service -f
```