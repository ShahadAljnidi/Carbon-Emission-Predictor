"""Scratch script: load the real model and predict on three drivers."""

from carbonapp.config import Settings
from carbonapp.predictors import SklearnPredictor
from carbonapp.schemas import PredictionInput

predictor = SklearnPredictor(Settings().model_path)
print("Model:", predictor.model_name, predictor.metrics)

base = dict(
    body_type="normal", sex="male", diet="omnivore", how_often_shower="daily",
    heating_energy_source="electricity", transport="private", vehicle_type="petrol",
    social_activity="sometimes", air_travel="rarely", waste_bag_size="medium",
    energy_efficiency="No", recycling=["Paper"], cooking_with=["Stove"],
    monthly_grocery_bill=150, waste_bag_weekly_count=3,
    tv_pc_daily_hours=4, internet_daily_hours=4, new_clothes_monthly=5,
)
for km in (100, 5000, 9000):
    value = predictor.predict(PredictionInput(**base, vehicle_monthly_distance_km=km))
    print(f"{km:>5} km -> {value:8.1f}")