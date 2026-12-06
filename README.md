# Carbon Emission Predictor

A web service that predicts an individual's carbon emission from lifestyle inputs. It has a JSON API, a web form, strict input validation, one log line per request, and tests that run without loading the model.

The project structure follows the Tuwaiq Academy guide "Project 01: SnapDetect Line by Line", adapted from image object detection to tabular regression.

## What it does

- `POST /predict` takes 19 lifestyle inputs and returns the predicted emission.
- `/ui` is a form with dropdowns and number boxes that calls the same service.
- `/docs` is the automatic API documentation built from the input schema.
- Inputs outside what the model saw in training are rejected with a 422 instead of returning a meaningless number.

## Model results

Trained on 10,000 rows. The target is `CarbonEmission` (median about 2080, right-skewed).

| Candidate | 5-fold CV MAE |
|---|---|
| Mean baseline | 781.8 |
| Ridge | 176.7 |
| Ridge, log target | 204.1 |
| Gradient boosting | 116.0 |
| **Gradient boosting, log target** | **113.9** |

The winner was chosen by cross-validation on the training set only. The held-out test set (20%) was used once, for the winner:

| Metric | Value |
|---|---|
| MAE | 112.2 |
| RMSE | 155.7 |
| R2 | 0.977 |

Limitations:
- The log target improved CV MAE by only about 2 points over the raw target, which is small.
- The dataset looks synthetic, so these scores should not be read as real-world accuracy.
- The model is a tree ensemble. It cannot extrapolate, which is why inputs are limited to the training ranges.

## Project layout

```
carbon-app\
├── data\                 carbon_emission.csv (not committed)
├── models\               model.joblib (created by train.py)
├── logs\                 requests.jsonl (created when the service runs)
├── samples\              valid.json, bad.json (created by make_samples.py)
├── carbonapp\
│   ├── __init__.py       project root path
│   ├── config.py         settings from environment variables
│   ├── features.py       feature building shared by training and serving
│   ├── schemas.py        input and output contract, validation rules
│   ├── predictors.py     Predictor interface, FakePredictor, SklearnPredictor
│   ├── logs.py           JSONL logger
│   ├── service.py        predict and log, one place for both front doors
│   ├── api.py            FastAPI app, request ids, validation error logging
│   └── ui.py             Gradio form
├── tests\                conftest.py, test_api.py
├── train.py              trains, compares, saves the best model
├── try_predictor.py      scratch script to try the real model
└── make_samples.py       writes the sample request files
```

## Setup (Windows, PowerShell)

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```powershell
cd C:\path\to\carbon-app
uv sync
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned   # once per computer
.venv\Scripts\Activate.ps1
```

Put the dataset at `data\carbon_emission.csv`, then train once:

```powershell
python train.py
```

This prints the cross-validation scores, the test metrics, and saves `models\model.joblib`.

## Run

```powershell
python -m uvicorn carbonapp.api:create_app_with_ui --factory --port 8000
```

- Form: http://127.0.0.1:8000/ui
- API docs: http://127.0.0.1:8000/docs

API only, without the form:

```powershell
python -m uvicorn carbonapp.api:create_app --factory --port 8000
```

## Call the API

Create the sample files, then send one:

```powershell
python make_samples.py
curl.exe -s -H "Content-Type: application/json" -d "@samples\valid.json" http://127.0.0.1:8000/predict
```

Response:

```json
{
  "request_id": "19d007b647bb40c9988622b231223f21",
  "model_name": "hist_gb_log",
  "predicted_emission": 2918.2,
  "latency_ms": 16.7
}
```

Send your own request id in the `X-Request-ID` header (letters, digits, `_` and `-`, up to 64 characters). Unsafe ids are replaced with a generated one. The id is returned in the response header and body and written to the log.

## Input rules

Categorical fields accept only the values seen in training:

| Field | Allowed values |
|---|---|
| `body_type` | normal, obese, overweight, underweight |
| `sex` | female, male |
| `diet` | omnivore, pescatarian, vegan, vegetarian |
| `how_often_shower` | daily, less frequently, more frequently, twice a day |
| `heating_energy_source` | coal, electricity, natural gas, wood |
| `transport` | private, public, walk/bicycle |
| `vehicle_type` | None, diesel, electric, hybrid, lpg, petrol |
| `social_activity` | never, often, sometimes |
| `air_travel` | frequently, never, rarely, very frequently |
| `waste_bag_size` | extra large, large, medium, small |
| `energy_efficiency` | No, Sometimes, Yes |
| `recycling` | list of Paper, Plastic, Glass, Metal (may be empty) |
| `cooking_with` | list of Stove, Oven, Microwave, Grill, Airfryer (may be empty) |

Numeric fields:

| Field | Range |
|---|---|
| `monthly_grocery_bill` | 50 to 299 |
| `vehicle_monthly_distance_km` | 0 to 9999 |
| `waste_bag_weekly_count` | 1 to 7 |
| `tv_pc_daily_hours` | 0 to 24 |
| `internet_daily_hours` | 0 to 24 |
| `new_clothes_monthly` | 0 to 50 |

Rules that match the training data:
- `vehicle_type` must be `None` unless `transport` is `private`, and a private transport user must have a real vehicle type.
- Distance is at most 2000 km for `public` and 99 km for `walk/bicycle`.

Any violation returns HTTP 422 with the field and message, and the model is never called.

## Logging

Every request writes one line to `logs\requests.jsonl`, whether it succeeds or fails:

```json
{"ts": "2026-12-06T02:24:07.109+00:00", "request_id": "19d007...", "model_name": "hist_gb_log", "status": "ok", "error": null, "latency_ms": 16.7, "predicted_emission": 2918.2}
{"ts": "2026-12-06T02:24:07.319+00:00", "request_id": "889fdc...", "status": "error", "error": "ValidationError", "fields": [""]}
```

Rejected requests log the names of the failing fields, never the values, because the inputs describe a person's lifestyle. An empty field name means the rule involves several fields at once, such as vehicle type and transport.

Read the last lines:

```powershell
Get-Content logs\requests.jsonl -Tail 2
```

## Tests

```powershell
python -m pytest tests -v
```

Eight tests cover the normal answer, request id reuse and replacement, unknown categories, the transport and distance rules, missing fields, and the log (including that rejected values are not written to it). They use a fake predictor, so they need no model file and finish in under a second.

## Configuration

Environment variables override the defaults:

| Variable | Default |
|---|---|
| `CARBON_DATA_PATH` | `data\carbon_emission.csv` |
| `CARBON_MODEL_PATH` | `models\model.joblib` |
| `CARBON_LOG_PATH` | `logs\requests.jsonl` |

## Troubleshooting

| Symptom | Fix |
|---|---|
| `running scripts is disabled on this system` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again |
| `.venv` not found | `cd` into the project root, the folder that contains `.venv` |
| `No model at ... Run train.py first.` | Run `python train.py` |
| `address already in use` on port 8000 | Another server is running. Stop it with Ctrl+C or use `--port 8001` |
| 422 with `"loc": ["body"]` and "Field required" | The request body is empty. Recreate the samples with `python make_samples.py` |
| `curl` prints a table instead of JSON | Use `curl.exe`, not `curl`, in PowerShell |
| Changes to `schemas.py` have no effect | Restart the server, it loads the code at startup |
