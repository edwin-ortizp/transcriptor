"""Conservative, offline speech gate using faster-whisper's bundled Silero ONNX."""
import threading

import numpy as np


class SpeechDetector:
    def __init__(self):
        self.lock = threading.Lock()
        self.error = ""

    def _spans(self, samples):
        with self.lock:
            if self.error:
                return None
            try:
                from faster_whisper.vad import VadOptions, get_speech_timestamps
                return get_speech_timestamps(samples, VadOptions(
                    threshold=0.35, min_speech_duration_ms=0, speech_pad_ms=400))
            except Exception as exc:
                self.error = str(exc)
                return None

    def contains_speech(self, samples):
        """None means unavailable: callers must transcribe rather than discard audio."""
        spans = self._spans(samples)
        return None if spans is None else bool(spans)

    def speech_only(self, samples):
        """The stretches with voice joined (short pauses stay); empty without voice; None if unavailable."""
        spans = self._spans(samples)
        if spans is None:
            return None
        if not spans:
            return samples[:0]
        return np.concatenate([samples[s["start"]:s["end"]] for s in spans])
