"""Shared feature building, used by training and by the service."""

import pandas as pd

CSV_TO_FIELD= {
    "Body Type": "body_type",
    "Sex": "sex",
    "Diet": "diet",
    "How Often Shower": "how_often_shower",
    "Heating Energy Source": "heating_energy_source",
    "Transport": "transport",
    "Vehicle Type": "vehicle_type",
    "Social Activity": "social_activity",
    "Frequency of Traveling by Air": "air_travel",
    "Waste Bag Size": "waste_bag_size",
    "Energy efficiency": "energy_efficiency",
    "Recycling": "recycling",
    "Cooking_With": "cooking_with",
    "Monthly Grocery Bill": "monthly_grocery_bill",
    "Vehicle Monthly Distance Km": "vehicle_monthly_distance_km",
    "Waste Bag Weekly Count": "waste_bag_weekly_count",
    "How Long TV PC Daily Hour": "tv_pc_daily_hours",
    "How Long Internet Daily Hour": "internet_daily_hours",
    "How Many New Clothes Monthly": "new_clothes_monthly",
}

CATEGORICAL= [
      "body_type", "sex", "diet", "how_often_shower", "heating_energy_source",
      "transport", "vehicle_type", "social_activity", "air_travel",
      "waste_bag_size", "energy_efficiency",
]

NUMERIC= [
     "monthly_grocery_bill", "vehicle_monthly_distance_km",
     "waste_bag_weekly_count", "tv_pc_daily_hours",
     "internet_daily_hours", "new_clothes_monthly",
]

RECYCLING_ITEMS= ["Paper", "Plastic", "Glass", "Metal"]
COOKING_ITEMS= ["Stove", "Oven", "Microwave", "Grill", "Airfryer"]

def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """df has snake_case columns, recycling and cooking_with hold lists."""
    out= df[CATEGORICAL + NUMERIC].copy()
    for item in RECYCLING_ITEMS:
        out[f'recycle_{item.lower()}'] = df["recycling"].apply(lambda xs: int(item in xs))
    for item in COOKING_ITEMS:
        out[f"cook_{item.lower()}"] = df["cooking_with"].apply(lambda xs: int(item in xs))
    return out