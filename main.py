from flask import Flask, request, jsonify, render_template_string, Response
from datetime import datetime
from functools import wraps
import os
import hmac

app = Flask(__name__)

notifications = []

DASHBOARD_USER = os.environ.get("DASHBOARD_USER", "")
DASHBOARD_PASSWORD = os.environ.get("DASHBOARD_PASSWORD", "")
API_KEY = os.environ.get("API_KEY", "")


def dashboard_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not DASHBOARD_USER or not DASHBOARD_PASSWORD:
            return "Dashboard credentials are not configured.", 503

        auth = request.authorization

        if (
            not auth
            or not hmac.compare_digest(auth.username or "", DASHBOARD_USER)
            or not hmac.compare_digest(auth.password or "", DASHBOARD_PASSWORD)
        ):
            return Response(
                "Login required",
                401,
                {"WWW-Authenticate": 'Basic realm="Notification Dashboard"'}
            )

        return f(*args, **kwargs)
    return decorated


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Android Notification Manager</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #101827;
            color: white;
            padding: 25px;
        }
        h1 { color: #38bdf8; }
        .card {
            background: #1e293b;
            padding: 15px;
            margin: 12px 0;
            border-radius: 10px;
        }
        .sender { color: #38bdf8; font-weight: bold; }
        .message { margin-top: 8px; white-space: pre-wrap; }
        .time { color: #94a3b8; font-size: 12px; }
    </style>
</head>
<body>
    <h1>Android Notification Manager</h1>
    <p>WhatsApp notification dashboard</p>
    <div id="messages">Waiting for notifications...</div>

    <script>
        async function loadMessages() {
            try {
                const response = await fetch('/api/notifications');

                if (!response.ok) {
                    throw new Error('Could not load notifications');
                }

                const data = await response.json();
                const area = document.getElementById('messages');
                area.replaceChildren();

                if (!data.length) {
                    area.textContent = 'No notifications received yet.';
                    return;
                }

                data.slice().reverse().forEach(item => {
                    const card = document.createElement('div');
                    card.className = 'card';

                    const sender = document.createElement('div');
                    sender.className = 'sender';
                    sender.textContent = item.sender;

                    const message = document.createElement('div');
                    message.className = 'message';
                    message.textContent = item.message;

                    const time = document.createElement('div');
                    time.className = 'time';
                    time.textContent = item.time;

                    card.append(sender, message, time);
                    area.appendChild(card);
                });
            } catch (error) {
                document.getElementById('messages').textContent =
                    'Unable to load notifications.';
            }
        }

        loadMessages();
        setInterval(loadMessages, 3000);
    </script>
</body>
</html>
"""


@app.route("/")
@dashboard_auth
def dashboard():
    return render_template_string(HTML)


@app.route("/api/notifications", methods=["GET"])
@dashboard_auth
def get_notifications():
    return jsonify(notifications)


@app.route("/api/notifications", methods=["POST"])
def receive_notification():
    if not API_KEY:
        return jsonify({"error": "API key is not configured"}), 503

    supplied_key = request.headers.get("X-API-Key", "")

    if not hmac.compare_digest(supplied_key, API_KEY):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    if data.get("app") != "com.whatsapp":
        return jsonify({"error": "WhatsApp notifications only"}), 400

    notification = {
        "sender": str(data.get("sender", "Unknown"))[:200],
        "message": str(data.get("message", ""))[:2000],
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    notifications.append(notification)

    if len(notifications) > 500:
        del notifications[:-500]

    return jsonify({"status": "received"}), 201


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
