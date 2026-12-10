"""Transcriptor de reuniones local: python app.py (ventana propia) o python app.py --browser

Arranque (docs/ARCHITECTURE.md): crea la app FastAPI, monta los routers de transcriptor/api y abre las ventanas.
La configuración y el estado compartido viven en transcriptor/container.py.
"""
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from transcriptor import container as c
from transcriptor.api import ROUTERS

app = FastAPI(lifespan=c.lifespan)
app.mount("/static", StaticFiles(directory=c.BASE / "static"), name="static")


@app.middleware("http")
async def revalidate_pages(request, call_next):
    """CHG-021: after an update the window must not mix cached scripts with new pages.
    no-cache still lets the browser reuse a file, but only after the server confirms it (ETag)."""
    response = await call_next(request)
    if request.url.path in ("/", "/manager") or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


for router in ROUTERS:
    app.include_router(router)


def free_port(start):
    for port in range(start, start + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No hay puertos libres")


def serve(port):
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


def run_window(url, port):
    import webview
    from desktop import Desktop
    threading.Thread(target=serve, args=(port,), daemon=True).start()
    while True:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.1)
    def drain():
        if c.session.worker:
            c.session.worker.join()
    c.desktop = Desktop(url, lambda: c.session.stop(), drain,
                        lambda: c.analysis_queue.stop() if c.analysis_queue else None, lambda: c.probe.stop(),
                        toggle_dictation=c.dictation.toggle,
                        dictation_label=lambda: c.hotkey.format_spec(c.settings.load()["dictation_hotkey"]),
                        work_area=c.paste.foreground_work_area,
                        capturing=lambda: c.session.state in ("recording", "paused"))
    c.window = c.desktop.widget
    c.window.events.shown += lambda: c.set_opacity(c.settings.load()["opacity"])
    c.desktop.start_tray()
    c.calls.source = c.call_detector.default_source()
    c.calls.start()
    # A fixed profile: the default private one is a temp folder that WebView2 still locks on exit.
    webview.start(private_mode=False, storage_path=str(c.BASE / "state" / "webview"))
    drain()
    if c.analysis_queue:
        c.analysis_queue.stop()
    # Everything is saved. Skip interpreter finalization: WinForms/WebView2 threads may still
    # call into Python through pythonnet and crash with NullReferenceException.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)


if __name__ == "__main__" and c.ARGS.download:
    c.download.cli(c.ARGS.download, c.download_source())
    sys.exit(0)

if __name__ == "__main__" and c.ARGS.import_zip:
    c.download.cli_import(c.ARGS.import_zip)
    sys.exit(0)

if __name__ == "__main__":
    port = free_port(c.ARGS.port)
    url = f"http://127.0.0.1:{port}"
    print(f"[transcriptor] {url}")
    if c.ARGS.browser or c.ARGS.no_browser:
        if not c.ARGS.no_browser:
            threading.Timer(1.2, lambda: webbrowser.open(url)).start()
        serve(port)
    else:
        try:
            run_window(url, port)
        except ImportError:
            print("[transcriptor] pywebview no está instalado; abriendo en el navegador.")
            threading.Timer(1.2, lambda: webbrowser.open(url)).start()
            serve(port)
