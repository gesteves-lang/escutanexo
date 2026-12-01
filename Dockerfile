FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app ./app
COPY templates ./templates
COPY static ./static
COPY scripts ./scripts
RUN useradd -u 1000 -m nexo && mkdir -p /data && chown nexo /data
USER nexo
ENV AMBIENTE=producao PASTA_DADOS=/data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/saude')"
# Um único processo: o agendador de lembretes roda junto e não pode duplicar.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
