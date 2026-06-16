# Docker — DevOps handoff

## What ships in the image

- **App:** `src/` (FastAPI agent, LangGraph, `POST /agent/run`, health routes).
- **Vendored deps:** `vendor/cams_otel_stub` and `vendor/platform_sdk_stub` (editable installs from `requirements.txt`). The runtime image **includes** `vendor/` so those installs keep working.
- **Default config:** `src/config/agent_config.json` baked in unless overridden (see below).

## Build (no GCP secret required)

From the **repository root** (parent of `docker/`):

```bash
docker build -t cams-agent2:latest -f docker/Dockerfile .
```

## Run

Minimal:

```bash
docker run --rm -p 8007:8007 \
  -e GOOGLE_API_KEY=<litellm-virtual-key-or-gateway-key> \
  cams-agent2:latest
```

- **LiteLLM / Gemini via gateway:** set `GOOGLE_API_KEY` to whatever your LiteLLM proxy expects (often a virtual key). Optional: mount config with `secrets.litellm.api_key` instead.
- **OpenWeatherMap:** optional. If unset, `live_weather` uses **wttr.in** (no key). Set `OPENWEATHERMAP_API_KEY` for OpenWeatherMap only.
- **CAMS auth DB / JWT:** for local-style runs use `-e USE_AUTH_DATABASE=false` (default in `settings`). Production: DB URL + JWT as per your platform.

## Override `agent_config.json`

Pick one:

| Method | Notes |
|--------|--------|
| **Volume** | Mount file at `/app/config/agent_config.json` — entrypoint copies it into `src/config/`. |
| **Env** | Set `CONFIG_JSON` to the full JSON string — entrypoint writes `src/config/agent_config.json`. |
| **Path** | Set `APP_CONFIG_PATH` to a file inside the container (e.g. another mount target). |

Example with mounted config:

```bash
docker run --rm -p 8007:8007 \
  -v /path/on/host/agent_config.json:/app/config/agent_config.json:ro \
  -e GOOGLE_API_KEY=... \
  cams-agent2:latest
```

## Health checks

- **Liveness:** `GET /health/live` (used by Dockerfile `HEALTHCHECK` and compose).
- **Readiness:** `GET /health/ready` (if implemented in app — confirm in `src/agent/__main__.py`).

Default listen **port** is **8007** (`PORT` env).

## Private PyPI / Artifact Registry (optional)

This repo’s `requirements.txt` installs from **PyPI + local `vendor/`** only. If you fork and add private wheels from GCP Artifact Registry (or another index), restore a BuildKit `RUN --mount=type=secret,...` pattern and document the secret name for CI.

## Compose

`docker-compose.yml` in the repo root is for **local** smoke tests; extend `environment:` with keys your environment needs (`GOOGLE_API_KEY`, `OPENWEATHERMAP_API_KEY`, `USE_AUTH_DATABASE`, etc.).
