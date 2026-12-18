#!/usr/bin/env bash
# Instala el skill software-factory-ssdlc en Claude Code.
# macOS, Linux y Windows (desde Git Bash). Uso: bash install.sh
set -euo pipefail

src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skill/software-factory-ssdlc"
base="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
dest="$base/skills/software-factory-ssdlc"

if [ ! -f "$src/SKILL.md" ]; then
  echo "No encuentro $src/SKILL.md. Corre este script desde la raíz del repositorio clonado." >&2
  exit 1
fi

mkdir -p "$base/skills"
if [ -e "$dest" ]; then
  # El respaldo va fuera de skills/: si no, Claude Code lo cargaría como un segundo skill.
  mkdir -p "$base/skills-backup"
  backup="$base/skills-backup/software-factory-ssdlc-$(date +%Y%m%d%H%M%S)"
  mv "$dest" "$backup"
  echo "Había una versión instalada: la moví a $backup"
fi

cp -R "$src" "$dest"
chmod +x "$dest/template/.factory/bin/"* "$dest/template/.factory/checks.sh" "$dest/scripts/"*.py 2>/dev/null || true

echo "Skill instalado en $dest"
echo
echo "Siguiente paso: reinicia Claude Code, abre tu proyecto y pide:"
echo "  «Instala la software factory en este proyecto»"
