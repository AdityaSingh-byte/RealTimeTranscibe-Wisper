from __future__ import annotations

import logging
import platform
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import sounddevice as sd

from ..config import TranscribeConfig

log = logging.getLogger(__name__)


def list_devices() -> List[Dict[str, Any]]:
    devices = sd.query_devices()
    hostapis = sd.query_hostapis()
    res: List[Dict[str, Any]] = []
    for i, d in enumerate(devices):
        hostapi_name = hostapis[d["hostapi"]]["name"] if isinstance(d.get("hostapi"), int) else None
        res.append(
            {
                "id": i,
                "name": d.get("name"),
                "hostapi": hostapi_name,
                "max_input_channels": d.get("max_input_channels"),
                "max_output_channels": d.get("max_output_channels"),
                "default_samplerate": d.get("default_samplerate"),
            }
        )
    return res


def _select_device(device: Optional[str]) -> Optional[int]:
    if device is None:
        return None
    # If numeric index passed as string
    try:
        return int(device)
    except (TypeError, ValueError):
        pass
    # Search by substring
    name_q = str(device).casefold()
    for i, d in enumerate(sd.query_devices()):
        if name_q in str(d.get("name", "")).casefold():
            return i
    raise ValueError(f"Audio device not found: {device}")


class AudioCapture:
    def __init__(self, cfg: TranscribeConfig, on_audio: Callable[[np.ndarray], None]):
        self.cfg = cfg
        self.on_audio = on_audio
        self._stream: Optional[sd.InputStream] = None
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            if self._stream is not None:
                return
            device_index = _select_device(self.cfg.device)
            extra = None

            # WASAPI loopback for Windows system audio
            if self.cfg.source == "system" and platform.system() == "Windows":
                try:
                    extra = sd.WasapiSettings(loopback=True)
                    if device_index is None:
                        # default to current default output device for loopback
                        try:
                            _, default_output = sd.default.device
                            if isinstance(default_output, int) and default_output >= 0:
                                device_index = default_output
                        except Exception:
                            pass
                except Exception as e:
                    log.warning("WASAPI loopback not available: %s", e)

            log.info(
                "Opening audio stream: device=%s, samplerate=%s, channels=%s, source=%s",
                device_index,
                self.cfg.sample_rate,
                self.cfg.channels,
                self.cfg.source,
            )

            def _callback(indata: np.ndarray, frames: int, time: Any, status: sd.CallbackFlags) -> None:
                if status:
                    log.debug("Audio callback status: %s", status)
                try:
                    self.on_audio(indata.copy())
                except Exception:
                    log.exception("on_audio callback failed")

            # Determine block size (frames)
            blocksize = self.cfg.block_size if self.cfg.block_size is not None else int(self.cfg.sample_rate * self.cfg.chunk_seconds)
            if blocksize <= 0:
                blocksize = 0  # let backend decide

            self._stream = sd.InputStream(
                samplerate=self.cfg.sample_rate,
                channels=self.cfg.channels,
                dtype="float32",
                callback=_callback,
                blocksize=blocksize,
                device=device_index,
                extra_settings=extra,
            )
            self._stream.start()

    def stop(self) -> None:
        with self._lock:
            if self._stream is not None:
                try:
                    self._stream.stop()
                finally:
                    self._stream.close()
                self._stream = None
