FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr poppler-utils \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md /app/
COPY src /app/src

RUN pip install --no-cache-dir .

COPY scripts /app/scripts
RUN mkdir -p /app/output

EXPOSE 8000

CMD ["riverwalk-ccrs-assistant-serve", "--host", "0.0.0.0", "--port", "8000"]
