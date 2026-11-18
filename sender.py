import time
import requests
from datetime import datetime, timezone
import uuid
import copy

URL = "https://handydashboard.com/api"
TESTURL= "https://httpbin.org/post" #TODO test with test url for errors catching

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

        try:
            r = requests.post(TESTURL, json={"readings": [msg]}, headers={"Authorization": "Bearer test"}, timeout=8) #TODO set up server
            print(r.status_code, r.text)
            msg_send_ok = (r.status_code == 200)

            match r.status_code: #TODO save failed messages to send later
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
        print(latest["status"]["last_send_ok"])

if __name__ == "__main__":
    test_latest = {
        "status": {},
        "info": {"box_id": "TEST01"},
    }
    main(test_latest)