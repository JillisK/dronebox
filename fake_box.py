
# HOW TO USE:
# Use: python3 fake_box.py <box_id> <lat> <lon>
# python3 fake_box.py test-3 51.4500 5.4900

import copy
import sys
import time
from datetime import datetime, timezone
import requests
from box_logging.logger import app_log
from sender import make_message
from main import load_config

box_id, lat, lon = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])

config = load_config()

latest = {"status": {}, "info": {"box_id": box_id}}

while True:
    lat += 0.0001  # moves about 11 m north every message, so it looks like flying
    latest["position"] = {
        "fix": "3d", 
        "lat": round(lat, 6), 
        "lon": lon,
        "position_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "altitude_m": 40.0, 
        "speed_mps": 1.1, 
        "satellites": 14,
        "course": 0.0, 
        "hdop": 0.7, 
        "pdop": 1.1, 
        "vdop": 0.8,
    }
    latest["sensors"] = {
        "temperature_c": 4.2,
        "humidity_percent": 60,
        "battery_percent": 87,
        "shock_detected": False,
    }
    msg = make_message(copy.deepcopy(latest))  # a copy, because make_message removes "status"
    try:
        r = requests.post(config["server_url"], json={"readings": [msg]},
                          headers={"Authorization": f"Bearer {config['api_key']}"}, timeout=8)
        app_log(f"{box_id}: {r.status_code}")
    except requests.exceptions.RequestException as e:
        app_log(f"{box_id}: error: {e}", level="E")
    time.sleep(10)