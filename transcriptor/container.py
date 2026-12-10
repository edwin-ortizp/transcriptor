"""Configuration and shared state of the running app: settings, the capture session, dictation, stores and
the live channel. The routers in transcriptor/api read everything from here (docs/ARCHITECTURE.md)."""
import hashlib
from contextlib import asynccontextmanager, ExitStack, contextmanager
import argparse
import asyncio
import os
import queue
import re
import shutil
import sys
import threading
import time
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from fastapi import WebSocket, HTTPException

import audio
import audio_compress
import recording
import analysis
import insights
import analysis_pipeline
import dictation as dictation_module
import call_detector
import hotkey
import paste
from dictation_store import DictationStore
import session_export
from insight_rules import InsightRules
from session_repository import AUDIO_TYPES, SessionRepository, file_stem
from session_edits import SessionEdits
from probe import AudioProbe
import corrections
from mapping_store import MappingStore, MappingConflict
from vocabulary import Vocabulary
from personal_terms import PersonalTerms
from review import LocalSpelling, ReviewService
import download
import models
import settings
import transcriber
from speech_detection import SpeechDetector

BASE = Path(__file__).resolve().parent.parent
# CHG-017: the welcome dialog only shows on a computer where the app had never saved its settings.
FIRST_RUN = not settings.PATH.is_file()
OUT_DIR = BASE / "transcripciones"
OUT_DIR.mkdir(exist_ok=True)

def output_dir(value=None):
    value = settings.load()["output_dir"] if value is None else value
    path = Path(os.path.expandvars(value)).expanduser() if value.strip() else OUT_DIR
    return (BASE / path).resolve() if not path.is_absolute() else path.resolve()


def validate_output(value):
    path = output_dir(value)
    path.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=path):
        pass
    return path


if sys.stdout is None:  # pythonw: sin consola, el log va a un archivo
    sys.stdout = sys.stderr = open(BASE / "transcriptor.log", "a", encoding="utf-8", buffering=1)
DEFAULT_PORT = 8791

parser = argparse.ArgumentParser()
parser.add_argument("--cpu", action="store_true", help="forzar CPU")
parser.add_argument("--browser", action="store_true", help="usar el navegador en vez de la ventana propia")
parser.add_argument("--no-browser", action="store_true", help="solo servidor")
parser.add_argument("--dict", help="TSV(s) de correcciones separados por ;")
parser.add_argument("--port", type=int, default=DEFAULT_PORT)
parser.add_argument("--threads", type=int, help="núcleos máximos en CPU (por defecto, según 'Uso del procesador')")
parser.add_argument("--download", choices=list(download.SPECS), help="descargar un modelo y salir")
parser.add_argument("--source", choices=list(download.SOURCES),
                    help="de dónde descargar: auto (Hugging Face y luego GitHub), github o huggingface")
parser.add_argument("--import", dest="import_zip", metavar="ZIP", help="importar un modelo desde un .zip y salir")
ARGS, _ = parser.parse_known_args()


def lower_priority():
    """Prioridad 'por debajo de lo normal': Windows atiende primero a Teams, el navegador, etc."""
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x00004000)  # BELOW_NORMAL
    except Exception:
        pass


lower_priority()


def download_source():
    return ARGS.source or settings.load()["download_source"]


if download_source() == "github":
    download.github_only()
GPU = (not ARGS.cpu) and transcriber.has_gpu()
force_cpu_after_failure = False


async def maintain_models():
    last_purge = time.monotonic()
    while True:
        await asyncio.sleep(5)
        await asyncio.to_thread(session.unload_if_idle)
        if time.monotonic() - last_purge >= 3600:
            last_purge = time.monotonic()
            await asyncio.to_thread(maintain_dictation_audio)

@asynccontextmanager
async def lifespan(_app):
    global loop, shutting_down
    loop = asyncio.get_running_loop()
    shutting_down = False
    maintenance = asyncio.create_task(maintain_models())
    try:
        await asyncio.to_thread(register_hotkeys)
        await asyncio.to_thread(maintain_dictation_audio, True)
        repository.list()
        try:
            get_analysis_queue().start()
        except (OSError, ValueError, KeyError):
            broadcast({'type':'analysis', 'session_id':None, 'state':'error', 'error':'No se pudo recuperar la cola guardada'})
        yield
    finally:
        shutting_down = True
        hotkeys.stop()
        maintenance.cancel()
        try:
            await maintenance
        except asyncio.CancelledError:
            pass
        try:
            if analysis_queue:
                analysis_queue.stop()
            await asyncio.to_thread(probe.stop)
            session.stop()
            if session.worker:
                await asyncio.to_thread(session.worker.join)
        finally:
            loop = None


shutting_down = False


def code_version():
    """A fingerprint of the code on disk (CHG-021): it changes when a git pull lands while the app runs."""
    digest = hashlib.sha1()
    for path in sorted([*BASE.glob("*.py"), *(BASE / "transcriptor").rglob("*.py"), *(BASE / "static").rglob("*")]):
        try:
            if path.is_file():
                stat = path.stat()
                digest.update(f"{path.relative_to(BASE)}:{stat.st_mtime_ns}:{stat.st_size};".encode())
        except OSError:
            pass
    return digest.hexdigest()[:12]


STARTED_VERSION = code_version()
clients: set[WebSocket] = set()
loop: asyncio.AbstractEventLoop | None = None
desktop = None
analysis_queue = None
analysis_queue_lock = threading.Lock()
window = None  # ventana pywebview, si se usa
def dictionary_selection():
    if ARGS.dict:
        return ARGS.dict, '--dict'
    if os.environ.get('TRANSCRIPTOR_DICT'):
        return os.environ['TRANSCRIPTOR_DICT'], 'TRANSCRIPTOR_DICT'
    if settings.load()['dict_paths']:
        return settings.load()['dict_paths'], 'Preferencias'
    # CHG-016: the person's own file (created with the first replacement), plus the author's old default if
    # this computer has it.
    paths = [str(personal_mappings_path())]
    if corrections.DEFAULT.is_file():
        paths.append(str(corrections.DEFAULT))
    return ';'.join(paths), 'Predeterminado'


def personal_mappings_path():
    local = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData' / 'Local')))
    return local / 'Transcriptor' / 'mappings.tsv'


def vocabulary_hotwords(rules):
    """Hints for Whisper: Vocabulario first, then the replacement targets (CHG-016)."""
    return rules.hotwords(extra=personal_terms.terms())


fixes = corrections.Corrections(dictionary_selection()[0])
dictionary_lock = threading.RLock()


def current_corrections():
    global fixes
    with dictionary_lock:
        raw, _ = dictionary_selection()
        paths = [Path(p.strip()) for p in raw.split(';') if p.strip()]
        if paths != fixes.paths:
            fixes = corrections.Corrections(raw)
        fixes.reload_if_changed()
        return fixes


mapping_store = MappingStore(lambda:current_corrections().paths, protected_roots=(BASE / "dictionaries",))
vocabulary = Vocabulary(BASE / 'dictionaries')


def broadcast(msg: dict):
    if desktop is not None:
        desktop.activity(msg)
    if loop is None or loop.is_closed():
        return
    for ws in list(clients):
        asyncio.run_coroutine_threadsafe(ws.send_json(msg), loop)



