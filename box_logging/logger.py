import json
import time
from datetime import datetime, timezone
from pathlib import Path
import os

def main(latest, config, sms_needed):
    LOG_DIR = Path(__file__).resolve().parent / "logs"
    LOG_DIR.mkdir(exist_ok=True)
    log_path = LOG_DIR / "logfile.log"

    while True:
        try:
            snapshot = latest.snapshot()
            snapshot["logged_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            line = json.dumps(snapshot, default=str)
            with open(log_path, "a") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
        except Exception as e:
            print("Error writing to log file:", e)
        time.sleep(10)