import logging
import math
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List, Tuple
import httpx
from backend.app.core.config import settings

logger = logging.getLogger("krishi_mitra.weather")

DISTRICT_COORDS: Dict[str, tuple[float, float]] = {
    "mandya": (12.5218, 76.8951),
    "mysuru": (12.2958, 76.6394),
    "hassan": (13.0033, 76.1004),
    "tumakuru": (13.3409, 77.1010),
    "kolar": (13.1358, 78.1291),
    "chikkaballapura": (13.4355, 77.7275),
    "ramanagara": (12.7209, 77.2799),
    "bengaluru urban": (12.9716, 77.5946),
    "bengaluru rural": (13.2385, 77.5615),
    "belagavi": (15.8497, 74.4977),
    "dharwad": (15.4589, 75.0078),
    "haveri": (14.7958, 75.3992),
    "gadag": (15.4167, 75.6167),
    "bagalkot": (16.1691, 75.6615),
    "vijayapura": (16.8302, 75.7100),
    "kalaburagi": (17.3297, 76.8343),
    "bidar": (17.9104, 77.5199),
    "raichur": (16.2076, 77.3463),
    "yadgir": (16.7700, 77.1400),
    "ballari": (15.1394, 76.9214),
    "vijayanagara": (15.2736, 76.3900),
    "shivamogga": (13.9299, 75.5681),
    "davanagere": (14.4644, 75.9218),
    "chitradurga": (14.2251, 76.3980),
    "chikkamagaluru": (13.3153, 75.7754),
    "chamarajanagar": (11.9261, 76.9437),
    "kodagu": (12.4244, 75.7382),
    "dakshina kannada": (12.8703, 74.8806),
    "udupi": (13.3409, 74.7421),
    "uttara kannada": (14.7951, 74.6869),
    "koppal": (15.3456, 76.1553),
    "pune": (18.5204, 73.8567),
    "ludhiana": (30.9010, 75.8573),
    "jaipur": (26.9124, 75.7873),
    "thanjavur": (10.7870, 79.1378),
}


def _wmo_condition(code: int, language: str = "en") -> str:
    if code == 0:
        return {"kn": "ಸ್ಪಷ್ಟ ಆಕಾಶ (Clear Sky)", "hi": "साफ आसमान", "en": "Clear Sky"}.get(language, "Clear Sky")
    if code in (1, 2):
        return {"kn": "ಭಾಗಶಃ ಮೋಡ (Partly Cloudy)", "hi": "आंशिक बादल", "en": "Partly Cloudy"}.get(language, "Partly Cloudy")
    if code == 3:
        return {"kn": "ಮೋಡ ಕವಿದ ವಾತಾವರಣ (Overcast)", "hi": "घने बादल", "en": "Overcast"}.get(language, "Overcast")
    if 51 <= code <= 67 or 80 <= code <= 82:
        return {"kn": "ಮಳೆ ಸಾಧ್ಯತೆ (Rain Showers)", "hi": "बारिश की संभावना", "en": "Rain Showers"}.get(language, "Rain Showers")
    if code >= 95:
        return {"kn": "ಗುಡುಗು ಸಹಿತ ಮಳೆ (Thunderstorm)", "hi": "आंधी-तूफान", "en": "Thunderstorm"}.get(language, "Thunderstorm")
    return {"kn": "ಸಾಧಾರಣ ಹವಾಮಾನ (Mild Weather)", "hi": "सामान्य मौसम", "en": "Mild Weather"}.get(language, "Mild Weather")


def _agromet_advisory(temp: float, rain_prob: float, language: str = "en") -> str:
    if rain_prob >= 60:
        if language == "kn":
            return "ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಮಳೆ ಸಾಧ್ಯತೆ ಹೆಚ್ಚು: ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ ಮತ್ತು ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಸ್ವಚ್ಛಗೊಳಿಸಿ."
        if language == "hi":
            return "बारिश की अधिक संभावना है: छिड़काव टालें और खेत में जल निकासी की व्यवस्था करें।"
        return "High rain probability: postpone foliar sprays and clear field drainage channels to prevent waterlogging."
    if temp >= 34:
        if language == "kn":
            return "ಹೆಚ್ಚಿನ ತಾಪಮಾನ: ಆವಿಯಾಗುವಿಕೆ ತಪ್ಪಿಸಲು ಸಂಜೆ ವೇಳೆ ನೀರಾವರಿ ನೀಡಿ ಮತ್ತು ಮಲ್ಚಿಂಗ್ (ಹೊದಿಕೆ) ಬಳಸಿ."
        if language == "hi":
            return "उच्च तापमान: वाष्पीकरण कम करने के लिए शाम के समय सिंचाई करें।"
        return "High daytime temperature: irrigate during evening hours and use crop residue mulching to conserve soil moisture."
    if language == "kn":
        return "ಕೃಷಿ ಚಟುವಟಿಕೆಗಳಿಗೆ ಅನುಕೂಲಕರ ಹವಾಮಾನ: ಅಂತರ-ಬೇಸಾಯ, ಕಳೆ ನಿಯಂತ್ರಣ ಮತ್ತು ಸಮತೋಲಿತ ಪೋಷಕಾಂಶ ನೀಡಿಕೆಗೆ ಉತ್ತಮ ಸಮಯ."
    if language == "hi":
        return "कृषि कार्यों के लिए अनुकूल मौसम: निराई-गुड़ाई और संतुलित उर्वरक प्रबंधन के लिए उपयुक्त समय।"
    return "Favorable weather conditions for field inter-cultivation, weeding, and balanced nutrient application."


