from conftest import VALID, read_log


def post(client, payload, headers=None):
    return client.post("/predict", json=payload, headers=headers)


def test_predict_returns_prediction(client):
    response = post(client, VALID)
    assert response.status_code == 200
    body = response.json()
    assert body["model_name"] == "fake-predictor"
    assert body["predicted_emission"] == 2000.0
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_request_id_from_caller_is_reused(client):
    response = post(client, VALID, headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"
    assert response.json()["request_id"] == "abc-123"


def test_unsafe_request_id_is_replaced(client):
    response = post(client, VALID, headers={"X-Request-ID": "a b"})
    assert response.headers["X-Request-ID"] != "a b"
    assert len(response.headers["X-Request-ID"]) == 32


def test_unknown_category_is_rejected(client, predictor):
    response = post(client, dict(VALID, diet="carnivore"))
    assert response.status_code == 422
    assert predictor.calls == 0  # the model never sees bad input


def test_vehicle_with_public_transport_is_rejected(client, predictor):
    response = post(client, dict(VALID, transport="public"))
    assert response.status_code == 422
    assert predictor.calls == 0


def test_distance_over_transport_limit_is_rejected(client, predictor):
    payload = dict(
        VALID, transport="public", vehicle_type="None", vehicle_monthly_distance_km=3000
    )
    response = post(client, payload)
    assert response.status_code == 422
    assert predictor.calls == 0


def test_missing_field_is_rejected(client, predictor):
    payload = {k: v for k, v in VALID.items() if k != "sex"}
    response = post(client, payload)
    assert response.status_code == 422
    assert predictor.calls == 0


def test_every_request_writes_one_log_line(client, settings):
    post(client, VALID, headers={"X-Request-ID": "good-1"})
    post(client, dict(VALID, diet="carnivore"), headers={"X-Request-ID": "bad-1"})
    ok, error = read_log(settings.log_path)
    assert ok["request_id"] == "good-1" and ok["status"] == "ok"
    assert ok["predicted_emission"] == 2000.0 and ok["latency_ms"] >= 0
    assert error["request_id"] == "bad-1" and error["status"] == "error"
    assert error["error"] == "ValidationError" and error["fields"] == ["diet"]
    # The log names the failing field but never the value that was sent.
    assert "carnivore" not in settings.log_path.read_text(encoding="utf-8")