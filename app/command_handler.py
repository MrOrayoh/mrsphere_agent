import subprocess
import os
import shutil
import base64
from app.file_browser import list_directory


def download_file(path): 

    try:

        if not os.path.exists(path):

            return {
                "success": False,
                "error": "File does not exist: " + path
            }

        with open(path, "rb") as file:

            data = base64.b64encode(
                file.read()
            ).decode()

        return {
            "success": True,
            "filename": os.path.basename(path),
            "data": data
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }


def execute_command(command):

    print("COMMAND:", repr(command))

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

    elif command.startswith("delete "):

        path = command[7:]

        try:

            if os.path.isdir(path):

                shutil.rmtree(path)

            else:

                os.remove(path)

            return f"Deleted: {path}"

        except Exception as e:

            return str(e)

    elif command.startswith("mkdir "):

        path = command[6:]

        try:

            os.makedirs(path)

            return f"Folder created: {path}"

        except Exception as e:

            return str(e)

    elif command.startswith("rename "):

        parts = command.split("|")

        old = parts[1]

        new = parts[2]

        try:

            os.rename(
                old,
                new
            )

            return f"Renamed {old} to {new}"

        except Exception as e:

            return str(e)

    elif command.startswith("download "):

        path = command[9:].strip()

        print("Download path:", path)
        print("Exists:", os.path.exists(path))

        result = download_file(path)

        print("Download result:", result)

        return result

    else:

        if command.startswith("ls "):

            print("LS BLOCK EXECUTED")

            path = command[3:]

            return list_directory(path)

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