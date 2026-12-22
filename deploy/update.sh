#!/usr/bin/env bash
# Pull the latest code and restart. Run as root:  sudo bash /opt/darts/app/deploy/update.sh
set -euo pipefail

as_darts() { sudo -u darts --preserve-env=DJANGO_DEBUG,DJANGO_SECRET_KEY,DJANGO_ALLOWED_HOSTS,DJANGO_CSRF_TRUSTED_ORIGINS,DJANGO_DB_PATH "$@"; }
set -a; . /etc/darts/darts.env; set +a

as_darts git -C /opt/darts/app pull --ff-only
[ -x /opt/darts/venv/bin/python ] || as_darts python3 -m venv /opt/darts/venv
as_darts /opt/darts/venv/bin/pip install -q -r /opt/darts/app/requirements.txt
cd /opt/darts/app
as_darts /opt/darts/venv/bin/python manage.py migrate --noinput
as_darts /opt/darts/venv/bin/python manage.py collectstatic --noinput -v 0
systemctl restart darts
echo "Updated to $(git -C /opt/darts/app log -1 --format='%h %s')"
