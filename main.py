import queue
import threading
import time
import HAT_handler, sender
from box_logging import logger
import json
from pathlib import Path
import copy
from types import MappingProxyType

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
    with open(CONFIG_FILE) as f:
        return json.load(f)
sms_queue = queue.Queue()

def main():
    config = MappingProxyType(load_config())
    latest.update("info", box_id=config["box_id"])

    print("Starting HAT handler, sender threads and logger...")
    threading.Thread(target=HAT_handler.main, args=(latest,config,sms_queue), daemon=True).start()
    threading.Thread(target=sender.main, args=(latest,config,sms_queue), daemon=True).start()
    threading.Thread(target=logger.main, args=(latest,config,sms_queue), daemon=True).start()
    while True:
        #TODO watchdog
        time.sleep(1)

if __name__ == "__main__":
    main()