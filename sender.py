import time
import requests
from datetime import datetime, timezone
import uuid
import copy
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

def main(latest,config):
    next_send = time.monotonic()
    session = requests.Session()
    interface = config.get("network_interface")
    if interface:
        session.mount("https://", InterfaceAdapter(interface))

    while True:
        msg = make_message(latest.snapshot())

        try:
            r = session.post(config["server_url"], json={"readings": [msg]}, headers={"Authorization": f"Bearer {config['api_key']}"}, timeout=8)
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

        latest.update("status", last_send_ok=msg_send_ok)
        
        next_send += 10
        time.sleep(max(0, next_send - time.monotonic()))

if __name__ == "__main__":
    import json
    from pathlib import Path
    from main import SharedLatest

    with open(Path(__file__).parent / "config.json") as f:
        test_config = json.load(f)

    test_latest = SharedLatest({"status": {}, "info": {"box_id": test_config["box_id"]}})
    main(test_latest, test_config)