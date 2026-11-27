<#
  Single entry point for the reel toolchain. Sets every cache/model path to E: first.

  .\reel.ps1 doctor                                   health check (starts Ollama if needed)
  .\reel.ps1 make "topic" [--template NAME] [...]     make a reel (see pipeline/make_reel.py)
  .\reel.ps1 template list|show|new|add-ref|validate|preview ...
  .\reel.ps1 voice list|add|samples ...
  .\reel.ps1 socials <slug>                           rebuild output\<slug>\socials.txt from script.json
  .\reel.ps1 analyze <video> <out_dir>                analyze one video without a template
#>
$ErrorActionPreference = 'Continue'
$Base = 'E:\Ai Reels'
if (-not (Test-Path "$Base\ai-reeler")) {
  Write-Host ''
  Write-Host '!!! WARNING: The E: SSD (E:\Ai Reels) is NOT connected. !!!' -ForegroundColor Red
  Write-Host 'Plug in the SSD and try again. Nothing will be installed on C: as a fallback.' -ForegroundColor Red
  exit 2
}
$env:OLLAMA_MODELS = "$Base\ollama-models"
$env:UV_CACHE_DIR = "$Base\cache\uv"
$env:UV_LINK_MODE = 'copy'
$env:UV_PYTHON_INSTALL_DIR = "$Base\tools\python"
$env:npm_config_cache = "$Base\cache\npm"
$env:HF_HOME = "$Base\cache\huggingface"
$env:TORCH_HOME = "$Base\cache\torch"
$env:PYTHONIOENCODING = 'utf-8'
$env:Path = "$Base\tools\uv;$Base\tools\ollama;" + $env:Path

$uv = "$Base\tools\uv\uv.exe"
$map = @{ doctor = 'doctor.py'; make = 'make_reel.py'; template = 'templates.py'; voice = 'voice.py'; analyze = 'analyze_ref.py'; socials = 'socials.py' }
if ($args.Count -eq 0 -or -not $map.ContainsKey($args[0])) {
  Get-Content $PSCommandPath | Select-Object -Skip 1 -First 10
  exit 1
}
Push-Location "$Base\ai-reeler"
try {
  $rest = @($args | Select-Object -Skip 1)
  & $uv run --quiet python "pipeline/$($map[$args[0]])" @rest
  exit $LASTEXITCODE
} finally { Pop-Location }
