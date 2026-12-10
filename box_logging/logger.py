from datetime import datetime
import time
from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

file_index = [int(file.stem.split("_")[1]) for file in LOG_DIR.glob("app_*.log")]
next_number = max(file_index, default=0) + 1

_handler = RotatingFileHandler(LOG_DIR / f"app_{next_number}.log", maxBytes=5_000_000, backupCount=3)
_formatter = logging.Formatter("%(asctime)s : %(message)s", "%Y-%m-%d %H:%M:%S")
_handler.setFormatter(_formatter)

_app_logger = logging.getLogger("app")
_app_logger.setLevel(logging.INFO)
_app_logger.addHandler(_handler)

def app_log(message, level="I"):
    _app_logger.info(f"{level} : {message}")
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} : {level} : {message}")

def main(latest, config):
    while True:
        snapshot = latest.snapshot()
        status = snapshot.get("status", {})
        status_msg = f"hat_ok={status.get('hat_ok')}, last_send_ok={status.get('last_send_ok')}"
        app_log(f"Status: {status_msg}")
        time.sleep(config.get("status_log_interval_s", 10))