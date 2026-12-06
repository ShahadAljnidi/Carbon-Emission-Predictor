"""Web UI front door: a Gradio form that calls the same PredictionService."""

import uuid
from datetime import datetime, timezone
from typing import get_args, get_origin

import gradio as gr
from fastapi import FastAPI
from pydantic import ValidationError

from carbonapp.schemas import PredictionInput

# field name: (label, default). Defaults match samples\valid.json.
DROPDOWNS = {
    "body_type": ("Body type", "normal"),
    "sex": ("Sex", "male"),
    "diet": ("Diet", "omnivore"),
    "how_often_shower": ("How often shower", "daily"),
    "heating_energy_source": ("Heating energy source", "electricity"),
    "transport": ("Transport", "private"),
    "vehicle_type": ("Vehicle type", "petrol"),
    "social_activity": ("Social activity", "sometimes"),
    "air_travel": ("Frequency of air travel", "rarely"),
    "waste_bag_size": ("Waste bag size", "medium"),
    "energy_efficiency": ("Energy efficiency", "No"),
}
NUMBERS = {
    "monthly_grocery_bill": ("Monthly grocery bill", 150),
    "vehicle_monthly_distance_km": ("Vehicle monthly distance (km)", 5000),
    "waste_bag_weekly_count": ("Waste bags per week", 3),
    "tv_pc_daily_hours": ("TV / PC hours per day", 4),
    "internet_daily_hours": ("Internet hours per day", 4),
    "new_clothes_monthly": ("New clothes per month", 5),
}
LISTS = {
    "recycling": ("Recycling", ["Paper"]),
    "cooking_with": ("Cooking with", ["Stove"]),
}
FIELD_ORDER = list(DROPDOWNS) + list(NUMBERS) + list(LISTS)


def choices(field: str) -> list[str]:
    """Allowed values come from the schema, so the form and the API never disagree."""
    ann = PredictionInput.model_fields[field].annotation
    if get_origin(ann) is list:
        ann = get_args(ann)[0]
    return list(get_args(ann))


def build_ui(app: FastAPI) -> gr.Blocks:
    def run(*values):
        request_id = "ui-" + uuid.uuid4().hex[:12]
        try:
            inputs = PredictionInput(**dict(zip(FIELD_ORDER, values)))
        except ValidationError as exc:
            errors = exc.errors()
            # Log the failing field names, never the values.
            app.state.logger.write({
                "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "request_id": request_id,
                "status": "error",
                "error": "ValidationError",
                "fields": [".".join(str(p) for p in e["loc"]) for e in errors],
            })
            first = errors[0]
            where = ".".join(str(p) for p in first["loc"])
            raise gr.Error(f"{where}: {first['msg']}" if where else first["msg"]) from exc
        result = app.state.service.predict(inputs, request_id)
        return f"{result.predicted_emission:,.0f}", result.model_dump()

    def sync_vehicle(transport: str):
        # Only private transport can have a vehicle; keep the form consistent.
        return gr.Dropdown(value="petrol" if transport == "private" else "None")

    with gr.Blocks(title="Carbon Emission Predictor") as demo:
        gr.Markdown("# Carbon Emission Predictor\nFill the form and press Predict.")
        comps = {}
        with gr.Row():
            with gr.Column():
                for field, (label, default) in DROPDOWNS.items():
                    comps[field] = gr.Dropdown(choices(field), value=default, label=label)
            with gr.Column():
                for field, (label, default) in NUMBERS.items():
                    comps[field] = gr.Number(value=default, label=label, precision=0)
                for field, (label, default) in LISTS.items():
                    comps[field] = gr.CheckboxGroup(choices(field), value=default, label=label)
        button = gr.Button("Predict", variant="primary")
        value_out = gr.Textbox(label="Predicted emission")
        json_out = gr.JSON(label="API response")

        comps["transport"].change(sync_vehicle, comps["transport"], comps["vehicle_type"])
        button.click(
            run, inputs=[comps[f] for f in FIELD_ORDER], outputs=[value_out, json_out]
        )
    return demo
