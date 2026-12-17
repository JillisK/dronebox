import glob
import json
import os
import time

from box_logging.logger import app_log

LOGS_DIR = os.path.expanduser("~/Desktop/scripts/logs")

def log_snapshot(data):
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        log_files = glob.glob(os.path.join(LOGS_DIR, "log_*.json"))

        if log_files:
            latest_log = max(log_files, key=os.path.getmtime)
            # 1 minute = 60 seconds
            if time.time() - os.path.getmtime(latest_log) < 60:
                return

        # create a filename based on the current time
        entry = {"log_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), **data}
        timestamp_str = time.strftime("%Y_%m_%d_%H_%M_%S")
        log_path = os.path.join(LOGS_DIR, f"log_{timestamp_str}.json")

        # log file containing time and all current metrics
        with open(log_path, "w") as f:
            json.dump(entry, f, indent=2)
    except OSError as error:
        app_log(f"Could not write snapshot log: {error}", "W")
