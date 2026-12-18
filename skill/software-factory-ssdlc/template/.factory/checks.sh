#!/usr/bin/env bash
# Los checks del repo. Exit 0 solo cuando el código está listo para revisar.
#
# El gate corre este script desde el checkout principal, con el workdir del job
# como directorio actual. Rápido, determinista y no interactivo: sin modos
# watch, sin preguntas, sin nada que reescriba archivos (nada de --fix).
#
# El instalador reemplaza la línea de abajo por los comandos reales, p. ej.:
#   npm ci --prefer-offline
#   npm run lint
#   npm run typecheck
#   npm test -- --run
#   npm run build
set -euo pipefail

echo ".factory/checks.sh no tiene checks todavía. Agrega los comandos de test, lint, typecheck y build del repo." >&2
exit 1
