from __future__ import annotations

import argparse
import json
import logging
import signal
import sys
import time
from typing import Optional

import uvicorn

from .config import ServerConfig, TranscribeConfig
from .audio.capture import list_devices
from .utils.logging import setup_logging
from .recognizer.service import PrintSink, TranscribeService
from .server.api import create_app


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="live-transcribe", description="Live transcription using faster-whisper")
    p.add_argument("command", nargs="?", default="listen", choices=["listen", "serve"], help="Run mode")
    p.add_argument("--list-devices", action="store_true", help="List audio devices and exit")

    # Common transcription flags
    p.add_argument("--model", default="base", help="Model size or local path")
    p.add_argument("--compute-type", default="auto", help="CTranslate2 compute type")
    p.add_argument("--language", default=None, help="Force language (e.g. en)")
    p.add_argument("--task", default="transcribe", choices=["transcribe", "translate"], help="Task type")
    p.add_argument("--source", default="mic", choices=["mic", "system"], help="Audio source")
    p.add_argument("--device", default=None, help="Input device name or index")
    p.add_argument("--sample-rate", type=int, default=16000, help="Sample rate")
    p.add_argument("--channels", type=int, default=1, help="Channels (1=mono)")
    p.add_argument("--chunk-seconds", type=float, default=1.0, help="Audio chunk size (seconds)")
    p.add_argument("--block-size", type=int, default=None, help="Frames per audio callback; defaults to sample_rate*chunk_seconds")
    p.add_argument("--window-seconds", type=float, default=15.0, help="Sliding window size")
    p.add_argument("--step-seconds", type=float, default=None, help="Inference step interval; defaults to chunk-seconds")
    p.add_argument("--vad-filter", action=argparse.BooleanOptionalAction, default=True, help="Enable VAD filter")
    p.add_argument("--beam-size", type=int, default=1, help="Beam size (1=greedy)")
    p.add_argument("--word-timestamps", action=argparse.BooleanOptionalAction, default=True, help="Emit word timings")

    # Server options
    p.add_argument("--host", default="0.0.0.0", help="Server host (serve)")
    p.add_argument("--port", type=int, default=8000, help="Server port (serve)")
    p.add_argument("--no-cors", dest="cors", action="store_false", help="Disable CORS (serve)")

    return p.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    setup_logging()

    if args.list_devices:
        print(json.dumps({"devices": list_devices()}, indent=2))
        return 0

    if args.command == "serve":
        app = create_app(ServerConfig(host=args.host, port=args.port, cors=args.cors))
        uvicorn.run(app, host=args.host, port=args.port)
        return 0

    # Default: listen (local)
    step_seconds = args.step_seconds if args.step_seconds is not None else args.chunk_seconds

    cfg = TranscribeConfig(
        model=args.model,
        compute_type=args.compute_type,
        language=args.language,
        task=args.task,
        source=args.source,
        device=args.device,
        sample_rate=args.sample_rate,
        channels=args.channels,
        chunk_seconds=args.chunk_seconds,
        block_size=args.block_size,
        window_seconds=args.window_seconds,
        step_seconds=step_seconds,
        vad_filter=args.vad_filter,
        beam_size=args.beam_size,
        word_timestamps=args.word_timestamps,
    )
    svc = TranscribeService(cfg, sink=PrintSink())

    stop = False

    def _handle_sigint(sig, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sigint)
    signal.signal(signal.SIGTERM, _handle_sigint)

    svc.start()
    try:
        while not stop:
            time.sleep(0.2)
    finally:
        svc.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
