from gpiozero import DigitalInputDevice


class HallSensor:

    def __init__(self, pin=27):
        self.sensor = DigitalInputDevice(
            pin,
            pull_up=None,
            active_state=False
        )

    def is_magnet_detected(self):
        return self.sensor.is_active

    def close(self):
        self.sensor.close()
