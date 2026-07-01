import subprocess
import os


def execute_command(command):

    if command == "restart":

        print("Restart command received.")

        os.system("shutdown /r /t 0")

        return "Restart command executed."

    elif command == "shutdown":

        print("Shutdown command received.")

        os.system("shutdown /s /t 0")

        return "Shutdown command executed."

    elif command == "lock":

        print("Lock command received.")

        os.system("rundll32.exe user32.dll,LockWorkStation")

        return "Lock command executed."

    else:

        try:

            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True
            )

            if result.stdout:

                return result.stdout

            return result.stderr

        except Exception as e:

            return str(e)