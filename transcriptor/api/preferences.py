"""Ajustes: saved preferences and the output folder."""
import download
import models
import os
import settings
import transcriber
from fastapi import APIRouter, HTTPException

from transcriptor import container as c
from transcriptor.api.schemas import SettingsReq

router = APIRouter()


@router.get("/settings")
def get_settings():
    return {**settings.load(), **c.dict_state(), "effective_output_dir": str(c.output_dir())}


@router.post("/settings")
def post_settings(req: SettingsReq):
    if req.backup_audio is not None:
        if c.session.state not in ("ready", "finished"):
            raise HTTPException(409, "El respaldo se elige antes de iniciar")
        settings.save({"backup_audio": req.backup_audio})
    if req.output_dir is not None:
        try:
            path = c.validate_output(req.output_dir.strip())
        except (OSError, ValueError) as exc:
            raise HTTPException(400, f"No se puede usar esa carpeta: {exc}")
        settings.save({"output_dir": str(path) if req.output_dir.strip() else ""})
    if req.dict_paths is not None:
        settings.save({"dict_paths": req.dict_paths})
        c.current_corrections()
    if req.opacity is not None:
        settings.save({"opacity": max(0.2, min(1.0, req.opacity))})
    if req.opacity_hover is not None:
        settings.save({"opacity_hover": req.opacity_hover})
    if req.download_source in download.SOURCES:
        settings.save({"download_source": req.download_source})
        if req.download_source == "github":
            download.github_only()
    if req.cpu_mode in transcriber.CPU_MODES:
        if c.session.state not in ("ready", "finished"):
            raise HTTPException(409, "Termina la sesión antes de cambiar el uso del procesador")
        settings.save({"cpu_mode": req.cpu_mode})
    for option in ("speech_detection", "unload_models_when_idle"):
        value = getattr(req, option)
        if value is not None:
            settings.save({option: value})
    if req.unload_models_when_idle is not None:
        c.session.unload_if_idle()
    if req.live_partials is not None:
        settings.save({"live_partials": req.live_partials})
        c.session.live = req.live_partials
    if req.model is not None:
        # Saved when chosen, so dictation uses the model the widget shows.
        info = models.resolve(req.model)
        if not info or info.get("download"):
            raise HTTPException(422, "Ese modelo no está disponible; descárgalo primero")
        settings.save({"model": req.model})
    if req.language is not None:
        settings.save({"language": req.language})
    if req.onboarded is not None:
        settings.save({"onboarded": req.onboarded})
    if req.call_suggest is not None:
        settings.save({"call_suggest": req.call_suggest})
    if req.call_ignore is not None:
        # Only removes apps from the list (Quitar); adding happens from the suggestion window.
        current = settings.load()["call_ignore"]
        settings.save({"call_ignore": [name for name in current if name in req.call_ignore]})
    c.broadcast({"type": "settings_changed"})
    return get_settings()


@router.post("/browse-output")
def browse_output():
    if c.window is None:
        return {"path": None}
    import webview
    res = c.window.create_file_dialog(webview.FileDialog.FOLDER)
    return {"path": res[0] if res else None}


@router.post("/open-output")
def open_output():
    try:
        os.startfile(c.output_dir())
    except OSError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True}
