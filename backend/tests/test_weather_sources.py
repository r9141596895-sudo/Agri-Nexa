from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from backend.app.core import config
from backend.app.main import app
import backend.app.services.weather_service as weather_service_module
from backend.app.services.weather_service import WeatherService

client = TestClient(app)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeClient:
    payload = {}

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def get(self, *args, **kwargs):
        return FakeResponse(self.payload)


def test_open_meteo_forecast_keeps_missing_probabilities_missing(monkeypatch):
    today = datetime.now(timezone.utc).date()
    dates = [(today + timedelta(days=index)).isoformat() for index in range(4)]
    FakeClient.payload = {
        "utc_offset_seconds": 19800,
        "current": {
            "time": f"{dates[0]}T12:00",
            "temperature_2m": 24.5,
            "relative_humidity_2m": 70,
            "wind_speed_10m": 8.0,
            "weather_code": 2,
            "precipitation": 0.0,
        },
        "daily": {
            "time": dates,
            "temperature_2m_max": [28, 29, 30, 31],
            "temperature_2m_min": [18, 19, 20, 21],
            "precipitation_probability_max": [None, 10, 0, 40],
            "weather_code": [2, 3, 1, 61],
        },
    }
    monkeypatch.setattr(weather_service_module.httpx, "Client", FakeClient)
    monkeypatch.setattr(config.settings, "WEATHER_API_KEY", None)

    result = WeatherService().get_weather_forecast(district="Mandya", language="en")

    assert result["available"] is True
    assert result["source_kind"] == "forecast"
    assert result["is_live"] is True
    assert result["rainfall_probability"] is None
    assert result["forecast"][0]["rain_probability"] == 10
    assert result["observation_time"].endswith("+00:00")


def test_unknown_district_does_not_return_another_districts_weather(monkeypatch):
    def unexpected_request(*args, **kwargs):
        raise AssertionError("Unknown locations must not trigger a request using fallback coordinates.")

    monkeypatch.setattr(weather_service_module.httpx, "Client", unexpected_request)

    result = WeatherService().get_weather_forecast(district="Unknown District", language="en")

    assert result["available"] is False
    assert result["source_kind"] == "unavailable"
    assert "coordinates" in result["message"]
    assert "temperature_celsius" not in result


def test_nasa_power_observations_filter_fill_values_and_report_date_lag(monkeypatch):
    today = datetime.now(timezone.utc).date()
    valid_date = (today - timedelta(days=2)).strftime("%Y%m%d")
    missing_date = (today - timedelta(days=1)).strftime("%Y%m%d")
    FakeClient.payload = {
        "header": {"fill_value": -999},
        "properties": {
            "parameter": {
                "T2M": {valid_date: 22.4, missing_date: -999},
                "T2M_MAX": {valid_date: 29.0, missing_date: -999},
                "T2M_MIN": {valid_date: 18.0, missing_date: -999},
                "PRECTOTCORR": {valid_date: 2.5, missing_date: -999},
                "RH2M": {valid_date: 75.0, missing_date: -999},
                "WS2M": {valid_date: 2.0, missing_date: -999},
            }
        },
    }
    monkeypatch.setattr(weather_service_module.httpx, "Client", FakeClient)

    result = WeatherService().get_nasa_power_observations(
        latitude=12.5218,
        longitude=76.8951,
        days=7,
        location_name="Mandya",
    )

    assert result["available"] is True
    assert result["source_kind"] == "near_real_time_daily_observations"
    assert result["is_forecast"] is False
    assert result["observed_through"] == datetime.strptime(valid_date, "%Y%m%d").date().isoformat()
    assert result["data_lag_days"] == 2
    assert len(result["observations"]) == 1
    assert result["observations"][0]["temperature_mean_c"] == 22.4
    assert result["observations"][0]["precipitation_mm"] == 2.5
    assert result["observations"][0]["wind_speed_kmh"] == 7.2


def test_nasa_power_rejects_invalid_coordinates_before_request(monkeypatch):
    def unexpected_request(*args, **kwargs):
        raise AssertionError("Invalid coordinates must be rejected before the request.")

    monkeypatch.setattr(weather_service_module.httpx, "Client", unexpected_request)

    try:
        WeatherService().get_nasa_power_observations(latitude=91, longitude=0)
    except ValueError as exc:
        assert "valid latitude" in str(exc)
    else:
        raise AssertionError("Invalid latitude should raise ValueError.")


