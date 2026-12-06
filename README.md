# Catálogo de documentos – Proyecto DevOps (Semana 6)

Solución web local para que una unidad administrativa consulte **una única versión vigente**
de sus documentos de consulta (procedimientos, formularios, instructivos y normativa),
con su categoría y el estado del servicio. Los datos son **simulados**.

| Servicio | Tecnología | Responsabilidad | Puerto |
|---|---|---|---|
| `frontend` | Nginx:alpine | Interfaz del catálogo y proxy hacia la API | `8080:80` (único expuesto) |
| `api` | Python Flask + Gunicorn | `/api/documentos`, `/api/categorias`, `/health` | `5000` interno (no expuesto) |

Flujo: **Navegador → frontend (Nginx) → api (Flask)** por la red interna `catalogo-net`,
usando el nombre de servicio `api` (nunca `localhost` entre contenedores).

## Estructura

```
s6-proyecto-devops/
├── frontend/            # Interfaz web
│   ├── src/             # index.html, app.js, styles.css
│   ├── nginx.conf       # proxy /api y /health → http://api:5000
│   └── Dockerfile
├── api/                 # Servicio API
│   ├── src/app.py
│   ├── tests/test_app.py
│   ├── requirements.txt / requirements-dev.txt
│   └── Dockerfile
├── config/documentos.json   # catálogo simulado (volumen de solo lectura)
├── .github/workflows/ci-pipeline.yml
├── compose.yaml         # definición declarativa comentada
├── compose.escalado.yaml  # override para réplicas de la API
├── .env.example         # plantilla con valores ficticios
├── .gitignore           # excluye .env real
├── evidencias/          # capturas y registros
└── README.md
```

## Requisitos

- Git y una cuenta de GitHub.
- Docker Desktop con Docker Compose v2 (`docker compose version`).
- Navegador web y una terminal (PowerShell, CMD, Git Bash o equivalente).

## 1. Instalación

```bash
git clone https://github.com/MODPDS/s6-proyecto-devops.git
cd s6-proyecto-devops
```

## 2. Configuración

```bash
cp .env.example .env        # en PowerShell: Copy-Item .env.example .env
```

Edite `.env` y reemplace `SECRET_KEY` por un valor propio. **No suba `.env` al repositorio.**

| Variable | Uso | Valor de ejemplo |
|---|---|---|
| `APP_ENV` | Nombre del entorno | `desarrollo` |
| `APP_VERSION` | Etiqueta de las imágenes | `1.0.0` |
| `FRONTEND_PORT` | Puerto del equipo para el frontend | `8080` |
| `LOG_LEVEL` | Nivel de registro de la API | `INFO` |
| `SECRET_KEY` | Clave de la aplicación (obligatoria) | `valor-ficticio-reemplazar` |

## 3. Validación y ejecución

```bash
docker compose config --quiet && echo "configuración válida"
docker compose up -d --build
docker compose ps           # ambos servicios deben indicar (healthy)
```

Abra **http://localhost:8080**: el estado verde y la tabla de documentos se obtienen desde la API.

## 4. Pruebas y verificación

```bash
curl http://localhost:8080/health                         # estado de la API (vía Nginx)
curl http://localhost:8080/api/documentos                 # catálogo completo
curl "http://localhost:8080/api/documentos?categoria=Formularios"
docker compose exec frontend wget -qO- http://api:5000/health   # comunicación por nombre de servicio
curl --max-time 3 http://localhost:5000/health            # debe FALLAR: la API no está expuesta
```

Pruebas unitarias (opcional, sin contenedores):

```bash
pip install -r api/requirements-dev.txt
pytest -v api/tests
```

## 5. Logs y detención ordenada

```bash
docker compose logs -f api frontend
docker inspect --format '{{.State.Health.Status}}' catalogo-api
docker compose stop          # detiene sin eliminar
docker compose down          # elimina contenedores y red (conserva el volumen api-logs)
docker compose down -v       # además elimina el volumen
```

