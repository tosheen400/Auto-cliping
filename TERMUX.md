# Hosting Auto-Clipping in Termux

You can run the entire stack on an Android phone with [Termux](https://termux.dev). The only real catch is **transcription**: the local Whisper model (`faster-whisper`) does not install cleanly on ARM/Android. The easiest path is to use the **OpenAI Whisper API** for transcription on Termux. Everything else (FastAPI, Celery, Redis, ffmpeg, Next.js) runs natively.

> **Hardware reality check:** you need at least 4 GB RAM and a few GB free storage. Clipping a 1-hour video on a phone takes minutes, not seconds. Keep the device plugged in and use [`termux-wake-lock`](https://wiki.termux.com/wiki/Termux-wake-lock) so Android doesn't kill the workers.

---

## 1. Install Termux (the right one)

Install from **F-Droid** or **GitHub Releases**, not the Play Store — the Play Store version is outdated and won't work.

- F-Droid: https://f-droid.org/packages/com.termux/
- GitHub: https://github.com/termux/termux-app/releases

Then in Termux:

```bash
pkg update && pkg upgrade -y
termux-setup-storage          # grant storage permission when prompted
```

## 2. Install system packages

```bash
pkg install -y \
  git python nodejs-lts redis ffmpeg \
  build-essential clang libjpeg-turbo \
  termux-api openssh
```

## 3. Clone the repo

```bash
cd ~
git clone https://github.com/tosheen400/Auto-cliping.git
cd Auto-cliping
```

## 4. Configure for Termux

```bash
cp .env.example .env
nano .env
```

Set these values:

```env
# Use the OpenAI API for transcription (local Whisper won't compile on Termux)
TRANSCRIPTION_PROVIDER=openai
OPENAI_API_KEY=sk-...your-key...

# Local paths (no Docker)
REDIS_URL=redis://127.0.0.1:6379/0
STORAGE_DIR=/data/data/com.termux/files/home/Auto-cliping/storage

# Frontend talks to backend on the same device
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Create the storage dir:

```bash
mkdir -p storage/{uploads,clips,jobs}
```

## 5. Backend — Python deps

The default `requirements.txt` includes `faster-whisper`, which needs `ctranslate2` and won't build on Android. Use a Termux-specific requirements file:

```bash
cat > backend/requirements.termux.txt <<'EOF'
fastapi==0.115.0
uvicorn[standard]==0.30.6
python-multipart==0.0.9
pydantic==2.9.2
pydantic-settings==2.5.2
celery[redis]==5.4.0
redis==5.0.8
openai==1.51.0
ffmpeg-python==0.2.0
numpy==1.26.4
aiofiles==24.1.0
python-dotenv==1.0.1
EOF
```

Install:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip wheel
pip install -r requirements.termux.txt
cd ..
```

> If `numpy` fails to build, run `MATHLIB="m" pip install numpy==1.26.4` and retry.

## 6. Frontend — Node deps

```bash
cd frontend
npm install
cd ..
```

## 7. Start the four processes

You need **four** things running: Redis, FastAPI, the Celery worker, and Next.js. The cleanest way is one Termux session per process — long-press to add tabs, or use `tmux`.

```bash
pkg install -y tmux
tmux new -s auto
```

Inside tmux, split into 4 panes (`Ctrl-b "` to split horizontally, `Ctrl-b %` to split vertically) and run:

**Pane 1 — Redis**
```bash
redis-server --daemonize no --bind 127.0.0.1 --port 6379
```

**Pane 2 — FastAPI**
```bash
cd ~/Auto-cliping/backend
source .venv/bin/activate
set -a; source ../.env; set +a
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Pane 3 — Celery worker**
```bash
cd ~/Auto-cliping/backend
source .venv/bin/activate
set -a; source ../.env; set +a
celery -A app.workers.celery_app worker --loglevel=info --concurrency=1
```

> `--concurrency=1` on a phone — clipping is CPU-heavy.

**Pane 4 — Next.js**
```bash
cd ~/Auto-cliping/frontend
set -a; source ../.env; set +a
npm run dev -- -H 0.0.0.0 -p 3000
```

Detach with `Ctrl-b d`. Reattach later with `tmux attach -t auto`.

## 8. Keep it alive

```bash
termux-wake-lock
```

Without this, Android may pause your workers when the screen is off.

## 9. Open the app

- **On the phone:** http://localhost:3000
- **From another device on the same Wi-Fi:** find your phone's IP with `ifconfig | grep inet`, then visit `http://<phone-ip>:3000`. You'll also need to update `NEXT_PUBLIC_API_URL` in `.env` to `http://<phone-ip>:8000` and restart the frontend.

## 10. Optional — auto-start on boot

Use [termux-services](https://wiki.termux.com/wiki/Termux-services):

```bash
pkg install -y termux-services
sv-enable redis
```

For the FastAPI / Celery / Next.js processes, write small service scripts under `~/.termux/boot/` (requires the [Termux:Boot](https://f-droid.org/packages/com.termux.boot/) addon).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip install faster-whisper` fails | Expected on ARM. Use the OpenAI provider as shown above. |
| `numpy` build fails | `MATHLIB="m" pip install numpy==1.26.4` |
| ffmpeg "Permission denied" writing files | Make sure `STORAGE_DIR` is inside `~` (Termux home), not `/sdcard`. |
| Celery says "could not connect to redis" | Pane 1 must be running; check `redis-cli ping` returns `PONG`. |
| LAN device can't reach the app | Ensure both devices are on the same Wi-Fi and your router doesn't block client-to-client traffic. Some carrier routers do. |
| Phone overheats / kills jobs | Lower `CLIP_TARGET_COUNT`, keep `--concurrency=1`, plug in power, and enable wake lock. |

## What you trade off vs. the Docker setup

- **No local Whisper.** You must use the OpenAI API (or transcribe elsewhere and POST the transcript — not implemented yet).
- **One worker, slower clipping.** Phones are not GPUs.
- **Manual process supervision.** No `docker-compose up` magic; you babysit four processes.

If you outgrow Termux, the same `.env` works on a small Linux VPS — just `docker-compose up --build` there instead.
