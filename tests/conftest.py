import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from carbonapp.api import create_app
from carbonapp.config import Settings
from carbonapp.predictors import FakePredictor

VALID = dict(
    body_type="normal", sex="male", diet="omnivore", how_often_shower="daily",
    heating_energy_source="electricity", transport="private", vehicle_type="petrol",
    social_activity="sometimes", air_travel="rarely", waste_bag_size="medium",
    energy_efficiency="No", recycling=["Paper"], cooking_with=["Stove"],
    monthly_grocery_bill=150, vehicle_monthly_distance_km=5000,
    waste_bag_weekly_count=3, tv_pc_daily_hours=4, internet_daily_hours=4,
    new_clothes_monthly=5,
)


def read_log(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
    ]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    # Every test writes to its own log file and never touches logs/.
    return Settings(log_path=tmp_path / "requests.jsonl")


@pytest.fixture
def predictor() -> FakePredictor:
    return FakePredictor()


@pytest.fixture
def client(predictor: FakePredictor, settings: Settings):
    # "with" runs the app lifespan, exactly as uvicorn does at startup.
    with TestClient(create_app(predictor=predictor, settings=settings)) as c:
        yield c