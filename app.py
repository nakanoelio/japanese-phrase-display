import os
import random
import socket
import threading
import time
from flask import Flask, jsonify, redirect, render_template, url_for

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PHRASES_FILE = os.path.join(APP_DIR, "phrases.txt")
DISPLAY_SECONDS = 300  # 5 minutes
MAX_HISTORY = 500
HOST = "0.0.0.0"
PORT = 5000

app = Flask(__name__)

_lock = threading.Lock()
_phrases = []
_phrases_mtime = None
_history = []
_history_pos = -1
_last_change = 0.0
_version = 0


def _load_phrases_locked():
    """Reload phrases.txt if it has been created, updated, or removed."""
    global _phrases, _phrases_mtime, _history, _history_pos, _last_change, _version

    try:
        mtime = os.path.getmtime(PHRASES_FILE)
    except OSError:
        _phrases = []
        _phrases_mtime = None
        _history = []
        _history_pos = -1
        return

    if mtime == _phrases_mtime:
        return

    loaded = []
    # utf-8-sig handles standard UTF-8 as well as files saved with a BOM in Notepad
    with open(PHRASES_FILE, "r", encoding="utf-8-sig") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split("|")]
            if len(parts) < 4:
                continue
            jp, kana, romaji, pt = parts[0], parts[1], parts[2], parts[3]
            # Join any remaining segments into the optional usage note
            note = " | ".join(parts[4:]).strip() if len(parts) >= 5 else ""
            if jp or kana or romaji or pt:
                loaded.append({
                    "jp": jp,
                    "kana": kana,
                    "romaji": romaji,
                    "pt": pt,
                    "note": note,
                })

    _phrases = loaded
    _phrases_mtime = mtime

    # Keep history valid if the file shrank
    if _phrases:
        _history = [idx for idx in _history if 0 <= idx < len(_phrases)]
        if not _history:
            _history = [_pick_random_index_locked(None)]
            _history_pos = 0
            _last_change = time.time()
            _version += 1
        elif _history_pos >= len(_history):
            _history_pos = len(_history) - 1
    else:
        _history = []
        _history_pos = -1


def _pick_random_index_locked(exclude_idx):
    count = len(_phrases)
    if count <= 1:
        return 0
    choices = [i for i in range(count) if i != exclude_idx]
    return random.choice(choices)


def _advance_locked():
    """Move forward in history if we stepped back; otherwise pick a new random phrase."""
    global _history, _history_pos, _last_change, _version

    if not _phrases:
        return

    if _history_pos < len(_history) - 1:
        _history_pos += 1
    else:
        current_idx = _history[_history_pos] if _history_pos >= 0 else None
        next_idx = _pick_random_index_locked(current_idx)
        _history.append(next_idx)
        if len(_history) > MAX_HISTORY:
            trim = len(_history) - MAX_HISTORY
            _history = _history[trim:]
            _history_pos = len(_history) - 1
        else:
            _history_pos = len(_history) - 1

    _last_change = time.time()
    _version += 1


def _go_prev_locked():
    """Go back to the previous phrase in history if available."""
    global _history_pos, _last_change, _version

    if not _phrases:
        return

    if _history_pos > 0:
        _history_pos -= 1
        _last_change = time.time()
        _version += 1


def _get_state(action=None):
    global _history_pos, _last_change, _version
    with _lock:
        _load_phrases_locked()

        if not _phrases:
            return {
                "jp": "No phrases found",
                "kana": "phrases.txt",
                "romaji": "",
                "pt": "Adicione frases no formato: Japonês | Hiragana/Katakana | Romaji | Português | Nota (opcional)",
                "note": "",
                "can_prev": False,
                "remaining_seconds": DISPLAY_SECONDS,
                "display_seconds": DISPLAY_SECONDS,
                "version": _version,
            }

        now = time.time()

        if action == "next":
            _advance_locked()
        elif action == "prev":
            _go_prev_locked()
        else:
            if _history_pos < 0 or _history_pos >= len(_history):
                _history.append(_pick_random_index_locked(None))
                _history_pos = len(_history) - 1
                _last_change = now
                _version += 1
            elif (now - _last_change) >= DISPLAY_SECONDS:
                _advance_locked()

        elapsed = max(0.0, time.time() - _last_change)
        remaining = max(1, int(DISPLAY_SECONDS - elapsed))
        phrase = _phrases[_history[_history_pos]]

        return {
            "jp": phrase["jp"],
            "kana": phrase["kana"],
            "romaji": phrase["romaji"],
            "pt": phrase["pt"],
            "note": phrase["note"],
            "can_prev": _history_pos > 0,
            "remaining_seconds": remaining,
            "display_seconds": DISPLAY_SECONDS,
            "version": _version,
        }


@app.after_request
def disable_cache(response):
    # Prevent old iOS Safari from serving stale cached pages or JSON
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/")
def index():
    state = _get_state()
    return render_template("index.html", **state)


@app.route("/next")
def next_page():
    _get_state(action="next")
    return redirect(url_for("index"))


@app.route("/prev")
def prev_page():
    _get_state(action="prev")
    return redirect(url_for("index"))


@app.route("/api/current")
def api_current():
    return jsonify(_get_state())


@app.route("/api/next")
def api_next():
    return jsonify(_get_state(action="next"))


@app.route("/api/prev")
def api_prev():
    return jsonify(_get_state(action="prev"))


def _get_local_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


if __name__ == "__main__":
    local_ip = _get_local_ip()
    print("=" * 50)
    print("Japanese Phrase Display Server (HTTP only)")
    print("Phrases file : {}".format(PHRASES_FILE))
    print("Interval     : {} seconds".format(DISPLAY_SECONDS))
    print("This PC      : http://127.0.0.1:{}/".format(PORT))
    print("Local network: http://{}:{}/".format(local_ip, PORT))
    print("=" * 50)
    app.run(host=HOST, port=PORT, debug=False, threaded=True)
