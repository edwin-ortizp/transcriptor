"""App state for the windows (/info), diagnostics and the live channel (/ws)."""
import diagnostics
import settings
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from transcriptor import container as c

router = APIRouter()


@router.get('/diagnostics')
def get_diagnostics():
    return diagnostics.run(c.local_spelling.load, c.output_dir)


@router.get("/info")
def info():
    version = c.code_version()
    return {"window": c.window is not None, "pinned": bool(getattr(c.window, "on_top", False)),
            "onboarding": c.FIRST_RUN and not settings.load()["onboarded"], **c.dict_state(),
            "version": c.STARTED_VERSION, "stale": version != c.STARTED_VERSION}


@router.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    c.clients.add(websocket)
    with c.session.lock:
        initial = {**c.session.snapshot(), "history": list(c.session.history), "discreet": c.discreet}
    await websocket.send_json(initial)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        c.clients.discard(websocket)
