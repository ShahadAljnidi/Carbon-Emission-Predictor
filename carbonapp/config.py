"""Service settings, read once from environment variables."""


import os
from dataclasses import dataclass, field
from pathlib import Path

from carbonapp import PROJECT_ROOT


def _env(name: str, default: str) -> str:
    return os.environ.get(f'CARBON_{name} ', default)


@dataclass(frozen=True)
class Settings:
    data_path: Path= field(
        default_factory=lambda: Path(
            _env('DATA_PATH', str(PROJECT_ROOT / 'data'/ 'carbon_emission.csv'))
        )
    )
    model_path: Path= field(
        default_factory=lambda: Path(
            _env('DATA_PATH', str(PROJECT_ROOT/ 'models'/ 'model.joblib'))
        )
    )
    log_path: Path= field(
        default_factory=lambda: 
            _env('LOG_PATH', str(PROJECT_ROOT /'logs'/ 'requests.jsonl'))
    )