import threading
import time
import HAT_handler, sender

latest = {
    "status": {},
    "info": {"box_id": "TEST01"}, #TODO get this from somewhere, config file, also API KEY
}

def main():
    print("Starting HAT handler and sender threads...")
    threading.Thread(target=HAT_handler.main, args=(latest,), daemon=True).start()
    threading.Thread(target=sender.main, args=(latest,), daemon=True).start()
    while True:
        #TODO watchdog
        time.sleep(1)

if __name__ == "__main__":
    main()