# config/

Configuración complementaria del entorno local.

- `documentos.json`: catálogo **simulado** de documentos. Se monta en el
  contenedor `api` como volumen de solo lectura; si se edita, la API
  entrega los cambios sin reconstruir la imagen.
