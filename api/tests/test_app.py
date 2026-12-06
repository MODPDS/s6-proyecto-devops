"""Pruebas unitarias de la API (se ejecutan con pytest en GitHub Actions)."""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
os.environ["DATA_FILE"] = str(RAIZ / "config" / "documentos.json")
sys.path.insert(0, str(RAIZ / "api" / "src"))

from app import app  # noqa: E402

cliente = app.test_client()


def test_health_responde_ok():
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"
    assert r.get_json()["documentos"] > 0


def test_documentos_entrega_catalogo_con_categoria():
    r = cliente.get("/api/documentos")
    datos = r.get_json()
    assert r.status_code == 200
    assert datos["total"] == len(datos["documentos"]) >= 8
    for doc in datos["documentos"]:
        assert {"codigo", "titulo", "categoria", "version"} <= doc.keys()


def test_filtro_por_categoria():
    r = cliente.get("/api/documentos?categoria=Formularios")
    datos = r.get_json()
    assert r.status_code == 200
    assert all(d["categoria"] == "Formularios" for d in datos["documentos"])


def test_categoria_inexistente_devuelve_404():
    assert cliente.get("/api/documentos?categoria=Recetas").status_code == 404


def test_categorias_resumen():
    nombres = [c["categoria"] for c in cliente.get("/api/categorias").get_json()]
    assert {"Procedimientos", "Formularios", "Instructivos", "Normativa"} <= set(nombres)
