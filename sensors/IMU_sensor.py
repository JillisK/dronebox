import time

import smbus2


class MPU6050:
    ADDRESS = 0x68

    PWR_MGMT_1 = 0x6B
    ACCEL_XOUT_H = 0x3B
    GYRO_XOUT_H = 0x43

    def __init__(self, bus=1):
        self.bus = smbus2.SMBus(bus)

        # Wake up MPU6050
        self.bus.write_byte_data(
            self.ADDRESS, self.PWR_MGMT_1, 0
        )

        time.sleep(0.1)

    def _read_word(self, register):
        high = self.bus.read_byte_data(self.ADDRESS, register)
        low = self.bus.read_byte_data(self.ADDRESS, register + 1)

        value = (high << 8) | low

        if value >= 32768:
            value -= 65536

        return value

    def read_acceleration(self):
        scale = 16384.0

        return {
            "x": self._read_word(0x3B) / scale,
            "y": self._read_word(0x3D) / scale,
            "z": self._read_word(0x3F) / scale
        }

    def read_gyroscope(self):
        scale = 131.0

        return {
            "x": self._read_word(0x43) / scale,
            "y": self._read_word(0x45) / scale,
            "z": self._read_word(0x47) / scale
        }

    def close(self):
        self.bus.close()