def preparation_state():
    """The draft for the next meeting (GET /preparation)."""
    prefs = settings.load()
    return {'title':prefs['draft_title'], 'context':prefs['draft_context'],
            'backup_audio':prefs['backup_audio'], 'template':prefs['template']}

class Session:
    def __init__(self):
        self.context = ""
        self.finalized = False
        self.template = "meeting"
        self.created_at = None
        self.backup_enabled = False
        self.backup = None
        self.archive_path = None
        self.archive_lock = threading.RLock()
        self.saved_parts = []
        self.markers = []
        self.insights = None
        self.duration = 0.0
        self.backup_error = ""
        self.archive_error = ""
        self.lock = threading.RLock()
        self.file_lock = threading.Lock()
        self.revision = 0
        self.state = "ready"
        self.session_id = None
        self.status_text = "Listo"
        self.paused_at = None
        self.partial_worker = None
        self.history = []
        self.failure_text = ""
        self.title = "Reunión"
        self.model_name = None
        self.language = None
        self.running = False  # sesión pedida (incluye la carga del modelo)
        self.active = False   # capturas y archivo listos: ya se pueden cambiar fuentes en caliente
        self.models = {}
        self.captures = {}   # etiqueta -> SourceCapture activa
        self.retired = []    # capturas detenidas que aún pueden entregar audio
        self.worker = None
        self.file = None
        self.path = None
        self.queue = None
        self.t0 = 0.0
        self.chunk = (6.0, 15.0)
        self.last_level = 0.0
        self.gpu = threading.Lock()          # finales y parciales no usan el motor a la vez
        self.partials = {}                   # etiqueta -> (inicio, audio) más reciente
        self.partials_cv = threading.Condition()
        self.last_final = {}                 # etiqueta -> inicio del último bloque final
        self.partials_paused_until = 0.0
        self.partial_last = {}
        self.engine = None
        self.source_health = {}
        self.source_gaps = []
        self.source_monitor = None
        self.last_model_use = time.monotonic()
        self.speech_detection = True
        self.detector = SpeechDetector()
        self.vad_warning = False
        self.base_status = ""
        self.lagging = False
        prefs = settings.load()
        self.live = prefs["live_partials"]
        self.sources = {
            "Yo": {"enabled": prefs["use_mic"], "id": prefs["mic_id"]},
            "Otros": {"enabled": True, "id": prefs["speaker_id"]},
        }

    def snapshot(self):
        return {"type": "status", "revision": self.revision, "state": self.state, "session_id": self.session_id,
                "path": str(self.path) if self.path else None,
                "running": self.active, "text": self.status_text,
                "title": self.title, "model": self.model_name, "language": self.language,
                "context": self.context, "template": self.template, "created_at": self.created_at, "backup_enabled": self.backup_enabled,
                "backup_next": settings.load()["backup_audio"], "backup_active": self.backup is not None,
                "failure_text": self.failure_text,
                "backup_error": self.backup_error, "archive_error": self.archive_error, "archive_path": str(self.archive_path) if self.archive_path else None,
                "markers": list(self.markers), "duration": self.elapsed()}

    def status(self, state, text):
        self.revision += 1
        self.state, self.status_text = state, text
        broadcast(self.snapshot())

    def emit(self, msg):
        msg = {**msg, "session_id": self.session_id}
        if msg["type"] in ("text", "note"):
            msg.setdefault("id", uuid.uuid4().hex)
            self.history.append(msg)
            self.persist()
        broadcast(msg)
        if self.insights and msg["type"] in ("text", "note"):
            self.insights.feed(msg)

    def elapsed(self):
        if not self.t0:
            return self.duration
        if self.state == "finished":
            return self.duration
        return max(0.0, (self.paused_at or time.monotonic()) - self.t0)

    def prompt(self, recent):
        return "\n".join(x for x in (self.context, recent) if x) or None

    def _backup_submit(self, source, start, samples):
        # Captures keep this callback; the backup itself can be switched on and off mid-session.
        backup = self.backup
        if backup is not None:
            backup.submit(source, start, samples)

    def set_backup(self, enabled):
        with self.lock:
            if self.state in ("ready", "finished"):
                # Between sessions the switch is the preference for the next recording.
                settings.save({"backup_audio": enabled})
                broadcast({"type": "preparation", **preparation_state()})
                broadcast(self.snapshot())
                return self.snapshot()
            if self.state not in ("recording", "paused") or not self.archive_path:
                raise HTTPException(409, "Espera a que la sesión termine de iniciar o de pausar")
            if enabled == bool(self.backup):
                return self.snapshot()
            if enabled:
                self.backup_error = ""
                self.backup = recording.AudioBackup(self.archive_path.parent, self.backup_failed)
            else:
                backup, self.backup = self.backup, None
                backup.close(self.elapsed())
                self.saved_parts = backup.manifest()
            self.backup_enabled = enabled
            self._note("Respaldo de audio activado" if enabled else "Respaldo de audio desactivado")
            self.persist()
            self.revision += 1
            broadcast(self.snapshot())
            return self.snapshot()

    def backup_failed(self, message):
        self.backup_error = message
        broadcast({"type": "backup_error", "session_id": self.session_id, "text": message})

    def part_renamed(self, archive, old, new):
        """A finished session's audio was compressed: persist() must not bring back the old name."""
        with self.archive_lock:
            if not self.archive_path or self.archive_path.resolve() != Path(archive).resolve():
                return
            for part in self.saved_parts:
                if part['file'] == old:
                    part['file'] = new
            for part in (self.backup.parts.values() if self.backup else ()):
                if part[2] == old:
                    part[2] = new

    def persist(self):
        if not self.archive_path:
            return
        with self.archive_lock:
            data = {"version": 2, "template": self.template, "created_at": self.created_at, "session_id": self.session_id, "title": self.title,
                    "context": self.context, "model": self.model_name, "language": self.language,
                    "txt": "../" + self.path.name, "duration": self.elapsed(),
                    "history": list(self.history), "markers": list(self.markers),
                    "insights": self.insights.public() if self.insights else [],
                    "backup_enabled": self.backup_enabled, "backup_error": self.backup_error,
                    "failure_text": self.failure_text, "source_gaps": list(self.source_gaps),
                    "parts": self.backup.manifest() if self.backup else self.saved_parts}
            try:
                recording.atomic_json(self.archive_path, data)
                self.archive_error = ""
            except (OSError, ValueError) as exc:
                self.archive_error = f"No se pudieron guardar los datos de sesión: {exc}"
                broadcast({"type": "archive_error", "session_id": self.session_id, "text": self.archive_error})

    def marker(self, label=None):
        with self.lock:
            if self.state != "recording":
                raise HTTPException(409, "Solo se puede marcar mientras se graba")
            moment = self.elapsed()
            marker = {"id": uuid.uuid4().hex, "start": moment,
                      "text": label or f"Marcador {len(self.markers) + 1}"}
            self.markers.append(marker)
            self._note(f"Marcador: {marker['text']}", marker["id"], moment)
            self.persist()
            broadcast({"type": "markers", "session_id": self.session_id, "markers": self.markers})
            return marker

    def begin(self, req):
        with self.lock:
            if self.state != "ready":
                raise HTTPException(409, "La sesión no está lista para iniciar")
            try:
                self.corrections = current_corrections().snapshot()
            except (OSError, UnicodeError):
                raise HTTPException(400, "No se pudieron leer los reemplazos; revísalos en Diccionario")
            prefs = settings.load()
            self.context = (req.context if req.context is not None else prefs["draft_context"]).strip()
            template = req.template or prefs["template"]
            self.template = template if template in analysis.templates else "meeting"
            self.created_at = datetime.now().isoformat(timespec="seconds")
            self.backup_enabled = req.backup_audio if req.backup_audio is not None else prefs["backup_audio"]
            self.duration = 0.0
            self.source_gaps = []
            self.source_health = {}
            self.speech_detection = prefs["speech_detection"]
            self.detector = SpeechDetector()
            self.vad_warning = False
            self.finalized = False
            self.title = req.title.strip() or prefs["draft_title"] or "Reunión"
            self.model_name, self.language = req.model, req.language
            self.failure_text = ""
            self.output_folder = output_dir()
            self.session_id = uuid.uuid4().hex
            self.insights = make_insight_engine(self)
            self.status("starting", "Iniciando…")
            self.running = True
            self.worker = threading.Thread(target=self.start, args=(req,), daemon=True)
            self.worker.start()
        return self.snapshot()

    def new_session(self):
        with self.lock:
            if self.state != "finished":
                raise HTTPException(409, "Primero termina la sesión actual")
            self.context = ""
            self.created_at = None
            self.finalized = False
            self.backup = None
            self.archive_path = None
            self.saved_parts = []
            self.backup_error = ""
            self.archive_error = ""
            self.markers = []
            self.duration = 0.0
            self.t0 = 0.0
            self.path = None
            self.queue = None
            self.engine = None
            self.partial_worker = None
            self.partial_last = {}
            self.partials_paused_until = 0.0
            self.session_id = None
            self.history = []
            self.insights = None
            self.title = "Reunión"
            self.model_name = self.language = None
            self.status("ready", "Listo para una nueva sesión")
        return self.snapshot()

    def pause(self):
        with self.lock:
            if self.state != "recording":
                raise HTTPException(409, "Solo se puede pausar mientras se graba")
            self.active = False
            self.paused_at = time.monotonic()
            for label in self.sources:
                self._close_capture(label)
            self.status("pausing", "Pausando… procesando el audio pendiente")
        return self.snapshot()

    def resume(self):
        with self.lock:
            if self.state != "paused":
                raise HTTPException(409, "La sesión todavía no está pausada")
            self.t0 += time.monotonic() - self.paused_at
            self.paused_at = None
            self.retired = []
            try:
                for label in ("Otros", "Yo"):
                    if self.sources[label]["enabled"]:
                        try:
                            self._open_capture(label)
                        except Exception as exc:
                            self._source_failed(label, exc)
                self.active = True
                self._note("Reanudación")
                self.status("recording", self.base_status)
            except Exception as exc:
                for label in list(self.captures):
                    self._close_capture(label)
                self.running = False
                self.status("finishing", f"Error al reanudar: {exc}. Terminando…")
        return self.snapshot()

    def get_model(self, model_id):
        info = models.resolve(model_id)
        if info is None or info.get("download"):
            raise RuntimeError("ese modelo aún no está descargado")
        threads = ARGS.threads or transcriber.cpu_threads(settings.load()["cpu_mode"])
        key = (model_id, threads, ARGS.cpu or not GPU or force_cpu_after_failure)
        with self.gpu:
            if key not in self.models:
                for previous in self.models.values():
                    transcriber.release_engine(previous)
                self.models.clear()
                broadcast({"type": "status", "text": f"Cargando {info['label']}…"})
                self.models[key] = transcriber.load_model(info, key[2], threads)
            self.last_model_use = time.monotonic()
            return self.models[key]

    def unload_if_idle(self, now=None):
        with self.lock:
            if (not settings.load()["unload_models_when_idle"] or self.running or dictation.busy()
                    or self.state not in ("ready", "finished")
                    or (self.worker and self.worker.is_alive())
                    or (self.partial_worker and self.partial_worker.is_alive())
                    or self._alive() or (self.queue is not None and not self.queue.empty())):
                return False
            with self.gpu:
                if (now if now is not None else time.monotonic()) - self.last_model_use < 600:
                    return False
                for engine in self.models.values():
                    transcriber.release_engine(engine)
                self.models.clear()
                self.engine = None
                return True

    def _infer(self, chunk, language, prompt=None, fast=False):
        global force_cpu_after_failure
        with self.gpu:
            engine = self.engine
            if engine is None:
                if not force_cpu_after_failure:
                    raise RuntimeError("El motor de transcripción no está disponible")
                if fast:
                    return ""
                engine = self._activate_cpu_engine(None)
            self.last_model_use = time.monotonic()
            detection = self.detector.contains_speech(chunk) if self.speech_detection else None
            if self.speech_detection and detection is None and not self.vad_warning:
                self.vad_warning = True
                self._note("Detector de voz no disponible; se continúa sin detección previa")
                broadcast({"type": "status", "text": "Detector de voz no disponible; transcripción habitual"})
            if detection is False:
                return ""
            engine.vad_filter = detection is None
            try:
                return engine.transcribe(chunk, language, prompt, fast=True) if fast else engine.transcribe(chunk, language, prompt)
            except Exception as exc:
                if engine.device != "cuda" or not transcriber.is_cuda_error(exc):
                    raise
                force_cpu_after_failure = True
                exc.__traceback__ = None  # release native frames before allocating CPU weights
                transcriber.release_engine(engine)
                self.models.clear()
                self.engine = None
                replacement = self._activate_cpu_engine(detection)
                # A partial is disposable; the complete final is retried exactly once.
                if fast:
                    return ""
                return replacement.transcribe(chunk, language, prompt, fast=False)

    def _activate_cpu_engine(self, detection):
        """Caller holds the inference lock. Also retries a previously failed CPU load."""
        info = models.resolve(self.model_name)
        if info is None or info.get("download"):
            raise RuntimeError("El modelo local ya no está disponible para continuar en CPU")
        threads = ARGS.threads or transcriber.cpu_threads(settings.load()["cpu_mode"])
        replacement = transcriber.load_model(info, True, threads)
        replacement.hotwords = vocabulary_hotwords(self.corrections)
        replacement.vad_filter = detection is None
        self.engine = replacement
        self.models[(self.model_name, threads, True)] = replacement
        self.chunk = replacement.chunk
        for capture in list(self.captures.values()):
            capture.min_chunk, capture.max_chunk = self.chunk
        self.partials.clear()
        self.base_status = f"Grabando ({replacement.name} · cpu) · GPU no disponible"
        self._note("Fallo de GPU; se continúa con el mismo modelo en CPU")
        broadcast({"type": "status", "text": self.base_status})
        return replacement

    def pending_seconds(self, extra=0):
        q = self.queue
        if q is None:
            return 0
        with q.mutex:
            samples = sum(len(item[2]) for item in q.queue)
        return int((samples + extra) / audio.TARGET_RATE)

    def _report_backlog(self, current_len):
        pend = self.pending_seconds(current_len)
        if not self.active:
            if pend > 0:
                broadcast({"type": "status", "text": f"{'Pausando' if self.state == 'pausing' else 'Terminando'}… quedan ~{pend} s por transcribir"})
            return
        waiting = self.pending_seconds()  # bloques en cola además del que se está transcribiendo
        if waiting >= 4:
            self.lagging = True
            broadcast({"type": "status", "text": f"Transcribiendo con atraso: ~{pend} s pendientes"})
        elif self.lagging:
            self.lagging = False
            broadcast({"type": "status", "text": self.base_status})

    def level(self, label, rms):
        now = time.monotonic()
        if now - self.last_level > 0.2 or label == "Yo":
            self.last_level = now
            broadcast({"type": "level", "source": label, "value": min(rms * 20, 1.0)})

    def sources_state(self):
        with self.lock:
            state = {"type": "sources", "running": self.active}
            for label, source in self.sources.items():
                capture = self.captures.get(label)
                health = self.source_health.get(label, {})
                state[label] = {
                    "enabled": source["enabled"], "id": source["id"],
                    "name": capture.device.name if capture else "",
                    "effective_id": getattr(capture.device, "id", "") if capture else "",
                    "health": health.get("state", "idle") if source["enabled"] else "disabled",
                    "error": health.get("error", ""),
                }
            return state

    def _source_failed(self, label, error, start=None):
        health = self.source_health.get(label, {})
        if health.get("state") != "reconnecting":
            gap = {"source": label, "start": self.elapsed() if start is None else start, "end": None,
                   "duration": None, "reason": str(error)}
            self.source_gaps.append(gap)
            self._note(f"{label}: captura interrumpida; reconectando el mismo dispositivo")
            health = {"state": "reconnecting", "attempt": 0,
                      "next": time.monotonic() + 1, "gap": gap}
        health["error"] = str(error)
        self.source_health[label] = health
        self.persist()
        broadcast(self.sources_state())
        self.emit({"type": "partial", "source": label, "text": ""})
        self.level(label, 0)

    def _end_source_gap(self, label, outcome):
        health = self.source_health.get(label, {})
        gap = health.get("gap")
        if gap and gap["end"] is None:
            gap["end"] = self.elapsed()
            gap["duration"] = max(0, gap["end"] - gap["start"])
            gap["outcome"] = outcome
            self._note(f"{label}: interrupción de {gap['duration']:.1f} s ({outcome}); audio no capturado")

    def _monitor_sources_once(self, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            if not self.active or self.state != "recording":
                return
            for label, source in self.sources.items():
                if not source["enabled"]:
                    continue
                cap = self.captures.get(label)
                if cap and not cap.is_alive():
                    self.captures.pop(label, None)
                    self._source_failed(label, cap.error or "La captura terminó inesperadamente", getattr(cap, "last_sample_end", None))
                health = self.source_health.get(label, {})
                if label not in self.captures and health.get("state") == "reconnecting" and now >= health["next"]:
                    try:
                        self._open_capture(label)
                        self._end_source_gap(label, "recuperada")
                        self.source_health[label] = {"state": "healthy", "error": ""}
                        broadcast(self.sources_state())
                    except Exception as exc:
                        health["error"] = str(exc)
                        health["attempt"] += 1
                        health["next"] = max(now, time.monotonic()) + (2, 5, 10)[min(health["attempt"] - 1, 2)]
                        broadcast(self.sources_state())

    def _monitor_sources(self):
        while self.running:
            self._monitor_sources_once()
            time.sleep(0.2)

    def _note(self, text, marker_id=None, moment=None):
        if not self.file:
            return
        moment = self.elapsed() if moment is None else moment
        ts = time.strftime("%H:%M:%S", time.gmtime(moment))
        with self.file_lock:
            self.file.write(f"[{ts}] — {text} —\n")
            self.file.flush()
        self.emit({"type": "note", "time": ts, "start": moment, "marker_id": marker_id, "text": text})

    def _open_capture(self, label):
        """Arranca la captura de una fuente con su dispositivo elegido. Devuelve un aviso o None."""
        src = self.sources[label]
        for old in self.retired:
            if old.label == label and old.is_alive():
                raise RuntimeError(f"{label}: el dispositivo anterior todavía se está cerrando")
        if label == "Yo":
            dev, fell_back = audio.mic(src["id"])
        else:
            dev, fell_back = audio.system_loopback(src["id"])
        mn, mx = self.chunk
        def guard(callback):
            def deliver(*args):
                if self.captures.get(label) is cap or (callback == self._backup_submit and cap in self.retired and cap.is_alive()):
                    callback(*args)
            return deliver
        cap = audio.SourceCapture(label, dev, self.queue, self.t0, guard(self.level), mn, mx,
                                  guard(self.on_partial), guard(self._backup_submit))
        self.captures[label] = cap
        cap.start()
        if not cap.ready.wait(5):
            cap.stop()
            self.retired.append(cap)
            self.captures.pop(label, None)
            raise RuntimeError(f"No responde el dispositivo de {label}")
        if cap.error:
            cap.stop()
            self.retired.append(cap)
            self.captures.pop(label, None)
            raise RuntimeError(f"No se pudo abrir {label}: {cap.error}")
        if self.source_health.get(label, {}).get("state") != "reconnecting":
            self.source_health[label] = {"state": "healthy", "error": ""}
        if fell_back:
            return f"{'micrófono' if label == 'Yo' else 'salida'} elegido no disponible, uso el predeterminado"
        return None

    def _close_capture(self, label):
        cap = self.captures.pop(label, None)
        self._end_source_gap(label, "fuente detenida")
        self.source_health[label] = {"state": "idle", "error": ""}
        if cap:
            self.retired.append(cap)
            cap.stop()

    def set_source(self, label, enabled=None, device_id=None):
        with self.lock:
            if self.state in ("starting", "pausing", "finishing"):
                raise HTTPException(409, "Espera a que termine la transición")
            src = self.sources[label]
            changed_dev = device_id is not None and device_id != src["id"]
            if device_id is not None:
                src["id"] = device_id
            if enabled is not None:
                src["enabled"] = enabled
            if label == "Yo":
                settings.save({"use_mic": src["enabled"], "mic_id": src["id"]})
            else:
                settings.save({"speaker_id": src["id"]})
            if self.active:
                if changed_dev or not src["enabled"]:
                    self._end_source_gap(label, "selección cambiada" if changed_dev else "fuente desactivada")
                    self.source_health[label] = {"state": "idle", "error": ""}
                active = label in self.captures
                if active and (not src["enabled"] or changed_dev):
                    self._close_capture(label)
                    if not src["enabled"]:
                        self._note(f"{'micrófono' if label == 'Yo' else 'audio de la reunión'} apagado")
                if src["enabled"] and label not in self.captures:
                    try:
                        warn = self._open_capture(label)
                    except Exception as exc:
                        self._source_failed(label, exc)
                        return self.sources_state()
                    name = self.captures[label].device.name
                    self._note(f"{'micrófono' if label == 'Yo' else 'audio de la reunión'}: {name}"
                               + (f" ({warn})" if warn else ""))
        state = self.sources_state()
        broadcast(state)
        return state

    def start(self, req):
        language, model_name = req.language, req.model
        try:
            engine = self.get_model(model_name)
            engine.hotwords = vocabulary_hotwords(self.corrections)
            if models.is_english_only(model_name):
                language = "en"
            with self.lock:
                if not self.running:
                    self.status("finished", "Sesión cancelada antes de grabar")
                    return
                self.t0 = time.monotonic()
                self.paused_at = None
                title = self.title
                folder = validate_output(str(self.output_folder))
                stem = file_stem(f"{datetime.now():%Y-%m-%d_%H%M%S}", title)
                n = 0
                while True:
                    self.path = folder / f"{stem}{f' ({n})' if n else ''}.md"
                    if any(self.path.with_suffix(ext).exists() for ext in (".txt", ".session", ".analysis.json", ".analysis.md", ".md.edits", ".txt.edits")):
                        n += 1
                        continue
                    try:
                        self.file = open(self.path, "x", encoding="utf-8")
                        break
                    except FileExistsError:
                        n += 1
                self.file.write(f"# {title} — {datetime.now():%Y-%m-%d %H:%M}\n\n")
                self.file.flush()
                folder = self.path.with_suffix(".session")
                folder.mkdir()
                self.archive_path = folder / "session.json"
                if self.backup_enabled:
                    self.backup = recording.AudioBackup(folder, self.backup_failed)
                self.persist()
                self.queue = audio.new_queue()
                self.chunk = engine.chunk
                self.retired = []
                notes = []
                for label in ("Otros", "Yo"):
                    if self.sources[label]["enabled"]:
                        try:
                            warn = self._open_capture(label)
                        except Exception as exc:
                            self._source_failed(label, exc)
                            warn = None
                        if warn:
                            notes.append(warn)
                self.active = True
            self.last_final = {}
            self.partials = {}
            self.engine = engine
            self.lagging = False
            self.partial_worker = threading.Thread(target=self._partials_work,
                args=(engine, language or None), daemon=True)
            self.partial_worker.start()
            self.base_status = (f"Grabando ({engine.name} · {engine.device}) · {len(self.corrections.rules)} reglas"
                                + (" · bloques largos, sin texto en vivo" if not engine.live_ok else "")
                                + (" · " + "; ".join(notes) if notes else ""))
            with self.lock:
                if self.state == "starting":
                    self.status("recording", self.base_status)
            broadcast(self.sources_state())
            self.source_monitor = threading.Thread(target=self._monitor_sources, daemon=True)
            self.source_monitor.start()
            self._work(self.queue, engine, language or None)
        except Exception as exc:
            self.failure_text = str(exc)
            with self.lock:
                self.running = self.active = False
                for label in list(self.captures):
                    self._close_capture(label)
            for cap in self.retired:
                cap.join()
            if self.queue is not None and self.file is not None:
                self.status("finishing", f"Error: {exc}. Guardando audio pendiente…")
                self._work(self.queue, engine, language or None)
            else:
                if self.file:
                    self.file.close()
                    self.file = None
                self.status("finished", f"Error: {exc}")

    def on_partial(self, label, start, chunk):
        if not self.live or time.monotonic() < self.partials_paused_until:
            return
        if self.engine is None or not self.engine.live_ok:
            return
        if self.engine.device == "cpu":  # en CPU, provisionales más espaciados para no saturar el procesador
            now = time.monotonic()
            if now - self.partial_last.get(label, 0) < 1.2:
                return
            self.partial_last[label] = now
        with self.partials_cv:
            self.partials[label] = (start, chunk)  # solo importa el más reciente
            self.partials_cv.notify()

    def _partials_work(self, engine, language):
        """Texto provisional: retranscribe la frase en curso sin bloquear a los finales."""
        while self.running:
            if not self.active:
                time.sleep(0.05)
                continue
            with self.partials_cv:
                if not self.partials:
                    self.partials_cv.wait(timeout=0.5)
                    continue
                label, (start, chunk) = self.partials.popitem()
            if not self.active:
                continue
            if len(chunk) < audio.TARGET_RATE:  # con menos de 1 s Whisper tiende a inventar
                continue
            if not self.queue.empty() or start <= self.last_final.get(label, -1):
                continue  # hay finales pendientes o esta frase ya se cerró
            t = time.monotonic()
            if self.engine is None or not self.engine.live_ok:
                continue
            try:
                text = self._infer(chunk, language, self.context or None, fast=True)
            except Exception:
                continue
            if time.monotonic() - t > 2.0:  # motor lento: pausar el texto en vivo un rato
                self.partials_paused_until = time.monotonic() + 3
            if self.active and text and start > self.last_final.get(label, -1):
                self.emit({"type": "partial", "source": label,
                           "time": time.strftime("%H:%M:%S", time.gmtime(start)), "text": text})

    @staticmethod
    def _drop_overlap(prev: str, text: str) -> str:
        """Si el bloque empieza repitiendo las últimas palabras del anterior (palabra partida), las quita."""
        norm = lambda w: re.sub(r"[^\w]", "", w.lower())
        pw, tw = prev.split(), text.split()
        for n in range(min(4, len(pw), len(tw) - 1), 0, -1):
            if [norm(w) for w in pw[-n:]] == [norm(w) for w in tw[:n]] and any(norm(w) for w in tw[:n]):
                rest = " ".join(tw[n:])
                return rest[:1].upper() + rest[1:] if prev.rstrip().endswith((".", "?", "!")) else rest
        return text

    def _alive(self):
        return any(c.is_alive() for c in list(self.captures.values()) + self.retired)

    def _work(self, q, engine, language):
        prompts = {}
        while self.running or not q.empty() or self._alive():
            with self.lock:
                if self.state == "pausing" and q.empty() and not self._alive():
                    # Freeze at capture stop, excluding both drain time and the pause.
                    self.partials.clear()
                    self._note("Pausa")
                    self.status("paused", "En pausa · Reanudar continúa en el mismo archivo")
            try:
                label, start, chunk = q.get(timeout=0.1)
            except Exception:
                continue
            self.last_final[label] = start
            self._report_backlog(len(chunk))
            try:
                text = self._infer(chunk, language, self.prompt(prompts.get(label)))
            except Exception as exc:
                self.failure_text = f"Hay bloques sin transcribir: {exc}"
                self._note(f"{label}: bloque no transcrito de {start:.2f} a {start + len(chunk) / audio.TARGET_RATE:.2f} s: {exc}")
                self.emit({"type": "partial", "source": label, "text": ""})
                broadcast({"type": "status", "text": self.failure_text})
                continue
            text = self._drop_overlap(prompts.get(label, ""), text)
            text = self.corrections.apply(text)
            if not text:
                self.emit({"type": "partial", "source": label, "text": ""})  # limpia el provisional
                continue
            prompts[label] = text[-200:]
            ts = time.strftime("%H:%M:%S", time.gmtime(start))
            with self.lock:
                try:
                    with self.file_lock:
                        self.file.write(f"[{ts}] [{label}] {text}\n")
                        self.file.flush()
                except OSError as exc:
                    self.failure_text = f"Error de escritura; la transcripción puede estar incompleta: {exc}"
                    self.stop()
                self.emit({"type": "text", "time": ts, "start": start,
                           "end": start + len(chunk) / audio.TARGET_RATE, "source": label, "text": text})
        if self.source_monitor and self.source_monitor is not threading.current_thread():
            self.source_monitor.join()
        if self.partial_worker and self.partial_worker is not threading.current_thread():
            self.partial_worker.join()
        with self.lock:
            with self.file_lock:
                try:
                    self.file.close()
                except OSError as exc:
                    self.failure_text = f"Error al cerrar el archivo: {exc}"
                self.file = None
            self.duration = self.elapsed()
            if self.backup:
                self.backup.close(self.duration)
            self.partials.clear()
            self.persist()
            self.finalized = True
            self.last_model_use = time.monotonic()
            session_finished(self)
            self.status("finished", (f"Error: {self.failure_text}. Archivo: {self.path}"
                        if self.failure_text else f"Finalizada. Guardado en {self.path}"))
            broadcast(self.sources_state())

    def stop(self):
        with self.lock:
            if self.state in ("ready", "finished", "finishing"):
                return self.snapshot()
            for label in self.sources:
                self._close_capture(label)
            self.duration = self.elapsed()
            if self.paused_at is None:
                self.paused_at = time.monotonic()
            self.running = False
            self.active = False
            self.status("finishing", "Terminando… procesando todo el audio pendiente")
        return self.snapshot()


session = Session()
probe = AudioProbe(broadcast)
discreet = False


def dictation_sound(kind):
    if not settings.load()["dictation_sounds"] or sys.platform != "win32":
        return
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_OK if kind == "start" else winsound.MB_ICONASTERISK)
    except Exception:
        pass  # sounds are a courtesy


