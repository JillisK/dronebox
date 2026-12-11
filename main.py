import copy
import json
import os
import threading
import time
from pathlib import Path
from types import MappingProxyType

from dotenv import load_dotenv

import HAT_handler
import sender
from box_logging import logger
from box_logging.logger import app_log


class SharedLatest:
    def __init__(self, initial=None):
        self._data = copy.deepcopy(initial or {})
        self._lock = threading.Lock()

    def snapshot(self):
        with self._lock:
            return copy.deepcopy(self._data)

    def set(self, key, value):
        with self._lock:
            self._data[key] = copy.deepcopy(value)

    def update(self, key, **fields):
        with self._lock:
            self._data.setdefault(key, {}).update(copy.deepcopy(fields))

latest = SharedLatest({"status": {}, "info": {}})


CONFIG_FILE = Path(__file__).parent / "config.json"
def load_config():
    load_dotenv(Path(__file__).parent / ".env")
    with open(CONFIG_FILE) as f:
        config = json.load(f)
    config["box_id"] = os.environ["BOX_ID"]
    config["server_url"] = os.environ["SERVER_URL"]
    config["api_key"] = os.environ["API_KEY"]
    config["phone_number"] = os.environ["PHONE_NUMBER"]
    return config

sms_needed = threading.Event()

def main():
    app_log("----STARTING PROGRAM----")
    config = MappingProxyType(load_config())
    latest.update("info", box_id=config["box_id"])

    app_log("Starting HAT handler, sender threads and logger...")
    threading.Thread(target=HAT_handler.main, args=(latest,config,sms_needed), daemon=True).start()
    threading.Thread(target=sender.main, args=(latest,config,sms_needed), daemon=True).start()
    threading.Thread(target=logger.main, args=(latest,config), daemon=True).start()
    while True:
        #TODO watchdog
        time.sleep(1)

if __name__ == "__main__":
    main()