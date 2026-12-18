# Descripción para Docker Hub (rperdomo4/factory-graphify)

## Descripción corta (máximo 100 caracteres)

graphify 0.9.130 para análisis AST local sin red. Uso propio, sin garantía.

## Overview

# factory-graphify

Imagen mínima de [graphify](https://github.com/Graphify-Labs/graphify) (paquete
`graphifyy` de PyPI) para construir y consultar un grafo de conocimiento del
código en modo `--code-only`: análisis AST local, sin LLM, sin API keys y sin
red. La uso como parte de una software factory propia.

## Uso propio y sin garantía

Esta imagen es para uso personal y de mi equipo. Se publica tal cual, **sin
garantía de ningún tipo**, expresa o implícita, ni de funcionamiento,
seguridad, mantenimiento o actualización. No tiene soporte. Si la usas, lo
haces bajo tu propia responsabilidad; para uso serio, revisa el Dockerfile y
constrúyela tú.

Bájala siempre por digest, no solo por etiqueta:

```bash
docker pull rperdomo4/factory-graphify@sha256:277e5b834f4250d3cfd15e4a981b58adaedbb048fe5ebf40889c81b92f262fc9
```

## Cómo está construida

```dockerfile
FROM python:3.12-slim
ARG GRAPHIFY_VERSION=0.9.130
RUN pip install --no-cache-dir "graphifyy==${GRAPHIFY_VERSION}" \
 && graphify --help | grep -q -- "--code-only"
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
ENTRYPOINT ["graphify"]
```

Plataformas: `linux/amd64` y `linux/arm64`. No contiene código, datos ni
credenciales de ningún proyecto.

## Uso sin red

```bash
docker run --rm --pull never --network none \
  -v "$PWD:$PWD:ro" -v "$PWD/graph-out:$PWD/graph-out" -w "$PWD" \
  rperdomo4/factory-graphify:0.9.130 extract "$PWD" --code-only --out "$PWD/graph-out"
```

## Licencias

- **graphify** © 2026 Safi Shamsi y los contribuidores de Graphify, bajo la
  [Apache License 2.0](https://github.com/Graphify-Labs/graphify/blob/main/LICENSE).
  Partes contribuidas antes del cambio de licencia siguen disponibles bajo la
  licencia MIT ([LICENSE-MIT](https://github.com/Graphify-Labs/graphify/blob/main/LICENSE-MIT)).
  Ver su [NOTICE](https://github.com/Graphify-Labs/graphify/blob/main/NOTICE).
  Los textos de LICENSE, LICENSE-MIT y NOTICE vienen dentro de la imagen, en
  `/usr/local/lib/python3.12/site-packages/graphifyy-0.9.130.dist-info/licenses/`.
- **Imagen base** [`python:3.12-slim`](https://hub.docker.com/_/python):
  Python bajo la Python Software Foundation License, sobre Debian, cuyos
  paquetes tienen sus propias licencias libres.
- **Dependencias de Python** de graphify: cada una con su propia licencia,
  incluida en su carpeta `dist-info` dentro de la imagen.

Esta imagen no está afiliada ni respaldada por los autores de graphify.
