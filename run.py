import time
import requests

from app.system_info import get_system_info
from app.command_handler import execute_command

SERVER = "http://127.0.0.1:8000"

while True:

    try:

        info = get_system_info()

        response = requests.post(
            f"{SERVER}/agent/heartbeat",
            json=info
        )

        print(response.status_code)
        print(response.json())

        # Poll the backend for commands with debugging
        response = requests.get(
            f"{SERVER}/commands/poll/{info['ip_address']}"
        )

        print("Poll Response:", response.json())

        # Step 181: Extract the poll response dictionary, command ID, and actual command string
        poll = response.json()
        command_id = poll.get("id")
        command = poll.get("command")

        print("Received Command:", command)

        # Step 181: If a command is found, execute it and send the result back to the server
        if command:

            print("Executing command...")

            output = execute_command(command)

            if isinstance(output, dict) and output.get("success"):

                requests.post(

                    f"{SERVER}/terminal/file-output",

                    json={

                        "id": command_id,

                        "filename": output["filename"],

                        "data": output["data"]

                    }

                )

            else:

                requests.post(

                    f"{SERVER}/terminal/output",

                    json={

                        "id": command_id,

                        "output": str(output)

                    }

                )

    except Exception as e:
        print(e)

    time.sleep(5)