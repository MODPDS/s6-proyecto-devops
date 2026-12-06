# Imagen del servicio "api" (Python Flask servido con Gunicorn).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Primero las dependencias: Docker reutiliza esta capa si solo cambia el código.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ .

# Usuario sin privilegios (buena práctica de seguridad en contenedores).
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data /app/logs && chown -R appuser /app/logs
USER appuser

# Puerto interno: solo accesible dentro de la red de Docker Compose.
EXPOSE 5000

# Healthcheck propio de la imagen (Compose lo redefine con sus parámetros).
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)"

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "app:app"]
