import time

from app.collector import collect_system_information
from app.heartbeat import send_heartbeat
from app.config import HEARTBEAT_INTERVAL


def start_agent():

    print("MrSphere Agent Started...")

    while True:

        try:

            info = collect_system_information()

            response = send_heartbeat(info)

            print(response)

        except Exception as e:

            print(f"Error: {e}")

        time.sleep(HEARTBEAT_INTERVAL)