class WeatherService:
    """
    Forecast service plus a separate NASA POWER near-real-time daily observations feed.
    """

    _CACHE_TTL_SECONDS = 600

    def __init__(self) -> None:
        self._forecast_cache: Dict[Tuple[float, float, str], Tuple[float, Dict[str, Any]]] = {}

    def get_weather_forecast(
        self,
        district: Optional[str] = "Mandya",
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        language: str = "kn",
    ) -> Dict[str, Any]:
        location_name = (district or "Mandya").strip()
        lat, lon = latitude, longitude
        if lat is None or lon is None:
            coords = DISTRICT_COORDS.get(location_name.lower())
            if coords is None:
                return self._unavailable_weather(
                    location_name,
                    self._unavailable_message("unknown_location", language),
                )
            lat, lon = coords
        if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
            return self._unavailable_weather(
                location_name,
                self._unavailable_message("invalid_coordinates", language),
            )

        cache_key = (round(lat, 3), round(lon, 3), language)
        cached_entry = self._forecast_cache.get(cache_key)
        if cached_entry and (time.monotonic() - cached_entry[0]) < self._CACHE_TTL_SECONDS:
            return dict(cached_entry[1])

        # Open-Meteo provides both current conditions and a forecast without synthesizing values.
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    "https://api.open-meteo.com/v1/forecast",
                    params={
                        "latitude": lat,
                        "longitude": lon,
                        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code,precipitation",
                        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
                        "forecast_days": 4,
                        "timezone": "auto",
                    },
                )
                response.raise_for_status()
                om = response.json()

            current = om.get("current", {})
            daily = om.get("daily", {})
            temp = float(current["temperature_2m"])
            humidity = float(current["relative_humidity_2m"])
            wind = float(current["wind_speed_10m"])
            code = int(current["weather_code"])
            rain_values = daily.get("precipitation_probability_max", [])
            today_rain = rain_values[0] if rain_values and rain_values[0] is not None else None

            forecast: List[Dict[str, Any]] = []
            dates = daily.get("time", [])
            tmaxs = daily.get("temperature_2m_max", [])
            tmins = daily.get("temperature_2m_min", [])
            wcodes = daily.get("weather_code", [])
            for index in range(1, min(4, len(dates))):
                weather_code = int(wcodes[index]) if index < len(wcodes) and wcodes[index] is not None else None
                rain_probability = (
                    rain_values[index]
                    if index < len(rain_values) and rain_values[index] is not None
                    else None
                )
                forecast.append({
                    "date": dates[index],
                    "temp_max": tmaxs[index] if index < len(tmaxs) else None,
                    "temp_min": tmins[index] if index < len(tmins) else None,
                    "rain_probability": rain_probability,
                    "condition": _wmo_condition(weather_code, language) if weather_code is not None else "Unknown",
                    "weather_code": weather_code,
                })

            observed_at = self._open_meteo_observation_time(om)
            result = {
                "available": True,
                "configured": True,
                "location_name": location_name,
                "district": location_name,
                "latitude": lat,
                "longitude": lon,
                "temperature_celsius": temp,
                "humidity_pct": humidity,
                "condition": _wmo_condition(code, language),
                "weather_code": code,
                "wind_speed_kmh": round(wind, 1),
                "precipitation_mm": current.get("precipitation"),
                "rainfall_probability": today_rain,
                "forecast": forecast,
                "agricultural_advisory": (
                    _agromet_advisory(temp, int(today_rain), language)
                    if today_rain is not None
                    else None
                ),
                "source": "Open-Meteo Forecast API",
                "current_source": "Open-Meteo Current Conditions",
                "forecast_source": "Open-Meteo Daily Forecast" if forecast else None,
                "forecast_period_start": forecast[0]["date"] if forecast else None,
                "forecast_period_end": forecast[-1]["date"] if forecast else None,
                "source_kind": "forecast",
                "is_live": True,
                "freshness": "live",
                "observation_time": observed_at,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            self._forecast_cache[cache_key] = (time.monotonic(), result)
            return dict(result)
        except Exception:
            logger.warning("Open-Meteo forecast request failed.")

        # OpenWeatherMap's current-conditions endpoint is an observation, not a forecast.
        if settings.WEATHER_API_KEY and settings.WEATHER_API_KEY.strip():
            try:
                with httpx.Client(timeout=8.0) as client:
                    response = client.get(
                        "https://api.openweathermap.org/data/2.5/weather",
                        params={
                            "lat": lat,
                            "lon": lon,
                            "appid": settings.WEATHER_API_KEY.strip(),
                            "units": "metric",
                        },
                    )
                    response.raise_for_status()
                    data = response.json()
                weather = data["weather"][0]
                main = data["main"]
                observation_epoch = data.get("dt")
                observation_time = (
                    datetime.fromtimestamp(observation_epoch, timezone.utc).isoformat()
                    if observation_epoch is not None
                    else None
                )
                rain = data.get("rain") or {}
                return {
                    "available": True,
                    "configured": True,
                    "location_name": location_name,
                    "district": location_name,
                    "latitude": lat,
                    "longitude": lon,
                    "temperature_celsius": float(main["temp"]),
                    "humidity_pct": float(main["humidity"]),
                    "condition": str(weather["description"]).title(),
                    "weather_code": self._open_weather_code_to_wmo(int(weather["id"])),
                    "wind_speed_kmh": round(float(data["wind"]["speed"]) * 3.6, 1),
                    "precipitation_mm": rain.get("1h", rain.get("3h")),
                    "forecast": [],
                    "source": "OpenWeatherMap Current Weather API",
                    "current_source": "OpenWeatherMap Current Weather API",
                    "forecast_source": None,
                    "source_kind": "current_observation",
                    "is_live": True,
                    "freshness": "live",
                    "observation_time": observation_time,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            except Exception:
                logger.warning("OpenWeatherMap current-weather request failed.")

        return self._unavailable_weather(
            location_name,
            self._unavailable_message("providers_unavailable", language),
            lat,
            lon,
        )

    def get_nasa_power_observations(
        self,
        latitude: float,
        longitude: float,
        days: int = 7,
        location_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            raise ValueError("Coordinates must be valid latitude and longitude values.")
        if days < 1 or days > 14:
            raise ValueError("days must be between 1 and 14.")

        today = datetime.now(timezone.utc).date()
        start = today - timedelta(days=max(days * 2, 14))
        end = today - timedelta(days=1)
        parameters = "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,WS2M"
        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.get(
                    "https://power.larc.nasa.gov/api/temporal/daily/point",
                    params={
                        "parameters": parameters,
                        "community": "AG",
                        "longitude": longitude,
                        "latitude": latitude,
                        "start": start.strftime("%Y%m%d"),
                        "end": end.strftime("%Y%m%d"),
                        "format": "JSON",
                        "time-standard": "UTC",
                    },
                )
                response.raise_for_status()
                payload = response.json()

            series = payload["properties"]["parameter"]
            fill_value = payload.get("header", {}).get("fill_value", -999)
            date_keys = sorted(series.get("T2M", {}).keys())
            observations = []
            for date_key in date_keys:
                mean_temp = self._nasa_value(series, "T2M", date_key, fill_value)
                if mean_temp is None:
                    continue
                observations.append({
                    "date": datetime.strptime(date_key, "%Y%m%d").date().isoformat(),
                    "temperature_mean_c": mean_temp,
                    "temperature_max_c": self._nasa_value(series, "T2M_MAX", date_key, fill_value),
                    "temperature_min_c": self._nasa_value(series, "T2M_MIN", date_key, fill_value),
                    "precipitation_mm": self._nasa_value(series, "PRECTOTCORR", date_key, fill_value),
                    "humidity_pct": self._nasa_value(series, "RH2M", date_key, fill_value),
                    "wind_speed_kmh": self._nasa_value(series, "WS2M", date_key, fill_value, multiplier=3.6),
                })

            observations = observations[-days:]
            observed_through = observations[-1]["date"] if observations else None
            observation_start = observations[0]["date"] if observations else None
            lag_days = (
                (today - datetime.strptime(observed_through, "%Y-%m-%d").date()).days
                if observed_through
                else None
            )
            return {
                "available": bool(observations),
                "location_name": location_name or "Selected farm location",
                "latitude": latitude,
                "longitude": longitude,
                "source": "NASA POWER Daily API",
                "source_url": "https://power.larc.nasa.gov/docs/services/api/temporal/daily/",
                "community": "AG",
                "parameters": ["T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR", "RH2M", "WS2M"],
                "source_kind": "near_real_time_daily_observations",
                "is_forecast": False,
                "observation_start": observation_start,
                "observation_end": observed_through,
                "observed_through": observed_through,
                "data_lag_days": lag_days,
                "requested_days": days,
                "observations": observations,
                "wind_unit_conversion": "Converted from NASA POWER WS2M (m/s * 3.6) to km/h",
                "note": (
                    "Daily satellite and model-derived data can be delayed; these are recent observations, not live conditions or a forecast."
                    if observations
                    else "No usable non-fill daily NASA POWER observations were returned for this date range."
                ),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as exc:
            logger.warning("NASA POWER daily observation request failed.")
            raise RuntimeError("NASA POWER daily observations are temporarily unavailable.") from exc

    @staticmethod
    def _nasa_value(
        series: Dict[str, Dict[str, Any]],
        parameter: str,
        date_key: str,
        fill_value: Any,
        multiplier: float = 1.0,
    ) -> Optional[float]:
        raw_value = series.get(parameter, {}).get(date_key)
        if raw_value is None:
            return None
        try:
            value = float(raw_value)
            if not math.isfinite(value) or value == float(fill_value):
                return None
            return round(value * multiplier, 1)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _open_meteo_observation_time(payload: Dict[str, Any]) -> Optional[str]:
        raw_time = payload.get("current", {}).get("time")
        if not raw_time:
            return None
        try:
            parsed = datetime.fromisoformat(raw_time)
            if parsed.tzinfo is None:
                offset = int(payload.get("utc_offset_seconds", 0))
                parsed = parsed.replace(tzinfo=timezone(timedelta(seconds=offset)))
            return parsed.astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def _open_weather_code_to_wmo(code: int) -> Optional[int]:
        if 200 <= code <= 232:
            return 95
        if 300 <= code <= 531:
            return 61
        if 600 <= code <= 622:
            return 71
        if code == 800:
            return 0
        if code == 801:
            return 1
        if code == 802:
            return 2
        if code in (803, 804):
            return 3
        return None

    @staticmethod
    def _unavailable_weather(
        location_name: str,
        message: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
    ) -> Dict[str, Any]:
        return {
            "available": False,
            "configured": False,
            "location_name": location_name,
            "district": location_name,
            "latitude": latitude,
            "longitude": longitude,
            "message": message,
            "forecast": [],
            "source": "Live weather unavailable",
            "source_kind": "unavailable",
            "is_live": False,
            "freshness": "unavailable",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _unavailable_message(reason: str, language: str) -> str:
        messages = {
            "unknown_location": {
                "kn": "ಈ ಸ್ಥಳಕ್ಕೆ ನಿರ್ದೇಶಾಂಕಗಳು ಲಭ್ಯವಿಲ್ಲ. ನಕ್ಷೆಯಲ್ಲಿ ಗುರುತಿಸಿದ ಸ್ಥಳವನ್ನು ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ನಿರ್ದೇಶಾಂಕಗಳನ್ನು ಒದಗಿಸಿ.",
                "hi": "इस स्थान के निर्देशांक उपलब्ध नहीं हैं। कोई मैप किया हुआ स्थान चुनें या निर्देशांक दें।",
                "en": "No coordinates are available for this location. Select a mapped location or provide coordinates.",
            },
            "invalid_coordinates": {
                "kn": "ಆಯ್ಕೆಮಾಡಿದ ಸ್ಥಳದ ನಿರ್ದೇಶಾಂಕಗಳು ಅಮಾನ್ಯವಾಗಿವೆ.",
                "hi": "चुने गए स्थान के निर्देशांक अमान्य हैं।",
                "en": "The selected location coordinates are invalid.",
            },
            "providers_unavailable": {
                "kn": "ನೇರ ಹವಾಮಾನ ಸೇವೆಗಳು ಲಭ್ಯವಿಲ್ಲ. ಯಾವುದೇ ಮುನ್ಸೂಚನೆ ಅಥವಾ ಪ್ರಸ್ತುತ ಓದನ್ನು ತೋರಿಸಲಾಗುತ್ತಿಲ್ಲ.",
                "hi": "लाइव मौसम सेवाएँ उपलब्ध नहीं हैं। कोई पूर्वानुमान या वर्तमान रीडिंग नहीं दिखाई जा रही है।",
                "en": "Live weather providers are unavailable. No forecast or current reading is being shown.",
            },
        }
        localized_messages = messages.get(reason, messages["providers_unavailable"])
        return localized_messages.get(language, localized_messages["en"])


weather_service = WeatherService()
