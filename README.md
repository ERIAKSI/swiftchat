# SwiftChat — Flask + Socket.IO

A clean, minimal real-time chat app built with Flask and Socket.IO.

## Features
- Join any room by name (default: `lobby`)
- Nickname-based chat (no sign-in)
- Real-time messaging with timestamps
- Typing indicator
- Basic rate-limiting & XSS safety
- Single-file server, simple static front-end

## Local Setup
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate

pip install -r requirements.txt
python app.py
# open http://localhost:5000
```

If you get a WebSocket error on some hosts, ensure port `5000` is open or set `PORT` env:
```bash
set PORT=8080  # Windows
export PORT=8080  # macOS/Linux
python app.py
```

## Deploy
- **Render / Railway / Fly.io**: use `python app.py` as the start command.
- **Heroku**-style: included `Procfile` and `runtime.txt`. Set config var `SECRET_KEY`.
- Allow WebSockets on your platform.

## Security Notes
- `SECRET_KEY` defaults to a dev value; set a strong one in production.
- CORS is currently permissive (`"*"`). For production, restrict to your domain in `SocketIO(..., cors_allowed_origins="https://yourdomain")`.
- This app stores no data. Add a database if you want message history.

## Customization
- Edit `static/styles.css` for theme/colors.
- Extend events in `app.py` to add private rooms, file attachments, or auth.
