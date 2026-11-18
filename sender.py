import time
import requests
from datetime import datetime, timezone
import uuid
import copy

URL = "https://handydashboard.com/api"
TESTURL= "https://httpbin.org/post"

def make_message(latest):
    msg = dict(latest)          
    del msg["status"]
    msg = copy.deepcopy(msg)  
    msg["info"]["time"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    msg["info"]["msg_id"] = str(uuid.uuid4())
    return msg

def main(latest):
    next_send = time.monotonic()
    while True:
        next_send += 10
        time.sleep(max(0, next_send - time.monotonic()))
        msg = make_message(latest)
        r = requests.post(TESTURL, json={"readings": [msg]}, headers={"Authorization": "Bearer test"}, timeout=8)
        print(r.status_code, r.text)

if __name__ == "__main__":
    test_latest = {
        "status": {},
        "info": {"box_id": "TEST01"},
    }
    main(test_latest)