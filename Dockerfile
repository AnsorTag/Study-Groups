FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_ENV=production PORT=10000
WORKDIR /srv
COPY requirements.txt .
RUN sed '/^pytest/d' requirements.txt > /tmp/runtime.txt \
    && python -m pip install --no-cache-dir --upgrade pip==26.3.1 \
    && python -m pip install --no-cache-dir -r /tmp/runtime.txt \
    && useradd --system --uid 10001 --no-create-home study
COPY app/ app/
USER study
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=12s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health',timeout=10)"
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"$PORT\" --no-access-log"]
