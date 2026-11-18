#!/bin/bash
# Skyline ERP - one-shot installer for a Debian/Ubuntu VM (Google Cloud e2-micro).
# Usage:  sudo bash install.sh <duckdns-subdomain> <duckdns-token>
#   example: sudo bash install.sh skylineerp 12345678-aaaa-bbbb-cccc-1234567890ab
# Result: https://<subdomain>.duckdns.org  (free HTTPS via Caddy / Let's Encrypt)
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run with sudo"; exit 1; }
SUB="${1:-}"; TOKEN="${2:-}"
[ -n "$SUB" ] && [ -n "$TOKEN" ] || { echo "Usage: sudo bash install.sh <duckdns-subdomain> <duckdns-token>"; exit 1; }
SRC="$(cd "$(dirname "$0")/.." && pwd)"
DOMAIN="$SUB.duckdns.org"

echo "[1/7] Packages..."
apt-get update -y
apt-get install -y python3 curl gpg debian-keyring debian-archive-keyring apt-transport-https unzip
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -y && apt-get install -y caddy
fi

echo "[2/7] Small swap file (e2-micro has only 1 GB RAM)..."
if ! swapon --show | grep -q swapfile; then
  fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "[3/7] App files -> /opt/skyline (data folder is never overwritten)..."
id skyline >/dev/null 2>&1 || useradd --system --home /opt/skyline --shell /usr/sbin/nologin skyline
mkdir -p /opt/skyline/QMS_Project
rsync -a --exclude data --exclude backups "$SRC/QMS_Project/" /opt/skyline/QMS_Project/ 2>/dev/null || { cp -rn "$SRC/QMS_Project/." /opt/skyline/QMS_Project/; cp -f "$SRC/QMS_Project/server.py" "$SRC/QMS_Project/backup_daily.py" /opt/skyline/QMS_Project/; cp -rf "$SRC/QMS_Project/web/." /opt/skyline/QMS_Project/web/; }
chown -R skyline:skyline /opt/skyline

echo "[4/7] App service (auto-start, auto-restart)..."
cat > /etc/systemd/system/skyline.service <<UNIT
[Unit]
Description=Skyline ERP
After=network.target
[Service]
User=skyline
WorkingDirectory=/opt/skyline/QMS_Project
ExecStart=/usr/bin/python3 server.py --proxy --nobrowser
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now skyline

echo "[5/7] HTTPS reverse proxy (Caddy)..."
cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
    encode gzip
    reverse_proxy 127.0.0.1:8765 {
        header_up X-Real-IP {remote_host}
    }
}
CADDY

echo "[6/7] DuckDNS (keeps the name pointing to this VM even if the IP changes)..."
cat > /usr/local/bin/duckdns-update.sh <<DUCK
#!/bin/bash
curl -s "https://www.duckdns.org/update?domains=$SUB&token=$TOKEN&ip=" -o /var/log/duckdns.log
DUCK
chmod 700 /usr/local/bin/duckdns-update.sh
/usr/local/bin/duckdns-update.sh; echo "DuckDNS replied: $(cat /var/log/duckdns.log)"
echo '*/5 * * * * root /usr/local/bin/duckdns-update.sh' > /etc/cron.d/duckdns
systemctl restart caddy

echo "[7/7] Daily backup at 23:30 (keeps last 14 in /opt/skyline/QMS_Project/backups)..."
echo '30 23 * * * skyline cd /opt/skyline/QMS_Project && /usr/bin/python3 backup_daily.py >> /var/log/skyline_backup.log 2>&1' > /etc/cron.d/skyline-backup
touch /var/log/skyline_backup.log && chown skyline /var/log/skyline_backup.log

echo
echo "DONE.  Open  https://$DOMAIN  (first HTTPS certificate can take a minute)."
echo "First open: sign-up page. Setup key is in QMS_Project/setup_key.txt (one time)."
echo "Check status:  systemctl status skyline caddy"
