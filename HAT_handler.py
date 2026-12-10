import time
import serial
from datetime import datetime, timezone
import termios
from box_logging.logger import app_log

KNOTS_TO_MPS = 0.5144

def read_reply(hat, command="", timeout=2):
    """Read reply lines until OK or an error, without the echo."""
    lines = []
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        line = hat.readline().decode(errors="replace").strip()
        if not line or line == command:
            continue
        lines.append(line)
        if line in ("OK", "ERROR") or line.startswith(("+CME ERROR", "+CMS ERROR")):
            break
    return lines

def send_at(hat, command, timeout=2):
    hat.reset_input_buffer()
    hat.write((command + "\r").encode())
    return read_reply(hat, command, timeout)

def send_sms(hat, phone, message, timeout=10):
    """Send an SMS message using the HAT."""
    position = message.get("position") 
    if position is None:
        text = "No position information available."
    elif position["fix"] == "none":
        text = f"Last known box location: {position['lat']:.6f}, {position['lon']:.6f}."
    else:
        text = f"Current box location: {position['lat']:.6f}, {position['lon']:.6f}"

    reply = send_at(hat, f'AT+CMGS="{phone}"')
    if ">" not in reply:
        return False
    
    hat.write((text + "\x1A").encode())  # Ctrl+Z to send
    reply = read_reply(hat, timeout=timeout)
    if "OK" in reply:
        return True
    app_log(f"Failed to send SMS: {reply}", level="W")
    return False

def split_gnss_info(info_str):
    """Split the GNSS information string into its components."""
    if not info_str or not info_str.strip().startswith("+CGNSSINFO:"):
        return None

    # Keep only the first line (drops the OK after it), remove the prefix, split by commas
    line = info_str.strip().splitlines()[0]
    components = [comp.strip() for comp in line[len("+CGNSSINFO:"):].split(",")]

    # The HAT always sends 16 fields. The first one is empty when there is no fix.
    if len(components) != 16 or components[0] == "":
        return None

    return {
        "fix_mode": components[0],
        "gps_sats": components[1],
        "glonass_sats": components[2],
        "beidou_sats": components[3],
        "latitude": components[4],
        "lat_direction": components[5],
        "longitude": components[6],
        "lon_direction": components[7],
        "date": components[8],
        "utc_time": components[9],
        "altitude": components[10],
        "speed": components[11],
        "course": components[12],
        "pdop": components[13],
        "hdop": components[14],
        "vdop": components[15],
    }

def latlon_conversion(text, direction):
    if direction not in ("N", "S", "E", "W"):
        raise ValueError(f"unknown direction {direction!r}")
    value = float(text)
    degrees = int(value // 100)
    minutes = value - degrees * 100
    result = degrees + minutes / 60
    if direction in ("S", "W"):
        result = -result
    return round(result, 6)

def convert_gnss_info(info):
    try:
        time_text = info["utc_time"].split(".")[0]
        position_time = datetime.strptime(info["date"] + time_text, "%d%m%y%H%M%S")
        return {
            "fix": f"{info['fix_mode']}d",
            "lat": latlon_conversion(info["latitude"], info["lat_direction"]),
            "lon": latlon_conversion(info["longitude"], info["lon_direction"]),
            "position_time": position_time.replace(tzinfo=timezone.utc).isoformat(),
            "altitude_m": float(info["altitude"]) if info["fix_mode"] == "3" else None,
            "speed_mps": round(float(info["speed"]) * KNOTS_TO_MPS, 2),
            "satellites": int(info["gps_sats"]) + int(info["glonass_sats"]) + int(info["beidou_sats"]),
            "course": float(info["course"]) if info["course"] else None,
            "hdop": float(info["hdop"]) if info["hdop"] else None,
            "pdop": float(info["pdop"]) if info["pdop"] else None,
            "vdop": float(info["vdop"]) if info["vdop"] else None,
        }
    except ValueError:
        return None

def get_gnss_info(hat):
    """Get GNSS information from the HAT."""
    rec_lines = send_at(hat, "AT+CGNSSINFO")
    if not rec_lines or rec_lines[0] == "ERROR":
        return None
    return rec_lines[0]

def setup_hat(hat):
    """Check the HAT answers and turn GNSS on. Returns True when the HAT is ready."""
    if "OK" not in send_at(hat, "AT"):
        return False

    status = send_at(hat, "AT+CGPS?")
    if status and status[0].startswith("+CGPS: 0"):
        send_at(hat, "AT+CGPS=1")
    send_at(hat, "AT+CMGF=1")

    return True

def main(latest, config, sms_needed):
    # send_sms(hat, number, msg, config["sms_interval_s"])
    old_info = None
    while True: #TODO sms queue check and send
        try:
            with serial.Serial(config["serial_port"], 115200, timeout=1) as hat:
                if setup_hat(hat): 
                    last_GNSStime = 0
                    while True:
                        if time.monotonic() - last_GNSStime > 2: 
                            reply = get_gnss_info(hat)
                            latest.update("status", hat_ok=reply is not None)
                            info = split_gnss_info(reply)
                            position = convert_gnss_info(info) if info else None
                            if position:
                                latest.set("position", position)
                                old_info = {**position, "fix": "none"}
                                app_log(f"New position: fix:{position['fix']}, lat:{position['lat']}, lon:{position['lon']}, alt:{position['altitude_m']}")
                            else:
                                latest.set("position", old_info)
                                if old_info is not None:
                                    app_log(f"No fix, using last known position: fix:{old_info['fix']}, lat:{old_info['lat']}, lon:{old_info['lon']}, alt:{old_info['altitude_m']}", level="W")
                                else:
                                    app_log("No fix yet, no known position", level="W")                            
                            last_GNSStime = time.monotonic()

                        if sms_needed.is_set():
                            sms_needed.clear()
                            sms_message = latest.snapshot()
                            if send_sms(hat, config["phone_number"], sms_message):
                                app_log("SMS sent successfully")
                            else:
                                app_log("Failed to send SMS", level="W")
                        time.sleep(0.5)
                else:
                    app_log("HAT does not answer", level="E")
                    latest.set("position", old_info)
                    latest.update("status", hat_ok=False)

        except (serial.SerialException, OSError, termios.error) as e:
            app_log(f"Problem with the HAT:{e}", level="E")
            latest.set("position", old_info)
            latest.update("status", hat_ok=False)

        time.sleep(5)

if __name__ == "__main__":
    import threading
    from main import SharedLatest, load_config

    test_config = load_config()

    test_latest = SharedLatest({"status": {}, "info": {"box_id": test_config["box_id"]}})
    main(test_latest, test_config, sms_needed=threading.Event())