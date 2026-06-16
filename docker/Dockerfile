# syntax=docker/dockerfile:1
# Multi-stage build: venv in builder, slim runtime image.
# Requirements use vendored stubs under ./vendor (editable installs) — vendor must be copied before pip.

FROM python:3.12-slim AS builder

WORKDIR /app

RUN python3 -m venv venv
ENV PATH="/app/venv/bin:$PATH"

COPY requirements.txt .
COPY vendor/ ./vendor/

RUN pip install --upgrade pip \
    && pip install -r requirements.txt --no-input

# Production stage
FROM python:3.12-slim

WORKDIR /app

COPY --from=builder /app/venv /app/venv
ENV PATH="/app/venv/bin:$PATH"

COPY src/ ./src/
# Editable installs in the venv point at /app/vendor/…
COPY vendor/ ./vendor/

COPY docker/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/docker-entrypoint.sh && \
    chmod +x /usr/local/bin/docker-entrypoint.sh

RUN mkdir -p /app/config /app/secrets

ENV HOST=0.0.0.0
ENV PORT=8007
ENV LOG_LEVEL=INFO

EXPOSE 8007

# Respect PORT at runtime (read by app and by this check)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import os,urllib.request; p=os.environ.get('PORT','8007'); urllib.request.urlopen(f'http://127.0.0.1:{p}/health/live')" || exit 1

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["python", "-m", "src.agent"]
