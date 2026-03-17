FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=Asia/Tashkent \
    API_BASE_URL=https://vobkent1politex.uz \
    MQTT_BROKER_HOST=85.239.63.24 \
    MQTT_BROKER_PORT=1883 \
    MQTT_USERNAME=taxi_user \
    MQTT_PASSWORD=Elbek780900e

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app

CMD ["python", "-m", "bot.main"]
