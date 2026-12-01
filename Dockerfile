FROM python:3.13-slim-trixie

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        fonts-dejavu-core libharfbuzz-subset0 libpango-1.0-0 libpangoft2-1.0-0 nginx \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --no-create-home renderer

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py rendering.py gunicorn.conf.py openapi.json ./
COPY templates/ templates/
COPY static/ static/
COPY deploy/configure_openapi.py deploy/nginx.conf deploy/pdf-api.conf deploy/start.sh deploy/

USER renderer
EXPOSE 8000 8080
CMD ["bash", "deploy/start.sh"]
