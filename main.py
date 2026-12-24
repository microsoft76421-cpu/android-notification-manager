from flask import Flask, request, jsonify, render_template_string
from datetime import datetime
import os

app = Flask(__name__)

notifications = []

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
        .message { margin-top: 8px; }
        .time { color: #94a3b8; font-size: 12px; }
    </style>
</head>
<body>
    <h1>Android Notification Manager</h1>
    <p>WhatsApp notification dashboard</p>
    <div id="messages">Waiting for notifications...</div>

    <script>
        async function loadMessages() {
            const response = await fetch('/api/notifications');
            const data = await response.json();
            const area = document.getElementById('messages');

            if (!data.length) {
                area.innerHTML = 'No notifications received yet.';
                return;
            }

            area.innerHTML = data.slice().reverse().map(item => `
                <div class="card">
                    <div class="sender">${item.sender}</div>
                    <div class="message">${item.message}</div>
                    <div class="time">${item.time}</div>
                </div>
            `).join('');
        }

        loadMessages();
        setInterval(loadMessages, 3000);
    </script>
</body>
</html>
"""

@app.route("/")
def dashboard():
    return render_template_string(HTML)

@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    return jsonify(notifications)

@app.route("/api/notifications", methods=["POST"])
def receive_notification():
    data = request.get_json(silent=True) or {}

    if data.get("app") != "com.whatsapp":
        return jsonify({"error": "WhatsApp notifications only"}), 400

    notification = {
        "sender": str(data.get("sender", "Unknown"))[:200],
        "message": str(data.get("message", ""))[:2000],
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    notifications.append(notification)

    return jsonify({"status": "received"}), 201

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
