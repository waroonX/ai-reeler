# Installs Node deps next to this skill (on E:, nothing on C:). Safe to re-run.
$skill = Split-Path -Parent $PSScriptRoot
Set-Location $skill
if (-not (Test-Path package.json)) { npm init -y | Out-Null }
npm install three@0.152.2 puppeteer-core sharp --no-audit --no-fund --loglevel=error
New-Item -ItemType Directory -Force (Join-Path $skill 'work') | Out-Null
Write-Host "SETUP OK"
