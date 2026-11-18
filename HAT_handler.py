import time
import serial

def send_at(hat, command, timeout=5):
    """Send one AT command and return the reply lines, without the echo."""
    hat.reset_input_buffer()
    hat.write((command + "\r").encode())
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
    return True

def main(latest):
    old_info = None
    while True:
        try:
            with serial.Serial("/dev/ttyUSB2", 115200, timeout=1) as hat:
                if setup_hat(hat):
                    while True:
                        reply = get_gnss_info(hat)  
                        info = split_gnss_info(reply)
                        if info:                        
                            latest["position"] = info
                            old_info = {**info, "fix_mode": "none"} 
                            print("New position:", info)
                        else:
                            latest["position"] = old_info
                            print("No fix, using last known position:", old_info)
                        time.sleep(2)
                else:
                    print("HAT does not answer")
                    latest["position"] = old_info

        except (serial.SerialException, OSError) as e:
            print("Problem with the HAT:", e)
            latest["position"] = old_info

        time.sleep(5)

if __name__ == "__main__":
    test_latest = {
        "status": {},
        "info": {"box_id": "TEST01"},
    }
    main(test_latest)
