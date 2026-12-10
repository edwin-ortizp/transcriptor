"""Call suggestion (CHG-015): what the detector saw and what the person chose."""
import settings
from fastapi import APIRouter, HTTPException

from transcriptor import container as c
from transcriptor.api.schemas import StartReq
from transcriptor.api.capture import new_session
from transcriptor.api.capture import start

router = APIRouter()


@router.get('/call')
def get_call():
    return c.calls.state()


@router.post('/call/record')
def record_call():
    title = c.calls.record()
    if title is None:
        raise HTTPException(409, 'La sugerencia ya no está disponible')
    if c.desktop:
        c.desktop.show_widget()
    if c.session.state == "finished":
        new_session()
    try:
        result = start(StartReq(title=title))
    except HTTPException:
        c.calls.answer_end()
        raise
    return result


@router.post('/call/dismiss')
def dismiss_call():
    c.calls.dismiss()
    return c.calls.state()


@router.post('/call/ignore')
def ignore_call():
    app_name = c.calls.ignore()
    if app_name:
        ignored = settings.load()["call_ignore"]
        if app_name not in ignored:
            settings.save({"call_ignore": [*ignored, app_name]})
            c.broadcast({"type": "settings_changed"})
    return c.calls.state()


@router.post('/call/finish')
def finish_call():
    c.calls.answer_end()
    return c.session.stop()


@router.post('/call/keep')
def keep_call():
    c.calls.answer_end()
    return c.calls.state()
