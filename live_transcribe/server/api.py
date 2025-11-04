from __future__ import annotations

import asyncio
import logging
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from ..config import ServerConfig, TranscribeConfig
from ..audio.capture import list_devices
from ..utils.logging import setup_logging
from ..recognizer.service import EventSink, TranscribeService
from .pubsub import EventBus

log = logging.getLogger(__name__)


class BusSink(EventSink):
    def __init__(self, bus: EventBus) -> None:
        self.bus = bus

    def emit(self, event):
        self.bus.publish(event)


def create_app(cfg: Optional[ServerConfig] = None) -> FastAPI:
    setup_logging()
    cfg = cfg or ServerConfig()
    app = FastAPI(title="LiveTranscribe", version="0.1.0")
    bus = EventBus()
    app.state.bus = bus
    app.state.service: Optional[TranscribeService] = None
    app.state.server_cfg = cfg

    if cfg.cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.on_event("startup")
    async def on_startup():
        bus.attach_loop(asyncio.get_running_loop())
        log.info("API startup complete")

    @app.get("/health")
    async def health():
        running = bool(app.state.service and app.state.service.running())
        return {"status": "ok", "running": running}

    @app.get("/devices")
    async def devices():
        return {"devices": list_devices()}

    @app.get("/config")
    async def get_config():
        svc = app.state.service
        return svc.cfg.model_dump() if svc else {}

    @app.post("/start")
    async def start(cfg: TranscribeConfig):
        # Stop previous service if any
        if app.state.service:
            try:
                app.state.service.stop()
            except Exception:
                log.exception("Error stopping previous service")
        app.state.service = TranscribeService(cfg, sink=BusSink(bus))
        app.state.service.start()
        return {"status": "started"}

    @app.post("/stop")
    async def stop():
        if app.state.service:
            app.state.service.stop()
            app.state.service = None
        return {"status": "stopped"}

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await ws.accept()
        q = bus.subscribe()
        try:
            # Send initial status
            await ws.send_json({"type": "status", "data": {"hello": "live-transcribe"}})
            while True:
                event = await q.get()
                await ws.send_json(event)
        except WebSocketDisconnect:
            pass
        except Exception:
            log.exception("WebSocket error")
        finally:
            bus.unsubscribe(q)
    return app

