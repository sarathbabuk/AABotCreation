$ErrorActionPreference = 'Stop'
Write-Host 'Starting Bot Studio at http://127.0.0.1:8765. Press Ctrl+C to stop.'
python (Join-Path $PSScriptRoot 'app.py')