## 6. Ciclo de vida y supervisión de los contenedores

| Etapa | Comando | Qué ocurre |
|---|---|---|
| Crear e iniciar | `docker compose up -d --build` | Construye imágenes, crea red, volumen y contenedores, y los inicia |
| Supervisar estado | `docker compose ps` · `docker inspect --format '{{.State.Health.Status}}' catalogo-api` | Estado `running`/`healthy` de cada servicio |
| Supervisar recursos | `docker stats --no-stream` | CPU, memoria y red por contenedor |
| Supervisar eventos | `docker events --since 10m --filter type=container` | Historial de creación, inicio, healthchecks y reinicios |
| Reiniciar | `docker compose restart api` | Reinicia el servicio sin recrearlo |
| Detener | `docker compose stop` | Contenedores en estado `exited`, se conservan |
| Eliminar | `docker compose down` (`-v` borra volúmenes) | Elimina contenedores y red |

## 7. Escalado y disponibilidad (orquestación)

`compose.escalado.yaml` sobrescribe `compose.yaml` (sin modificarlo) para permitir réplicas de la API:

```bash
docker compose -f compose.yaml -f compose.escalado.yaml up -d --scale api=3
docker compose -f compose.yaml -f compose.escalado.yaml ps        # 3 réplicas healthy
for i in 1 2 3 4 5 6; do curl -s localhost:8080/api/documentos | grep -o '"origen":"[^"]*"'; done
```

Nginx resuelve `api` con el DNS interno de Docker (127.0.0.11) y reparte las consultas entre las réplicas.
Para comprobar la disponibilidad, se detiene el proceso de una réplica; `restart: unless-stopped` la reinicia
y las demás siguen atendiendo:

```bash
docker compose -f compose.yaml -f compose.escalado.yaml exec --index 1 api python -c "import os,signal; os.kill(1, signal.SIGTERM)"
docker compose -f compose.yaml -f compose.escalado.yaml ps        # api-1 vuelve a healthy
docker inspect -f '{{.RestartCount}}' catalogo-documentos-api-1  # reinicios = 1
```

## Pipeline CI/CD (GitHub Actions)

Archivo `.github/workflows/ci-pipeline.yml`, se activa con `push` y `pull_request` hacia `main`:

1. **Validar configuración**: estructura, ausencia de `.env` versionado y `docker compose config`.
2. **Build y pruebas**: `pytest`, `docker compose build`, `up --wait`, pruebas de `/health`
   y `/api/documentos`, verificación de que el puerto 5000 no está expuesto, escalado a 3 réplicas
   con balanceo, prueba de disponibilidad ante la caída de una réplica, logs y `down`.
3. **Escaneo de vulnerabilidades (opcional)**: Grype sobre las imágenes `frontend` y `api` (informativo).
4. **Deploy simulado** (solo `push` a `main`): genera la configuración renderizada (con
   `SECRET_KEY` enmascarada) y muestra el procedimiento `docker compose up -d --build`;
   no publica en servidores externos.

## Seguridad

- `.env` real excluido en `.gitignore`; solo se versiona `.env.example` con valores ficticios.
- `SECRET_KEY` es obligatoria (`${SECRET_KEY:?}`): sin `.env`, Compose se detiene en vez de usar un valor inseguro.
- La API no expone puertos al equipo anfitrión y se ejecuta con un usuario sin privilegios.
- Los datos se montan en **solo lectura**; el workflow usa `permissions: contents: read`.

## Solución de problemas

| Síntoma | Causa | Solución |
|---|---|---|
| `required variable SECRET_KEY is missing a value` | No existe `.env` | `cp .env.example .env` |
| `port is already allocated` en 8080 | Otro programa usa el puerto | Cambie `FRONTEND_PORT` en `.env` |
| Frontend no inicia | La API aún no está `healthy` | `docker compose logs api` |
