"""Dictation: its settings, the shortcut toggle and the history."""
import hotkey
import models
import settings
import trash
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from session_repository import AUDIO_TYPES

from transcriptor import container as c
from transcriptor.api.schemas import DictationSettingsReq

router = APIRouter()


@router.get("/dictation-settings")
def get_dictation_settings():
    return c.dictation_settings_state()


@router.post("/dictation-settings")
def save_dictation_settings(req: DictationSettingsReq):
    previous = settings.load()
    changes = {}
    if req.hotkey is not None:
        try:
            changes["dictation_hotkey"] = hotkey.normalize(req.hotkey)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        if changes["dictation_hotkey"] == "ctrl+alt+v":
            raise HTTPException(422, "Ctrl+Alt+V ya se usa para volver a pegar el último dictado")
    for field, key in (("enabled", "dictation_enabled"), ("paste", "dictation_paste"),
                       ("sounds", "dictation_sounds"), ("language", "dictation_language"),
                       ("retention_days", "dictation_retention_days")):
        if getattr(req, field) is not None:
            changes[key] = getattr(req, field)
    settings.save(changes)
    error = c.register_hotkeys()
    if error and "dictation_hotkey" in changes and changes["dictation_hotkey"] != previous["dictation_hotkey"]:
        settings.save({"dictation_hotkey": previous["dictation_hotkey"]})
        c.register_hotkeys()
        raise HTTPException(409, error)
    c.broadcast({"type": "settings_changed"})
    return c.dictation_settings_state()


@router.post("/dictation/toggle")
def toggle_dictation():
    return {"state": c.dictation.toggle()}


@router.get("/dictations")
def list_dictations(q: str = Query("", max_length=200), page: int = Query(0, ge=0)):
    data = c.dictation_store.list(q, page)
    # A readable model name for the detail; the record keeps the id it was made with.
    data["items"] = [{**item, "model_label": models.short_label(item.get("model")) if item.get("model") else None}
                     for item in data["items"]]
    return data


@router.get("/dictations/{dictation_id}/audio")
def dictation_audio(dictation_id: str):
    try:
        path = c.dictation_store.audio_path(dictation_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc.args[0]))
    return FileResponse(path, media_type=AUDIO_TYPES[path.suffix])


@router.post("/dictations/{dictation_id}/retranscribe")
def retranscribe_dictation(dictation_id: str):
    try:
        return c.dictation.retranscribe(dictation_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc.args[0]))
    except RuntimeError as exc:
        if "Ya se está transcribiendo" in str(exc):
            raise HTTPException(409, str(exc))
        raise HTTPException(500, f"No se pudo transcribir: {exc}")
    except Exception as exc:
        raise HTTPException(500, f"No se pudo transcribir: {exc}")


@router.post("/dictations/{dictation_id}/apply-replacements")
def apply_replacements_to_dictation(dictation_id: str):
    """CHG-020: the saved replacements also fix this dictation's text; the audio is not touched."""
    try:
        record = c.dictation_store.get(dictation_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc.args[0]))
    if dictation_id in c.dictation.retranscribing:
        raise HTTPException(409, "Ya se está transcribiendo este dictado; espera a que termine")
    if not record.get("text"):
        raise HTTPException(409, "Este dictado no tiene texto para corregir")
    try:
        text = c.current_corrections().apply(record["text"])
    except (OSError, UnicodeError):
        raise HTTPException(400, "No se pudieron leer los reemplazos; revísalos en Diccionario")
    changed = text != record["text"]
    if changed:
        record = c.dictation_store.update(dictation_id, text=text)
    label = models.short_label(record.get("model")) if record.get("model") else None
    return {"changed": changed, "record": {**record, "model_label": label}}


@router.delete("/dictations/{dictation_id}")
def delete_dictation(dictation_id: str):
    try:
        c.dictation_store.delete(dictation_id, trash.send_to_trash)
    except KeyError as exc:
        raise HTTPException(404, str(exc.args[0]))
    except OSError as exc:
        raise HTTPException(500, f"No se pudo eliminar el dictado: {exc}")
    return {"ok": True}
