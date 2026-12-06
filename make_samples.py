"""Write the two sample requests used to test the API."""

import json
from pathlib import Path

valid = dict(
    body_type="normal", sex="male", diet="omnivore", how_often_shower="daily",
    heating_energy_source="electricity", transport="private", vehicle_type="petrol",
    social_activity="sometimes", air_travel="rarely", waste_bag_size="medium",
    energy_efficiency="No", recycling=["Paper"], cooking_with=["Stove"],
    monthly_grocery_bill=150, vehicle_monthly_distance_km=5000,
    waste_bag_weekly_count=3, tv_pc_daily_hours=4, internet_daily_hours=4,
    new_clothes_monthly=5,
)
bad = dict(valid, transport="public")  # public transport with a petrol car

Path("samples").mkdir(exist_ok=True)
Path("samples/valid.json").write_text(json.dumps(valid), encoding="utf-8")
Path("samples/bad.json").write_text(json.dumps(bad), encoding="utf-8")
print("written")