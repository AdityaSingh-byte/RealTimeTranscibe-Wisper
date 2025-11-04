from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Dict, Optional
import queue

import numpy as np

from ..config import TranscribeConfig
from ..utils.ring_buffer import RingBuffer
from ..audio.capture import AudioCapture
from .faster_whisper_engine import RealTimeTranscriber, segments_to_dicts

log = logging.getLogger(__name__)


class EventSink:
    def emit(self, event: Dict) -> None:  # pragma: no cover - interface
        raise NotImplementedError


class PrintSink(EventSink):
    def emit(self, event: Dict) -> None:
        if event.get("type") == "segment":
            data = event.get("data", {})
            print(f"[{data.get('start', 0):6.2f} - {data.get('end', 0):6.2f}] {data.get('text','')}")
        else:
            print(event)


class QueueSink(EventSink):
    """Thread-safe in-memory queue for local embedding without any server."""

    def __init__(self, maxsize: int = 1000) -> None:
        self.queue: "queue.Queue[Dict]" = queue.Queue(maxsize=maxsize)

    def emit(self, event: Dict) -> None:
        try:
            self.queue.put_nowait(event)
        except queue.Full:
            # Drop if consumer is slow
            pass


class TranscribeService:
    def __init__(self, cfg: TranscribeConfig, sink: Optional[EventSink] = None):
        self.cfg = cfg
        self.sink = sink or PrintSink()
        self._ring = RingBuffer(capacity_seconds=max(60.0, cfg.window_seconds * 2.0), sample_rate=cfg.sample_rate)
        self._capture = AudioCapture(cfg, on_audio=self._on_audio)
        self._transcriber = RealTimeTranscriber(cfg)
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._last_emit_time = 0.0
        self._last_word_end_time = 0.0

    # Public API
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._last_emit_time = 0.0
        self._last_word_end_time = 0.0
        self._capture.start()
        self.sink.emit({"type": "status", "data": {"state": "running"}})
        self._thread = threading.Thread(target=self._run_loop, name="TranscribeLoop", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        try:
            self._capture.stop()
        finally:
            pass
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        self.sink.emit({"type": "status", "data": {"state": "stopped"}})

    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _on_audio(self, frames: np.ndarray) -> None:
        self._ring.append(frames)

    # Worker
    def _run_loop(self) -> None:
        min_frames = int(self.cfg.sample_rate * min(0.8 * self.cfg.window_seconds, self.cfg.chunk_seconds))
        while not self._stop.is_set():
            audio, t_offset = self._ring.last_window(self.cfg.window_seconds)
            if len(audio) >= min_frames:
                try:
                    segments = self._transcriber.transcribe(audio)
                    seg_dicts = segments_to_dicts(segments, t_offset=t_offset)
                    self._emit_new_words(seg_dicts)
                except Exception:
                    log.exception("Transcription step failed")
            time.sleep(self.cfg.step_seconds)

    def _emit_new_words(self, segs: list[dict]) -> None:
        # Emit only words we haven't emitted before, using end timestamp as a cursor.
        eps = 1e-3
        words_out: list[dict] = []
        segs_sorted = sorted(segs, key=lambda s: (s.get("start", 0.0), s.get("end", 0.0)))

        for s in segs_sorted:
            words = s.get("words") or []
            if words:
                for w in words:
                    w_end = float(w.get("end", 0.0))
                    if w_end > self._last_word_end_time + eps:
                        words_out.append(w)
            else:
                # Fallback if no word timestamps available: emit segment if it moved forward
                s_end = float(s.get("end", 0.0))
                if s_end > self._last_emit_time + eps and s.get("text"):
                    self._last_emit_time = s_end
                    payload = dict(s)
                    payload["is_final"] = True
                    self.sink.emit({"type": "segment", "data": payload})

        if words_out:
            start = float(words_out[0].get("start", self._last_word_end_time))
            end = float(words_out[-1].get("end", self._last_word_end_time))
            text = "".join([w.get("word", "") for w in words_out]).strip()
            self._last_word_end_time = end
            self._last_emit_time = max(self._last_emit_time, end)
            payload = {
                "id": None,
                "text": text,
                "start": start,
                "end": end,
                "words": words_out,
                "is_final": True,
            }
            self.sink.emit({"type": "segment", "data": payload})
