# Darts

A darts scorer and leaderboard for playing x01 (301/501/701) with colleagues.

- **Scorer:** tap the dartboard where each dart lands, or type a visit total. Busts and double-outs are handled, checkouts are suggested, and undo works.
- **Invite-only accounts:** an admin creates single-use invite links; there is no public sign-up.
- **Shared history:** finished matches are saved for everyone, with members or one-off guests as players.
- **Stats:** leaderboard, 3-dart averages, 180s, best checkouts and head-to-head records.

Built with Django and SQLite.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py create_invite --admin   # open the printed link to create your account
.venv\Scripts\python manage.py runserver
```

Run the tests with `.venv\Scripts\python manage.py test`.

## Inviting people

Log in as an admin, open **Invites**, create a link and send it. Each link works once and expires after 7 days. Members, matches and invites can also be managed under `/admin/`.

## Deploying

The site runs on an Ubuntu server under gunicorn, behind a Cloudflare Tunnel:

- `deploy/setup.sh`: first-time setup (system user, virtualenv, secrets in `/etc/darts/darts.env`, systemd service).
- `deploy/update.sh`: pull the latest code, migrate, collect static files and restart.

Settings come from environment variables: `DJANGO_DEBUG`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` and `DJANGO_DB_PATH`.
