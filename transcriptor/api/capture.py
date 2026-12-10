"""Live capture: start, pause and stop a meeting, sources and devices, models, markers and the audio check."""
import audio
import download
import json
import models
import os
import settings
import threading
import transcriber
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from session_repository import AUDIO_TYPES

from transcriptor import container as c
from transcriptor.api.schemas import BackupReq, DiscretionReq, MarkerReq, PreparationReq, SourceReq, StartReq

router = APIRouter()


@router.get("/models")
def list_models():
    out = []
    for m in models.discover():
        whisper = m["engine"] == "whisper"
        turbo = whisper and models.is_turbo(m["id"])
        slow = not c.GPU and whisper and not turbo and not models.is_english_only(m["id"])
        label = m["label"]
        if not c.GPU and turbo:
            label += " — más preciso, con algo de atraso sin GPU"
        elif slow:
            label += " — lento sin GPU"
        out.append({"id": m["id"], "label": label, "engine": m["engine"], "slow": slow,
                    "turbo": turbo, "download": m.get("download"), "source": m.get("source", ""),
                    "mb": download.SPECS.get(m.get("download") or "", {}).get("mb")})
    return {"gpu": c.GPU, "models": out, "cpu_modes": transcriber.CPU_MODES, "sources": download.SOURCES,
            "cores": os.cpu_count()}


@router.post("/download/{key}")
def start_download(key: str):
    if key not in download.SPECS:
        return {"ok": False}
    if key in c.downloading:
        return {"ok": True, "already": True}
    c.downloading[key] = True
    spec = download.SPECS[key]

    def progress(mb, total):
        c.broadcast({"type": "download", "key": key, "mb": int(mb), "total": total,
                   "text": f"Descargando {spec['label']}… {int(mb):,} / {total:,} MB".replace(",", ".")})

    def run():
        try:
            path = download.download(key, progress, log=lambda m: c.broadcast(
                {"type": "download", "key": key, "text": m.replace("[descarga] ", "")}),
                source=c.download_source())
            c.broadcast({"type": "download", "key": key, "done": True, "select": path.name,
                       "text": f"{spec['label']} descargado. Ya no se vuelve a descargar."})
        except Exception as exc:
            c.broadcast({"type": "download", "key": key, "error": True,
                       "text": f"No se pudo descargar {spec['label']}: {exc}"})
        finally:
            c.downloading.pop(key, None)

    threading.Thread(target=run, daemon=True).start()
    return {"ok": True}


@router.post("/start")
def start(req: StartReq):
    saved = settings.load()
    if req.model is None:
        req.model = saved["model"]
    if req.language is None:
        req.language = saved["language"]
    with c.session.lock:
        try:
            c.probe.stop()
        except RuntimeError as exc:
            raise HTTPException(409, str(exc))
        result = c.session.begin(req)
    settings.save({"language": req.language, "model": req.model, "backup_audio": c.session.backup_enabled,
                   "template": c.session.template, "draft_context": "", "draft_title": "Reunión"})
    return result


@router.post("/stop")
def stop():
    return c.session.stop()


@router.post("/pause")
def pause():
    return c.session.pause()


@router.post("/resume")
def resume():
    return c.session.resume()


@router.post("/new-session")
def new_session():
    return c.session.new_session()


@router.post("/backup")
def toggle_backup(req: BackupReq):
    return c.session.set_backup(req.enabled)


@router.post("/discretion")
def discretion(req: DiscretionReq):
    c.discreet = req.enabled
    if c.discreet:
        c.probe.stop()
    if c.desktop:
        c.desktop.set_compact(c.discreet)
    message = {"type": "discretion", "enabled": c.discreet}
    c.broadcast(message)
    return message


@router.post("/probe/start")
def probe_start():
    with c.session.lock:
        if c.session.state not in ("ready", "finished"):
            raise HTTPException(409, "La prueba solo está disponible antes de iniciar")
        try:
            return c.probe.start(c.session.sources)
        except RuntimeError as exc:
            raise HTTPException(409, str(exc))


