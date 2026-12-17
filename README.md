# Dronebox

Software for the Raspberry Pi in the dronebox. All parts of the program share one dictionary, `latest`. Every few seconds the sender sends the contents of `latest` to the server over 4G.

This README explains how to connect your own part (for example a sensor program) to:

1. the **logging** (`app_log`)
2. the **shared data** (`latest`)

## Getting started

Some packages come from `apt` instead of pip: GTK 4 for the touchscreen, and the GPIO and I2C libraries for the sensors. Install them once on each Pi:

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 python3-gpiozero python3-lgpio python3-smbus2
```

Then create the virtual environment **with** `--system-site-packages`, so it can also use those apt packages:

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # fill in BOX_ID, SERVER_URL, API_KEY and PHONE_NUMBER
.venv/bin/python main.py
```

Already have a `.venv` without it? Set `include-system-site-packages = true` in `.venv/pyvenv.cfg`.

Always start from the root folder of the repo, otherwise Python cannot find `box_logging`, `sensors` and `UI`. `.env` is not in git; each Pi has its own copy.

`requirements.txt` only lists the pip packages inside `.venv`. After installing a new pip package, update it with `--local`, otherwise all apt packages end up in it too:

```bash
.venv/bin/pip freeze --local > requirements.txt
```

## Logging

Use `app_log` for all messages instead of `print`:

```python
from box_logging.logger import app_log

app_log("Sensor started")                              # information
app_log("Temperature out of range", level="W")         # warning
app_log(f"Sensor does not respond: {e}", level="E")    # error
```

| Level | Meaning |
|---|---|
| `"I"` (default) | Information: everything works as expected |
| `"W"` | Warning: something is wrong, but the program carries on |
| `"E"` | Error: a part is not working |

What happens:

- Every message goes to the terminal **and** to a log file, with the date and time in front:
  `2026-12-17 14:03:12 : W : Temperature out of range`
- The log files are in `box_logging/logs/` (not in git).
- Each start writes one new log file with a higher number: `app_1.log`, `app_2.log`, and so on. That file keeps growing for as long as the program runs.
- Old files are never deleted, so check the free space on the SD card now and then (`df -h`).
- Every program that imports the logger gets its own number, including test runs of `fake_box.py` or `HAT_handler.py` on their own.
- The logger also writes a status line every 10 seconds (`hat_ok`, `last_send_ok`). The interval is `status_log_interval_s` in `config.json`.

## Sharing data through `latest`

`latest` is one dictionary shared by all parts. Never change it directly (`latest["x"] = ...`). Only use these three functions; they make sure two parts never write at the same time.

| Function | What it does |
|---|---|
| `latest.update(key, field=value, ...)` | Adds or changes fields in block `key`. Other fields in that block stay. If the block does not exist yet, it is created. |
| `latest.set(key, value)` | Replaces the whole block `key` with `value`. |
| `latest.snapshot()` | Returns a copy of everything. Changing that copy does not change `latest`. |

### Example

```python
latest.update("temperature", value_c=4.2, max_c=8.0)
latest.update("temperature", value_c=4.5)     # max_c stays 8.0

latest.set("temperature", {"value_c": 4.5})   # max_c is now gone

data = latest.snapshot()
print(data["temperature"]["value_c"])
```

### Existing blocks

| Block | Filled by | Sent to the server? |
|---|---|---|
| `info` | `main.py` (`box_id`) and the sender (`time`, `msg_id`) | yes |
| `position` | HAT handler (GPS position) | yes |
| `status` | every part: whether it works (`hat_ok`, `last_send_ok`, `temperature_sensor_ok`, ...) | **no**, only for the box itself |
| your own block | your part | yes |

Rules:

- **Everything except `status` is sent to the server** and stored there in full. A new block does not need to be registered anywhere else.
- **Only write to blocks and fields you created yourself.** If you change or `set` something another part made, you may overwrite or remove its data by accident.
- The one exception is `status`: every part adds its own fields there, because `status` holds the state of all systems. Start your fields with the name of your part, and never touch fields of other parts: `latest.update("status", temperature_sensor_ok=False)`.
- Give your own block a clear name (for example `temperature`).
- Put the unit in the field name: `value_c`, `pressure_hpa`, `humidity_pct`.
- Only use values that fit in JSON: numbers, text, `True`/`False`, `None`, lists and dictionaries.
- Use `update` for single readings. Only use `set` when you replace the whole block at once.

## Example: a sensor part

A sensor part reads its sensor in a loop, puts the reading in its own block and its health in `status`, and logs problems with `app_log`:

```python
import time

from box_logging.logger import app_log

while True:
    try:
        value = read_sensor()          # your own code
        latest.update("temperature", value_c=value)
        latest.update("status", temperature_sensor_ok=True)
    except Exception as e:
        app_log(f"Temperature sensor: {e}", level="E")
        latest.update("status", temperature_sensor_ok=False)
    time.sleep(2)
```
