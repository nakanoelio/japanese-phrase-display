# Japanese Phrase Display (Local HTTP Server)

A minimal, plain-HTTP Flask web server that displays random Japanese words and phrases on a high-contrast black-and-white page. Built specifically to run smoothly on legacy browsers such as Safari on an **iPad 2** (no HTTPS, no ES6 JavaScript, and no modern CSS layout features required).

## Features

- **Simple high-contrast display:** Pure black background (`#000000`) with white text (`#ffffff`) showing:
  1. Japanese (kanji / standard written form)
  2. Hiragana / katakana reading
  3. Romaji reading
  4. Portuguese translation
  5. Optional usage note (hidden automatically when blank)
- **Auto-advance timer:** Displays each entry for **5 minutes** (`300` seconds) with a labeled countdown (`Next in M:SS`) and a thin white progress bar before switching to a random different entry.
- **Navigation controls:** Touch-friendly **Previous** and **Next** buttons. **Previous** steps back through history; **Next** steps forward if you went back, or selects a new random entry at the end of history.
- **Live phrase reloading:** Edit and save `phrases.txt` at any time—changes are picked up automatically without restarting the server.
- **Legacy browser compatibility:**
  - Plain HTTP only (no TLS/HTTPS required)
  - Classic CSS (`display: table` / `table-cell`)
  - Pure ES5 JavaScript (`XMLHttpRequest`) to avoid white flashes on updates
  - `<noscript>` meta-refresh and `/prev` / `/next` link fallbacks if JavaScript is disabled
  - `Cache-Control: no-store` headers to prevent stale responses on older iOS Safari
  - `apple-mobile-web-app-capable` meta tags for fullscreen **Add to Home Screen** mode on iPad 2

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the server

```bash
python app.py
```

The terminal prints both the local PC URL (`http://127.0.0.1:5000/`) and your LAN URL (for example, `http://192.168.x.x:5000/`).

Open the LAN URL in Safari on your iPad 2 (or any other device on the same local network).

> **Windows Firewall tip:** If other devices on your network cannot reach the page, allow incoming TCP port `5000` (or `python.exe`) on your **Private** network in Windows Defender Firewall.

## Editing `phrases.txt`

Add one entry per line in UTF-8 encoding, separated by `|` (pipe):

```text
Japanese | Katakana / Hiragana | Romaji | Portuguese | Usage note (optional)
```

- Blank lines and lines starting with `#` are ignored.
- UTF-8 with or without BOM is supported (safe to edit in Windows Notepad).
- The 5th field (`Usage note`) is optional.

Example:

```text
こちら、温めていただけますか。 | こちら、あたためていただけますか。 | Kochira, atatamete itadakemasu ka? | Pode esquentar isto, por favor? | Pedido comum em lojas de conveniência ao comprar bentō ou comida pronta.
```

## Configuration

Settings can be adjusted directly at the top of `app.py`:

| Constant | Default | Description |
| --- | --- | --- |
| `PHRASES_FILE` | `phrases.txt` | Path to the phrases file |
| `DISPLAY_SECONDS` | `300` | Display duration per phrase in seconds (5 minutes) |
| `MAX_HISTORY` | `500` | Maximum number of history entries kept in memory |
| `HOST` | `0.0.0.0` | Network interface to bind to |
| `PORT` | `5000` | HTTP port |

## Project Structure

```text
.
├── app.py               # Flask HTTP server and phrase rotation logic
├── phrases.txt          # UTF-8 list of Japanese/Portuguese phrases
├── requirements.txt     # Python dependencies (Flask)
├── templates/
│   └── index.html       # Legacy-friendly HTML/CSS/ES5 frontend
├── .gitignore
└── README.md
```

## Note on Server Type

This project uses Flask's built-in development server, which is intended strictly for trusted **local network** use. Do not expose it directly to the public internet.
