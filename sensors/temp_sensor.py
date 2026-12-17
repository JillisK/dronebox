from pathlib import Path


class DS18B20:

    def __init__(self):
        devices = sorted(
            Path('/sys/bus/w1/devices').glob('28-*')
        )

        if not devices:
            raise RuntimeError(
                'No DS18B20 detected. Check wiring and 1-Wire configuration.'
            )

        if len(devices) > 1:
            raise RuntimeError(
                'Multiple DS18B20 sensors detected; select a device explicitly.'
            )

        self.device_file = devices[0] / 'w1_slave'

    def read_temperature(self):
        lines = self.device_file.read_text().splitlines()

        if len(lines) < 2 or not lines[0].strip().endswith('YES'):
            raise RuntimeError(
                'DS18B20 reading failed CRC validation.'
            )

        _, separator, value = lines[1].partition('t=')

        if not separator:
            raise RuntimeError(
                'DS18B20 temperature value missing.'
            )

        return int(value.strip()) / 1000.0

    def close(self):
        # No persistent file or GPIO handle to close.
        pass
