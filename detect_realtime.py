import cv2
import os, sqlite3, uuid, datetime, time, requests, asyncio, json
from pathlib import Path
from collections import Counter, deque
from ultralytics import YOLO
import winsound  # สำหรับเสียงเตือน

# -----------------------------------------------------------
# CONFIG
# -----------------------------------------------------------
MODEL_PATH = "runs/detect/train5/weights/best.pt"
DEFAULT_CONF = 10
DEFAULT_ZOOM = 100
DEVICE_ID = "CAM01"
ZONE = "LINE-A"

DISCORD_WEBHOOK = "https://discordapp.com/api/webhooks/1432787537507778603/fy3poW7ZjE-b2MDfCKK8c2DhVx5kWEJTx3LNQ4mhdEWonlkQ1E_Ds9rW2HfQgX3JbaHX"
NO_MASK_THRESHOLD = 5   # วินาที
ALERT_COOLDOWN = 15     # ป้องกันการแจ้งซ้ำเร็วเกินไป


CLASS_COLORS = {"mask": (0, 255, 0), "no_mask": (0, 0, 255)}

# -----------------------------------------------------------
# DATABASE SETUP
# -----------------------------------------------------------
DB_PATH = "safety_events.db"
SNAP_DIR = Path("snapshots"); SNAP_DIR.mkdir(exist_ok=True)

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            ts TEXT,
            device_id TEXT,
            zone TEXT,
            cls TEXT,
            conf REAL,
            x1 INTEGER, y1 INTEGER, x2 INTEGER, y2 INTEGER,
            snapshot_path TEXT
        )
        """)
    print("✅ Database initialized:", DB_PATH)

def log_event(device_id, zone, cls, conf, bbox, frame):
    eid = str(uuid.uuid4())
    ts = datetime.datetime.utcnow().isoformat()
    x1, y1, x2, y2 = bbox
    snap_path = SNAP_DIR / f"{ts.replace(':','-')}_{cls}.jpg"
    try:
        cv2.imwrite(str(snap_path), frame[max(0, y1):y2, max(0, x1):x2])
    except Exception as e:
        print("⚠️ Snapshot error:", e)
        snap_path = ""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
        INSERT INTO events (id, ts, device_id, zone, cls, conf, x1, y1, x2, y2, snapshot_path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (eid, ts, device_id, zone, cls, float(conf), x1, y1, x2, y2, str(snap_path)))
    return str(snap_path)

# -----------------------------------------------------------
# ALERT FUNCTIONS (Discord + Sound)
# -----------------------------------------------------------
def discord_embed_alert(title, description, color, img_path=None):
    """ส่ง Embed Message เข้า Discord"""
    try:
        embed = {
            "title": title,
            "description": description,
            "color": color,
            "footer": {"text": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        }
        data = {"embeds": [embed]}
        files = None
        if img_path and os.path.exists(img_path):
            files = {'file': open(img_path, 'rb')}
        requests.post(DISCORD_WEBHOOK, json=data, files=files)
    except Exception as e:
        print("⚠️ Discord notify error:", e)

def play_alert_sound():
    """เสียงเตือน"""
    winsound.MessageBeep(winsound.MB_ICONHAND)

# -----------------------------------------------------------
# LOAD MODEL
# -----------------------------------------------------------
print("🚀 Loading model...")
model = YOLO(MODEL_PATH)
print("✅ Model loaded successfully!")
print("📋 Classes:", model.names)

# -----------------------------------------------------------
# CAMERA SETUP
# -----------------------------------------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ Cannot open webcam")
    exit()

cv2.namedWindow("🟢 Smart Safety Detection (Realtime)")
cv2.createTrackbar("Confidence", "🟢 Smart Safety Detection (Realtime)", DEFAULT_CONF, 100, lambda x: None)
cv2.createTrackbar("Zoom %", "🟢 Smart Safety Detection (Realtime)", DEFAULT_ZOOM, 150, lambda x: None)

init_db()

prev_time = 0
window = deque(maxlen=120)
last_alert_time = 0
no_mask_start = None

# -----------------------------------------------------------
# MAIN LOOP
# -----------------------------------------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    conf_value = cv2.getTrackbarPos("Confidence", "🟢 Smart Safety Detection (Realtime)") / 100
    zoom_value = cv2.getTrackbarPos("Zoom %", "🟢 Smart Safety Detection (Realtime)") / 100

    # Zoom
    if zoom_value != 1:
        h, w = frame.shape[:2]
        new_w, new_h = int(w * zoom_value), int(h * zoom_value)
        resized = cv2.resize(frame, (new_w, new_h))
        if zoom_value > 1:
            x1 = (new_w - w) // 2
            y1 = (new_h - h) // 2
            frame = resized[y1:y1 + h, x1:x1 + w]
        else:
            pad_x = (w - new_w) // 2
            pad_y = (h - new_h) // 2
            frame = cv2.copyMakeBorder(resized, pad_y, pad_y, pad_x, pad_x, cv2.BORDER_CONSTANT, value=(0, 0, 0))

    # DETECTION
    results = model(frame, conf=conf_value)
    class_counter = Counter()
    detected_no_mask = False
    last_snapshot = None

    for r in results:
        for box in r.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            class_name = model.names[cls_id]
            color = CLASS_COLORS.get(class_name, (255, 255, 255))

            #วาดกรอบ + Label
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"{class_name} ({conf:.2f})", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            class_counter[class_name] += 1

            #บันทกึก event ทั้ง mask และ no_mask
            if class_name in ["mask", "no_mask"]:
                snap_path = log_event(DEVICE_ID, ZONE, class_name, conf, (x1, y1, x2, y2), frame)

                #เฉพาะ no_mask จะมีการแจ้งเตือน
                if class_name == "no_mask":
                    detected_no_mask = True
                    discord_embed_alert(
                        title="⚠️ Safety Alert – No Mask Detected 🚨",
                        description=(
                            f"🔴 ตรวจพบผู้ไม่สวมหน้ากากในโซน **{ZONE}**\n"
                            f"📷 กล้อง: {DEVICE_ID}\n"
                            f"🕒 Time: **{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}**\n"
                            f"🔍 Confidence: **{conf:.2f}**"
                        ),
                        color=16711680,
                        img_path=snap_path
                    )

    # HUD
    curr_time = time.time()
    fps = 1 / (curr_time - prev_time) if prev_time else 0
    prev_time = curr_time
    cv2.putText(frame, f"FPS: {fps:.1f} | Conf: {conf_value:.2f}", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    # Compliance
    total = sum(class_counter.values())
    mask_ok = class_counter.get("mask", 0)
    if total > 0:
        window.append(mask_ok / total)
    compliance = (sum(window) / len(window)) * 100 if window else 100

    # -------------------------------------------------------
    # 🚀 ส่งข้อมูล Realtime ไป Dashboard ทุกเฟรม
    # -------------------------------------------------------
    realtime_event = {
        "timestamp": datetime.datetime.now().isoformat(),
        "device_id": DEVICE_ID,
        "zone": ZONE,
        "mask": mask_ok,
        "no_mask": class_counter.get("no_mask", 0),
        "compliance": round(compliance, 2)
    }


    # -------------------------------------------------------
    # ⏱️ ตรวจจับ no_mask ต่อเนื่อง + แจ้งเตือน
    # -------------------------------------------------------
    if detected_no_mask:
        if no_mask_start is None:
            no_mask_start = curr_time
        elif curr_time - no_mask_start >= NO_MASK_THRESHOLD and (curr_time - last_alert_time > ALERT_COOLDOWN):
            last_alert_time = curr_time
            description = (
                f"🚨 พบผู้ไม่สวมหน้ากากในโซน **{ZONE}**\n"
                f"📍 กล้อง: {DEVICE_ID}\n"
                f"⏱️ ไม่ใส่ต่อเนื่อง: {NO_MASK_THRESHOLD} วินาที\n"
                f"📊 Compliance: {compliance:.1f}%"
            )
            discord_embed_alert(
                title="🚨 Safety Alert – No Mask Detected",
                description=description,
                color=16711680,
                img_path=last_snapshot
            )
            play_alert_sound()
            print("🚨 Alert sent to Discord + Realtime update")
            no_mask_start = None
    else:
        no_mask_start = None

    cv2.putText(frame, f"Compliance(2m avg): {compliance:.0f}%", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    cv2.imshow("🟢 Smart Safety Detection (Realtime)", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
print("👋 Detection ended.")
