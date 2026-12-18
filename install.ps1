# Instala el skill software-factory-ssdlc en Claude Code (Windows, PowerShell).
# Uso: powershell -ExecutionPolicy Bypass -File .\install.ps1
$ErrorActionPreference = 'Stop'

$src = Join-Path $PSScriptRoot 'skill\software-factory-ssdlc'
$base = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME '.claude' }
$skills = Join-Path $base 'skills'
$dest = Join-Path $skills 'software-factory-ssdlc'

if (-not (Test-Path (Join-Path $src 'SKILL.md'))) {
    throw "No encuentro $src\SKILL.md. Corre este script desde la raíz del repositorio clonado."
}

New-Item -ItemType Directory -Force -Path $skills | Out-Null
if (Test-Path $dest) {
    # El respaldo va fuera de skills\: si no, Claude Code lo cargaría como un segundo skill.
    $backups = Join-Path $base 'skills-backup'
    New-Item -ItemType Directory -Force -Path $backups | Out-Null
    $backup = Join-Path $backups "software-factory-ssdlc-$(Get-Date -Format yyyyMMddHHmmss)"
    Move-Item $dest $backup
    Write-Host "Había una versión instalada: la moví a $backup"
}

Copy-Item -Recurse $src $dest

Write-Host "Skill instalado en $dest"
Write-Host ""
Write-Host "Siguiente paso: reinicia Claude Code, abre tu proyecto y pide:"
Write-Host "  «Instala la software factory en este proyecto»"