def dictation_engine():
    return session.get_model(settings.load()["model"])


hotkeys = hotkey.HotkeyService()
hotkey_error = None


def dictation_recording(active):
    """Esc cancels only while recording, so it keeps working in other apps the rest of the time."""
    try:
        if active:
            hotkeys.register("cancel", "esc", dictation.cancel, allow_bare=True)
        else:
            hotkeys.unregister("cancel")
    except Exception as exc:
        print(f"[transcriptor] Esc no disponible para cancelar el dictado: {exc}")


dictation_store = DictationStore(output_dir)
dictation = dictation_module.DictationController(
    open_mic=lambda mic_id: audio.mic(mic_id)[0], get_engine=dictation_engine, gpu_lock=session.gpu,
    corrections=current_corrections, store=dictation_store, deliver=paste.deliver, emit=broadcast,
    settings_load=settings.load, foreground_app=paste.foreground_app, on_recording=dictation_recording,
    sound=dictation_sound, compress=lambda dictation_id: enqueue_dictation_compression(dictation_id),
    model_label=models.short_label,
    speech=lambda samples: session.detector.speech_only(samples)
    if settings.load().get("speech_detection", True) else None,
    vocabulary=lambda: personal_terms.terms())

dictation_compress_jobs = queue.Queue()
dictation_compress_worker = None


