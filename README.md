# Pi Dashboard

A small web app that keeps an inventory of every Raspberry Pi on your network
(model, IP, OS, apps, storage) and lets you run a fixed set of maintenance
actions on them over SSH: check status, update packages, reboot, shut down,
restart a systemd service or a Docker container.

Stack: FastAPI + SQLite backend, React (Vite) frontend, one Docker image.

## Run it (on a Pi, with Docker)

```bash
cp .env.example .env        # then edit PIDASH_PASSWORD
docker compose up -d --build
```

Open `http://<pi-ip>:8000` and log in with that password. Data lives in `./data`
(back up `./data/pidash.db`). The login is the only protection, so keep the
dashboard on your LAN and don't expose it to the internet.

## Run it for development

```bash
# backend
cd backend && python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
PIDASH_PASSWORD=dev uvicorn app.main:app --reload
pytest

# frontend (separate terminal, proxies /api to :8000)
cd frontend && npm install && npm run dev
```

## Enabling remote actions on a Pi

The dashboard connects with the system `ssh` client using one key file per Pi.
It never runs free-form commands, only the whitelist in `backend/app/actions.py`.

1. On the dashboard host, create a key and put it in the keys folder:
   ```bash
   mkdir -p data/keys
   ssh-keygen -t ed25519 -N "" -f data/keys/pi4-media
   chmod 600 data/keys/pi4-media
   ```
2. On the Pi, create a dedicated user and authorize the public key:
   ```bash
   sudo adduser --disabled-password --gecos "" pidash
   sudo -u pidash mkdir -p /home/pidash/.ssh
   echo "<contents of pi4-media.pub>" | sudo -u pidash tee -a /home/pidash/.ssh/authorized_keys
   sudo chmod 700 /home/pidash/.ssh && sudo chmod 600 /home/pidash/.ssh/authorized_keys
   ```
3. On the Pi, allow only the needed commands without a password
   (`sudo visudo -f /etc/sudoers.d/pidash`):
   ```
   pidash ALL=(root) NOPASSWD: /usr/bin/apt-get update, /usr/bin/apt-get -y upgrade, \
       /usr/sbin/reboot, /usr/sbin/shutdown -h now, /usr/bin/systemctl restart *
   ```
   `apt-get update && apt-get -y upgrade` runs as two sudo calls, so both are listed.
   For Docker restarts, add the user to the `docker` group: `sudo usermod -aG docker pidash`.
   `systemctl restart *` lets that user restart any service; narrow it to specific
   services if you prefer.
4. In the dashboard, edit the Pi and set the IP, SSH user (`pidash`), port, and key file
   name (`pi4-media`). Press **Check status** to test the connection.

The first connection to a Pi trusts its host key and stores it in `data/known_hosts`.

## Configuration

| Variable | Purpose |
|---|---|
| `PIDASH_PASSWORD` | Required. Admin password. |
| `PIDASH_SECRET` | Optional. Signs session cookies (defaults to the password). |
| `PIDASH_DATA_DIR` | Data folder (`/data` in Docker). |
| `PIDASH_SSH_COMMAND_TIMEOUT` | Seconds before a remote command is stopped (default 1800). |
