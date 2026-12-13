# Build context: repo root (see sut/docker-compose.yml).
FROM python:3.12-slim
WORKDIR /app
COPY sut/conduit/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY sut/__init__.py sut/toggles.py sut/
COPY sut/conduit sut/conduit
ENV HOST=0.0.0.0 PORT=8000 CONDUIT_DB=/tmp/conduit.sqlite3 \
    COVERAGE_RCFILE=/app/sut/conduit/coverage.ini \
    PYTHONPATH=/app:/app/sut/conduit DJANGO_SETTINGS_MODULE=realworld.settings \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=10 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["coverage", "run", "-m", "qa_hooks.serve"]
