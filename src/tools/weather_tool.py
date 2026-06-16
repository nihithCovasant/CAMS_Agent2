"""
Live weather: OpenWeatherMap when an API key is set; otherwise wttr.in (no key) for local/demo.
Auto-discovered by the tool registry. Single string input for LangGraph retriever compatibility.
"""

import re
from typing import Any, Optional
from urllib.parse import quote

import httpx
from langchain_core.tools import tool

from src.config.settings import settings

_OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
_WTTR_URL_TEMPLATE = "https://wttr.in/{location}?format=j1"

# Cache config-derived key once per process (env always wins on each call first)
_owm_config_key_loaded = False
_owm_config_key: Optional[str] = None


def _normalize_location_query(raw: str) -> str:
    """Strip common phrasing so weather backends get a usable city string."""
    s = (raw or "").strip()
    if not s:
        return ""
    s = re.sub(
        r"(?i)^(what'?s|what is|tell me|show me|get)\s+",
        "",
        s,
    )
    s = re.sub(r"(?i)^(the\s+)?(current\s+)?weather\s+(in|for|at)\s+", "", s)
    s = re.sub(r"(?i)\s+(weather|forecast).*$", "", s)
    return s.strip()


def _openweathermap_api_key() -> Optional[str]:
    """Env (.env / secret manager) first, then agent_config.json → secrets.openweathermap.api_key."""
    env_key = settings.openweathermap_api_key
    if env_key and str(env_key).strip():
        return str(env_key).strip()

    global _owm_config_key_loaded, _owm_config_key
    if not _owm_config_key_loaded:
        _owm_config_key_loaded = True
        try:
            from src.config.agent_config import load_agent_config, get_secrets

            cfg = load_agent_config()
            sec = get_secrets("default", cfg)
            ow = sec.get("openweathermap") or {}
            k = ow.get("api_key") or sec.get("openweathermap_api_key")
            _owm_config_key = str(k).strip() if k else None
        except Exception:
            _owm_config_key = None

    return _owm_config_key


def _weather_openweathermap(q: str, key: str) -> str:
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(
                _OPENWEATHER_URL,
                params={
                    "q": q,
                    "appid": key,
                    "units": "metric",
                },
            )
    except httpx.RequestError as e:
        return f"Weather request failed (network): {e}"

    if r.status_code == 401:
        return "OpenWeatherMap rejected the API key (401). Check OPENWEATHERMAP_API_KEY or secrets.openweathermap.api_key."
    if r.status_code == 404:
        return f'No weather data for "{q}". Try a clearer city name.'
    if r.status_code != 200:
        return f"Weather API error ({r.status_code}): {r.text[:200]}"

    data: dict[str, Any] = r.json()
    name = data.get("name", q)
    country = (data.get("sys") or {}).get("country", "")
    main = data.get("main") or {}
    weather = (data.get("weather") or [{}])[0]
    desc = weather.get("description", "unknown")
    temp = main.get("temp")
    feels = main.get("feels_like")
    humidity = main.get("humidity")
    wind = (data.get("wind") or {}).get("speed")

    loc = f"{name}, {country}" if country else name
    parts = [
        f"Current weather for {loc}: {desc}.",
    ]
    if temp is not None:
        parts.append(f"Temperature {temp:.0f}°C")
        if feels is not None:
            parts.append(f"(feels like {feels:.0f}°C)")
        parts[-1] += "."
    if humidity is not None:
        parts.append(f"Humidity {humidity}%.")
    if wind is not None:
        parts.append(f"Wind {wind} m/s.")
    return " ".join(parts)


def _weather_wttr_in(q: str) -> str:
    """Public wttr.in JSON API — no API key; suitable for dev/demo."""
    path_loc = quote(q, safe="")
    url = _WTTR_URL_TEMPLATE.format(location=path_loc)
    headers = {"User-Agent": "CAMS-Agent2/1.0 (weather lookup; https://github.com/chubin/wttr.in)"}
    try:
        with httpx.Client(timeout=20.0, headers=headers) as client:
            r = client.get(url)
    except httpx.RequestError as e:
        return f"Weather request failed (network): {e}"

    if r.status_code == 404:
        return f'No weather data for "{q}". Try another spelling or add a country (e.g. Paris,FR).'
    if r.status_code != 200:
        return f"Weather lookup error ({r.status_code}): {r.text[:200]}"

    try:
        data = r.json()
    except Exception:
        return "Weather response could not be parsed. Try again or use a simpler place name."

    cc = (data.get("current_condition") or [{}])[0]
    if not cc:
        return f'No current conditions returned for "{q}".'

    desc_list = cc.get("weatherDesc") or [{}]
    desc = desc_list[0].get("value", "unknown") if isinstance(desc_list[0], dict) else str(desc_list[0])
    temp_c = cc.get("temp_C")
    feels_c = cc.get("FeelsLikeC")
    humidity = cc.get("humidity")
    wind_k = cc.get("windspeedKmph")
    wind_dir = cc.get("winddir16Point")

    area = (data.get("nearest_area") or [{}])[0]
    name = area.get("areaName", [{}])[0].get("value", q) if isinstance(area.get("areaName"), list) else area.get("areaName", q)
    region = area.get("region", [{}])
    if isinstance(region, list) and region and isinstance(region[0], dict):
        region = region[0].get("value", "")
    country = area.get("country", [{}])
    if isinstance(country, list) and country and isinstance(country[0], dict):
        country = country[0].get("value", "")
    loc_bits = [b for b in (name, region, country) if b]
    loc = ", ".join(loc_bits) if loc_bits else q

    parts = [f"Current weather for {loc}: {desc}."]
    if temp_c is not None:
        try:
            t = float(temp_c)
            parts.append(f"Temperature {t:.0f}°C")
        except (TypeError, ValueError):
            parts.append(f"Temperature {temp_c}°C")
        if feels_c is not None:
            try:
                f_like = float(feels_c)
                parts.append(f"(feels like {f_like:.0f}°C)")
            except (TypeError, ValueError):
                parts.append(f"(feels like {feels_c}°C)")
        parts[-1] += "."
    if humidity is not None:
        parts.append(f"Humidity {humidity}%.")
    if wind_k is not None:
        wdir = f", {wind_dir}" if wind_dir else ""
        parts.append(f"Wind {wind_k} km/h{wdir}.")
    parts.append("(Source: wttr.in — set OPENWEATHERMAP_API_KEY for OpenWeatherMap.)")
    return " ".join(parts)


@tool
def live_weather(location_query: str) -> str:
    """Fetch current weather for a place. Input is a city name or short location phrase (e.g. 'London', 'Austin TX')."""
    q = _normalize_location_query(location_query)
    if not q:
        q = location_query.strip() if location_query else ""
    if not q:
        return "Please name a city or place to look up weather."

    key = _openweathermap_api_key()
    if key:
        return _weather_openweathermap(q, key)
    return _weather_wttr_in(q)
