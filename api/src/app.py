"""API del catálogo de documentos (servicio "api").

Entrega datos simulados del catálogo leídos desde un archivo JSON montado como
volumen de solo lectura. No usa bases de datos externas ni datos reales.
"""
import json
import logging
import os
import socket
from datetime import datetime, timezone

from flask import Flask, jsonify, request

APP_ENV = os.getenv("APP_ENV", "desarrollo")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DATA_FILE = os.getenv("DATA_FILE", "/app/data/documentos.json")
LOG_DIR = os.getenv("LOG_DIR", "")

app = Flask(__name__)
# El valor real llega por variable de entorno (.env); nunca se escribe en el código.
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "solo-para-pruebas")

handlers = [logging.StreamHandler()]
if LOG_DIR:
    os.makedirs(LOG_DIR, exist_ok=True)
    handlers.append(logging.FileHandler(os.path.join(LOG_DIR, "consultas.log")))
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                    format="%(asctime)s [api] %(levelname)s %(message)s",
                    handlers=handlers)
log = logging.getLogger("catalogo")


def cargar_documentos():
    """Lee el catálogo simulado en cada consulta (refleja cambios sin reconstruir)."""
    with open(DATA_FILE, encoding="utf-8") as archivo:
        return json.load(archivo)


@app.get("/health")
def health():
    """Estado del servicio: lo usan el healthcheck de Docker y el pipeline."""
    try:
        total = len(cargar_documentos())
        estado, codigo = "ok", 200
    except (OSError, ValueError):
        total, estado, codigo = 0, "error", 503
    return jsonify(status=estado, servicio="api", version=APP_VERSION,
                   entorno=APP_ENV, documentos=total,
                   contenedor=socket.gethostname(),
                   hora=datetime.now(timezone.utc).isoformat(timespec="seconds")), codigo


@app.get("/api/documentos")
def documentos():
    """Catálogo completo o filtrado por ?categoria=Nombre."""
    docs = cargar_documentos()
    categoria = request.args.get("categoria")
    if categoria:
        docs = [d for d in docs if d["categoria"].lower() == categoria.lower()]
        if not docs:
            return jsonify(error=f"No existe la categoría '{categoria}'"), 404
    log.info("consulta /api/documentos categoria=%s resultados=%d", categoria or "todas", len(docs))
    return jsonify(total=len(docs), documentos=docs, origen=socket.gethostname())


@app.get("/api/categorias")
def categorias():
    """Categorías disponibles con la cantidad de documentos de cada una."""
    conteo = {}
    for doc in cargar_documentos():
        conteo[doc["categoria"]] = conteo.get(doc["categoria"], 0) + 1
    return jsonify([{"categoria": c, "documentos": n} for c, n in sorted(conteo.items())])


if __name__ == "__main__":  # solo para pruebas manuales sin contenedor
    app.run(host="0.0.0.0", port=5000)
