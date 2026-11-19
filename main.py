import threading
import time
import HAT_handler, sender
import json
from pathlib import Path

CONFIG_FILE = Path(__file__).parent / "config.json"

def load_config():
    with open(CONFIG_FILE) as f:
        return json.load(f)

    
latest = {
    "status": {},
    "info": {"box_id": "TEST01"}, #TODO get this from somewhere, config file, also API KEY
}

def main():
    config = load_config()
    latest["info"]["box_id"] = config["box_id"]
    
    print("Starting HAT handler and sender threads...")
    threading.Thread(target=HAT_handler.main, args=(latest,), daemon=True).start()
    threading.Thread(target=sender.main, args=(latest,config), daemon=True).start()
    while True:
        #TODO watchdog
        time.sleep(1)

if __name__ == "__main__":
    main()