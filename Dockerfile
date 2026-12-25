FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_DEBUG=0 PORT=10000
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd --system --uid 10001 kannakku
COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt && pip check
COPY app.py production.py ./
COPY kannakku/*.py ./kannakku/
COPY kannakku/languages/*.py ./kannakku/languages/
COPY static/ ./static/
USER 10001
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request, json; assert json.load(urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health', timeout=3)) == {'ok': True}"
CMD ["sh", "-ec", "test -n \"$SARVAM_API_KEY\" || { echo 'Missing SARVAM_API_KEY' >&2; exit 1; }; exec gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 150 'production:create_app()'"]
