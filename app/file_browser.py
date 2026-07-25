import os
from datetime import datetime


def list_directory(path):

    try:

        items = []

        for item in os.listdir(path):

            full_path = os.path.join(path, item)

            stat = os.stat(full_path)

            items.append({

                "name": item,

                "path": full_path,

                "type": "Folder" if os.path.isdir(full_path) else "File",

                "size": (
                    os.path.getsize(full_path)
                    if os.path.isfile(full_path)
                    else None
                ),

                "modified": datetime.fromtimestamp(
                    stat.st_mtime
                ).isoformat()

            })

        items.sort(
            key=lambda x: (
                x["type"] != "Folder",
                x["name"].lower()
            )
        )

        return {

            "success": True,

            "path": path,

            "items": items

        }

    except Exception as e:

        return {

            "success": False,

            "error": str(e)

        }