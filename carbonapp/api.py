"""HTTP front door: FastAPI routes, request ids and error logging."""

import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from carbonapp.config import Settings
from carbonapp.logs import JsonlLogger
from carbonapp.predictors import Predictor, SklearnPredictor
from carbonapp.schemas import PredictionInput, PredictionResult
from carbonapp.service import PredictionService

REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")


def create_app(
    predictor: Predictor | None = None, settings: Settings | None = None
) -> FastAPI:
    """Build the app. Tests pass a FakePredictor; production loads the model."""
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Load the model once at startup, never per request.
        logger = JsonlLogger(settings.log_path)
        app.state.logger = logger
        app.state.service = PredictionService(
            predictor or SklearnPredictor(settings.model_path), logger
        )
        yield

    app = FastAPI(title="Carbon Emission Predictor", version="1.0.0", lifespan=lifespan)

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        # Reuse the caller's id when it is safe; otherwise create a fresh one.
        incoming = request.headers.get("X-Request-ID", "")
        if REQUEST_ID_PATTERN.fullmatch(incoming):
            request_id = incoming
        else:
            request_id = uuid.uuid4().hex
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        errors = [
            {"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()
        ]
        # Log which fields failed, never the values the person typed.
        app.state.logger.write({
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "request_id": request.state.request_id,
            "status": "error",
            "error": "ValidationError",
            "fields": [".".join(str(p) for p in e["loc"][1:]) for e in errors],
        })
        return JSONResponse(status_code=422, content={"detail": errors})

    # A plain "def" route runs in a worker thread, so it never blocks the event loop.
    @app.post("/predict", response_model=PredictionResult)
    def predict(inputs: PredictionInput, request: Request) -> PredictionResult:
        return request.app.state.service.predict(inputs, request.state.request_id)

    return app

def create_app_with_ui() -> FastAPI:
    """The production entry point: API plus the Gradio form at /ui."""
    import gradio as gr

    from carbonapp.ui import build_ui

    app = create_app()
    return gr.mount_gradio_app(app, build_ui(app), path="/ui")