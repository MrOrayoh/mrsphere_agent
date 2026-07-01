import requests

from app.config import SERVER


def send_heartbeat(data):

    response = requests.post(

        f"{SERVER}/agent/heartbeat",

        json=data,

        timeout=10

    )

    print(response.status_code)

    return response.json()