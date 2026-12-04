import time
import requests
from datetime import datetime, timezone
import uuid
import socket
from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPConnection

class InterfaceAdapter(HTTPAdapter):
    """Makes every connection of a Session go through one network interface."""
    def __init__(self, interface, **kwargs):
        self.interface = interface
        super().__init__(**kwargs)

    def init_poolmanager(self, *args, **kwargs):
        kwargs["socket_options"] = HTTPConnection.default_socket_options + [
            (socket.SOL_SOCKET, socket.SO_BINDTODEVICE, self.interface.encode())
        ]
        super().init_poolmanager(*args, **kwargs)

def make_message(msg):
    del msg["status"]
    msg["info"]["time"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    msg["info"]["msg_id"] = str(uuid.uuid4())
    return msg

def main(latest, config, sms_queue):
    next_send = time.monotonic()
    active_session = requests.Session()
    interface = config.get("network_interface")
    if interface:
        active_session.mount("https://", InterfaceAdapter(interface))

    last_sms_send = time.monotonic()
    success_cnt = 0
    fail_cnt = 0
    reply = None
    while True:

        # HTTP POST sending
        if time.monotonic() >= next_send:
            msg = make_message(latest.snapshot())

            try:
                reply = active_session.post(config["server_url"], json={"readings": [msg]}, headers={"Authorization": f"Bearer {config['api_key']}"}, timeout=8)
                print(reply.status_code)
                msg_send_ok = (reply.status_code == 200)

                match reply.status_code:
                    case 200:
                        pass  
                    case 400:
                        print("Bad request, check your data")
                    case 401:
                        print("Unauthorized, check your API key")
                    case code if code >= 500:
                        print(f"Server error {code}, try again later")
                    case _:
                        print(f"Unexpected reply {reply.status_code}")

            except requests.exceptions.RequestException as e:
                print("Error sending message:", e)
                msg_send_ok = False

            if msg_send_ok:
                success_cnt += 1
                if success_cnt >= config["sms_stop_after_successes"]:
                    fail_cnt = 0
                    success_cnt = config["sms_stop_after_successes"] + 1
            else:
                fail_cnt += 1
                success_cnt = 0

            latest.update("status", last_send_ok=msg_send_ok, post_status_code=reply.status_code if reply is not None else None)

            reply = None

            next_send += config["post_interval_s"]
            if next_send < time.monotonic():
                next_send = time.monotonic() + config["post_interval_s"]

        # SMS sending backup
        if fail_cnt >= config["sms_start_after_fails"] and time.monotonic() >= last_sms_send + config["sms_interval_s"]:
            sms_queue.put(make_message(latest.snapshot()))
            last_sms_send = time.monotonic()
        print(sms_queue.qsize(), "messages in SMS queue")
        time.sleep(1)

if __name__ == "__main__":
    import json
    from pathlib import Path
    from main import SharedLatest
    import queue

    with open(Path(__file__).parent / "config.json") as f:
        test_config = json.load(f)

    test_latest = SharedLatest({"status": {}, "info": {"box_id": test_config["box_id"]}})
    main(test_latest, test_config, sms_queue=queue.Queue())