import time
import sqlite3
import threading
import cv2
from pyzbar.pyzbar import decode
from flask import Flask, render_template_string, Response, jsonify
from gpiozero import Motor
from mfrc522 import SimpleMFRC522

# ==========================================
# 1. HARDWARE INITIALIZATION
# ==========================================
motor_left = Motor(forward=17, backward=27, pwm=True)
motor_right = Motor(forward=22, backward=23, pwm=True)
rfid_reader = SimpleMFRC522()

camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

app = Flask(__name__)

DB_PATH = "inventory.db"
mode = "IDLE"
latest_frame = None
frame_lock = threading.Lock()
last_logged = {}

# ==========================================
# 2. SQLITE DATABASE
# ==========================================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''CREATE TABLE IF NOT EXISTS scans (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        code TEXT NOT NULL,
                        scan_type TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )''')
    conn.commit()
    conn.close()

def log_scan(code_str, scan_type):
    global last_logged
    now = time.time()

    # 5-second debounce window to prevent duplicate scan entries
    if code_str in last_logged and (now - last_logged[code_str]) < 5.0:
        return
    last_logged[code_str] = now

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT INTO scans (code, scan_type) VALUES (?, ?)",
            (str(code_str), scan_type)
        )
        conn.commit()
        conn.close()
        print(f"[LOGGED] {scan_type}: {code_str}")
    except Exception as e:
        print(f"[DB ERROR] {e}")

# ==========================================
# 3. BACKGROUND WORKER (VISION, RFID, MOTORS)
# ==========================================
def scanner_and_patrol_worker():
    global mode, latest_frame
    patrol_step_timer = time.time()
    driving_phase = True

    while True:
        # A. Optical Barcode / QR Decoding
        success, frame = camera.read()
        if success:
            decoded_objs = decode(frame)
            for obj in decoded_objs:
                barcode_data = obj.data.decode("utf-8")
                log_scan(barcode_data, "BARCODE/QR")

                (x, y, w, h) = obj.rect
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    barcode_data,
                    (x, max(y - 10, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    2
                )

            with frame_lock:
                latest_frame = frame.copy()

        # B. RFID Polling (Non-blocking SPI read)
        try:
            rfid_id, _ = rfid_reader.read_no_block()
            if rfid_id:
                log_scan(str(rfid_id), "RFID")
        except Exception:
            pass

        # C. Autonomous Step-and-Scan Patrol Rhythm (1.2s Drive / 0.8s Pause)
        if mode == "AUTO":
            elapsed = time.time() - patrol_step_timer
            if driving_phase and elapsed < 1.2:
                motor_left.forward(0.5)
                motor_right.forward(0.5)
            elif driving_phase and elapsed >= 1.2:
                motor_left.stop()
                motor_right.stop()
                driving_phase = False
                patrol_step_timer = time.time()
            elif not driving_phase and elapsed >= 0.8:
                driving_phase = True
                patrol_step_timer = time.time()

        time.sleep(0.05)

# ==========================================
# 4. FLASK DASHBOARD & REAL-TIME STREAM
# ==========================================
def generate_frames():
    while True:
        with frame_lock:
            if latest_frame is None:
                continue
            ret, buffer = cv2.imencode(".jpg", latest_frame)
            if not ret:
                continue
            frame_bytes = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )
        time.sleep(0.05)

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AIS-01 Live Dashboard</title>
    <style>
        body { font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; text-align: center; margin: 0; padding: 20px; }
        .container { max-width: 820px; margin: 0 auto; }
        .status-badge { display: inline-block; padding: 6px 14px; border-radius: 999px; background: #1e293b; font-weight: 600; margin-bottom: 16px; }
        .btn { padding: 12px 24px; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 15px; font-weight: 600; margin: 8px; }
        .btn-green { background: #10b981; }
        .btn-red { background: #ef4444; }
        img { width: 100%; max-width: 640px; border: 2px solid #334155; border-radius: 10px; background: #020617; }
        table { width: 100%; border-collapse: collapse; margin-top: 24px; background: #1e293b; border-radius: 8px; overflow: hidden; }
        th, td { padding: 10px 14px; border-bottom: 1px solid #334155; text-align: left; font-size: 14px; }
        th { background: #020617; color: #94a3b8; text-transform: uppercase; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>AIS-01 Autonomous Inventory Scanner</h1>
        <div class="status-badge">Mode: <span id="mode-text">{{ mode }}</span></div>

        <div>
            <img src="{{ url_for('video_feed') }}" alt="Live Camera Feed">
        </div>

        <div style="margin-top: 16px;">
            <button class="btn btn-green" onclick="sendCmd('auto')">Start Patrol</button>
            <button class="btn btn-red" onclick="sendCmd('stop')">Stop Bot</button>
        </div>

        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Code</th>
                    <th>Type</th>
                    <th>Timestamp</th>
                </tr>
            </thead>
            <tbody id="scan-rows"></tbody>
        </table>
    </div>

    <script>
        async function sendCmd(action) {
            const res = await fetch(`/cmd/${action}`);
            const data = await res.json();
            document.getElementById("mode-text").innerText = data.mode;
        }

        async function refreshScans() {
            const res = await fetch("/api/scans");
            const rows = await res.json();
            const tbody = document.getElementById("scan-rows");
            tbody.innerHTML = rows.map(r => `
                <tr>
                    <td>${r.id}</td>
                    <td>${r.code}</td>
                    <td>${r.scan_type}</td>
                    <td>${r.timestamp}</td>
                </tr>
            `).join("");
        }

        refreshScans();
        setInterval(refreshScans, 2000);
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE, mode=mode)

@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@app.route("/cmd/<action>")
def handle_command(action):
    global mode
    if action == "auto":
        mode = "AUTO"
    elif action == "stop":
        mode = "IDLE"
        motor_left.stop()
        motor_right.stop()
    return jsonify({"status": "success", "mode": mode})

@app.route("/api/scans")
def get_scans():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, code, scan_type, timestamp FROM scans ORDER BY id DESC LIMIT 25"
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

if __name__ == "__main__":
    init_db()
    threading.Thread(target=scanner_and_patrol_worker, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, threaded=True)
