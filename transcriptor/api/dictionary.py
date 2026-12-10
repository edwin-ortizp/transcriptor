"""Diccionario: vocabulary, replacements and the review of suspicious words."""
import corrections
import models
import os
import settings
from fastapi import APIRouter, HTTPException, Query
from personal_terms import normalized as normalize_term
from typing import Literal

from transcriptor import container as c
from transcriptor.api.schemas import MappingDeleteReq, MappingPreviewReq, MappingReq, PersonalTermDeleteReq, PersonalTermReq, ReviewDecisionReq

router = APIRouter()


@router.get('/dictionary/personal-terms')
def get_personal_terms(q: str = Query(default='',max_length=200),page: int = Query(default=1,ge=1),page_size: int = Query(default=50,ge=1,le=100)):
    def load():
        data = c.personal_terms.read()
        matches = [e for e in data['entries'] if normalize_term(q) in normalize_term(e['term'])]
        start = (page-1)*page_size
        return {**data,'entries':matches[start:start+page_size],'entries_count':len(data['entries']),
                'total':len(matches),'page':page,'page_size':page_size}
    return c.review_operation(load)


@router.post('/dictionary/personal-terms')
def add_personal_term(req: PersonalTermReq):
    result = c.review_operation(lambda:c.personal_terms.add(req.term,req.revision))
    c.broadcast({'type':'personal_terms_changed'})
    return {'ok':True,'revision':result['revision'],'backup':result.get('backup')}


@router.delete('/dictionary/personal-terms/{entry_id}')
def remove_personal_term(entry_id: str, req: PersonalTermDeleteReq):
    result = c.review_operation(lambda:c.personal_terms.delete(entry_id,req.revision))
    c.broadcast({'type':'personal_terms_changed'})
    return {'ok':True,'revision':result['revision'],'backup':result.get('backup')}


@router.get('/sessions/{sid}/suspects')
def get_suspects(sid: str,q: str = Query(default='',max_length=200),status: Literal['pending','reviewed']='pending',
                 page: int = Query(default=1,ge=1),page_size: int = Query(default=25,ge=1,le=100)):
    c.stored_session(sid)
    return c.review_operation(lambda:c.reviews.get(sid,q,status,page,page_size))


@router.post('/sessions/{sid}/suspects/search')
def search_suspects(sid: str):
    c.stored_session(sid)
    return c.review_operation(lambda:c.reviews.start(sid))


@router.post('/sessions/{sid}/suspects/{entry_id}/decision')
def decide_suspect(sid: str,entry_id: str,req: ReviewDecisionReq):
    c.stored_session(sid)
    result = c.review_operation(lambda:c.reviews.decide(sid,entry_id,req.action,req.revision))
    if req.action == 'accept':
        c.broadcast({'type':'personal_terms_changed'})
    return result


@router.get('/dictionary/terms')
def dictionary_terms(source: Literal['es','en','own'] = 'es', q: str = Query(default='',max_length=200),
                     page: int = Query(default=1,ge=1), page_size: int = Query(default=50,ge=1,le=100)):
    try:
        return c.vocabulary.search(source,q,page,page_size)
    except (OSError,ValueError):
        raise HTTPException(400,'No se pudo leer el vocabulario incluido en la aplicación')


@router.get('/dictionary/vocabulary')
def dictionary_vocabulary():
    # CHG-016: what reaches the model besides the person's own words, and whether the saved model uses it.
    info = models.resolve(settings.load()["model"]) or {}
    return {'from_replacements': c.current_corrections().replacement_words(),
            'model_uses_vocabulary': info.get('engine', 'whisper') == 'whisper'}


@router.get('/dictionary/mappings')
def dictionary_mappings():
    try:
        data = c.mapping_store.snapshot()
        _, origin = c.dictionary_selection()
        return {**data, 'configuration_origin':origin,
                'can_create_personal':not any(f['exists'] for f in data['files']) and origin not in ('--dict','TRANSCRIPTOR_DICT'),
                'personal_path':str(c.personal_mappings_path())}
    except (OSError,UnicodeError):
        raise HTTPException(400,'No se pudieron leer los archivos configurados; revisa permisos y codificación UTF-8')


@router.post('/dictionary/mappings/{file_id}/rules')
def mapping_add(file_id: str, req: MappingReq):
    return c.mutate_mapping(file_id,req.revision,'add',rule=(req.source,req.target,req.mode,req.case))


@router.patch('/dictionary/mappings/{file_id}/rules/{row_id}')
def mapping_edit(file_id: str, row_id: str, req: MappingReq):
    return c.mutate_mapping(file_id,req.revision,'edit',row_id,(req.source,req.target,req.mode,req.case))


@router.delete('/dictionary/mappings/{file_id}/rules/{row_id}')
def mapping_delete(file_id: str, row_id: str, req: MappingDeleteReq):
    return c.mutate_mapping(file_id,req.revision,'delete',row_id)


@router.post('/dictionary/mappings/preview')
def mapping_preview(req: MappingPreviewReq):
    try:
        return {'text':c.current_corrections().apply(req.text)}
    except (OSError,UnicodeError):
        raise HTTPException(400,'No se pudieron leer los reemplazos para probar el texto')


@router.post('/dictionary/mappings/create-personal')
def mapping_create_personal():
    with c.dictionary_lock:
        current = dictionary_mappings()
        if not current['can_create_personal']:
            raise HTTPException(409,'Hay un archivo existente o una configuración --dict/TRANSCRIPTOR_DICT que tiene prioridad')
        path = c.personal_mappings_path()
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            if not path.exists():
                with path.open('x',encoding='utf-8') as file:
                    file.write('# origen\tdestino\tword|any\tcase|nocase\n')
            corrections.Corrections(str(path))  # Validate before selecting an existing personal file.
            if c.dictionary_selection()[1] != 'Predeterminado':  # the default list already includes it
                settings.save({'dict_paths':str(path)})
            c.current_corrections()
        except (OSError,UnicodeError):
            raise HTTPException(400,'No se pudo crear o utilizar el archivo personal; revisa permisos y UTF-8')
    c.broadcast({'type':'dictionary_changed'})
    return dictionary_mappings()


@router.post("/browse-dict")
def browse_dict():
    if c.window is None:
        return {"path": None}
    import webview
    res = c.window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=False,
                                    file_types=("Diccionario (*.tsv;*.txt)", "Todos (*.*)"))
    return {"path": res[0] if res else None}


@router.post("/open-dict")
def open_dict():
    for p in c.current_corrections().paths:
        if p.is_file():
            os.startfile(p)
            break
    return {"ok": True}
