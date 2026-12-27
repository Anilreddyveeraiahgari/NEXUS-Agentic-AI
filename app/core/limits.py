from collections import deque
from contextlib import asynccontextmanager
from time import monotonic

from fastapi import HTTPException


requests = {}
active = False

WINDOW = 3600
MAX_TRACKED_CLIENTS = 2000


@asynccontextmanager
async def chat_slot(client_id: str, limit: int):

    global active

    now = monotonic()

    for key, queue in list(requests.items()):
        while queue and now - queue[0] >= WINDOW:
            queue.popleft()

        if not queue:
            requests.pop(key, None)

    if active:
        raise HTTPException(
            status_code=429,
            detail="NEXUS is busy. Please try again shortly.",
            headers={"Retry-After": "10"},
        )

    if client_id not in requests:
        if len(requests) >= MAX_TRACKED_CLIENTS:
            raise HTTPException(
                status_code=503,
                detail="Service capacity reached.",
            )

        requests[client_id] = deque()

    queue = requests[client_id]

    if len(queue) >= limit:
        raise HTTPException(
            status_code=429,
            detail="Hourly message limit reached.",
        )

    queue.append(now)
    active = True

    try:
        yield
    finally:
        active = False