@router.post("/probe/stop")
def probe_stop():
    try:
        return c.probe.stop()
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))


@router.post("/markers")
def add_marker(req: MarkerReq):
    return c.session.marker(req.text.strip() or None)


@router.patch("/markers/{marker_id}")
def edit_marker(marker_id: str, req: MarkerReq):
    return c.change_marker(marker_id, req.text.strip() or "Marcador")


@router.delete("/markers/{marker_id}")
def delete_marker(marker_id: str):
    return c.change_marker(marker_id, None)


@router.get('/preparation')
def preparation():
    return c.preparation_state()


@router.post('/preparation')
def save_preparation(req: PreparationReq):
    with c.session.lock:
        if c.session.state not in ('ready','finished'):
            raise HTTPException(409, 'La preparación se fija antes de iniciar la grabación')
        if req.template not in c.analysis.templates:
            raise HTTPException(400, 'Formato de análisis desconocido')
        settings.save({'draft_title':req.title.strip() or 'Reunión', 'draft_context':req.context,
                       'backup_audio':req.backup_audio, 'template':req.template})
    c.broadcast({'type':'preparation', **preparation()})
    return preparation()


@router.get("/session-data")
def session_data():
    with c.session.lock:
        parts = []
        if c.session.archive_path and c.session.archive_path.is_file():
            data = json.loads(c.session.archive_path.read_text(encoding='utf-8'))
            for index, part in enumerate(data.get('parts', [])):
                part = dict(part)
                path = c.safe_audio_path(part['file'])
                part['available'] = path.is_file()
                part['url'] = f"/session-audio/{c.session.session_id}/{index}"
                parts.append(part)
        return {**c.session.snapshot(), 'history': list(c.session.history), 'parts': parts}


@router.get("/session-audio/{session_id}/{index}")
def session_audio(session_id: str, index: int):
    with c.session.lock:
        if c.session.state != 'finished' or c.session.session_id != session_id:
            raise HTTPException(409, "Audio disponible solo al terminar la sesión actual")
        data = session_data()
        if index < 0 or index >= len(data['parts']):
            raise HTTPException(404, "Parte de audio no encontrada")
        path = c.safe_audio_path(data['parts'][index]['file'])
        if not path.is_file():
            raise HTTPException(404, "Falta el archivo de audio")
        return FileResponse(path, media_type=AUDIO_TYPES[path.suffix])


@router.get("/devices")
def devices():
    return audio.list_devices()


@router.get("/sources")
def get_sources():
    return c.session.sources_state()


@router.post("/source")
def post_source(req: SourceReq):
    if req.source not in ("Yo", "Otros"):
        return {"ok": False}
    with c.session.lock:
        try:
            c.probe.stop()
        except RuntimeError as exc:
            raise HTTPException(409, str(exc))
        return c.session.set_source(req.source, req.enabled, req.device_id)


@router.post("/import-model")
def import_model():
    """Elige un .zip con el selector de archivos y lo instala en modelos/."""
    if c.window is None:
        return {"ok": False, "text": "Solo disponible en la ventana de la app"}
    import webview
    res = c.window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=False,
                                    file_types=("Modelo (*.zip)", "Todos (*.*)"))
    if not res:
        return {"ok": False}
    try:
        c.broadcast({"type": "status", "text": "Importando modelo… (puede tardar un minuto)"})
        path = download.import_zip(res[0])
    except Exception as exc:
        return {"ok": False, "text": f"No se pudo importar: {exc}"}
    return {"ok": True, "select": path.name, "text": f"Modelo importado en modelos/{path.name}"}


@router.post("/open")
def open_file():
    target = c.session.path if c.session.path else c.output_dir()
    os.startfile(target)
    return {"ok": True}
