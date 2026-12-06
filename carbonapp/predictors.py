"""Predictors: one interface, a fake for tests and the real trained model."""

from typing import Protocol

import joblib
import pandas as pd

from carbonapp.features import build_features
from carbonapp.schemas import PredictionInput


class Predictor(Protocol):
    """Anything that can turn a validated input into an emission value."""

    model_name= str

    def predict(self, inputs: PredictionInput) -> float: ...


class FakePredictor:
    """Returns a fixed value instantly. No model file needed."""

    model_name= 'fake-predictor'

    def __init__(self, value: float= 2000.0):
        self.value= value
        self.calls= 0


    def predict(self, inputs: PredictionInput) -> float:
        self.calls +=1
        return self.value



class SklearnPredictor:
    """The pipeline saved by train.py."""

    def __init__(self, model_path):
        try:
            bundle= joblib.load(model_path)
        except FileNotFoundError as exc:
            raise RuntimeError(
                f'No model at {model_path}. Run train.py first'
            ) from exc
        self.model= bundle['model']
        self.model_name= bundle['name']
        self.metrics= bundle['metrics']
        self.columns= bundle['columns']


    def predict(self, inputs: PredictionInput) -> float :
        row= pd.DataFrame([inputs.model_dump()])
        features= build_features(row)[self.columns]
        return float(self.model.predict(features)[0])