"""Saved meetings: list, search, read, rename, edit the text, export, open and delete."""
import json
import os
import session_export
import subprocess
import sys
import trash
from dictation_store import folded
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response
from pathlib import Path
from session_repository import AUDIO_TYPES
from typing import Literal
from urllib.parse import quote

from transcriptor import container as c
from transcriptor.api.schemas import ApplySessionEditReq, EditPreviewReq, ExportReq, MarkerReq, OpenDocumentReq, OpenSessionReq, RenameSessionReq

router = APIRouter()


@router.get('/sessions')
def sessions_list():
    return c.repository.list()


@router.get('/sessions/search')
def sessions_search(q: str = Query(default='', max_length=200)):
    """Meetings whose text contains q, with a fragment around it (CHG-018). Titles are filtered in the page."""
    if not q.strip():
        return {'results': []}
    if not c.repository.paths:
        c.repository.list()
    return {'results': c.repository.search(q, folded)}


@router.get('/sessions/{sid}/export')
def export_download(sid: str, format: Literal['md', 'txt', 'docx'] = 'docx'):
    """The browser downloads the file; the app window uses POST to choose where to save it."""
    data = c.stored_session(sid)
    name = c.export_name(data, format)
    return Response(session_export.render(data, format), media_type=session_export.MEDIA[format],
                    headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(name)}"})


@router.post('/sessions/{sid}/export')
def export_save(sid: str, req: ExportReq):
    data = c.stored_session(sid)
    if c.window is None:
        return {'path': None, 'download': f'/sessions/{sid}/export?format={req.format}'}
    import webview
    name = c.export_name(data, req.format)
    label = {'md': 'Markdown (*.md)', 'txt': 'Texto (*.txt)', 'docx': 'Documento de Word (*.docx)'}[req.format]
    chosen = c.window.create_file_dialog(webview.FileDialog.SAVE, directory=str(Path(data['txt_path']).parent),
                                       save_filename=name, file_types=(label,))
    if not chosen:
        return {'path': None}
    target = Path(chosen if isinstance(chosen, str) else chosen[0])
    if target.suffix.lower() != session_export.FORMATS[req.format]:
        target = target.with_name(target.name + session_export.FORMATS[req.format])
    try:
        target.write_bytes(session_export.render(data, req.format))
    except OSError as exc:
        raise HTTPException(400, f'No se pudo guardar: {exc}')
    return {'path': str(target)}


@router.post('/sessions/{sid}/open-folder')
def open_session_folder(sid: str):
    path = Path(c.stored_session(sid)['txt_path'])
    try:
        if sys.platform == 'win32':
            subprocess.Popen(['explorer', '/select,', str(path)])
        else:
            os.startfile(path.parent)
    except (OSError, AttributeError) as exc:
        raise HTTPException(400, str(exc))
    return {'ok': True, 'path': str(path.parent)}


@router.post('/sessions/{sid}/open-file')
def open_session_file(sid: str):
    path = Path(c.stored_session(sid)['txt_path'])
    try:
        os.startfile(path)
    except (OSError, AttributeError) as exc:
        raise HTTPException(400, str(exc))
    return {'ok': True, 'path': str(path)}


@router.get('/sessions/{sid}')
def get_stored_session(sid: str):
    data = c.stored_session(sid)
    transcript = Path(data.get('txt_path') or data.get('path') or '')
    try:
        document = c.repository.markdown_path(sid)
        has_analysis = document.is_file()
    except KeyError:
        has_analysis = False
    return {**data, 'documents':{'transcript':transcript.is_file(),
                                'analysis':has_analysis}}


