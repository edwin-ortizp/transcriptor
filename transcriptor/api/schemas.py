"""Request bodies of the HTTP API (pydantic), shared by the routers."""
from typing import Literal

from pydantic import BaseModel, Field


class StartReq(BaseModel):
    mic: bool = False
    mic_id: str = ""
    speaker_id: str = ""
    # Without them the saved choice from Ajustes is used (CHG-013); older clients may still send them.
    language: str | None = None
    model: str | None = None
    title: str = ""
    context: str | None = Field(default=None, max_length=2000)
    backup_audio: bool | None = None
    template: str | None = Field(default=None, max_length=40)


class SettingsReq(BaseModel):
    backup_audio: bool | None = None
    output_dir: str | None = None
    dict_paths: str | None = None
    opacity: float | None = None
    opacity_hover: bool | None = None
    speech_detection: bool | None = None
    unload_models_when_idle: bool | None = None
    live_partials: bool | None = None
    cpu_mode: str | None = None
    download_source: str | None = None
    model: str | None = None
    language: Literal["", "es", "en"] | None = None
    onboarded: bool | None = None
    call_suggest: bool | None = None
    call_ignore: list[str] | None = Field(default=None, max_length=50)


class SourceReq(BaseModel):
    source: str
    enabled: bool | None = None
    device_id: str | None = None


class OpacityReq(BaseModel):
    value: float


class BackupReq(BaseModel):
    enabled: bool


class MarkerReq(BaseModel):
    text: str = Field(default="", max_length=300)


class OpenSessionReq(BaseModel):
    path: str = ""


class DiscretionReq(BaseModel):
    enabled: bool


class InsightModeReq(BaseModel):
    mode: Literal['off', 'local', 'ai']


class InsightUpdateReq(BaseModel):
    pinned: bool | None = None
    dismissed: bool | None = None


class InsightSettingsReq(BaseModel):
    mode: Literal['off', 'local', 'ai'] | None = None
    model: str | None = None
    cooldown_seconds: int | None = None
    max_calls: int | None = None
    threshold: int | None = None


class InsightFeedbackReq(BaseModel):
    kind: Literal['false_positive', 'exclude', 'disable_rule']
    phrase: str | None = Field(default=None, max_length=200)


class InsightRuleReq(BaseModel):
    type: Literal['decision', 'commitment', 'risk', 'question']
    phrase: str = Field(max_length=200)
    weight: int = 2
    suggestion_id: str | None = None


class InsightRuleUpdateReq(BaseModel):
    enabled: bool | None = None
    weight: int | None = None


class InsightPhraseReq(BaseModel):
    phrase: str = Field(max_length=200)


class InsightTestReq(BaseModel):
    text: str = Field(max_length=5000)


class InsightReplayReq(BaseModel):
    limit: int = Field(default=10, ge=1, le=50)


class ExportReq(BaseModel):
    format: Literal['md', 'txt', 'docx']


class OpenDocumentReq(BaseModel):
    document: Literal['transcript', 'analysis']
    editor: Literal['obsidian', 'insiders']


class RenameSessionReq(BaseModel):
    title: str
    revision: str


class EditPreviewReq(BaseModel):
    operation: Literal['mappings','restore'] = 'mappings'


class ApplySessionEditReq(BaseModel):
    token: str


class PreparationReq(BaseModel):
    title: str = Field(default='Reunión', max_length=120)
    context: str = Field(default='', max_length=2000)
    backup_audio: bool = False
    template: str = Field(default='meeting', max_length=40)


class AnalysisSettingsReq(BaseModel):
    base_url: str | None = None
    model: str | None = None
    automatic: bool | None = None
    api_key: str | None = None
    clear_key: bool = False
    chunk_chars: int | None = None
    max_output_tokens: int | None = None
    context_window_tokens: int | None = None
    partial_output_tokens: int | None = None
    consolidation_output_tokens: int | None = None
    final_output_tokens: int | None = None
    requests_per_minute: int | None = None
    tokens_per_minute: int | None = None
    tokenizer_encoding: Literal['conservative','cl100k_base','o200k_base'] | None = None
    output_token_field: Literal['max_tokens','max_completion_tokens'] | None = None
    max_calls: int | None = None
    timeout_seconds: int | None = None
    input_price: float | None = None
    output_price: float | None = None


class AnalyzeReq(BaseModel):
    template: str = Field(default='meeting', max_length=40)


class TemplateReq(BaseModel):
    name: str = Field(default='', max_length=60)
    sections: str = Field(max_length=2000)


class QuestionReq(BaseModel):
    question: str = Field(max_length=500)


class ContinueAnalysisReq(BaseModel):
    acknowledge_uncertain: bool = False


class ShowManagerReq(BaseModel):
    route: str | None = Field(None, max_length=122)


class CloseReq(BaseModel):
    force: bool = False


class PersonalTermReq(BaseModel):
    revision: str
    term: str


class PersonalTermDeleteReq(BaseModel):
    revision: str


class ReviewDecisionReq(BaseModel):
    revision: str
    action: Literal['accept','ignore','restore','mapping']


class MappingReq(BaseModel):
    revision: str
    source: str
    target: str
    mode: Literal['word','any'] = 'word'
    case: Literal['case','nocase'] = 'nocase'


class MappingDeleteReq(BaseModel):
    revision: str


class MappingPreviewReq(BaseModel):
    text: str = Field(default='',max_length=20000)


class DictationSettingsReq(BaseModel):
    enabled: bool | None = None
    hotkey: str | None = Field(default=None, max_length=40)
    paste: Literal["cursor", "clipboard"] | None = None
    sounds: bool | None = None
    language: Literal["", "es", "en"] | None = None
    retention_days: int | None = Field(default=None, ge=0, le=3650)