def test_nasa_power_route_exposes_dated_observations(monkeypatch):
    expected = {
        "available": True,
        "source_kind": "near_real_time_daily_observations",
        "is_forecast": False,
        "observed_through": "2026-11-30",
        "observations": [{"date": "2026-11-30", "temperature_mean_c": 22.4}],
    }

    def fake_observations(**kwargs):
        assert kwargs["latitude"] == 12.5
        assert kwargs["longitude"] == 76.9
        assert kwargs["days"] == 7
        assert kwargs["location_name"] == "Mandya"
        return expected

    monkeypatch.setattr(
        weather_service_module.weather_service,
        "get_nasa_power_observations",
        fake_observations,
    )

    response = client.get(
        "/api/v1/weather/nasa-power?latitude=12.5&longitude=76.9&location_name=Mandya"
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_nasa_power_route_validates_coordinate_ranges():
    response = client.get("/api/v1/weather/nasa-power?latitude=91&longitude=0")

    assert response.status_code == 422


def test_open_meteo_failure_falls_back_to_openweathermap_current_only(monkeypatch):
    class FallbackClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def get(self, url, *args, **kwargs):
            if "open-meteo.com" in url:
                raise RuntimeError("Open-Meteo timeout")
            return FakeResponse({
                "dt": 1764684000,
                "weather": [{"id": 801, "description": "few clouds"}],
                "main": {"temp": 25.0, "humidity": 68},
                "wind": {"speed": 2.5},
                "rain": {"1h": 0.4},
            })

    monkeypatch.setattr(weather_service_module.httpx, "Client", FallbackClient)
    monkeypatch.setattr(config.settings, "WEATHER_API_KEY", "test-owm-key")

    result = WeatherService().get_weather_forecast(district="Mandya", language="en")

    assert result["available"] is True
    assert result["source_kind"] == "current_observation"
    assert result["current_source"] == "OpenWeatherMap Current Weather API"
    assert result["forecast"] == []
    assert result["wind_speed_kmh"] == 9.0
    assert result["observation_time"] is not None


def test_all_weather_providers_fail_without_fabricated_baseline(monkeypatch):
    class FailingClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def get(self, *args, **kwargs):
            raise RuntimeError("Network down")

    monkeypatch.setattr(weather_service_module.httpx, "Client", FailingClient)
    monkeypatch.setattr(config.settings, "WEATHER_API_KEY", None)

    result = WeatherService().get_weather_forecast(district="Mandya", language="en")

    assert result["available"] is False
    assert result["source_kind"] == "unavailable"
    assert result["is_live"] is False
    assert result["forecast"] == []
    assert "temperature_celsius" not in result


def test_nasa_power_all_fill_values_returns_unavailable(monkeypatch):
    today = datetime.now(timezone.utc).date()
    d1 = (today - timedelta(days=2)).strftime("%Y%m%d")
    d2 = (today - timedelta(days=1)).strftime("%Y%m%d")
    FakeClient.payload = {
        "header": {"fill_value": -999},
        "properties": {
            "parameter": {
                "T2M": {d1: -999, d2: -999},
                "T2M_MAX": {d1: -999, d2: -999},
                "T2M_MIN": {d1: -999, d2: -999},
                "PRECTOTCORR": {d1: -999, d2: -999},
                "RH2M": {d1: -999, d2: -999},
                "WS2M": {d1: -999, d2: -999},
            }
        },
    }
    monkeypatch.setattr(weather_service_module.httpx, "Client", FakeClient)

    result = WeatherService().get_nasa_power_observations(
        latitude=12.5218,
        longitude=76.8951,
        days=7,
        location_name="Mandya",
    )

    assert result["available"] is False
    assert result["is_forecast"] is False
    assert result["observations"] == []
    assert result["observed_through"] is None
    assert result["data_lag_days"] is None


def test_nasa_power_route_returns_502_on_provider_failure(monkeypatch):
    def failing_nasa(**kwargs):
        raise RuntimeError("NASA POWER down")

    monkeypatch.setattr(
        weather_service_module.weather_service,
        "get_nasa_power_observations",
        failing_nasa,
    )

    response = client.get("/api/v1/weather/nasa-power?latitude=12.5&longitude=76.9")

    assert response.status_code == 502


def test_weather_route_preserves_query_contract(monkeypatch):
    captured = {}

    def fake_weather(**kwargs):
        captured.update(kwargs)
        return {
            "available": True,
            "location_name": kwargs["district"],
            "source_kind": "forecast",
            "is_live": True,
            "forecast": [],
            "updated_at": "2026-12-02T00:00:00+00:00",
        }

    monkeypatch.setattr(weather_service_module.weather_service, "get_weather_forecast", fake_weather)

    response = client.get("/api/v1/weather?district=Mysuru&latitude=12.3&longitude=76.6&language=hi")

    assert response.status_code == 200
    assert captured == {
        "district": "Mysuru",
        "latitude": 12.3,
        "longitude": 76.6,
        "language": "hi",
    }