def dictation_compression_loop():
    while True:
        dictation_id = dictation_compress_jobs.get()
        try:
            dictation_store.compress(dictation_id)
        except Exception as exc:  # the WAV stays and plays; the next startup retries
            print(f"[transcriptor] No se pudo comprimir el dictado {dictation_id}: {exc}")


def enqueue_dictation_compression(dictation_id):
    global dictation_compress_worker
    dictation_compress_jobs.put(dictation_id)
    if dictation_compress_worker is None or not dictation_compress_worker.is_alive():
        dictation_compress_worker = threading.Thread(target=dictation_compression_loop, name='dictation-compress',
                                                     daemon=True)
        dictation_compress_worker.start()


def maintain_dictation_audio(startup=False):
    """Apply the audio retention; at startup also recover what a crash left behind."""
    try:
        if startup:
            dictation_store.recover()
        dictation_store.purge(settings.load()["dictation_retention_days"])
        if startup:
            for dictation_id in dictation_store.pending_audio():
                enqueue_dictation_compression(dictation_id)
    except Exception as exc:
        print(f"[transcriptor] Mantenimiento del audio de dictados: {exc}")


def register_hotkeys():
    """Bind the dictation shortcuts; a busy one is reported, not fatal."""
    global hotkey_error
    hotkey_error = None
    config = settings.load()
    if not config["dictation_enabled"]:
        hotkeys.unregister("dictate")
        hotkeys.unregister("repaste")
        return None
    errors = []
    for name, spec, action in (("dictate", config["dictation_hotkey"], dictation.toggle),
                               ("repaste", "ctrl+alt+v", dictation.repaste_last)):
        try:
            hotkeys.register(name, spec, action)
        except (hotkey.HotkeyBusy, ValueError, OSError, TimeoutError) as exc:
            errors.append(str(exc))
    if errors:
        hotkey_error = " ".join(errors)
        broadcast({"type": "dictation", "state": "error", "message": hotkey_error})
    return hotkey_error


