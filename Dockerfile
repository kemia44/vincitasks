# --- Étape 1 : build (installe les dépendances) ---
FROM python:3.15-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# --- Étape 2 : image finale ---
FROM python:3.15-slim
ENV VINCITASKS_DB=/tmp/vincitasks.db \
    PYTHONUNBUFFERED=1
WORKDIR /app
# Applique les correctifs de sécurité Debian publiés après l'image de base
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
COPY --from=build /install /usr/local
COPY app/ app/
COPY wsgi.py .

ARG APP_VERSION=0.0.0
ENV APP_VERSION=${APP_VERSION}

USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]