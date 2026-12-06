"""The core: validated input in, one prediction out, one log line."""

import time
from datetime import datetime, timezone

from carbonapp.logs import JsonlLogger
from carbonapp.predictors import Predictor
from carbonapp.schemas import PredictionInput, PredictionResult


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)


class PredictionService:
    def __init__(self, predictor: Predictor, logger: JsonlLogger) -> None:
        self.predictor = predictor
        self.logger = logger

    def predict(self, inputs: PredictionInput, request_id: str) -> PredictionResult:
        started = time.perf_counter()
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "request_id": request_id,
            "model_name": self.predictor.model_name,
        }
        try:
            value = self.predictor.predict(inputs)
        except Exception as exc:
            record.update(
                status="error",
                error=type(exc).__name__,
                latency_ms=_elapsed_ms(started),
            )
            self.logger.write(record)
            raise
        latency_ms = _elapsed_ms(started)
        record.update(
            status="ok",
            error=None,
            latency_ms=latency_ms,
            predicted_emission=round(value, 1),
        )
        self.logger.write(record)
        return PredictionResult(
            request_id=request_id,
            model_name=self.predictor.model_name,
            predicted_emission=round(value, 1),
            latency_ms=latency_ms,
        )