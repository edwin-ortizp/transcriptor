"""Live insights and their editable rules."""
import insights
import settings
from fastapi import APIRouter, HTTPException

from transcriptor import container as c
from transcriptor.api.schemas import InsightFeedbackReq, InsightModeReq, InsightPhraseReq, InsightReplayReq, InsightRuleReq, InsightRuleUpdateReq, InsightSettingsReq, InsightTestReq, InsightUpdateReq

router = APIRouter()


@router.get('/insights')
def get_insights():
    engine = c.session.insights
    return {'items':engine.public() if engine else [], 'state':engine.state() if engine else None,
            'session_id':c.session.session_id}


@router.post('/insights/now')
def insight_now():
    return {'ok':c.current_insights().now()}


@router.put('/insights/mode')
def insight_mode(req: InsightModeReq):
    engine = c.current_insights()
    if req.mode == 'ai' and engine.complete is None:
        engine.complete = c.insight_completion(engine.config)
        if engine.complete is None:
            raise HTTPException(400, 'Configura el modelo y la clave del análisis para usar insights con IA')
    engine.set_mode(req.mode)
    return engine.state()


@router.patch('/insights/{insight_id}')
def insight_update(insight_id: str, req: InsightUpdateReq):
    try:
        item = c.current_insights().update(insight_id, pinned=req.pinned, dismissed=req.dismissed)
        c.session.persist()  # pinned/discarded state is visible later in the manager
        return item
    except KeyError:
        raise HTTPException(404, 'Insight no encontrado')


@router.post('/insights/{insight_id}/feedback')
def insight_feedback(insight_id: str, req: InsightFeedbackReq):
    """Mark a false positive and optionally exclude its phrase or disable the rules behind it."""
    engine = c.current_insights()
    try:
        item = engine.false_positive(insight_id)
        if req.kind == 'exclude':
            c.insight_rules.add_exclusion(req.phrase or '')
        elif req.kind == 'disable_rule':
            for rule_id in item['rule_ids']:
                c.insight_rules.update_rule(rule_id, enabled=False)
    except KeyError:
        raise HTTPException(404, 'Insight o regla no encontrada')
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return item


@router.get('/insight-rules')
def get_insight_rules():
    return c.insight_rules.listing()


@router.post('/insight-rules')
def add_insight_rule(req: InsightRuleReq):
    def action():
        c.insight_rules.add_rule(req.type, req.phrase, req.weight)
        if req.suggestion_id:
            c.insight_rules.drop_suggestion(req.suggestion_id)
    return c.rules_call(action)


@router.patch('/insight-rules/{rule_id}')
def update_insight_rule(rule_id: str, req: InsightRuleUpdateReq):
    return c.rules_call(lambda: c.insight_rules.update_rule(rule_id, enabled=req.enabled, weight=req.weight))


@router.delete('/insight-rules/{rule_id}')
def delete_insight_rule(rule_id: str):
    return c.rules_call(lambda: c.insight_rules.delete_rule(rule_id))


@router.post('/insight-rules/exclusions')
def add_insight_exclusion(req: InsightPhraseReq):
    return c.rules_call(lambda: c.insight_rules.add_exclusion(req.phrase))


@router.post('/insight-rules/exclusions/remove')
def remove_insight_exclusion(req: InsightPhraseReq):
    return c.rules_call(lambda: c.insight_rules.remove_exclusion(req.phrase))


@router.delete('/insight-rules/suggestions/{suggestion_id}')
def drop_insight_suggestion(suggestion_id: str):
    return c.rules_call(lambda: c.insight_rules.drop_suggestion(suggestion_id))


@router.post('/insight-rules/test')
def test_insight_rules(req: InsightTestReq):
    return {'result':c.insight_rules.detect(req.text)}


@router.post('/insight-rules/replay')
def replay_insight_rules(req: InsightReplayReq):
    sessions = []
    for row in c.repository.list()['sessions'][:req.limit]:
        try:
            sessions.append(c.repository.get(row['session_id']))
        except (KeyError, OSError, ValueError):
            pass
    return c.insight_rules.replay(sessions)


@router.get('/insights-settings')
def get_insight_settings():
    return c.insights_config()


@router.post('/insights-settings')
def save_insight_settings(req: InsightSettingsReq):
    try:
        config = insights.validate_config({**c.insights_config(), **req.model_dump(exclude_unset=True)})
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    settings.save({'insights':config})
    return config
