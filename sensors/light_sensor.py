import time

import smbus2


class BH1750:
    ADDRESS = 0x23

    POWER_ON = 0x01
    RESET = 0x07
    CONTINUOUS_HIGH_RES_MODE = 0x10

    def __init__(self, bus=1):
        self.bus = smbus2.SMBus(bus)

        self.bus.write_byte(self.ADDRESS, self.POWER_ON)
        self.bus.write_byte(self.ADDRESS, self.RESET)
        self.bus.write_byte(
            self.ADDRESS,
            self.CONTINUOUS_HIGH_RES_MODE
        )

        time.sleep(0.2)

    def read_lux(self):
        read = smbus2.i2c_msg.read(self.ADDRESS, 2)
        self.bus.i2c_rdwr(read)

        data = list(read)
        raw_value = (data[0] << 8) | data[1]

        return raw_value / 1.2

    def close(self):
        self.bus.close()
