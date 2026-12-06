"""The data contract: what comes in and what goes out."""

from typing import Literal
from pydantic import BaseModel, Field, model_validator

MAX_DISTANCE= {'public': 2000, 'walk/bicycle':99}


class PredictionInput(BaseModel):
    body_type: Literal["normal", "obese", "overweight", "underweight"]
    sex: Literal["female", "male"]
    diet: Literal["omnivore", "pescatarian", "vegan", "vegetarian"]
    how_often_shower: Literal["daily", "less frequently", "more frequently", "twice a day"]
    heating_energy_source: Literal["coal", "electricity", "natural gas", "wood"]
    transport: Literal["private", "public", "walk/bicycle"]
    vehicle_type: Literal["None", "diesel", "electric", "hybrid", "lpg", "petrol"]
    social_activity: Literal["never", "often", "sometimes"]
    air_travel: Literal["frequently", "never", "rarely", "very frequently"]
    waste_bag_size: Literal["extra large", "large", "medium", "small"]
    energy_efficiency: Literal["No", "Sometimes", "Yes"]
    recycling: list[Literal["Paper", "Plastic", "Glass", "Metal"]]
    cooking_with: list[Literal["Stove", "Oven", "Microwave", "Grill", "Airfryer"]]

    monthly_grocery_bill: int= Field(ge=0)
    vehicle_monthly_distance_km: int = Field(ge=0, le=9999)
    waste_bag_weekly_count: int = Field(ge=0)
    tv_pc_daily_hours: int = Field(ge=0, le=24)
    internet_daily_hours: int = Field(ge=0, le=24)
    new_clothes_monthly: int = Field(ge=0)
    monthly_grocery_bill: int = Field(ge=50, le=299)
    waste_bag_weekly_count: int = Field(ge=1, le=7)
    new_clothes_monthly: int = Field(ge=0, le=50)


    @model_validator(mode='after')
    def check_transport_rules(self):
        if self.transport == 'private' and self.vehicle_type == 'None':
            raise ValueError('Private transport needs a vehicle type.')
        if self.transport != 'private' and self.vehicle_type != 'None':
            raise ValueError('Only private transport can have a vehicle type.')
        limit= MAX_DISTANCE.get(self.transport)
        if limit is not None and self.vehicle_monthly_distance_km > limit:
            raise ValueError(f'Distance for {self.transport} is at most {limit} km.')
        return self


class PredictionResult(BaseModel):
    request_id: str
    model_name: str
    predicted_emission: float
    latency_ms: float