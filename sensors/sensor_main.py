import time

from box_logging.logger import app_log
from sensors.sensor_data_collection import SensorAcquisition


def main(latest):
    sensors = None

    try:
        # Initialize all sensors
        sensors = SensorAcquisition()

        app_log("Sensor acquisition started.")
        latest.update("status", sensors_ok = True)

        while True:
            # Collect readings from all sensors
            readings = sensors.read_all()

            # Pass readings to the shared dictionary
            latest.set("sensors", readings)

            # Display readings in terminal
            app_log(f"Sensor readings: {readings}")

            time.sleep(1)

    except KeyboardInterrupt:
        app_log("Sensor acquisition stopped.", "I")

    finally:
        latest.update("status", sensors_ok = False)

        if sensors is not None:
            sensors.close()
            app_log("All sensors closed.", "I")


if __name__ == "__main__":
    import threading

    from main import SharedLatest, load_config

    test_config = load_config()

    test_latest = SharedLatest({"status": {}, "info": {"box_id": test_config["box_id"]}})
    main(test_latest, test_config, sms_needed=threading.Event())