downloading = {}


def change_marker(marker_id, text):
    with session.lock:
        marker = next((m for m in session.markers if m['id'] == marker_id), None)
        if marker is None:
            raise HTTPException(404, "Marcador no encontrado")
        if text is None:
            session.markers.remove(marker)
        else:
            marker['text'] = text
        # Keep the TXT annotations consistent with edits, including reopened sessions.
        with session.file_lock:
            for item in session.history:
                if item.get('marker_id') == marker_id:
                    item['text'] = f"Marcador: {text}" if text is not None else "Marcador eliminado"
            if session.path and session.path.is_file():
                with session.path.open(encoding="utf-8") as current_txt:
                    header = current_txt.readline()
                lines = [header.rstrip("\n") + "\n\n"]
                for item in session.history:
                    if item['type'] == 'text':
                        lines.append(f"[{item['time']}] [{item['source']}] {item['text']}\n")
                    else:
                        lines.append(f"[{item['time']}] — {item['text']} —\n")
                if session.file:
                    session.file.seek(0)
                    session.file.write(''.join(lines))
                    session.file.truncate()
                    session.file.flush()
                else:
                    session.path.write_text(''.join(lines), encoding='utf-8')
        session.persist()
        message = {"type": "markers", "session_id": session.session_id, "markers": session.markers,
                   "history": list(session.history)}
        broadcast(message)
        return message


