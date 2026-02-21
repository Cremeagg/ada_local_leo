# Quick Start / Stop — ADA Local Leo (Linux Mint)

These scripts are intended to make day-to-day usage **one command**:

- Start: `./quick_start.sh [gui|api|both]`
- Stop:  `./quick_stop.sh [--hard]`

## What “GUI” vs “API” means (simple)

- **GUI** starts the desktop app window (the same one you ran with `python3 main.py`).
- **API** starts a small local server at `http://127.0.0.1:8000` so you can build a phone/remote UI later.
  - Health check: `curl http://127.0.0.1:8000/health` (should return `{"ok": true}`)

## First-time setup reminders

1) Create venv and install base deps:
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

2) Install API deps (only needed if you use `api` or `both`):
```bash
python3 -m pip install -r requirements.refactor.txt
```

3) Install and pull an Ollama model (recommended default from upstream README):
```bash
ollama pull qwen3:1.7b
```

## Where logs and PID files go
The scripts store background process info here:
- `./.run/ada_gui.log`, `./.run/ada_gui.pid`
- `./.run/ada_api.log`, `./.run/ada_api.pid`
- `./.run/ollama_serve.log`, `./.run/ollama_serve.pid` (only if the script had to start `ollama serve`)

## If you installed Ollama as a systemd service
The start script will try `sudo systemctl start ollama` if it can't connect to `http://127.0.0.1:11434`.
The stop script **does not** stop the system service by default (so other apps aren’t disrupted). Use:
```bash
./quick_stop.sh --hard
```
to also attempt `sudo systemctl stop ollama`.
