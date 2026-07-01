from fastapi import APIRouter

router = APIRouter()


@router.post("/heartbeat")
def heartbeat(device: dict):
    print(device)

    return {
        "status": "connected"
    }