"""Meeting analysis: provider settings, formats, questions, jobs and their results."""
import os
import settings
from fastapi import APIRouter, HTTPException

from transcriptor import container as c
from transcriptor.api.schemas import AnalysisSettingsReq, AnalyzeReq, ContinueAnalysisReq, QuestionReq, TemplateReq

router = APIRouter()


@router.get('/analysis-settings')
def get_analysis_settings():
    config = c.analysis_config()
    try:
        has_key = bool(c.credentials.get(config['base_url']))
    except Exception:
        has_key = False
    return {**config, 'has_key':has_key, 'templates':c.analysis.templates.all()}


@router.post('/analysis-settings')
def save_analysis_settings(req: AnalysisSettingsReq):
    values = req.model_dump(exclude={'api_key','clear_key'}, exclude_unset=True)
    config = {**c.analysis_config(), **values}
    try:
        c.analysis.validate_config(config)
        if req.clear_key and not req.api_key and config['automatic']:
            raise ValueError('Desactiva el análisis automático antes de eliminar la clave')
        if config['automatic'] and not req.api_key and not c.credentials.get(config['base_url']):
            raise ValueError('Guarda una clave antes de activar el análisis automático')
        if req.clear_key:
            c.credentials.delete(config['base_url'])
        if req.api_key:
            c.credentials.set(config['base_url'], req.api_key.strip())
        if config['automatic'] and not c.credentials.get(config['base_url']):
            raise ValueError('Guarda una clave antes de activar el análisis automático')
        settings.save({'analysis':config})
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception:
        raise HTTPException(400, 'No se pudo guardar la clave en el almacén de credenciales de Windows')
    return get_analysis_settings()


@router.post('/analysis-test')
def test_analysis_connection():
    try:
        config = c.analysis.validate_config(c.analysis_config())
        key = c.credentials.get(config['base_url'])
        if not key:
            raise ValueError('Configura la clave del proveedor')
        text, usage = c.analysis.request_completion(config, key, 'Responde únicamente OK.', 'Prueba de conexión del Transcriptor. Sin conversaciones.')
        return {'ok':True, 'text':'Conexión y respuesta compatibles', 'usage':usage}
    except (c.analysis.AnalysisError, ValueError) as exc:
        raise HTTPException(400, str(exc))
    except Exception:
        raise HTTPException(400, 'No se pudo acceder a la credencial de Windows')


@router.get('/analysis-templates')
def list_templates():
    return c.template_listing()


@router.post('/analysis-templates')
def create_template(req: TemplateReq):
    try:
        template_id = c.analysis.templates.create(req.name, req.sections)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {**c.template_listing(), 'id':template_id}


@router.patch('/analysis-templates/{template_id}')
def update_template(template_id: str, req: TemplateReq):
    try:
        c.analysis.templates.update(template_id, req.name, req.sections)
    except KeyError:
        raise HTTPException(404, 'Formato no encontrado')
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return c.template_listing()


@router.delete('/analysis-templates/{template_id}')
def delete_template(template_id: str):
    """Removes a user format; a base format goes back to its original text."""
    try:
        c.analysis.templates.delete(template_id)
    except KeyError:
        raise HTTPException(404, 'Formato no encontrado')
    return c.template_listing()


@router.post('/sessions/{sid}/questions')
def ask_session(sid: str, req: QuestionReq):
    c.stored_session(sid)
    try:
        return c.get_analysis_queue().ask(sid, req.question)
    except c.analysis.AnalysisError as exc:
        raise HTTPException(502, str(exc))
    except (ValueError, OSError) as exc:
        raise HTTPException(400, str(exc))


@router.delete('/sessions/{sid}/questions/{question_id}')
def forget_question(sid: str, question_id: str):
    c.stored_session(sid)
    try:
        c.get_analysis_queue().forget_question(sid, question_id)
    except KeyError:
        raise HTTPException(404, 'Pregunta no encontrada')
    return {'ok':True}


@router.get('/sessions/{sid}/analysis')
def get_saved_analysis(sid: str):
    c.stored_session(sid)
    try:
        available = c.repository.markdown_path(sid).is_file()
    except KeyError:
        available = False
    return {**c.repository.analysis(sid), 'document_available':available}


@router.get('/sessions/{sid}/analysis/markdown')
def analysis_markdown(sid: str):
    path = c.analysis_document(sid)
    return {'path':str(path), 'text':path.read_text(encoding='utf-8')}


@router.post('/sessions/{sid}/analysis/open')
def open_analysis_document(sid: str):
    path = c.analysis_document(sid)
    try:
        os.startfile(path)
    except OSError as exc:
        raise HTTPException(400, str(exc))
    return {'ok':True, 'path':str(path)}


@router.post('/sessions/{sid}/analysis')
def analyze_session(sid: str, req: AnalyzeReq):
    c.stored_session(sid)
    try:
        queue = c.get_analysis_queue()
        job = queue.enqueue(sid, req.template)
        queue.start()
        return queue.public_job(job)
    except (ValueError, OSError) as exc:
        raise HTTPException(400, str(exc))


@router.get('/analysis-jobs/{job_id}/stages')
def get_analysis_stages(job_id: str):
    try:
        return c.get_analysis_queue().stages(job_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc))


@router.post('/analysis-jobs/{job_id}/continue')
def continue_analysis(job_id: str, req: ContinueAnalysisReq):
    try:
        queue = c.get_analysis_queue()
        result = queue.resume(job_id, req.acknowledge_uncertain)
        queue.start()
        return result
    except (ValueError, OSError) as exc:
        raise HTTPException(400, str(exc))