def live_session():
    with session.lock:
        if not session.session_id or not session.archive_path:
            return None
        return {**session.snapshot(), 'state':'finished' if session.finalized else session.state, 'history':list(session.history)}


repository = SessionRepository(output_dir, live_session, BASE / 'state' / 'session-index.json')
session_edits = SessionEdits(lambda:repository, mapping_store)
credentials = analysis.WindowsCredentials()


def analysis_config():
    saved = settings.load().get('analysis', {})
    config = {**analysis.DEFAULTS, **saved}
    for field in ('partial_output_tokens','consolidation_output_tokens','final_output_tokens'):
        if field not in saved:
            config[field] = min(config[field], config['max_output_tokens'])
    return config


insight_rules = InsightRules(insights.BASE_RULES, BASE / 'state' / 'insight-rules.user.json')
analysis.templates = analysis.AnalysisTemplates(analysis.templates.base_path, BASE / 'state' / 'analysis-templates.user.json')


def insights_config():
    return {**insights.DEFAULTS, **settings.load().get('insights', {})}


def insight_completion(config):
    """Small, non-retried call that reuses the analysis provider and its stored key."""
    provider = analysis_config()
    model = config['model'].strip() or provider.get('model', '')
    if not model:
        return None
    base_url = provider.get('base_url', analysis.DEFAULTS['base_url'])
    try:
        key = credentials.get(base_url)
    except Exception:
        key = None
    if not key and urlparse(base_url).hostname not in ('localhost', '127.0.0.1'):
        return None
    call_config = {**analysis.DEFAULTS, **provider, 'model':model}
    call_config['timeout_seconds'] = min(call_config['timeout_seconds'], 30)
    def complete(system, text, max_tokens):
        return analysis.request_completion({**call_config, 'max_output_tokens':max_tokens}, key or 'local', system, text)
    return complete


