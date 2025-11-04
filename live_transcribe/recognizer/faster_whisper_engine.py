from __future__ import annotations

import logging
from typing import Dict, Iterable, List, Optional

import numpy as np
from faster_whisper import WhisperModel

from ..config import TranscribeConfig

log = logging.getLogger(__name__)


class RealTimeTranscriber:
    def __init__(self, cfg: TranscribeConfig):
        self.cfg = cfg
        log.info("Loading faster-whisper model: %s (compute_type=%s)", cfg.model, cfg.compute_type)
        self.model = WhisperModel(cfg.model, device="auto", compute_type=cfg.compute_type)

    def transcribe(self, audio: np.ndarray) -> Iterable:
        segments, _info = self.model.transcribe(
            audio=audio,
            language=self.cfg.language,
            task=self.cfg.task,
            vad_filter=self.cfg.vad_filter,
            beam_size=self.cfg.beam_size,
            word_timestamps=self.cfg.word_timestamps,
            temperature=0.0,
            compression_ratio_threshold=2.4,
        )
        return segments


def segments_to_dicts(segments: Iterable, t_offset: float = 0.0) -> List[Dict]:
    out: List[Dict] = []
    for seg in segments:
        start = float(seg.start) + t_offset
        end = float(seg.end) + t_offset
        words = []
        if getattr(seg, "words", None):
            for w in seg.words:
                words.append({
                    "start": float(getattr(w, "start", 0.0)) + t_offset,
                    "end": float(getattr(w, "end", 0.0)) + t_offset,
                    "word": getattr(w, "word", ""),
                })
        out.append(
            {
                "id": getattr(seg, "id", None),
                "text": getattr(seg, "text", "").strip(),
                "start": start,
                "end": end,
                "words": words,
            }
        )
    return out
