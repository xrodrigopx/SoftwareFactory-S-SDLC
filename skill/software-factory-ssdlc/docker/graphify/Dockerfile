# Imagen mínima de graphify para la software factory.
#
# Se construye UNA vez, al instalar la fábrica (es lo único que usa internet):
#   docker build -t factory-graphify:0.9.130 --build-arg GRAPHIFY_VERSION=0.9.130 <skill>/docker/graphify
#
# Después la fábrica la corre siempre con `--pull never --network none`, sin
# variables de entorno del equipo y solo en modo `extract --code-only`
# (análisis AST local): no necesita internet ni API keys, y aunque quisiera
# conectarse no podría.
FROM python:3.12-slim

ARG GRAPHIFY_VERSION=0.9.130

RUN pip install --no-cache-dir "graphifyy==${GRAPHIFY_VERSION}" \
 && graphify --help | grep -q -- "--code-only"

ENV PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp

ENTRYPOINT ["graphify"]
