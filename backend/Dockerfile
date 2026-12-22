FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/Fqih/moniq"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY . .
RUN pip install --no-cache-dir -e ".[dev]"
RUN useradd -r -u 10001 moniq
USER moniq
EXPOSE 8000
CMD ["uvicorn", "app.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
