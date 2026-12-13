# Build context: repo root (see sut/docker-compose.yml).
FROM python:3.12-slim
WORKDIR /app
COPY sut/shoplite/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY sut/__init__.py sut/toggles.py sut/
COPY sut/shoplite sut/shoplite
ENV HOST=0.0.0.0 PORT=8000 SHOP_DB=/tmp/shoplite.db COVERAGE_RCFILE=/app/sut/shoplite/coverage.ini \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=10 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["coverage", "run", "-m", "sut.shoplite.serve"]