def make_insight_engine(owner):
    config = insights_config()
    sid = owner.session_id
    def emit(message):
        broadcast({**message, 'session_id':sid})
        if message['type'] == 'insight' and owner.session_id == sid:
            owner.persist()
    return insights.InsightEngine(config, emit, insight_completion(config) if config['mode'] != 'off' else None,
                                  rules=insight_rules)


def current_insights():
    if not session.insights:
        raise HTTPException(409, 'No hay una sesión en curso')
    return session.insights


def rules_call(action):
    try:
        action()
    except KeyError:
        raise HTTPException(404, 'Regla no encontrada')
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except OSError:
        raise HTTPException(500, 'No se pudieron guardar las reglas de insights')
    return insight_rules.listing()


def get_analysis_queue():
    global analysis_queue
    with analysis_queue_lock:
        if analysis_queue is None:
            analysis_queue = analysis.AnalysisQueue(repository, BASE / 'state' / 'analysis-queue.json',
                                                   analysis_config, credentials, broadcast,
                                                   lambda state: desktop.notify(state) if desktop else None)
        return analysis_queue


compression_jobs = queue.Queue()
compressing = set()
compression_worker = None
compression_batch = None
OPUS_SHARE = 25 / 512  # measured Opus kbps over 16 kHz, 16-bit stereo PCM


class CompressionGuard:
    """Reusable: the same locks as the other writers of session.json, always in this order."""
    def __enter__(self):
        self.held = (repository.lock, session.archive_lock)
        for lock in self.held:
            lock.acquire()

    def __exit__(self, *_):
        for lock in reversed(self.held):
            lock.release()


def compress_session_audio(sid, batch=False):
    """Compress one session now. Failures keep the WAV and only produce a notice."""
    try:
        broadcast({'type':'audio_compress', 'session_id':sid, 'state':'running'})
        manifest = repository.paths[sid]
        report = audio_compress.compress_session(manifest, lock=CompressionGuard(),
                                                 on_renamed=lambda old, new: session.part_renamed(manifest, old, new))
    except Exception as exc:
        report = {'converted':0, 'skipped':0, 'freed':0, 'errors':[{'file':'', 'error':type(exc).__name__}]}
    broadcast({'type':'audio_compress', 'session_id':sid, 'state':'error' if report['errors'] else 'done', 'batch':batch, **report})
    return report


def compression_loop():
    while True:
        sid, batch = compression_jobs.get()
        try:
            report = compress_session_audio(sid, batch is not None)
        finally:
            compressing.discard(sid)
        if batch is not None:
            batch_step(batch, report)


def batch_step(batch, report):
    global compression_batch
    batch['done'] += 1
    batch['freed'] += report['freed']
    batch['failed'] += bool(report['errors'])
    finished = batch['done'] == batch['total']
    if finished:
        compression_batch = None
    broadcast({'type':'audio_batch', 'state':'done' if finished else 'running', **batch})


def enqueue_compression(sid, batch=None):
    global compression_worker
    compressing.add(sid)
    compression_jobs.put((sid, batch))
    if compression_worker is None or not compression_worker.is_alive():
        compression_worker = threading.Thread(target=compression_loop, daemon=True)
        compression_worker.start()


def session_finished(captured):
    try:
        repository.register(captured.archive_path)
        broadcast({'type':'session_saved', 'session_id':captured.session_id})
        if (captured.backup and captured.backup.parts) or captured.saved_parts:
            enqueue_compression(captured.session_id)
        if analysis_config()['automatic'] and not captured.failure_text and not captured.archive_error:
            queue = get_analysis_queue()
            queue.enqueue(captured.session_id, captured.template, automatic=True)
            if not shutting_down and (desktop is None or not desktop.exiting):
                queue.start()
    except Exception as exc:
        message = str(exc) if isinstance(exc, ValueError) else 'No se pudo preparar el análisis. Revisa la configuración y el almacenamiento.'
        try:
            saved = repository.analysis(captured.session_id)
            repository.save_analysis(captured.session_id, {**saved, 'state':'error', 'error':message, 'updated_at':analysis.now()})
        except (OSError, KeyError):
            pass
        broadcast({'type':'analysis', 'session_id':captured.session_id, 'state':'error', 'error':message})


def export_name(data, fmt):
    stem = Path(data['txt_path']).stem if data.get('txt_path') else 'Reunión'
    return stem + session_export.FORMATS[fmt]


def stored_session(sid):
    try:
        return repository.get(sid)
    except KeyError as exc:
        raise HTTPException(404, str(exc))
    except (OSError, ValueError, TypeError) as exc:
        raise HTTPException(400, str(exc))


def editor_executable(editor):
    candidates = []
    if editor == 'obsidian':
        if os.name == 'nt':
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r'obsidian\shell\open\command') as key:
                    command = winreg.QueryValue(key, None)
                match = re.match(r'^"([^"]+\.exe)"', command, re.I)
                if match:
                    candidates.append(Path(match[1]))
            except OSError:
                pass
        candidates += [Path(os.environ.get('ProgramFiles', 'C:/Program Files'))/'Obsidian/Obsidian.exe',
                       Path(os.environ.get('LOCALAPPDATA', ''))/'Obsidian/Obsidian.exe']
    else:
        user_bin = Path(os.environ.get('LOCALAPPDATA', ''))/'Programs/Microsoft VS Code Insiders/bin'
        command = shutil.which('code-insiders', path=str(user_bin)) or shutil.which('code-insiders')
        if command:
            # Launch the actual executable, avoiding cmd.exe and shell parsing of file names.
            candidates.append(Path(command).parent.parent/'Code - Insiders.exe')
        candidates += [Path(os.environ.get('ProgramFiles', 'C:/Program Files'))/'Microsoft VS Code Insiders/Code - Insiders.exe',
                       Path(os.environ.get('LOCALAPPDATA', ''))/'Programs/Microsoft VS Code Insiders/Code - Insiders.exe']
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    name = 'Obsidian' if editor == 'obsidian' else 'VS Code Insiders'
    raise HTTPException(400, f'No se encontró {name}. Instala la aplicación para abrir el documento.')


@contextmanager
def editing_session(sid, text_change=False):
    # Finished-session readers inside queue/review locks never acquire the capture lock.
    with ExitStack() as stack:
        stack.enter_context(session.lock)
        if sid == session.session_id and not session.finalized:
            raise HTTPException(409,'Termina el procesamiento de esta sesión antes de modificarla')
        if analysis_queue is not None and analysis_queue.repository is repository:
            stack.enter_context(analysis_queue.condition)
            if text_change and any(j['session_id']==sid and j['state'] in ('pending','running') for j in analysis_queue.jobs):
                raise HTTPException(409,'Espera a que termine el análisis de esta sesión antes de cambiar su texto')
        stack.enter_context(reviews.lock)
        if text_change and sid in reviews.scanning:
            raise HTTPException(409,'Espera a que termine la búsqueda de palabras de esta sesión')
        stack.enter_context(repository.lock)
        if discreet: raise HTTPException(409,'Muestra el contenido para modificar la sesión')
        yield


