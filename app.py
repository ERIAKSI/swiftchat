import os
from datetime import datetime, timedelta
from markupsafe import escape

from flask import Flask, render_template, request
from flask_socketio import SocketIO, join_room, leave_room, emit

# --- App Setup ---
app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")

# Allow same-origin requests; set to "*" for quick tests, but same-origin is safer by default
socketio = SocketIO(app, cors_allowed_origins="*")  # For local demo or single-origin deploys

# --- Simple in-memory state ---
USERNAMES = {}           # sid -> username
LAST_MSG_AT = {}         # sid -> datetime for rate limit
ROOM_MEMBERS = {}        # room -> set of sids

# --- Config ---
MAX_NAME_LEN = 20
MAX_ROOM_LEN = 20
MAX_MSG_LEN = 500
MIN_MSG_INTERVAL = 0.5   # seconds

def now_ts():
    return datetime.now().strftime("%H:%M")

def clean_name(name: str, max_len: int):
    if not name:
        return None
    name = name.strip()
    if len(name) > max_len:
        name = name[:max_len]
    # Restrict characters for safety and clean UI
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_- "
    filtered = "".join(ch for ch in name if ch in allowed)
    return filtered or None

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("connect")
def on_connect():
    emit("system", {"type": "connected", "message": "Connected to server."})

@socketio.on("join")
def on_join(data):
    username = clean_name(data.get("username", ""), MAX_NAME_LEN)
    room = clean_name(data.get("room", "lobby"), MAX_ROOM_LEN) or "lobby"

    if not username:
        emit("system", {"type": "error", "message": "Invalid nickname."})
        return

    sid = request.sid
    USERNAMES[sid] = username

    join_room(room)
    ROOM_MEMBERS.setdefault(room, set()).add(sid)

    emit("system", {"type": "joined", "room": room, "username": username})
    emit("system", {
        "type": "notice",
        "message": f"{username} joined.",
        "timestamp": now_ts()
    }, to=room)

@socketio.on("send_message")
def on_message(data):
    sid = request.sid
    username = USERNAMES.get(sid, "Anon")
    room = clean_name(data.get("room", "lobby"), MAX_ROOM_LEN) or "lobby"
    msg = data.get("message", "")

    # Rate-limit
    last_at = LAST_MSG_AT.get(sid, datetime.min)
    if (datetime.now() - last_at).total_seconds() < MIN_MSG_INTERVAL:
        # Silently drop to keep UX smooth
        return
    LAST_MSG_AT[sid] = datetime.now()

    if not msg:
        return
    msg = msg.strip()
    if not msg:
        return
    if len(msg) > MAX_MSG_LEN:
        msg = msg[:MAX_MSG_LEN]

    # Escape to avoid XSS, and keep client side safe by using textContent
    safe = escape(msg)

    emit("chat_message", {
        "username": username,
        "message": str(safe),
        "timestamp": now_ts(),
        "room": room
    }, to=room)

@socketio.on("typing")
def on_typing(data):
    # Broadcast typing status to others in the same room
    sid = request.sid
    username = USERNAMES.get(sid, "Anon")
    room = clean_name(data.get("room", "lobby"), MAX_ROOM_LEN) or "lobby"
    is_typing = bool(data.get("is_typing", False))
    emit("typing", {"username": username, "is_typing": is_typing}, to=room, include_self=False)

@socketio.on("leave")
def on_leave(data):
    sid = request.sid
    username = USERNAMES.get(sid, "Anon")
    room = clean_name(data.get("room", "lobby"), MAX_ROOM_LEN) or "lobby"

    leave_room(room)
    if room in ROOM_MEMBERS and sid in ROOM_MEMBERS[room]:
        ROOM_MEMBERS[room].remove(sid)

    emit("system", {
        "type": "notice",
        "message": f"{username} left.",
        "timestamp": now_ts()
    }, to=room)

@socketio.on("disconnect")
def on_disconnect():
    sid = request.sid
    username = USERNAMES.pop(sid, "Anon")
    # Remove from any rooms we tracked
    for room, members in list(ROOM_MEMBERS.items()):
        if sid in members:
            members.remove(sid)
            emit("system", {
                "type": "notice",
                "message": f"{username} disconnected.",
                "timestamp": now_ts()
            }, to=room)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    # eventlet is installed via requirements for production-style websockets
    # This run method works locally and on many PaaS
    socketio.run(app, host="0.0.0.0", port=port, debug=True)
