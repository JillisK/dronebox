import time
import requests
from datetime import datetime, timezone
import uuid
import copy

test_latest = {
    "status": {},
    "info": {"box_id": "test-1"},
    "position": {
        "fix": "3d",
        "lat": 51.43539,
        "lon": 5.47757,
        "position_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "altitude_m": 25.0,
        "speed_mps": 0.0,
        "satellites": 12,
        "course": None,
        "hdop": 0.8,
        "pdop": 1.2,
        "vdop": 0.9,
    },
}

def make_message(latest):
    msg = dict(latest)          
    del msg["status"]
    msg = copy.deepcopy(msg)  
    msg["info"]["time"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    msg["info"]["msg_id"] = str(uuid.uuid4())
    return msg

def main(latest,config):
    next_send = time.monotonic()
    while True:
        msg = make_message(test_latest)

        try:
            r = requests.post(config["server_url"], json={"readings": [msg]}, headers={"Authorization": f"Bearer {config['api_key']}"}, timeout=8)
            print(r.status_code, r.text)
            msg_send_ok = (r.status_code == 200)

            match r.status_code:
                case 200:
                    pass  
                case 400:
                    print("Bad request, check your data")
                case 401:
                    print("Unauthorized, check your API key")
                case code if code >= 500:
                    print(f"Server error {code}, try again later")
                case _:
                    print(f"Unexpected reply {r.status_code}")

        except requests.exceptions.RequestException as e:
            print("Error sending message:", e)
            msg_send_ok = False

        latest["status"]["last_send_ok"] = msg_send_ok
        print(latest["status"])
        
        next_send += 10
        time.sleep(max(0, next_send - time.monotonic()))

if __name__ == "__main__":
    import json
    from pathlib import Path

    with open(Path(__file__).parent / "config.json") as f:
        test_config = json.load(f)

    test_latest = {
        "status": {},
        "info": {"box_id": test_config["box_id"]},
    }
    main(test_latest, test_config)