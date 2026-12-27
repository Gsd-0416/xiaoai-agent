# Start xiaogpt: inject the token from Codex config.toml as OPENAI_API_KEY, then run
# Usage:  .\run.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not $env:OPENAI_API_KEY) {
    $codexConfig = Join-Path $env:USERPROFILE '.codex\config.toml'
    if (Test-Path -LiteralPath $codexConfig) {
        $toml = Get-Content -LiteralPath $codexConfig -Raw
        $m = [regex]::Match($toml, 'experimental_bearer_token\s*=\s*"([^"]+)"')
        if ($m.Success) { $env:OPENAI_API_KEY = $m.Groups[1].Value }
    }
}
if (-not $env:OPENAI_API_KEY) { throw 'OPENAI_API_KEY not found. Set it manually and retry.' }

& "$root\.venv\Scripts\python.exe" "$root\start.py" --config "$root\config.yaml" @args
