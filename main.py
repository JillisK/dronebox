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
from sensors import sensor_main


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
    thread_parameters = {
        "HATHandlerThread": (HAT_handler.main, (latest, config, sms_needed)),
        "SenderThread": (sender.main, (latest, config, sms_needed)),
        "LoggerThread": (logger.main, (latest, config)),
        #"SensorThread": (sensor_main.main, (latest,)),
    }

    active_threads = {}

    for name, (target, args) in thread_parameters.items():
        active_threads[name] = threading.Thread(target=target, name=name, args=args, daemon=True)

    for t in active_threads.values():
        t.start()

    while True:
        for name, t in active_threads.items():
            if not t.is_alive():
                app_log(f"Thread {name} has stopped unexpectedly. Restarting...", "E")
                target, args = thread_parameters[name]
                t = threading.Thread(target=target, name=name, args=args, daemon=True)
                time.sleep(1)
                t.start()
                active_threads[name] = t
        time.sleep(1)

if __name__ == "__main__":
    main()