def edit_operation(sid, operation, text_change=False):
    try:
        with editing_session(sid,text_change):
            data = operation()
            if 'history' in data:
                if sid == session.session_id and session.finalized:
                    session.title = data['title']
                    session.history = list(data['history'])
                broadcast({'type':'session_updated','session_id':sid,'title':data['title'],'history':data['history']})
            return data
    except MappingConflict as exc:
        raise HTTPException(409,str(exc))
    except KeyError:
        raise HTTPException(404,'Sesión no encontrada; actualiza el listado')
    except (OSError,ValueError,TypeError) as exc:
        raise HTTPException(400,str(exc) if isinstance(exc,ValueError) else 'No se pudieron leer o guardar los archivos de la sesión. Se conserva el respaldo; revisa permisos y almacenamiento.')


def stored_marker_change(sid, marker_id, text):
    if sid == session.session_id:
        return change_marker(marker_id, text)
    try:
        data = repository.change_marker(sid, marker_id, text)
        broadcast({'type':'markers', 'session_id':sid, 'markers':data['markers'], 'history':data['history']})
        return data
    except KeyError as exc:
        raise HTTPException(404, str(exc))
    except (OSError, ValueError) as exc:
        raise HTTPException(400, str(exc))


def sessions_with_wav():
    """Finished sessions still holding a WAV, including one left over after an interrupted run."""
    found = {}
    for row in repository.list()['sessions']:
        sid = row['session_id']
        if row.get('legacy') or row.get('state') != 'finished' or sid in compressing:
            continue
        try:
            data = repository.get(sid, include_live=False)
            for part in data['parts']:
                wav = repository.audio_path(data['archive_path'], part['file']).with_suffix('.wav')
                if wav.is_file() and wav.stat().st_size > 44:
                    found[sid] = found.get(sid, 0) + wav.stat().st_size
        except (OSError, ValueError, KeyError):
            continue  # the list already warns about unreadable sessions
    return found


def compression_state():
    found = sessions_with_wav()
    wav_bytes = sum(found.values())
    return {'sessions':len(found), 'wav_bytes':wav_bytes, 'estimated_free':round(wav_bytes * (1 - OPUS_SHARE)),
            'batch':compression_batch}


def template_listing():
    return {'templates':analysis.templates.all(), 'system':analysis.SYSTEM,
            'stages':{stage:analysis_pipeline.instructions('', '{formato}', stage).strip() for stage in ('extract','consolidate','final')},
            'question_system':analysis.QUESTION_SYSTEM}


def analysis_document(sid):
    stored_session(sid)
    try:
        path = repository.markdown_path(sid)
        if not path.exists():
            path = repository.write_markdown(sid)
        return path
    except KeyError as exc:
        raise HTTPException(404, str(exc).strip("'"))
    except (OSError, ValueError) as exc:
        raise HTTPException(500, f'No se pudo generar el documento del análisis: {exc}')


MANAGER_ROUTE = re.compile(r'^#/[a-z0-9/_-]{0,120}$')


# --- CHG-015: suggest recording when a call app takes the microphone -------------------------------------
def call_busy():
    return session.state not in ("ready", "finished") or dictation.state != "idle"


calls = call_detector.CallDetector(
    call_detector.NullSource(), broadcast,
    enabled=lambda: settings.load()["call_suggest"],
    ignored=lambda: settings.load()["call_ignore"],
    busy=call_busy, recording=lambda: session.state in ("recording", "paused"))


def safe_audio_path(name):
    if not session.archive_path or Path(name).name != name or Path(name).suffix not in AUDIO_TYPES:
        raise HTTPException(400, "Referencia de audio inválida")
    root = session.archive_path.parent.resolve()
    path = (root / name).resolve()
    if path.parent != root:
        raise HTTPException(400, "Referencia de audio fuera de la sesión")
    return path


def personal_terms_path():
    local = Path(os.environ.get('LOCALAPPDATA',str(Path.home() / 'AppData' / 'Local')))
    return local / 'Transcriptor' / 'terms.tsv'


personal_terms = PersonalTerms(personal_terms_path)
local_spelling = LocalSpelling(BASE / 'dictionaries')
reviews = ReviewService(lambda:repository, local_spelling, personal_terms, mapping_store, broadcast)


def review_operation(action):
    try:
        return action()
    except MappingConflict as exc:
        raise HTTPException(409,str(exc))
    except KeyError as exc:
        raise HTTPException(404,str(exc))
    except (ValueError,UnicodeError) as exc:
        raise HTTPException(400,str(exc))
    except OSError:
        raise HTTPException(400,'No se pudo leer o guardar el vocabulario o la revisión. Revisa permisos y almacenamiento; no se confirmó la operación.')


def mutate_mapping(file_id, revision, operation, row_id=None, rule=None):
    try:
        result = mapping_store.mutate(file_id,revision,operation,row_id,rule)
        with dictionary_lock:
            fixes._stamp = None
            current_corrections()
        broadcast({'type':'dictionary_changed'})
        return result
    except MappingConflict as exc:
        raise HTTPException(409,str(exc))
    except KeyError as exc:
        raise HTTPException(404,str(exc))
    except ValueError as exc:
        raise HTTPException(400,str(exc))
    except (OSError,UnicodeError):
        raise HTTPException(400,'No se pudo guardar el archivo. Revisa permisos, almacenamiento y codificación; no se confirmó el cambio.')


def dict_state():
    current = current_corrections()
    missing = current.missing
    if dictionary_selection()[1] == 'Predeterminado':  # the personal file is created with the first replacement
        missing = [p for p in missing if p != str(personal_mappings_path())]
    return {"dict_paths": ";".join(str(p) for p in current.paths), "rules": len(current.rules),
            "missing": missing}


def dictation_settings_state():
    config = settings.load()
    return {"enabled": config["dictation_enabled"], "hotkey": config["dictation_hotkey"],
            "hotkey_label": hotkey.format_spec(config["dictation_hotkey"]), "paste": config["dictation_paste"],
            "sounds": config["dictation_sounds"], "language": config["dictation_language"],
            "retention_days": config["dictation_retention_days"],
            "available": hotkeys.available(), "hotkey_error": hotkey_error, "state": dictation.state}


def set_opacity(value):
    if window is None or window.native is None:
        return
    from System import Action  # pythonnet, viene con pywebview en Windows
    form = window.native
    value = max(0.2, min(1.0, value))
    form.Invoke(Action(lambda: setattr(form, "Opacity", value)))


dragging = threading.Event()


def _drag_loop(hwnd):
    """Sigue al cursor mientras el botón izquierdo esté presionado (WebView2 retiene la captura del mouse)."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    pt, rect = wintypes.POINT(), wintypes.RECT()
    user32.GetCursorPos(ctypes.byref(pt))
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    dx, dy = pt.x - rect.left, pt.y - rect.top
    try:
        while user32.GetAsyncKeyState(0x01) & 0x8000:  # VK_LBUTTON
            user32.GetCursorPos(ctypes.byref(pt))
            # SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE
            user32.SetWindowPos(hwnd, 0, pt.x - dx, pt.y - dy, 0, 0, 0x0001 | 0x0004 | 0x0010)
            time.sleep(0.008)
    finally:
        dragging.clear()
