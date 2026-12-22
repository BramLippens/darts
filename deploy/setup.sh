#!/usr/bin/env bash
# One-time server setup on Ubuntu. Run as root:  sudo bash setup.sh
set -euo pipefail

REPO=https://github.com/BramLippens/darts.git
HOST=${DARTS_HOST:-darts.bramlippens.dev}

apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get install -yq python3 python3-venv git sqlite3

id darts >/dev/null 2>&1 || useradd --system --home /opt/darts --shell /usr/sbin/nologin darts
mkdir -p /opt/darts/data /etc/darts
[ -d /opt/darts/app/.git ] || git clone "$REPO" /opt/darts/app
chown -R darts:darts /opt/darts

if [ ! -f /etc/darts/darts.env ]; then
  KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')
  cat > /etc/darts/darts.env <<EOF
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=$KEY
DJANGO_ALLOWED_HOSTS=$HOST
DJANGO_CSRF_TRUSTED_ORIGINS=https://$HOST
DJANGO_DB_PATH=/opt/darts/data/db.sqlite3
EOF
  chown root:darts /etc/darts/darts.env
  chmod 640 /etc/darts/darts.env
fi

install -m 644 /opt/darts/app/deploy/darts.service /etc/systemd/system/darts.service
systemctl daemon-reload
bash /opt/darts/app/deploy/update.sh
systemctl enable darts
echo "Darts is running on 127.0.0.1:8000"
