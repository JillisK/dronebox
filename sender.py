import time
import requests

fake_msg = {"boxid": "TEST01", "time": time.time(), "lat": 40.1234, "lon": -74.5678, "temperature": 25.5, "humidity": 60}

URL = "https://handydashboard.com/api"
TESTURL= "https://httpbin.org/post"

def main():

    next_send = time.monotonic()
    while True:
        next_send += 10
        time.sleep(max(0, next_send - time.monotonic()))
        r = requests.post(TESTURL, json={"readings": [fake_msg]}, headers={"Authorization": "Bearer test"}, timeout=8)
        print(r.status_code, r.text)

if __name__ == "__main__":
	main()
