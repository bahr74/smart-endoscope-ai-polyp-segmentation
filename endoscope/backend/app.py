"""
Smart Endoscope Simulation System — Backend v2
Cairo University · SBES161 · Medical Monitors & Life Support Equipment

Covers ALL PDF requirements:
  - 4 Sensors: Temperature, Pressure, Flow/Air, Light
  - Bonus IMU (MPU6050): tip orientation X/Y/Z
  - Closed-loop LED illumination (P-controller)
  - 3 Operating Modes: Diagnostic / Therapeutic / Emergency
  - Safety Alarm System: Buzzer + LED + App Notification
  - AI: Predictive alerts + abnormal pattern detection
  - Data logging to CSV + JSON history
  - All REST endpoints
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import threading, time, random, math, json, csv, os
from datetime import datetime
from collections import deque

# ── AI Polyp Inference (graceful degradation if TF/OpenCV not installed) ────
_AI_AVAILABLE  = False
_AI_LOAD_ERROR = "AI module not loaded"

try:
    import numpy as _np
    import cv2 as _cv2
    from flask_inference import (
        predict_mask  as _predict_mask,
        encode_to_b64 as _encode_b64,
        MODEL_LOADED  as _MODEL_LOADED,
        LOAD_ERROR    as _AI_LOAD_ERROR,
    )
    _AI_AVAILABLE = bool(_MODEL_LOADED)
except Exception as _ai_import_err:
    _AI_LOAD_ERROR = str(_ai_import_err)
    print(f"[AI] Polyp inference unavailable: {_ai_import_err}")

app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)

# ══════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════
MODES = {
    "diagnostic": {
        "label":         "Diagnostic",
        "description":   "Normal brightness + standard monitoring",
        "temp_max":      39.5,
        "pressure_max":  120,
        "flow_min":      30,
        "led_default":   60,
        "alarm_speed":   1.0,    # multiplier on how fast alarms trigger
    },
    "therapeutic": {
        "label":         "Therapeutic",
        "description":   "Higher brightness + stricter pressure control",
        "temp_max":      38.5,
        "pressure_max":  100,
        "flow_min":      40,
        "led_default":   80,
        "alarm_speed":   1.2,
    },
    "emergency": {
        "label":         "Emergency",
        "description":   "Maximum sensitivity + automatic safety actions",
        "temp_max":      37.5,
        "pressure_max":  90,
        "flow_min":      50,
        "led_default":   100,
        "alarm_speed":   2.0,
    },
}

DATA_LOG   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sensor_log.csv")
HIST_SIZE  = 180    # 3 minutes of data at 1 Hz
AI_WINDOW  = 10     # rolling window for trend analysis

# ══════════════════════════════════════════════
# SHARED STATE
# ══════════════════════════════════════════════
state = {
    "mode":          "diagnostic",
    "led_setpoint":  60,
    "led_actual":    60,
    "blockage":      False,
    "running":       True,
    "emergency_auto_actions": [],   # log of actions taken in emergency mode
}

latest_data = {}

history = {
    "temperature": deque(maxlen=HIST_SIZE),
    "pressure":    deque(maxlen=HIST_SIZE),
    "flow":        deque(maxlen=HIST_SIZE),
    "light":       deque(maxlen=HIST_SIZE),
    "imu_x":       deque(maxlen=HIST_SIZE),
    "imu_y":       deque(maxlen=HIST_SIZE),
    "imu_z":       deque(maxlen=HIST_SIZE),
    "led_actual":  deque(maxlen=HIST_SIZE),
    "timestamps":  deque(maxlen=HIST_SIZE),
    "alarms":      deque(maxlen=HIST_SIZE),
}

stats = {
    "total_readings": 0,
    "total_alarms":   0,
    "start_time":     datetime.now().isoformat(),
    "alarm_log":      deque(maxlen=50),
}

_t = 0.0   # simulation clock

# ══════════════════════════════════════════════
# SENSOR SIMULATION
# ══════════════════════════════════════════════

def sim_temperature(mode: str) -> float:
    """Realistic body-cavity temperature with drift, noise, and occasional spikes."""
    base  = {"diagnostic": 37.0, "therapeutic": 37.6, "emergency": 38.2}[mode]
    drift = 0.4 * math.sin(_t * 0.04)
    noise = random.gauss(0, 0.12)
    spike = 0
    if random.random() < 0.04:   # 4 % chance of thermal spike
        spike = random.uniform(1.0, 3.5)
    return round(max(35.0, min(43.0, base + drift + noise + spike)), 2)


def sim_pressure(mode: str) -> float:
    """mmHg: sinus-like wave + noise + occasional burst."""
    base  = {"diagnostic": 82, "therapeutic": 90, "emergency": 98}[mode]
    wave  = 7 * math.sin(_t * 0.07) + 3 * math.sin(_t * 0.2)
    noise = random.gauss(0, 3.5)
    burst = 0
    if random.random() < 0.05:
        burst = random.uniform(20, 50)
    return round(max(0, base + wave + noise + burst), 1)


def sim_flow(mode: str, blockage: bool) -> float:
    """Flow rate 0–100 %. Blockage → near zero rapidly."""
    if blockage:
        return round(random.uniform(0, 6), 1)
    base  = {"diagnostic": 65, "therapeutic": 72, "emergency": 78}[mode]
    noise = random.gauss(0, 3.5)
    dip   = 0
    if random.random() < 0.04:
        dip = -random.uniform(15, 35)
    return round(max(0, min(100, base + noise + dip)), 1)


def sim_light(setpoint: float) -> float:
    """LDR feedback: lags behind LED setpoint with noise."""
    lag   = random.gauss(0, 1.8)
    drift = 2.5 * math.sin(_t * 0.09)
    return round(max(0, min(100, setpoint + lag + drift)), 1)


def sim_imu() -> dict:
    """MPU6050 tip movement tracking — pitch/roll/yaw in degrees."""
    return {
        "x": round(15 * math.sin(_t * 0.06) + random.gauss(0, 0.8), 2),   # pitch
        "y": round(10 * math.cos(_t * 0.04) + random.gauss(0, 0.8), 2),   # roll
        "z": round( 5 * math.sin(_t * 0.10) + random.gauss(0, 0.5), 2),   # yaw
    }


def closed_loop_led(setpoint: float, light_fb: float, current: float) -> float:
    """Proportional controller: LED PWM adjusts to reach brightness setpoint."""
    error      = setpoint - light_fb
    kp         = 0.35
    correction = kp * error + random.gauss(0, 0.4)
    return round(max(0, min(100, current + correction)), 1)


# ══════════════════════════════════════════════
# AI: TREND + PREDICTIVE ANALYSIS
# ══════════════════════════════════════════════

def ai_trend(series: deque, window: int = AI_WINDOW) -> str:
    """Return 'rising', 'falling', or 'stable' based on recent slope."""
    if len(series) < window:
        return "stable"
    vals  = list(series)[-window:]
    slope = (vals[-1] - vals[0]) / window
    if slope >  0.15:
        return "rising"
    if slope < -0.15:
        return "falling"
    return "stable"


def ai_predict(series: deque, threshold: float, steps: int = 5, is_low: bool = False) -> dict:
    """Linear extrapolation: predict if threshold will be crossed in next N steps."""
    if len(series) < AI_WINDOW:
        return {"predicted_breach": False, "eta_steps": None}
    vals  = list(series)[-AI_WINDOW:]
    slope = (vals[-1] - vals[0]) / AI_WINDOW
    if slope == 0:
        return {"predicted_breach": False, "eta_steps": None}
    current = vals[-1]
    for i in range(1, steps + 1):
        projected = current + slope * i
        if (not is_low and projected > threshold) or (is_low and projected < threshold):
            return {"predicted_breach": True, "eta_steps": i}
    return {"predicted_breach": False, "eta_steps": None}


def ai_analysis(mode: str) -> dict:
    """Full AI diagnostic: trends, predictions, pattern detection."""
    cfg = MODES[mode]
    result = {
        "trends": {
            "temperature": ai_trend(history["temperature"]),
            "pressure":    ai_trend(history["pressure"]),
            "flow":        ai_trend(history["flow"]),
            "light":       ai_trend(history["light"]),
        },
        "predictions": {
            "temperature": ai_predict(history["temperature"], cfg["temp_max"]),
            "pressure":    ai_predict(history["pressure"],    cfg["pressure_max"]),
            "flow":        ai_predict(history["flow"],        cfg["flow_min"], is_low=True),
        },
        "pattern": "normal",
        "pattern_message": "",
    }

    # Pattern detection
    n_rising_bad   = sum(1 for s, d in [("temperature", False), ("pressure", False)]
                         if (not d and result["trends"][s] == "rising"))
    n_falling_flow = 1 if result["trends"]["flow"] == "falling" else 0
    n_predicted    = sum(1 for k, v in result["predictions"].items() if v["predicted_breach"])

    if n_predicted >= 2:
        result["pattern"]         = "critical_imminent"
        result["pattern_message"] = "AI: Multiple parameter breaches predicted within seconds!"
    elif n_predicted == 1:
        result["pattern"]         = "warning_trend"
        result["pattern_message"] = "AI: Abnormal trend detected — breach predicted soon."
    elif n_rising_bad >= 2 or n_falling_flow:
        result["pattern"]         = "deteriorating"
        result["pattern_message"] = "AI: Deteriorating sensor pattern — monitor closely."

    return result


# ══════════════════════════════════════════════
# ALARM EVALUATION
# ══════════════════════════════════════════════

def evaluate_alarms(data: dict, mode: str) -> dict:
    cfg    = MODES[mode]
    alerts = []
    speed  = cfg["alarm_speed"]

    temp_bad  = data["temperature"] > cfg["temp_max"]
    pres_bad  = data["pressure"]    > cfg["pressure_max"]
    flow_bad  = data["flow"]        < cfg["flow_min"]

    if temp_bad:
        alerts.append({
            "type": "HIGH_TEMP",
            "message": f"Temperature {data['temperature']} °C > {cfg['temp_max']} °C limit",
            "severity": "warning" if speed < 1.5 else "danger",
        })
    if pres_bad:
        alerts.append({
            "type": "HIGH_PRESSURE",
            "message": f"Pressure {data['pressure']} mmHg > {cfg['pressure_max']} mmHg limit",
            "severity": "warning" if speed < 1.5 else "danger",
        })
    if flow_bad:
        alerts.append({
            "type": "FLOW_BLOCKAGE",
            "message": f"Flow {data['flow']} % < {cfg['flow_min']} % minimum — obstruction detected!",
            "severity": "danger",
        })

    abnormal_count = sum([temp_bad, pres_bad, flow_bad])
    critical = abnormal_count >= 2

    if critical:
        alerts.append({
            "type": "CRITICAL_CONDITION",
            "message": "⚠ CRITICAL: Multiple parameters abnormal simultaneously!",
            "severity": "critical",
        })

    # Emergency mode: automatic safety actions
    if mode == "emergency" and abnormal_count >= 1:
        actions = []
        if temp_bad:
            actions.append("Auto-cooling activated (simulated)")
        if pres_bad:
            actions.append("Pressure relief valve opened (simulated)")
        if flow_bad:
            actions.append("Suction pump activated (simulated)")
        if actions:
            state["emergency_auto_actions"] = actions
            alerts.append({
                "type": "AUTO_ACTION",
                "message": "Emergency auto-actions: " + " | ".join(actions),
                "severity": "info",
            })
    else:
        state["emergency_auto_actions"] = []

    return {
        "alerts":        alerts,
        "alarm_active":  len(alerts) > 0,
        "critical":      critical,
        "buzzer":        len(alerts) > 0,
        "led_red":       critical,
        "led_yellow":    len(alerts) > 0 and not critical,
    }


# ══════════════════════════════════════════════
# SIMULATED LCD/OLED DISPLAY
# ══════════════════════════════════════════════

def build_oled_display(data: dict) -> dict:
    """Simulates what would be shown on a 128×64 OLED connected to the ESP32."""
    return {
        "line1": f"MODE: {data.get('mode','?').upper()[:11]}",
        "line2": f"T:{data.get('temperature','--')}C  P:{data.get('pressure','--')}",
        "line3": f"FLOW:{data.get('flow','--')}% L:{data.get('light','--')}%",
        "line4": f"LED:{data.get('led_actual','--'):.1f}%  {'⚠ALARM' if data.get('alarm_active') else 'OK    '}",
        "line5": f"IMU X:{data.get('imu',{}).get('x','--')} Y:{data.get('imu',{}).get('y','--')}",
        "line6": f"{datetime.now().strftime('%H:%M:%S')}  ENDOSIM",
    }


# ══════════════════════════════════════════════
# SENSOR LOOP (1 Hz background thread)
# ══════════════════════════════════════════════

def sensor_loop():
    global _t, latest_data

    # Init CSV
    if not os.path.exists(DATA_LOG):
        with open(DATA_LOG, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["timestamp", "mode", "temperature", "pressure", "flow",
                        "light", "led_setpoint", "led_actual",
                        "imu_x", "imu_y", "imu_z",
                        "alarm_active", "critical", "alerts"])

    while state["running"]:
        _t += 1.0
        mode     = state["mode"]
        blockage = state["blockage"]
        setpoint = state["led_setpoint"]

        temp  = sim_temperature(mode)
        pres  = sim_pressure(mode)
        flow  = sim_flow(mode, blockage)
        light = sim_light(setpoint)
        led   = closed_loop_led(setpoint, light, state["led_actual"])
        imu   = sim_imu()
        state["led_actual"] = led

        data = {
            "timestamp":    datetime.now().isoformat(),
            "mode":         mode,
            "temperature":  temp,
            "pressure":     pres,
            "flow":         flow,
            "light":        light,
            "led_setpoint": setpoint,
            "led_actual":   led,
            "imu":          imu,
        }

        alarm_info = evaluate_alarms(data, mode)
        data.update(alarm_info)

        # AI analysis every tick
        data["ai"] = ai_analysis(mode)

        # OLED display
        data["oled"] = build_oled_display(data)

        latest_data = data
        stats["total_readings"] += 1
        if alarm_info["alarm_active"]:
            stats["total_alarms"] += 1
            stats["alarm_log"].appendleft({
                "time":    data["timestamp"][11:19],
                "mode":    mode,
                "types":   [a["type"] for a in alarm_info["alerts"]],
            })

        # Update history
        history["temperature"].append(temp)
        history["pressure"].append(pres)
        history["flow"].append(flow)
        history["light"].append(light)
        history["imu_x"].append(imu["x"])
        history["imu_y"].append(imu["y"])
        history["imu_z"].append(imu["z"])
        history["led_actual"].append(led)
        history["timestamps"].append(data["timestamp"])
        history["alarms"].append(1 if alarm_info["alarm_active"] else 0)

        # CSV log
        with open(DATA_LOG, "a", newline="") as f:
            w = csv.writer(f)
            w.writerow([
                data["timestamp"], mode, temp, pres, flow, light,
                setpoint, led, imu["x"], imu["y"], imu["z"],
                alarm_info["alarm_active"], alarm_info["critical"],
                "|".join(a["type"] for a in alarm_info["alerts"])
            ])

        time.sleep(1)


# ══════════════════════════════════════════════
# REST API
# ══════════════════════════════════════════════

_FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend"))

@app.route("/")
def index():
    return send_from_directory(_FRONTEND_DIR, "index.html")


@app.route("/data")
def get_data():
    """Full current sensor snapshot including AI, OLED, alarm state."""
    return jsonify(latest_data)


@app.route("/history")
def get_history():
    """Historical sensor data. ?n=60 for last N readings."""
    n = min(int(request.args.get("n", 60)), HIST_SIZE)
    return jsonify({
        "timestamps":  list(history["timestamps"])[-n:],
        "temperature": list(history["temperature"])[-n:],
        "pressure":    list(history["pressure"])[-n:],
        "flow":        list(history["flow"])[-n:],
        "light":       list(history["light"])[-n:],
        "imu_x":       list(history["imu_x"])[-n:],
        "imu_y":       list(history["imu_y"])[-n:],
        "imu_z":       list(history["imu_z"])[-n:],
        "led_actual":  list(history["led_actual"])[-n:],
        "alarms":      list(history["alarms"])[-n:],
    })


@app.route("/mode", methods=["GET", "POST"])
def mode_endpoint():
    if request.method == "GET":
        return jsonify({"mode": state["mode"], "config": MODES[state["mode"]]})
    body = request.get_json(force=True)
    m = body.get("mode", "diagnostic")
    if m not in MODES:
        return jsonify({"error": "Invalid mode"}), 400
    state["mode"]         = m
    state["led_setpoint"] = MODES[m]["led_default"]
    state["led_actual"]   = MODES[m]["led_default"]
    return jsonify({"success": True, "mode": m, "config": MODES[m]})


@app.route("/alert", methods=["GET"])
def get_alert():
    if not latest_data:
        return jsonify({"alarm_active": False, "alerts": [], "critical": False})
    return jsonify({
        "alarm_active":  latest_data.get("alarm_active", False),
        "critical":      latest_data.get("critical", False),
        "alerts":        latest_data.get("alerts", []),
        "buzzer":        latest_data.get("buzzer", False),
        "led_red":       latest_data.get("led_red", False),
        "led_yellow":    latest_data.get("led_yellow", False),
        "auto_actions":  state["emergency_auto_actions"],
    })


@app.route("/led", methods=["GET", "POST"])
def led_endpoint():
    if request.method == "GET":
        return jsonify({
            "setpoint": state["led_setpoint"],
            "actual":   state["led_actual"],
            "feedback": list(history["light"])[-1] if history["light"] else 0,
        })
    body = request.get_json(force=True)
    v = max(0, min(100, float(body.get("brightness", 60))))
    state["led_setpoint"] = v
    return jsonify({"success": True, "setpoint": v})


@app.route("/blockage", methods=["POST"])
def toggle_blockage():
    body = request.get_json(force=True)
    state["blockage"] = bool(body.get("blocked", False))
    return jsonify({"success": True, "blockage": state["blockage"]})


@app.route("/imu")
def get_imu():
    """Latest IMU tip tracking data."""
    if not latest_data:
        return jsonify({"x": 0, "y": 0, "z": 0})
    return jsonify(latest_data.get("imu", {"x": 0, "y": 0, "z": 0}))


@app.route("/oled")
def get_oled():
    """Simulated OLED/LCD display content."""
    if not latest_data:
        return jsonify({})
    return jsonify(latest_data.get("oled", {}))


@app.route("/ai")
def get_ai():
    """AI analysis: trends + predictions + pattern."""
    if not latest_data:
        return jsonify({})
    return jsonify(latest_data.get("ai", {}))


@app.route("/stats")
def get_stats():
    """Overall session statistics."""
    return jsonify({
        "total_readings": stats["total_readings"],
        "total_alarms":   stats["total_alarms"],
        "start_time":     stats["start_time"],
        "uptime_seconds": (datetime.now() - datetime.fromisoformat(stats["start_time"])).seconds,
        "alarm_log":      list(stats["alarm_log"])[:10],
        "modes":          MODES,
    })


@app.route("/log")
def get_log():
    """Last 200 CSV log rows as JSON."""
    if not os.path.exists(DATA_LOG):
        return jsonify([])
    rows = []
    with open(DATA_LOG) as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return jsonify(rows[-200:])


# ── AI Polyp Image Segmentation ──────────────────────────────────────────────

def _compute_bbox(binary_mask):
    """
    Extract bounding box from binary mask using contours.
    Returns [x_min, y_min, x_max, y_max] in 256×256 space, or None if no polyp.
    """
    mask_u8 = (binary_mask * 255).astype(_np.uint8)
    contours, _ = _cv2.findContours(mask_u8, _cv2.RETR_EXTERNAL, _cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    # Merge all contours into one bounding rect
    all_points = _np.concatenate(contours)
    x, y, w, h = _cv2.boundingRect(all_points)
    return [int(x), int(y), int(x + w), int(y + h)]


def _draw_bbox_on_overlay(overlay_rgb, bbox, confidence):
    """
    Draw a yellow bounding box + confidence label on the overlay image (in-place copy).
    overlay_rgb: (256,256,3) uint8 RGB
    bbox: [x_min, y_min, x_max, y_max]
    Returns modified RGB array.
    """
    out = overlay_rgb.copy()
    # cv2 works in BGR
    out_bgr = _cv2.cvtColor(out, _cv2.COLOR_RGB2BGR)
    x0, y0, x1, y1 = bbox
    # Yellow rectangle
    _cv2.rectangle(out_bgr, (x0, y0), (x1, y1), (0, 255, 255), 2)
    # Label above box
    label = f"POLYP {confidence * 100:.0f}%"
    label_y = max(y0 - 6, 12)
    _cv2.putText(out_bgr, label, (x0, label_y),
                 _cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 3, _cv2.LINE_AA)
    _cv2.putText(out_bgr, label, (x0, label_y),
                 _cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, _cv2.LINE_AA)
    return _cv2.cvtColor(out_bgr, _cv2.COLOR_BGR2RGB)


def _classify_severity(confidence, polyp_detected):
    """Return severity string based on confidence value."""
    if not polyp_detected:
        return "none"
    if confidence < 0.3:
        return "low"
    if confidence < 0.7:
        return "medium"
    return "high"


@app.route("/ai/predict", methods=["POST"])
def ai_predict_image():
    """
    POST /ai/predict
    Multipart form-data with field 'image' (JPEG / PNG / BMP / etc.).
    Returns JSON:
      {
        success, polyp_detected, confidence,
        bbox, severity, emergency,
        mask_base64, overlay_base64
      }
    """
    if not _AI_AVAILABLE:
        return jsonify({
            "success": False,
            "error": f"AI model not available: {_AI_LOAD_ERROR}"
        }), 503

    if "image" not in request.files:
        return jsonify({
            "success": False,
            "error": "Missing 'image' field in multipart/form-data"
        }), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"success": False, "error": "Empty filename"}), 400

    # ── Decode uploaded image → RGB numpy array ───────────────────────────────
    try:
        raw     = _np.frombuffer(file.read(), _np.uint8)
        img_bgr = _cv2.imdecode(raw, _cv2.IMREAD_COLOR)
        if img_bgr is None:
            return jsonify({
                "success": False,
                "error": "Cannot decode image — unsupported format or corrupt file"
            }), 400
        img_rgb = _cv2.cvtColor(img_bgr, _cv2.COLOR_BGR2RGB)
    except Exception as e:
        return jsonify({"success": False, "error": f"Image decode error: {e}"}), 400

    # ── Run segmentation inference ────────────────────────────────────────────
    try:
        binary_mask, overlay_img, confidence = _predict_mask(img_rgb)
    except Exception as e:
        return jsonify({"success": False, "error": f"Inference failed: {e}"}), 500

    # ── Post-process: bbox, severity, emergency, bbox drawn on overlay ────────
    try:
        polyp_detected = bool(binary_mask.sum() > 0)
        confidence_val = round(float(confidence), 4)

        # Bounding box (None if no polyp)
        bbox = _compute_bbox(binary_mask) if polyp_detected else None

        # Draw bbox on overlay image
        final_overlay = overlay_img
        if bbox is not None:
            final_overlay = _draw_bbox_on_overlay(overlay_img, bbox, confidence_val)

        # Severity + emergency
        severity  = _classify_severity(confidence_val, polyp_detected)
        emergency = polyp_detected and confidence_val > 0.8

        # Encode mask → base64 PNG
        mask_u8  = (binary_mask * 255).astype(_np.uint8)
        mask_rgb = _cv2.cvtColor(mask_u8, _cv2.COLOR_GRAY2RGB)

        return jsonify({
            "success":        True,
            "polyp_detected": polyp_detected,
            "confidence":     confidence_val,
            "bbox":           bbox,           # [x_min, y_min, x_max, y_max] or null
            "severity":       severity,        # "none"|"low"|"medium"|"high"
            "emergency":      emergency,       # true when detected + conf > 0.8
            "mask_base64":    _encode_b64(mask_rgb),
            "overlay_base64": _encode_b64(final_overlay),
        })
    except Exception as e:
        return jsonify({"success": False, "error": f"Response encoding failed: {e}"}), 500


# ══════════════════════════════════════════════
if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))

    t = threading.Thread(target=sensor_loop, daemon=True)
    t.start()
    print(f"🔬 Smart Endoscope Simulation v2 — http://localhost:{port}")
    print("   Endpoints: /data  /history  /mode  /alert  /led  /imu  /oled  /ai  /stats  /log")
    app.run(host=host, port=port, debug=False)