# syntax=docker/dockerfile:1

## -----------------------------------------------------
## Build stage (use tag with -dev suffix)
FROM dhi.io/python:3.15-alpine-dev AS build-stage

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/purple-air/venv/bin:$PATH" \
    PURPLE_AIR_CONNECTION_RETRY_INTERVAL=5.0

# Required runtime secrets from environment variables:
# - PURPLE_AIR_MQTT_USERNAME
# - PURPLE_AIR_MQTT_PASSWORD
# - PURPLE_AIR_API_KEY

WORKDIR /purple-air

RUN python -m venv /purple-air/venv
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

## -----------------------------------------------------
## Final stage (use the same tag as above but without the -dev suffix e.g. 3.9.23-debian13-fips)
FROM dhi.io/python:3.15-alpine AS runtime-stage

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/purple-air/venv/bin:$PATH" \
    PURPLE_AIR_CONNECTION_RETRY_INTERVAL=5.0

# Required runtime secrets from environment variables:
# - PURPLE_AIR_MQTT_USERNAME
# - PURPLE_AIR_MQTT_PASSWORD
# - PURPLE_AIR_API_KEY

WORKDIR /purple-air

COPY --from=build-stage /purple-air/venv /purple-air/venv
COPY src/purple-air-to-mqtt.py .

CMD ["python", "purple-air-to-mqtt.py"]
