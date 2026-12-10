"""The two windows: pages, show, pin, minimize, close, opacity, drag and exit."""
import threading
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from transcriptor import container as c
from transcriptor.api.schemas import CloseReq, OpacityReq, ShowManagerReq

router = APIRouter()


@router.get("/")
def index():
    return FileResponse(c.BASE / "static" / "index.html")


@router.get("/manager")
def manager_page():
    return FileResponse(c.BASE / "static" / "manager.html")


@router.post('/show-manager')
def show_manager(req: ShowManagerReq | None = None):
    # Opens the main window, optionally on a section (docs/UX-DESIGN.md §2). Only plain hash routes pass.
    route = req.route if req else None
    if route is not None and not c.MANAGER_ROUTE.fullmatch(route):
        raise HTTPException(422, 'Ruta no válida')
    if c.desktop:
        c.desktop.show_manager(route)
    return {'native':c.desktop is not None, 'url':'/manager' + (route or '')}


@router.post('/show-widget')
def show_widget():
    if c.desktop:
        c.desktop.show_widget()
    return {'native':c.desktop is not None, 'url':'/'}


@router.post('/exit')
def exit_application():
    if c.desktop:
        c.desktop.exit()
    return {'ok':c.desktop is not None}


@router.post("/pin")
def pin():
    if c.window is None:
        return {"ok": False, "pinned": False}
    c.window.on_top = not c.window.on_top
    return {"ok": True, "pinned": c.window.on_top}


@router.post("/minimize")
def minimize():
    if c.window is not None:
        c.window.minimize()
    return {"ok": True}


@router.post("/close")
def close(req: CloseReq | None = None):
    if c.window is None:
        return {"ok": False}
    if c.session.state in ("recording", "paused"):
        # CHG-017: ✕ only hides the widget; the meeting keeps recording and the tray says so.
        if c.desktop is not None:
            c.desktop.hide_widget_recording()
        else:
            c.window.hide()
        return {"ok": True, "recording": True}
    worker_busy = c.session.worker is not None and c.session.worker.is_alive()
    pend = c.session.pending_seconds() if worker_busy else 0
    if pend > 0 and not (req and req.force):
        return {"ok": False, "pending": pend}
    c.probe.stop()
    c.session.stop()
    if c.desktop is not None:
        c.window.hide()
    else:
        threading.Thread(target=c.window.destroy, daemon=True).start()
    return {"ok": True}


@router.post("/opacity")
def post_opacity(req: OpacityReq):
    c.set_opacity(req.value)
    return {"ok": True}


@router.post("/drag")
def drag():
    if c.window is None or c.window.native is None or c.dragging.is_set():
        return {"ok": False}
    c.dragging.set()
    hwnd = int(str(c.window.native.Handle))
    threading.Thread(target=c._drag_loop, args=(hwnd,), daemon=True).start()
    return {"ok": True}
