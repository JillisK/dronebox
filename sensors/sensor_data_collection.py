from sensors.hall_sensor import HallSensor
from sensors.IMU_sensor import MPU6050
from sensors.light_sensor import BH1750
from sensors.temp_sensor import DS18B20


class SensorAcquisition:

    def __init__(self):
        self.imu = None
        self.light = None
        self.hall = None
        self.temperature = None

        try:
            print("Initializing sensors...")

            self.imu = MPU6050()
            print("MPU6050 initialized.")

            self.light = BH1750()
            print("BH1750 initialized.")

            self.hall = HallSensor()
            print("Hall sensor initialized.")

            self.temperature = DS18B20()
            print("DS18B20 initialized.")

            print("All sensors initialized successfully.")

        except Exception:
            self.close()
            raise

    def read_all(self):
        acceleration = self.imu.read_acceleration()
        gyroscope = self.imu.read_gyroscope()
        light = self.light.read_lux()
        magnet = self.hall.is_magnet_detected()
        temperature = self.temperature.read_temperature()

        return {
            "accelerometer_x": acceleration["x"],
            "accelerometer_y": acceleration["y"],
            "accelerometer_z": acceleration["z"],

            "gyroscope_x": gyroscope["x"],
            "gyroscope_y": gyroscope["y"],
            "gyroscope_z": gyroscope["z"],

            "light_lux": light,

            "hall_detected": magnet,

            "temperature_c": temperature
        }

    def close(self):
        for sensor in (
            self.imu,
            self.light,
            self.hall,
            self.temperature
        ):
            if sensor is not None:
                try:
                    sensor.close()
                except Exception as error:  # noqa: BLE001
                    print(f"Error closing sensor: {error}")

        self.imu = None
        self.light = None
        self.hall = None
        self.temperature = None