@router.post('/sessions/{sid}/document/open')
def open_session_document(sid: str, req: OpenDocumentReq):
    data = c.stored_session(sid)
    try:
        path = (c.repository.markdown_path(sid) if req.document == 'analysis'
                else Path(data.get('txt_path') or data.get('path') or '')).resolve()
        if not path.is_file():
            raise HTTPException(404, 'El documento todavía no existe o ya no está disponible.')
        if req.editor == 'obsidian' and path.suffix.lower() != '.md':
            raise HTTPException(400, 'Obsidian requiere una transcripción convertida a Markdown.')
        executable = c.editor_executable(req.editor)
        subprocess.Popen([str(executable), str(path)], shell=False,
                         creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    except KeyError:
        raise HTTPException(404, 'El documento todavía no está disponible.')
    except OSError as exc:
        raise HTTPException(400, f'No se pudo abrir el documento: {exc}')
    return {'ok':True, 'path':str(path), 'editor':req.editor}


@router.get('/sessions/{sid}/editing')
def session_editing_info(sid: str):
    return c.edit_operation(sid,lambda:c.session_edits.info(sid))


@router.delete('/sessions/{sid}')
def delete_session(sid: str):
    """Send a saved session to the Windows Recycle Bin; the live recording cannot be deleted."""
    with c.session.lock:
        if sid == c.session.session_id and c.session.state not in ('finished', 'ready'):
            raise HTTPException(409, 'No se puede eliminar la sesión que se está grabando; termínala primero')
        if sid in c.compressing:
            raise HTTPException(409, 'Se está comprimiendo el audio de esta sesión; inténtalo cuando termine')
        try:
            if c.analysis_queue is not None:
                c.analysis_queue.forget_session(sid)
            if sid == c.session.session_id and c.session.state == 'finished':
                c.session.new_session()  # the widget must not keep showing a deleted session
            paths = c.repository.delete(sid, trash.send_to_trash)
        except KeyError as exc:
            raise HTTPException(404, str(exc))
        except RuntimeError as exc:
            raise HTTPException(409, str(exc))
        except OSError as exc:
            raise HTTPException(500, f'No se pudo eliminar la sesión: {exc}')
    c.broadcast({'type':'session_deleted', 'session_id':sid})
    return {'ok':True, 'removed':[str(p) for p in paths]}


@router.patch('/sessions/{sid}/title')
def rename_saved_session(sid: str, req: RenameSessionReq):
    data = c.edit_operation(sid,lambda:c.session_edits.rename(sid,req.title,req.revision))
    # Files follow the title so the transcripts folder stays readable.
    with c.session.lock:
        if sid in c.compressing:
            return {**data, 'files_warning':'El título cambió, pero los archivos conservan el nombre anterior porque se está comprimiendo el audio.'}
        if c.analysis_queue is not None and any(j['session_id'] == sid and j['state'] == 'running' for j in c.analysis_queue.jobs):
            return {**data, 'files_warning':'El título cambió, pero los archivos se renombran cuando termine el análisis en curso.'}
        try:
            path = c.repository.relocate(sid, data['title'])
        except OSError as exc:
            return {**data, 'files_warning':f'El título cambió, pero no se pudieron renombrar los archivos (¿están abiertos?): {exc}'}
        if sid == c.session.session_id and c.session.finalized:
            if path.suffix.lower() in ('.txt', '.md'):
                c.session.path = path
            else:
                c.session.archive_path = path
                c.session.path = path.parent.parent / json.loads(path.read_text(encoding='utf-8'))['txt'][3:]
        if c.analysis_queue is not None:
            c.analysis_queue.relocate(sid, path)
        data = c.repository.get(sid, include_live=False)
    c.broadcast({'type':'session_updated','session_id':sid,'title':data['title']})
    return data


@router.post('/sessions/{sid}/text-preview')
def preview_session_text(sid: str, req: EditPreviewReq):
    return c.edit_operation(sid,lambda:c.session_edits.preview(sid,req.operation),True)


@router.post('/sessions/{sid}/text-apply')
def apply_session_text(sid: str, req: ApplySessionEditReq):
    return c.edit_operation(sid,lambda:c.session_edits.apply(sid,req.token),True)


@router.get('/sessions/{sid}/audio/{index}')
def stored_audio(sid: str, index: int):
    if c.session.state not in ('ready','finished') and c.session.sources['Otros']['enabled']:
        raise HTTPException(409, 'Reproducción bloqueada mientras se captura el audio del equipo')
    data = c.stored_session(sid)
    if data['state'] != 'finished':
        raise HTTPException(409, 'Termina la sesión antes de reproducirla')
    if index < 0 or index >= len(data['parts']):
        raise HTTPException(404, 'Parte de audio no encontrada')
    try:
        path = c.repository.audio_path(data['archive_path'], data['parts'][index]['file'])
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    if not path.is_file():
        raise HTTPException(404, 'Falta el archivo de audio')
    return FileResponse(path, media_type=AUDIO_TYPES[path.suffix])


@router.patch('/sessions/{sid}/markers/{marker_id}')
def stored_marker_edit(sid: str, marker_id: str, req: MarkerReq):
    return c.stored_marker_change(sid, marker_id, req.text.strip() or 'Marcador')


@router.delete('/sessions/{sid}/markers/{marker_id}')
def stored_marker_delete(sid: str, marker_id: str):
    return c.stored_marker_change(sid, marker_id, None)


@router.get('/audio-compression')
def get_audio_compression():
    return c.compression_state()


@router.post('/audio-compression')
def start_audio_compression():
    with c.session.lock:
        if c.compression_batch:
            raise HTTPException(409, 'Ya se está comprimiendo el audio')
        found = c.sessions_with_wav()
        if found:
            c.compression_batch = {'total':len(found), 'done':0, 'freed':0, 'failed':0}
            for sid in found:
                c.enqueue_compression(sid, c.compression_batch)
    return c.compression_state()


@router.post("/open-session")
def open_session(req: OpenSessionReq):
    selected = req.path
    target_window = c.desktop.manager if c.desktop is not None else c.window
    if not selected and target_window is not None:
        import webview
        result = target_window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=False,
                                                  file_types=("Reuniones (*.json;*.md;*.txt)",))
        selected = result[0] if result else ''
    if not selected:
        raise HTTPException(400, "Selecciona un session.json o una transcripción MD o TXT")
    try:
        return c.repository.register(Path(selected).expanduser(), external=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(400, f"No se puede abrir la sesión: {exc}")
