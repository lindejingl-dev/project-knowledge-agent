FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install \
    --timeout 120 --retries 10 --resume-retries 10 \
    "torch==2.15.0+cpu" \
    --index-url https://download.pytorch.org/whl/cpu

RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install \
    --timeout 120 --retries 10 --resume-retries 10 \
    -r requirements.txt \
    && python -m pip check

COPY app ./app
COPY data ./data
COPY reports ./reports
COPY web ./web

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]